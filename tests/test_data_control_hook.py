import shutil
import subprocess
from pathlib import Path
import unittest


HOOK = Path(__file__).resolve().parents[1] / 'tools/4gaboards_data_control_hook/index.js'


class DataControlHookTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is required')
    def test_query_result_callbacks_keep_request_context_on_reused_connection(self):
        script = r'''
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {createHmac}=require('node:crypto');
(async () => {
const key='01'.repeat(32);
const a='11111111-1111-4111-8111-111111111111';
const b='22222222-2222-4222-8222-222222222222';
for(const fail of [false,true]) {
  const tags=[],pending=[];
  const receiver={name:'native-query-receiver'};
  const failure=fail?new Error('query failed'):null;
  const client={query(text,values,callback){
    if(text.startsWith('SELECT set_config')){tags.push(values);callback(null);return;}
    pending.push(callback);
  }};
  class Pool{connect(callback){callback(null,client,()=>{});}}
  function load(name){if(name==='node:module')return {createRequire:()=>()=>({Pool})};return require(name);}
  load.resolve=()=> 'fake-adapter';const box={exports:{}};
  vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),{
    require:load,module:box,process:{env:{DATA_CONTROL_SIGNING_KEY:key}},Buffer,
    sails:{log:{warn(){}}}});
  const hook=box.exports({sendNativeQuery:async()=>({rows:[{active:true}]})});hook.initialize();const route=hook.routes.before['/*'].fn;
  function req(owner){const signature=createHmac('sha256',Buffer.from(key,'hex')).update(`${owner}.${owner}`).digest('hex');return {headers:{cookie:`dataControlOwner=${owner}.${owner}.${signature}`}};}
  const response={status(){throw Error('unexpected rejection')}};
  const pool=new Pool();let called=false;
  await route(req(a),response,()=>pool.connect((error,c)=>c.query('SELECT 1',[],function(error,result){
    assert.equal(this,receiver);assert.equal(error,failure);assert.equal(result,'result');
    called=true;pool.connect(()=>{});
  })));
  await route(req(b),response,()=>{
    // A pooled socket can deliver A's result under B's async context.
    pending.shift().call(receiver,failure,'result');
    pool.connect(()=>{}); // Restoring A's callback must not overwrite B's surrounding context.
  });
  assert.equal(called,true);
  assert.deepEqual(JSON.parse(JSON.stringify(tags)),[[a,a],[a,a],[b,b]]);
}
})().catch(error => {console.error(error); process.exitCode=1;});
'''
        result = subprocess.run(['node', '-e', script, str(HOOK)], capture_output=True,
                                text=True, encoding='utf-8', timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('node'), 'Node.js is required for the 4gaBoards hook')
    def test_queued_checkout_keeps_owner_in_nested_callback_and_clears_untagged_checkout(self):
        script = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { createHmac } = require('node:crypto');
(async () => {
const key = '01'.repeat(32);
const a = '11111111-1111-4111-8111-111111111111';
const childA = '33333333-3333-4333-8333-333333333333';
const b = '22222222-2222-4222-8222-222222222222';
const observed = [];
class Pool {
  pending = [];
  connect(done) { this.pending.push(done); }
  releaseQueued() {
    this.pending.shift()(null, { query(_, values, done) { observed.push(values); done(null); } }, () => {});
  }
}
function load(name) {
  if (name === 'node:module') return { createRequire: () => () => ({ Pool }) };
  return require(name);
}
load.resolve = () => 'fake-pg';
const moduleBox = { exports: {} };
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {
  require: load, process: { env: { DATA_CONTROL_SIGNING_KEY: key } }, module: moduleBox, Buffer,
});
const hook = moduleBox.exports({sendNativeQuery:async()=>({rows:[{active:true}]})});
hook.initialize();
const route = hook.routes.before['/*'].fn;
const pool = new Pool();
const response = { status() { throw new Error('Cookie was unexpectedly rejected'); } };
function cookie(run, creator) {
  const data = `${run}.${creator}`;
  return `dataControlOwner=${data}.${createHmac('sha256', Buffer.from(key, 'hex')).update(data).digest('hex')}`;
}
await route({ headers: { cookie: cookie(a, childA) } }, response, () => {
  pool.connect(() => pool.connect(() => {}));
});
await route({ isSocket: true, socket: { handshake: { headers: { cookie: cookie(b, b) } } } }, response, () => {
  // Request B is running when a pooled connection is handed to A's queued callback.
  pool.releaseQueued();
  pool.releaseQueued();
  pool.connect(() => {});
  pool.releaseQueued();
});
await route({ headers: {} }, response, () => pool.connect(() => {}));
pool.releaseQueued();
assert.deepEqual(JSON.parse(JSON.stringify(observed)), [[a, childA], [a, childA], [b, b], ['', '']]);
})().catch(error => {console.error(error); process.exitCode=1;});
'''
        result = subprocess.run(['node', '-e', script, str(HOOK)], capture_output=True,
                                text=True, encoding='utf-8', timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
