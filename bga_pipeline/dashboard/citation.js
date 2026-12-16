/* Bibliography widget shared by Pages and standalone reports. No network requests. */
(() => {
  const {meta, cff} = window.bgaCitation;
  const reserved = !meta.doi && !meta['date-released'] && meta.message.match(/Software DOI (10\.5281\/zenodo\.\d+) is reserved/)?.[1];
  const repo = meta['repository-code'];
  const data = meta.references[0];
  function download(text, name, type) {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], {type: type + ';charset=utf-8'}));
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 3000);
  }

  function citation(record, revision, year, version) {
    const dataset = record.type === 'data';
    const author = record.authors[0];
    const family = author['family-names'], given = author['given-names'];
    const title = record.title;
    const doi = record.doi;
    const url = doi ? 'https://doi.org/' + doi : repo + (revision ? '/tree/' + revision : '');
    const publisher = record.publisher?.name || (doi?.startsWith('10.5281/zenodo.') ? 'Zenodo' : 'GitHub');
    const details = [];
    if (version) details.push('Version ' + version + (record['date-released'] ? '' : ', in development'));
    if (revision) details.push('commit ' + revision.slice(0, 12));
    if (version && reserved) details.push('reserved DOI ' + reserved + ' (unpublished)');
    const suffix = details.length ? ' (' + details.join('; ') + ')' : '';
    const key = 'ForeroPineda' + (year || 'ND') + (dataset ? 'Databases' : 'BGA');
    const fields = {
      author: family + ', ' + given,
      title: '{' + title + '}',
      year, version, publisher, doi, url,
      note: details.join('; ') || undefined
    };
    const bib = Object.entries(fields).filter(([,v])=>v)
      .map(([k,v])=>'  ' + k + ' = {' + v + '}').join(',\n');
    const ris = [
      'TY  - ' + (dataset ? 'DATA' : 'COMP'), 'AU  - ' + fields.author,
      'TI  - ' + title, year && 'PY  - ' + year, 'PB  - ' + publisher,
      fields.note && 'N1  - ' + fields.note, doi && 'DO  - ' + doi, 'UR  - ' + url, 'ER  - '
    ].filter(Boolean).join('\r\n')+'\r\n';
    return {
      APA: family + ', ' + given[0] + '. (' + (year || 'n.d.') + '). ' + title + suffix +
        (dataset ? ' [Data set]. ' : ' [Computer software]. ') + publisher + '. ' + url,
      BibTeX: '@' + (dataset ? 'dataset' : 'software') + '{' + key + ',\n' + bib + '\n}',
      Vancouver: family + ' ' + given[0] + '. ' + title + suffix +
        (dataset ? ' [dataset]. ' : ' [computer program]. ') + publisher +
        (year ? '; ' + year : '') + '. Available from: ' + url,
      RIS: ris
    };
  }

  class BGACitation extends HTMLElement {
    connectedCallback() {
      if (this.shadowRoot) return;
      const root=this.attachShadow({mode:'open'});
      root.innerHTML=`
<style>
:host{display:block;min-width:0;margin:20px 0;--paper:var(--panel,#fff);--fg:var(--ink,#223237);--soft:var(--dim,#50626a);--border:var(--line,#cbd9d5);--green:var(--accent,#446708)}
*{box-sizing:border-box}
.card{background:var(--paper);color:var(--fg);border:1px solid var(--border);border-radius:16px;padding:clamp(14px,3vw,28px);font:15px/1.55 "Segoe UI",system-ui,sans-serif;overflow-wrap:anywhere}
.bio{display:flex;align-items:center;gap:6px 14px;flex-wrap:wrap}
.bio strong{font-size:18px;letter-spacing:-.02em}
a{color:var(--green);font-weight:650;text-underline-offset:3px}
p{color:var(--soft);margin:6px 0 15px}
.actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button{font:600 14px/1.35 "Segoe UI",system-ui,sans-serif;border:1px solid var(--border);border-radius:8px;padding:9px 13px;cursor:pointer;background:transparent;color:inherit;max-width:100%;white-space:normal}
button[aria-pressed=true],#copy{background:#b2df38;color:#1d282d;border-color:#b2df38}
button:focus-visible,a:focus-visible{outline:3px solid #599ccb;outline-offset:3px}
button:hover{border-color:var(--green)}
[role=group]{margin:14px 0}
[aria-label="Citation format"] button{padding:6px 10px}
pre{background:#1d2a30;color:#f3f8f8;border-radius:12px;white-space:pre-wrap;overflow-wrap:anywhere;padding:18px;font:15px/1.65 "Segoe UI",system-ui,sans-serif;margin:10px 0 16px;user-select:text}
pre.structured{font:13px/1.65 Consolas,monospace}
#status{color:var(--soft);font-size:14px}
.source{padding-top:15px;margin:16px 0 0;border-top:1px solid var(--border)}
@media print{.actions,#status{display:none}.card{padding:0;border:none}pre{background:white;color:#243035;padding:0}}
</style>
<div class="card">
<div class="bio"><strong>Nicolás Forero Pineda</strong><a id="orcid">ORCID</a></div>
<p id="affiliation"></p>
<div class="actions" role="group" aria-label="Work to cite">
<button data-work="software">BGA software</button><button data-work="data">External databases</button>
</div>
<p id="description"></p>
<div class="actions" role="group" aria-label="Citation format">
<button data-format>APA</button><button data-format>BibTeX</button><button data-format>Vancouver</button><button data-format>RIS</button>
</div>
<pre tabindex="0" aria-label="Citation text"></pre>
<div class="actions">
<button id="copy">Copy citation</button><button id="bib">Download .bib</button>
<button id="ris">Download .ris</button><button id="cff">CITATION.cff ↓</button>
</div>
<div id="status" role="status"></div>
<p class="source">Cite the <a id="dataset">external databases on Zenodo</a> separately if used. Also cite the relevant third-party tools. The dataset DOI identifies the databases only.</p>
</div>`;
      const get = sel=>root.querySelector(sel);
      const attr = this.dataset;
      const historical = attr.reportVersion === 'version not recorded';
      const mismatch = attr.reportVersion && attr.reportVersion !== meta.version;
      const released = Boolean(meta['date-released']);
      const revision = released || mismatch ? '' : attr.revision;
      const year = released && !mismatch ? meta['date-released'].slice(0,4) : revision ? attr.year : '';
      const software = mismatch ? {title:meta.title,authors:meta.authors,type:'software'} : meta;
      const items = {
        software:citation(software,revision,year,mismatch ? undefined : meta.version),
        data:citation(data,null,data.year)
      };
      let work='software',format='APA';
      get('#orcid').href=meta.authors[0].orcid;
      get('#orcid').textContent='ORCID '+meta.authors[0].orcid.split('/').pop();
      get('#affiliation').textContent=meta.authors[0].affiliation;
      get('#dataset').href=data.url;
      function refresh(){
        root.querySelectorAll('[data-work]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.work===work));
        root.querySelectorAll('[data-format]').forEach(b=>b.setAttribute('aria-pressed',b.textContent===format));
        get('pre').textContent=items[work][format];
        get('pre').classList.toggle('structured',format==='BibTeX'||format==='RIS');
        get('#cff').hidden=work!=='software'||Boolean(mismatch);
        get('#status').textContent='';
        get('#description').textContent=work==='data' ? 'Zenodo · Dataset published 3 August 2026 · DOI '+data.doi :
          historical ? 'The original report did not record a BGA version. This citation identifies the project only. Verify the revision before submitting your manuscript.' :
          mismatch ? 'Report version: '+attr.reportVersion+'. This general citation does not assign a release DOI to this report.' :
          released ? 'BGA '+meta.version+' · '+meta['date-released'] :
          'BGA '+meta.version+' · In development. '+(revision?'The citation identifies the displayed source revision. ':'')+(reserved ? 'Zenodo DOI ' + reserved + ' is reserved and will become active on publication. ' : '') + 'Cite the revision you used.';
      }
      root.querySelectorAll('[data-work]').forEach(b=>b.onclick=()=>{work=b.dataset.work;refresh()});
      root.querySelectorAll('[data-format]').forEach(b=>b.onclick=()=>{format=b.textContent;refresh()});
      get('#copy').onclick=async()=>{
        try{
          await navigator.clipboard.writeText(get('pre').textContent);
          get('#status').textContent='Citation copied.';
        }catch{
          const range=document.createRange();
          range.selectNodeContents(get('pre'));
          const selection=window.getSelection();
          selection.removeAllRanges();selection.addRange(range);
          get('#status').textContent='Select the citation and press Ctrl+C or Command+C.';
        }
      };
      get('#bib').onclick=()=>download(items[work].BibTeX,'BGA-'+work+'.bib','application/x-bibtex');
      get('#ris').onclick=()=>download(items[work].RIS,'BGA-'+work+'.ris','application/x-research-info-systems');
      get('#cff').onclick=()=>download(cff,'CITATION.cff','text/plain');
      refresh();
    }
  }
  customElements.define('bga-citation',BGACitation);
})();
