const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const version = process.env.GITHUB_SHA;
if (!/^[a-f0-9]{40}$/.test(version || '')) throw Error('Invalid commit SHA');

const year = execFileSync('git', ['log', '-1', '--format=%cs', version], {encoding:'utf8'}).slice(0,4);
if (!/^\d{4}$/.test(year)) throw Error('Missing revision year');
const metadata = fs.readFileSync('bga_pipeline/dashboard/citation-data.js', 'utf8');
const citation = JSON.parse(metadata.slice(metadata.indexOf('{'), metadata.lastIndexOf('}') + 1));
if (citation.cff !== fs.readFileSync('CITATION.cff', 'utf8').replace(/\r\n/g, '\n')) {
  throw Error('Stale citation data. Refresh with tools/sync_citation.py.');
}
for (const asset of ['citation-data.js', 'citation.js']) {
  fs.copyFileSync('bga_pipeline/dashboard/' + asset, 'docs/' + asset);
}
for (const page of ['docs/index.html', 'docs/guide.html']) {
  const html = fs.readFileSync(page, 'utf8');
  const published = html
    .replace(/data-revision="[a-f0-9]+" data-year="\d+"/g, 'data-revision="'+version+'" data-year="'+year+'"')
    .replace(/src="\.\.\/bga_pipeline\/dashboard\/(citation(?:-data)?\.js)"/g, 'src="$1?v='+version+'"')
    .replace(
      /((?:href|src)="(?:guide\.html|site\.css|copy\.js|references\.js))(?:\?v=[a-z0-9]+)?(?=["#])/gi,
      '$1?v=' + version
    );
  fs.writeFileSync(page, published);
}
