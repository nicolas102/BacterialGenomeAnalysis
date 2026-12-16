// SVG graphics use the arrays already present in the exported report.
function figure(id,group,unit,values,points){
  const target=document.getElementById(id+group.id);
  if(!target)return;
  const panel=target.closest('.panel');
  const title=panel.querySelector('h3').textContent+' · '+group.label;
  const wrap=el('div',null,'figure');
  target.replaceWith(wrap);
  const scatter=Array.isArray(points);
  const names=group.labels;
  if(!(scatter?points.length:names.length)){
    wrap.append(el('p','No values recorded.'));
    return;
  }
  const width=610,height=scatter?350:Math.max(125,93+names.length*34);
  const svg=svgNode('svg',{viewBox:'0 0 '+width+' '+height,width,height,role:'img','aria-label':title,
    style:'font-family:Segoe UI,Arial,sans-serif;font-size:15px;height:auto'});
  const add=(tag,props,text)=>{const n=svgNode(tag,props,text);svg.append(n);return n};
  function label(x,y,text,anchor='start',props={}){
    return add('text',{x,y,fill:'var(--ink)','text-anchor':anchor,...props},text);
  }
  add('rect',{width,height,fill:'var(--panel)'});
  label(12,25,title,'start',{'font-weight':700});
  if(scatter){
    const xs=Math.max(1,...points.map(d=>Math.ceil(d.x)));
    const ys=Math.max(100,...points.map(d=>Math.ceil(d.y)));
    for(let i=0;i<=4;i++){
      const x=80+i*124,y=280-i*56;
      add('path',{d:'M80 '+y+' H576 M'+x+' 56 V280',stroke:'var(--line)',fill:'none'});
      label(65,y+5,fmt(i*ys/4),'end');
      label(x,305,fmt(i*xs/4),'middle');
    }
    label(320,337,'Contamination (%)','middle');
    label(0,0,'Completeness (%)','middle',{transform:'translate(18 164) rotate(-90)'});
    points.forEach(d=>{
      if(unavailable(d.x)||unavailable(d.y))return;
      const x=80+496*d.x/xs,y=280-224*d.y/ys;
      const text=d.sample+' · '+d.y+'% completeness · '+d.x+'% contamination';
      const dot=add('circle',{cx:x,cy:y,r:7,fill:'var(--blue)',tabindex:0,'aria-label':text});
      dot.append(svgNode('title',{},text));
      if(points.length===1)label(x,y+26,d.sample,x>350?'end':'start');
    });
  }else{
    const max=Math.max(1,...values.filter(Number.isFinite));
    label(592,25,unit,'end',{fill:'var(--dim)'});
    names.forEach((name,i)=>{
      const y=65+34*i,v=values[i],valid=!unavailable(v)&&Number.isFinite(+v);
      const caption=String(name);
      label(12,y+5,caption.length>22?caption.slice(0,21)+'…':caption).append(svgNode('title',{},caption));
      add('rect',{x:200,y:y-7,width:290,height:14,rx:4,fill:'var(--line)'});
      if(valid){
        const bar=add('rect',{x:200,y:y-7,width:290*v/max,height:14,rx:4,fill:'var(--blue)'});
        bar.append(svgNode('title',{},caption+' · '+fmt(v)+' '+unit));
      }
      label(592,y+5,valid?fmt(v):'—','end');
    });
    label(200,height-8,'0');
    label(490,height-8,fmt(max),'end');
  }
  wrap.append(svg);
  const tools=el('div',null,'chart-tools');
  const data=el('details');
  data.append(el('summary','Data'));
  const list=el('ul');
  for(const item of scatter?points.map(d=>d.sample+' · '+d.y+'% completeness · '+d.x+'% contamination'):names.map((n,i)=>n+' · '+(unavailable(values[i])?'Not recorded':fmt(values[i])+' '+unit)))list.append(el('li',item));
  data.append(list);
  exportButtons(tools,svg,id+group.id,width,height);
  wrap.after(tools,data);
}
for(const group of assemblyGroups){
  figure('n50Chart-',group,'bp',group.n50);
  figure('genomeSizeChart-',group,'bp',group.genome_size);
  figure('scatterChart-',group,'%',null,group.scatter);
}
for(const group of resistomeGroups)figure('resistomeChart-',group,'Samples',group.values);
for(const group of virulenceGroups)figure('virulenceChart-',group,'Samples',group.values);

function exportButtons(tools,svg,filename,width,height){
  for(const ext of ['svg','png']){
    tools.append(button(ext.toUpperCase(),async()=>{
      const styles=getComputedStyle(document.body);
      const xml=new XMLSerializer().serializeToString(svg).replace(/var\(--(\w+)\)/g,(_,key)=>styles.getPropertyValue('--'+key).trim());
      const blob=new Blob([xml],{type:'image/svg+xml;charset=utf-8'});
      const file=filename+'.'+ext;
      if(ext==='svg')return save(blob,file);
      const image=new Image(),url=URL.createObjectURL(blob);
      try{
        image.src=url;
        await image.decode();
        const canvas=document.createElement('canvas');
        const scale=Math.min(2,15000/height);
        canvas.width=width*scale;canvas.height=height*scale;
        canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height);
        canvas.toBlob(b=>{if(b)save(b,file)});
      }finally{URL.revokeObjectURL(url)}
    }));
  }
}

const summaryTools=el('div',null,'chart-tools');
const summaryGraphic=svgNode('svg',{width:520,height:244,viewBox:'0 0 520 244',style:'font-family:Segoe UI,Arial,sans-serif'});
summaryGraphic.append(svgNode('rect',{width:520,height:244,fill:'var(--panel)'}));
summaryGraphic.append(svgNode('text',{x:20,y:32,fill:'var(--ink)','font-weight':700},$('h1').textContent+' · Execution status'));
const donut=wheel.cloneNode(true);
donut.setAttribute('x',16);donut.setAttribute('y',52);
donut.setAttribute('width',176);donut.setAttribute('height',176);
summaryGraphic.append(donut);
counts.forEach(([name,n],i)=>{
  summaryGraphic.append(svgNode('text',{x:228,y:100+i*40,fill:'var(--ink)'},name+' · '+n));
});
exportButtons(summaryTools,summaryGraphic,'execution-status',520,244);
$('#outcomes').after(summaryTools);
