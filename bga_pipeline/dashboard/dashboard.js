'use strict';
const $ = selector => document.querySelector(selector);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const button = (name, action) => {
  const b = el('button', name);
  b.onclick = action;
  return b;
};
const fmt = value => Number(value).toLocaleString('en-US', {maximumFractionDigits: 3});
const unavailable = value => value == null || /^(?:na|n\/a|nan|none|not available|—|-)?$/i.test(String(value).trim());
const menu = [
  ['General'],['overview','Overview','◫'],['execution','Execution status','◉'],
  ['Genome analysis'],['assembly','Assembly & QC','▥'],['taxonomy','Taxonomy','◇'],
  ['annotation','Annotation','≡'],['resistome','Resistome','◌'],['virulence','Virulence','▦'],['plasmids','Plasmids','◎'],
  ['Reports'],['samples','All samples','▤'],['reports','Individual reports','↗'],['export','Export','↓'],
  ['Documentation'],['methods','Methods & versions','¶'],['references','Cite & references','§']
];
function toggleMenu(open) {
  document.body.classList.toggle('open',open);
  $('#menu').setAttribute('aria-expanded', String(open));
}
function showPage(id) {
  const target = document.getElementById('sec-'+id);
  if (!target) return;
  document.querySelectorAll('.section').forEach(s=>s.classList.toggle('active',s===target));
  document.querySelectorAll('.navtab').forEach(b=>{
    b.classList.toggle('active',b.dataset.page===id);
    b.setAttribute('aria-current',b.dataset.page===id?'page':'false');
  });
  toggleMenu(false);
  window.scrollTo(0,0);
}
for (const [id,name,icon] of menu) {
  if (!name) { $('nav').append(el('div',id,'navlabel')); continue; }
  const b=button(name,()=>showPage(id));
  b.dataset.page=id;
  b.className='navtab';
  const symbol=el('i',icon);
  symbol.setAttribute('aria-hidden','true');
  b.prepend(symbol);
  $('nav').append(b);
}
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>showPage(b.dataset.page));
$('#menu').onclick=()=>{toggleMenu(!document.body.classList.contains('open'));window.scrollTo(0,0)};
$('#export').onclick=()=>showPage('export');
$('#overviewPrint').onclick=()=>{showPage('overview');window.print()};
showPage('overview');
function theme(light) {
  document.body.classList.toggle('light',light);
  $('#theme').textContent=light?'☾ Dark mode':'☀ Light mode';
  try { localStorage.setItem('bga-dashboard-theme',light?'light':'dark'); } catch {}
}
let light=false;
try { light=localStorage.getItem('bga-dashboard-theme')==='light'; } catch {}
theme(light);
$('#theme').onclick=()=>theme(!document.body.classList.contains('light'));

