// Read only host-validated registry paths, never arbitrary shell commands.
const fs = require('fs');
const path = require('path');
const allowed = new Set(['/app/public/user-avatars', '/app/public/project-background-images']);
const targets = JSON.parse(fs.readFileSync(0, 'utf8'));
function inspect(p) {
  let stat;
  try { stat = fs.lstatSync(p); } catch (e) { if (e.code === 'ENOENT') return; throw e; }
  if (stat.isSymbolicLink()) throw Error('Storage links are forbidden');
  if (stat.isDirectory()) for (const name of fs.readdirSync(p)) inspect(path.join(p, name));
}
for (const t of targets) {
  if (!allowed.has(t.root) || !/^[A-Za-z0-9_-]+$/.test(t.dirname)) throw Error('Invalid media path');
  if (fs.realpathSync(t.root) !== t.root) throw Error('Storage root is a link');
  const p = path.join(t.root, t.dirname);
  inspect(p);
  if (fs.existsSync(p) && !fs.statSync(p).isDirectory()) throw Error('Expected directory');
}
for (const t of targets) {
  const p = path.join(t.root, t.dirname);
  inspect(p);
  fs.rmSync(p, { recursive: true, force: true });
  if (fs.existsSync(p)) throw Error('Media files remain');
}
process.stdout.write(JSON.stringify(targets));
