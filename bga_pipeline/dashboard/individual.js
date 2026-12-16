'use strict';
const $ = selector => document.querySelector(selector);
const all = selector => Array.from(document.querySelectorAll(selector));
function el(tag,text,cls) {
  const node=document.createElement(tag);
  if(text!=null)node.textContent=text;
  if(cls)node.className=cls;
  return node;
}
function button(label,action){
  const b=el('button',label);
  b.onclick=action;
  return b;
}
function save(blob,name){
  const link=el('a');
  link.href=URL.createObjectURL(blob);
  link.download=name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
const sample=$('h1').textContent;
const prefix=sample.replace(/[^a-z0-9_-]/gi,'_');
function setMenu(open){
  document.body.classList.toggle('open',open);
  $('#menu').setAttribute('aria-expanded',String(open));
}
function show(id){
  all('.section').forEach(node=>node.classList.toggle('active',node.id===id));
  all('.navtab').forEach(node=>{
    node.classList.toggle('active',node.dataset.page===id);
    node.setAttribute('aria-current',node.dataset.page===id?'page':'false');
  });
  setMenu(false);
  window.scrollTo(0,0);
}
all('[data-page]').forEach(node=>node.onclick=()=>show(node.dataset.page));
$('#menu').onclick=()=>{setMenu(!document.body.classList.contains('open'));window.scrollTo(0,0)};
function setTheme(light){
  document.body.classList.toggle('light',light);
  $('#theme').textContent=light?'☾ Dark mode':'☀ Light mode';
  try{localStorage.setItem('bga-dashboard-theme',light?'light':'dark')}catch{}
}
let light=false;
try{light=localStorage.getItem('bga-dashboard-theme')==='light'}catch{}
setTheme(light);
$('#theme').onclick=()=>setTheme(!document.body.classList.contains('light'));
show('overview');

// Use the displayed fields only. Missing and non-numeric values stay missing.
function metric(section,name){
  const panel=all('.detail').find(s=>s.querySelector('h2').textContent===section);
  const row=Array.from(panel?.querySelectorAll('tbody tr')||[]).find(r=>r.cells[0]?.textContent.trim()===name);
  const raw=row?.cells[1]?.textContent.trim().replace(/,/g,'').replace(/%$/,'');
  return raw&&Number.isFinite(Number(raw))?Number(raw):null;
}
const format=n=>n.toLocaleString('en-US',{maximumFractionDigits:6});
for(const [id,name] of [['size','Genome Size'],['contigs','Contigs'],['n50','N50']]){
  const n=metric('Assembly Metrics',name);
  if(n===null)continue;
  const target=$('#'+id);
  target.textContent=id==='size'?(n/1e6).toLocaleString('en-US',{maximumFractionDigits:3}):format(n);
  if(id==='size')target.title=format(n)+' bp';
}
const palette={completed:'ok',warning:'warn',failed:'bad',skipped:'blue',not_available:'dim'};
const titles={completed:'Completed',warning:'Warning',failed:'Failed',skipped:'Skipped',not_available:'Not available'};
const counts=new Map();
const sections=new Map(all('.detail').map(s=>[s.querySelector('h2').textContent,s.id]));
for(const row of $('#states').tBodies[0].rows){
  const name=row.cells[0].textContent.trim(),badge=row.querySelector('.state');
  const state=badge.dataset.state;
  counts.set(state,(counts.get(state)||0)+1);
  const card=button(name,()=>show(sections.get(name)||'execution'));
  card.append(badge.cloneNode(true));
  $('#summaryStates').append(card);
}
const total=$('#states').tBodies[0].rows.length;
const summary=counts.has('failed')?'failed':counts.has('warning')?'warning':counts.has('not_available')?'not_available':counts.has('completed')?'completed':counts.has('skipped')?'skipped':'not_available';
$('#outcome').textContent=({failed:'Module failure',warning:'Module warning',completed:'All active modules completed',skipped:'Modules skipped',not_available:'Incomplete status data'})[summary];
$('#outcome').className=summary;
function svgNode(tag,attrs,text){
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,val] of Object.entries(attrs))node.setAttribute(key,val);
  if(text!=null)node.textContent=text;
  return node;
}
function figure(id,label,file,draw){
  const host=$('#'+id);
  const svg=svgNode('svg',{width:470,height:188,viewBox:'0 0 470 188',role:'img','aria-label':label,
    style:'font-family:Segoe UI,Arial,sans-serif;font-size:17px'});
  function add(tag,attrs,text){const n=svgNode(tag,attrs,text);svg.append(n);return n}
  function caption(x,y,text,attrs={}){return add('text',{x,y,fill:'var(--ink)',...attrs},text)}
  add('rect',{width:470,height:188,fill:'var(--panel)'});
  draw(add,caption);
  const tools=el('div',null,'chart-tools');
  const copy=svg.cloneNode(true);
  copy.setAttribute('height',226);
  copy.setAttribute('viewBox','0 -38 470 226');
  copy.prepend(svgNode('rect',{width:470,height:38,y:-38,fill:'var(--panel)'}));
  copy.append(svgNode('text',{x:8,y:-12,fill:'var(--ink)','font-weight':700},label+' · '+sample.slice(0,25)));
  exportButtons(tools,copy,prefix+'_'+file,470,226);
  host.append(svg,tools);
}
figure('qualityFigure','Genome quality','quality',(add,caption)=>{
  ['Completeness','Contamination'].forEach((name,i)=>{
    const n=metric('Genome Quality (CheckM2)',name),y=32+i*85;
    caption(6,y,name);
    const value=n===null?'Not recorded':format(n)+'%';
    caption(464,y,value,{'text-anchor':'end','font-weight':700});
    add('rect',{x:6,y:y+17,width:458,height:13,rx:6,fill:'var(--line)'});
    if(n!==null)add('rect',{x:6,y:y+17,width:458*Math.max(0,Math.min(100,n))/100,height:13,rx:6,fill:i?'var(--warn)':'var(--blue)'});
    caption(6,y+50,'0%',{'font-size':13,fill:'var(--dim)'});
    caption(464,y+50,'100%',{'font-size':13,fill:'var(--dim)','text-anchor':'end'});
  });
});
figure('statusFigure','Module status','status',(add,caption)=>{
  const ring={cx:93,cy:94,r:73,fill:'none','stroke-width':17,pathLength:100};
  add('circle',{...ring,stroke:'var(--line)'});
  let offset=0;
  Object.keys(palette).forEach((key,i)=>{
    const n=counts.get(key)||0,part=total?100*n/total:0,color='var(--'+palette[key]+')';
    if(part)add('circle',{...ring,stroke:color,'stroke-dasharray':part+' 100','stroke-dashoffset':-offset,transform:'rotate(-90 93 94)'});
    offset+=part;
    const y=33+i*33;
    add('circle',{cx:220,cy:y-5,r:5,fill:color});
    caption(238,y,titles[key]);
    caption(458,y,n,{'text-anchor':'end','font-weight':700});
  });
  caption(93,96,total,{'text-anchor':'middle','font-size':34,'font-weight':700});
  caption(93,120,'modules',{'text-anchor':'middle',fill:'var(--dim)'});
});