const samples=$('#samplesTable');
const rows=Array.from(samples.tBodies[0].rows);
const heads=Array.from(samples.tHead.rows[0].cells);
const fields=heads.map(h=>h.textContent.trim());
const value=(r,name)=>r.cells[fields.indexOf(name)]?.textContent.trim()||'—';
function sampleLink(row, label=value(row,'Sample')) {
  const a=row.querySelector('a');
  if (!a) return el('span',label);
  const link=a.cloneNode(false);
  link.rel='noopener';
  link.textContent=label;
  return link;
}
const states={
  completed:['✓','Completed','ok'], warning:['!','Warning','warn'],
  failed:['×','Failed','bad'], skipped:['↷','Skipped','skip'],
  not_available:['—','Not recorded','muted']
};
function state(value) {
  const key=String(value).toLowerCase().replaceAll(' ','_');
  return Object.hasOwn(states,key)?states[key]:states.not_available;
}
function statusCell(raw, compact=false) {
  const [icon,label,cls]=state(raw);
  const node=el('span',compact?icon:icon+' '+label,cls+(compact?' symbol':''));
  node.title=label;
  node.setAttribute('aria-label',label);
  return node;
}
// Parse the batch's existing quoted TSV fields without making new status inferences.
function readTSV(text) {
  const records=[];
  let row=[],field='',quoted=false;
  for(let i=0;i<text.length;i++){
    const ch=text[i];
    if(ch==='"' && quoted && text[i+1]==='"'){field+='"';i++;}
    else if(ch==='"') quoted=!quoted;
    else if(!quoted && (ch==='\t'||ch==='\n')){
      row.push(field);field='';
      if(ch==='\n'){records.push(row);row=[];}
    } else if(ch!=='\r') field+=ch;
  }
  if(field||row.length)records.push([...row,field]);
  return records;
}
const modules=new Map();
for(const text of Object.values(compiledTsvContentBySpecies)){
  if(!text)continue;
  const [names,...data]=readTSV(text);
  const index=names.indexOf('Sample');
  if(index<0)continue;
  for(const record of data){
    const statuses=new Map();
    names.forEach((name,i)=>{if(name.startsWith('Status: '))statuses.set(name.slice(8),record[i])});
    modules.set(record[index],statuses);
  }
}
const labels=['Assembly Metrics','Genome Quality (CheckM2)','Taxonomic Assignment','Genome Annotation','Resistome Analysis','Virulence Factors','Plasmid Analysis'];
const short=['Assembly','QC','Taxonomy','Annotation','Resistome','Virulence','Plasmids'];
const moduleStatus=(r,key)=>modules.get(value(r,'Sample'))?.get(key);
function grid(target,columns,lines){
  const wrapper=el('div',null,'scroll');
  wrapper.tabIndex=0;
  const table=el('table');
  const header=table.createTHead().insertRow();
  columns.forEach(t=>header.append(el('th',t)));
  const body=table.createTBody();
  for(const line of lines){
    const tr=body.insertRow();
    line.forEach(item=>tr.insertCell().append(item instanceof Node?item:unavailable(item)?'—':item));
  }
  wrapper.append(table);
  $(target).append(wrapper);
  if(!lines.length)$(target).append(el('p','No samples recorded.'));
}
grid('#matrix',['Sample',...short],rows.map(r=>[sampleLink(r),...labels.map(k=>statusCell(moduleStatus(r,k),true))]));
const legend=el('div',null,'legend');
for(const key of Object.keys(states))legend.append(statusCell(key));
$('#matrix').append(legend);
grid('#details',['Sample','Outcome','Recorded message'],rows.map(r=>[sampleLink(r),value(r,'Status'),value(r,'Error')]));
$('#details').append(el('p','Module status is taken from individual reported fields. Missing entries are left unclassified.'));
for(const [target,index] of [['#annotation',3],['#plasmids',6]]){
  const plasmids=index===6;
  grid(target,['Sample','Module status',...(plasmids?['Reported count']:[]),'Details'],
    rows.map(r=>[value(r,'Sample'),statusCell(moduleStatus(r,labels[index])),...(plasmids?[value(r,'Plasmid count')]:[]),r.querySelector('a')?sampleLink(r,'View report'):'Unavailable']));
}
grid('#reports',['Sample','Group','Status','Individual HTML'],rows.map(r=>[value(r,'Sample'),value(r,'Module'),value(r,'Status'),r.querySelector('a')?sampleLink(r,'Open report ↗'):'Unavailable']));

const counts=Object.entries(statusData);
const total=counts.reduce((sum,[,n])=>sum+Number(n),0);
const ns='http://www.w3.org/2000/svg';
function svgNode(tag,attrs,text){
  const node=document.createElementNS(ns,tag);
  Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));
  if(text!=null)node.textContent=text;
  return node;
}
const wheel=svgNode('svg',{viewBox:'0 0 160 160','aria-hidden':true});
const circle={cx:80,cy:80,r:66,fill:'none','stroke-width':14,pathLength:100};
wheel.append(svgNode('circle',{...circle,stroke:'var(--line)'}));
let offset=0;
const list=el('div');
for(const [name,count] of counts){
  const part=total?count/total*100:0;
  const cls=state(name)[2];
  const color=cls==='muted'?'dim':cls==='skip'?'blue':cls;
  if(part)wheel.append(svgNode('circle',{...circle,stroke:'var(--'+color+')','stroke-dasharray':part+' 100','stroke-dashoffset':-offset,transform:'rotate(-90 80 80)'}));
  offset+=part;
  const line=el('div',null,'metric');
  line.append(el('span',name,cls),el('b',count));
  list.append(line);
}
wheel.append(svgNode('text',{x:80,y:82,fill:'var(--ink)','text-anchor':'middle','font-size':30,'font-weight':700},total),
 svgNode('text',{x:80,y:101,fill:'var(--dim)','text-anchor':'middle','font-size':13},'samples'));
