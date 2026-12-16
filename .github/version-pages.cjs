const fs = require('node:fs');
const version = process.env.GITHUB_SHA;
if (!/^[a-f0-9]{40}$/.test(version || '')) throw Error('Invalid commit SHA');

for (const page of ['docs/index.html', 'docs/guide.html']) {
  const html = fs.readFileSync(page, 'utf8');
  const published = html.replace(
    /((?:href|src)="(?:guide\.html|site\.css|copy\.js|references\.js))(?:\?v=[a-z0-9]+)?(?=["#])/gi,
    '$1?v=' + version
  );
  fs.writeFileSync(page, published);
}
