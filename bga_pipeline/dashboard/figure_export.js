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
