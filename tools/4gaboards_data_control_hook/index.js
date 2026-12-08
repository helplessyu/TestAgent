const { AsyncLocalStorage } = require('node:async_hooks');
const { createHmac, timingSafeEqual } = require('node:crypto');
const { createRequire } = require('node:module');

const uuid = '[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}';
const tokenPattern = new RegExp(`^(${uuid})\\.(${uuid})\\.([0-9a-f]{64})$`);
const cookieName = 'dataControlOwner=';

module.exports = function defineDataControlHook(sails) {
  const key = process.env.DATA_CONTROL_SIGNING_KEY;
  if (!key) return {};
  if (!/^[0-9a-f]{64}$/i.test(key)) throw new Error('Invalid Data Control signing key');
  const secret = Buffer.from(key, 'hex');
  const context = new AsyncLocalStorage();
  const fromAdapter = createRequire(require.resolve('sails-postgresql'));
  const { Pool } = fromAdapter('pg');
  const instrumented = new WeakSet();

  function instrument(client) {
    if (instrumented.has(client)) return;
    instrumented.add(client);
    const query = client.query;
    client.query = function queryWithContext(...args) {
      const store = context.getStore();
      const callback = args[args.length - 1];
      if (typeof callback === 'function') {
        args[args.length - 1] = function contextCallback(error, ...values) {
          return context.run(store, () => callback.call(this, error, ...values));
        };
      }
      return query.apply(this, args);
    };
  }

  return {
    initialize() {
      const connect = Pool.prototype.connect;
      Pool.prototype.connect = function connectWithDataControlOwner(callback) {
        const store = context.getStore();
        const { run = '', creator = '' } = store || {};
        const checkout = (done) => connect.call(this, (error, client, release) => {
          if (error) return context.run(store, done, error);
          instrument(client);
          const command = "SELECT set_config('data_control.write_run',$1,false), set_config('data_control.write_creator',$2,false)";
          return client.query(command, [run, creator], (failure) => {
            if (failure) {
              release(failure);
              return context.run(store, done, failure);
            }
            return context.run(store, done, null, client, release);
          });
        });
        if (callback) return checkout(callback);
        return new Promise((resolve, reject) => checkout((error, client) => {
          if (error) reject(error);
          else resolve(client);
        }));
      };
    },
    routes: {
      before: {
        '/*': {
          async fn(req, res, next) {
            const probe = !req.isSocket && req.method === 'GET' && req.path === '/api/data-control/capability';
            const cookies = (req.isSocket ? req.socket?.handshake?.headers?.cookie : req.headers.cookie) || '';
            const cookie = cookies.split(/;\s*/).find((value) => value.startsWith(cookieName));
            if (!cookie) return probe ? res.status(403).send('Test owner required') : context.run(undefined, next);
            const match = tokenPattern.exec(cookie.slice(cookieName.length));
            if (!match) return res.status(403).send('Invalid test owner');
            const [, run, creator, signature] = match;
            const expected = createHmac('sha256', secret).update(`${run}.${creator}`).digest();
            if (!timingSafeEqual(expected, Buffer.from(signature, 'hex'))) {
              return res.status(403).send('Invalid test owner');
            }
            if (probe) {
              if (run !== creator) return res.status(403).send('Invalid test challenge');
              try {
                const result = await sails.sendNativeQuery('SELECT data_control.parallel_identity() AS identity, data_control.triggers_ready() AS ready');
                if (result.rows[0].ready !== true) return res.status(503).send('Test triggers unavailable');
                res.set('Cache-Control', 'no-store');
                return res.json({ nonce: run, database: result.rows[0].identity, hook_protocol: 4 });
              } catch {
                return res.status(503).send('Test database identity unavailable');
              }
            }
            try {
              const result = await sails.sendNativeQuery(
                'SELECT EXISTS (SELECT 1 FROM data_control.runs WHERE id=$1::uuid AND closed_at IS NULL '
                + 'AND coalesce(active_case_id,id)=$2::uuid) AS active', [run, creator]);
              if (result.rows[0].active !== true) return res.status(403).send('Test owner is no longer active');
            } catch {
              return res.status(503).send('Test owner unavailable');
            }
            return context.run({ run, creator }, next);
          },
        },
      },
    },
  };
};