$('#outcomes').append(wheel,list);
for(const [i,name] of ['Completeness','Contamination'].entries()){
  const line=el('div',name,'metric'),track=el('div',null,'track'),bar=el('div');
  const n=qualityValues[i];
  const available=rows.some(r=>!unavailable(value(r,name)))&&Number.isFinite(n);
  line.append(el('b',available?n.toFixed(1)+'%':'Not recorded'));
  bar.style.width=(available?Math.min(100,Math.max(0,n)):0)+'%';
  track.append(bar);
  $('#quality').append(line,track);
}
if(!rows.some(r=>!unavailable(value(r,'N50'))))$('#n50').textContent='Not recorded';

function save(blob,name){
  const link=el('a');
  link.href=URL.createObjectURL(blob);link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
function saveTSV(text,name){
  save(new Blob(['\ufeff',text],{type:'text/tab-separated-values;charset=utf-8'}),name+'.tsv');
}
const filter=$('#sampleFilter'),species=$('#speciesFilter'),download=$('#downloadCompiledTsv');
filter.placeholder='Search all fields';
filter.setAttribute('aria-label',filter.placeholder);
species.setAttribute('aria-label','Sample group');
const viewport=el('div',null,'scroll');
viewport.tabIndex=0;
samples.before(viewport);viewport.append(samples);
const controls=el('details'),options=el('div',null,'columns');
controls.append(el('summary','Visible columns'),options);
viewport.before(controls);
const actions=el('div',null,'pagebar');
const info=el('span');
let page=0,sort=0,direction=1,filtered=[];
const size=el('select');
size.setAttribute('aria-label','Rows per page');
for(const n of [10,25,50,100])size.append(new Option(n+' rows',n));
const prev=button('Previous',()=>{page--;draw()});
const next=button('Next',()=>{page++;draw()});
const compact=button('Compact rows',()=>{compact.textContent=samples.classList.toggle('compact')?'Roomy rows':'Compact rows'});
actions.append(info,compact,size,prev,next);
viewport.after(actions);
const collator=new Intl.Collator('en',{numeric:true,sensitivity:'base'});
function draw(){
  const query=filter.value.toLowerCase().trim();
  const numeric=s=>Number(s.replace(/[,%]/g,''));
  filtered=rows.filter(r=>(!species.value||value(r,'Module').toLowerCase()===species.value)&&r.textContent.toLowerCase().includes(query));
  filtered.sort((a,b)=>{
    const x=a.cells[sort].textContent.trim(),y=b.cells[sort].textContent.trim();
    return direction*(Number.isFinite(numeric(x))&&Number.isFinite(numeric(y))?numeric(x)-numeric(y):collator.compare(x,y));
  });
  const start=page*Number(size.value),end=Math.min(start+Number(size.value),filtered.length);
  samples.tBodies[0].replaceChildren(...filtered.slice(start,end));
  info.textContent=filtered.length?(start+1)+'–'+end+' of '+filtered.length:'No matching samples';
  prev.disabled=!page;next.disabled=end>=filtered.length;
  download.disabled=!compiledTsvContentBySpecies[species.value];
  heads.forEach((h,i)=>h.setAttribute('aria-sort',sort!==i?'none':direction===1?'ascending':'descending'));
}
heads.forEach((h,i)=>{
  const name=fields[i]==='Module'?'Group':fields[i];
  h.replaceChildren(button(name,()=>{direction=sort===i?-direction:1;sort=i;page=0;draw()}));
  if(!i)return;
  const label=el('label'),check=el('input');check.type='checkbox';check.checked=true;
  check.onchange=()=>{h.hidden=!check.checked;rows.forEach(r=>r.cells[i].hidden=h.hidden)};
  label.append(check,' '+name);options.append(label);
});
filter.oninput=species.onchange=size.onchange=()=>{page=0;draw()};
download.onclick=()=>saveTSV('sep=\t\r\n'+compiledTsvContentBySpecies[species.value].replace(/\r?\n/g,'\r\n'),'bga_'+species.value+'_compiled_final_reports');
$('#saveTable').onclick=()=>{
  const quote=s=>'"'+s.replace(/"/g,'""').replace(/^[=+@-]/,"'$&")+'"';
  const lines=[samples.tHead.rows[0],...filtered].map(r=>Array.from(r.cells).filter(c=>!c.hidden).map(c=>quote(c.textContent.trim())).join('\t'));
  saveTSV(lines.join('\r\n'),'bga_samples');
};
draw();
