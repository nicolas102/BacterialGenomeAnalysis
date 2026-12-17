// Offline checks for the documentation and shared report presentation assets.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname, '..');
const read = file => fs.readFileSync(path.resolve(root, file), 'utf8').replace(/\r\n/g, '\n');
const panels = 'bga_pipeline/dashboard';
const ids = new Map();
let count = 0;

for (const dir of ['docs', panels]) {
  for (const name of fs.readdirSync(path.join(root, dir))) {
    const file = path.join(root, dir, name);
    if (name.endsWith('.js')) execFileSync(process.execPath, ['--check', file]);
    if (dir === 'docs' && name.endsWith('.html')) {
      const values = [...read(file).matchAll(/\sid=["']([^"']+)["']/gi)].map(m => m[1]);
      assert.equal(new Set(values).size, values.length, 'Duplicate ID in ' + name);
      ids.set(file, new Set(values));
    }
  }
}

function check(file, ref) {
  if (/^(?:[a-z]+:|\/\/)/i.test(ref)) return;
  const [url, hash] = ref.split('#');
  const target = url ? path.resolve(path.dirname(file), decodeURIComponent(url.split('?')[0])) : file;
  assert(target.startsWith(root + path.sep) && fs.existsSync(target), file + ' missing ' + ref);
  if (hash && ids.has(target)) assert(ids.get(target).has(decodeURIComponent(hash)), 'Missing anchor ' + ref);
  count++;
}
for (const file of ids.keys()) {
  for (const [, ref] of read(file).matchAll(/\s(?:href|src)=["']([^"']+)["']/gi)) check(file, ref);
}
for (const name of fs.readdirSync(root).filter(n => n.endsWith('.md'))) {
  const file = path.join(root, name);
  for (const [, ref] of read(file).matchAll(/\]\(([^)\s]+)\)/g)) check(file, ref);
}
const raw = read(panels + '/citation-data.js');
const {cff, meta} = JSON.parse(raw.slice(raw.indexOf('{'), raw.lastIndexOf('}') + 1));
assert.equal(cff, read('CITATION.cff'), 'Refresh embedded CFF metadata');
assert.notEqual(meta.doi, meta.references[0].doi, 'Separate software and data DOIs');
for (const name of ['docs/index.html', 'docs/guide.html', panels + '/individual.html', panels + '/layout.html']) {
  assert(read(name).includes('<bga-citation'), 'Missing citation panel in ' + name);
}
console.log('Checked %d local references, JavaScript syntax and embedded citation metadata.', count);
