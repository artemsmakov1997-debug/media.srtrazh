/* Decode and inspect only local files, away from the page's UI thread. */
'use strict';
importScripts('photo-context-core.js?v=20261130');
let pixels=null;
addEventListener('message',async event=>{
 const {id,action,file,faces,poses,faceStatus}=event.data||{};
 try{
  if(action==='inspect'){
   if(!(file instanceof Blob))throw Error('Выберите файл фотографии.');
   if(file.size>PhotoContext.MAX_BYTES)throw Error('Выберите фото размером до 12 МБ.');
   PhotoContext.headerInfo(await file.arrayBuffer());
   let bitmap;
   try{bitmap=await createImageBitmap(file);}catch{throw Error('Не удалось открыть фото. Поддерживаются JPEG, PNG и WebP.');}
   try{
    if(bitmap.width*bitmap.height>PhotoContext.MAX_PIXELS)throw Error('Уменьшите фото до 24 мегапикселей.');
    const scale=Math.min(1,1000/Math.max(bitmap.width,bitmap.height));
    const canvas=new OffscreenCanvas(Math.max(1,Math.round(bitmap.width*scale)),Math.max(1,Math.round(bitmap.height*scale)));
    const ctx=canvas.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
    const preview=await canvas.convertToBlob({type:'image/jpeg',quality:.94});
    const s=Math.min(1,640/Math.max(canvas.width,canvas.height));
    const small=new OffscreenCanvas(Math.max(1,Math.round(canvas.width*s)),Math.max(1,Math.round(canvas.height*s)));
    const c=small.getContext('2d',{willReadFrequently:true});c.drawImage(canvas,0,0,small.width,small.height);pixels=c.getImageData(0,0,small.width,small.height);
    postMessage({id,result:{preview,width:canvas.width,height:canvas.height}});
   }finally{bitmap.close();}
  }else if(action==='analyse'){
   if(!pixels)throw Error('Загрузите фото заново.');
   postMessage({id,result:PhotoContext.analyseVisual(pixels,faces,poses,faceStatus)});
  }
 }catch(error){postMessage({id,error:error.message||'Не удалось обработать фото.'});}
});