const collator=new Intl.Collator('en',{numeric:true,sensitivity:'base'});
function tableControls(table){
  const head=Array.from(table.tHead.rows[0].cells),names=head.map(c=>c.textContent.trim());
  const body=table.tBodies[0],original=Array.from(body.rows);
  const title=table.closest('section').querySelector('h2').textContent;
  const controls=el('div',null,'quick-filters'),search=el('input'),details=el('details'),options=el('div',null,'columns');
  search.type='search';search.placeholder='Search this table';
  search.setAttribute('aria-label',title+' search');
  details.append(el('summary','Columns'),options);
  const viewport=el('div',null,'scroll');
  viewport.tabIndex=0;
  viewport.setAttribute('aria-label',title);
  const pages=el('div',null,'pagebar'),info=el('span'),limit=el('select');
  info.setAttribute('role','status');
  limit.setAttribute('aria-label','Rows per page');
  [10,25,50,100].forEach(n=>limit.append(new Option(n+' rows',n)));
  let page=0,sort=-1,order=1,filtered=[];
  const previous=button('Previous',()=>{page--;draw()});
  const next=button('Next',()=>{page++;draw()});
  const density=button('Compact rows',()=>{density.textContent=table.classList.toggle('compact')?'Roomy rows':'Compact rows'});
  const download=button('TSV ↓',()=>{
    const quote=s=>'"'+s.replace(/"/g,'""').replace(/^[=+@-]/,"'$&")+'"';
    const lines=[table.tHead.rows[0],...filtered].map(row=>Array.from(row.cells).filter(c=>!c.hidden).map(c=>quote(c.textContent.trim())).join('\t'));
    save(new Blob(['\ufeff',lines.join('\r\n')],{type:'text/tab-separated-values;charset=utf-8'}),prefix+'_'+title.replace(/\W+/g,'_')+'.tsv');
  });
  controls.append(search,density,download);
  pages.append(info,limit,previous,next);
  table.before(controls,details,viewport,pages);viewport.append(table);
  const checks=head.map((cell,i)=>{
    const label=el('label'),check=el('input');
    check.type='checkbox';check.checked=true;
    check.onchange=()=>{page=0;draw()};
    label.append(check,names[i]);options.append(label);
    cell.replaceChildren(button(names[i],()=>{order=sort===i?-order:1;sort=i;page=0;draw()}));
    return check;
  });
  function draw(print=false){
    const query=search.value.trim().toLowerCase();
    const onlyOne=checks.filter(c=>c.checked).length===1;
    head.forEach((cell,i)=>{
      checks[i].disabled=onlyOne&&checks[i].checked;
      cell.hidden=!print&&!checks[i].checked;
      cell.setAttribute('aria-sort',print||sort!==i?'none':order===1?'ascending':'descending');
      original.forEach(r=>r.cells[i].hidden=cell.hidden);
    });
    if(print){body.replaceChildren(...original);return}
    filtered=original.filter(row=>row.textContent.toLowerCase().includes(query));
    if(sort!==-1)filtered.sort((a,b)=>order*collator.compare(a.cells[sort].textContent,b.cells[sort].textContent));
    const start=page*Number(limit.value),end=Math.min(filtered.length,start+Number(limit.value));
    body.replaceChildren(...filtered.slice(start,end));
    info.textContent=filtered.length?(start+1)+'–'+end+' of '+filtered.length:'No matching rows';
    previous.disabled=!page;next.disabled=end===filtered.length;
    download.disabled=!filtered.length;
  }
  search.oninput=limit.onchange=()=>{page=0;draw()};
  window.addEventListener('beforeprint',()=>draw(true));
  window.addEventListener('afterprint',()=>draw());
  draw();
}
all('table.display').forEach(tableControls);
$('#printAll').onclick=()=>{document.body.classList.add('full');window.print()};
$('#printOverview').onclick=()=>{show('overview');window.print()};
window.addEventListener('afterprint',()=>document.body.classList.remove('full'));
