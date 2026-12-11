/* Local, explicitly requested inference. Images never leave this worker. */
'use strict';
importScripts('photo-context-core.js?v=20261211', 'photo-ai-core.js?v=20261211');
const MODEL_HASH='8392faaf0191c339ed76cf68861b1f4fac15da67e8669fa222e3181c59b2d748';
async function decode(file){
 const image=await createImageBitmap(file);
 try{
  const c=new OffscreenCanvas(image.width,image.height),x=c.getContext('2d',{willReadFrequently:true});
  x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(image,0,0);
  return x.getImageData(0,0,c.width,c.height);
 }finally{image.close();}
}
async function canvasIntegrity(){
 const expected=new Uint8ClampedArray(32*32*4);let seed=0x5eed1234;
 for(let i=0;i<expected.length;i++){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;expected[i]=i%4===3?255:seed&255;}
 const c=new OffscreenCanvas(32,32);c.getContext('2d').putImageData(new ImageData(expected,32,32),0,0);
 const actual=await decode(await c.convertToBlob({type:'image/png'}));
 return expected.every((value,index)=>value===actual.data[index]);
}
let busy=false;
addEventListener('message',async event=>{
 const {id,file}=event.data||{};if(busy)return;busy=true;
 const progress=text=>postMessage({id,type:'progress',text});let session;
 try{
  if(!(file instanceof Blob)||file.size>PhotoContext.MAX_BYTES)throw Error('Выберите фото размером до 12 МБ.');
  const bytes=await file.arrayBuffer();PhotoContext.headerInfo(bytes);
  const metadata=PhotoAI.sniffMetadata(new Uint8Array(bytes));
  if(!await canvasIntegrity())throw Error('Браузер изменяет пиксели при чтении. Оценка генерации недоступна; попробуйте другой браузер.');
  progress('Проверяем качество исходного изображения…');
  const image=await decode(file),quality=PhotoAI.inputQuality(image);
  if(!quality.usable){postMessage({id,type:'result',result:{method:PhotoAI.META.version,verdict:'not_analysed',quality,metadata}});return;}
  progress('Загружаем локальный детектор. При первом запуске — около 66 МБ…');
  const root=new URL('vendor/photo_ai/',self.location.href).href;
  importScripts(root+'ort.webgpu.min.js');
  ort.env.wasm.wasmPaths=root;ort.env.wasm.numThreads=1;ort.env.wasm.proxy=false;ort.env.wasm.initTimeout=90000;
  const response=await fetch(root+'model.onnx?v='+MODEL_HASH,{cache:'force-cache'});
  if(!response.ok)throw Error('Модель генерации пока недоступна. Повторите проверку позже.');
  const model=await response.arrayBuffer();
  const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',model))].map(x=>x.toString(16).padStart(2,'0')).join('');
  if(digest!==MODEL_HASH)throw Error('Модель не прошла проверку целостности. Обновите страницу и повторите проверку.');
  session=await ort.InferenceSession.create(model,{executionProviders:['wasm'],graphOptimizationLevel:'all'});
  progress('Модель проверяет изображение на вашем устройстве…');
  const infer=async values=>{
   const input=new ort.Tensor('float32',values,[1,3,384,384]);let output;
   try{output=await session.run({[session.inputNames[0]]:input});return Number(output[session.outputNames[0]].data[0]);}
   finally{input.dispose();if(output)Object.values(output).forEach(value=>value.dispose());}
  };
  const initial=await infer(PhotoAI.preprocess(image,PhotoAI.META));
  if(!Number.isFinite(initial))throw Error('Модель вернула некорректный результат.');
  let logit=initial,tta=false;
  const initialScore=PhotoAI.calibrate(initial,PhotoAI.META);
  if(initialScore>=.25&&initialScore<=.85){
   const values=Math.min(image.width,image.height)>=384?PhotoAI.preprocessNative(image,PhotoAI.META):PhotoAI.preprocessFit(image,PhotoAI.META);
   logit=(initial+await infer(values))/2;tta=true;
  }
  const score=PhotoAI.calibrate(logit,PhotoAI.META);
  const result={method:PhotoAI.META.version,verdict:PhotoAI.verdict(score,quality),score,quality,metadata,tta,backend:'wasm'};
  await session.release();session=null;postMessage({id,type:'result',result});
 }catch(error){const text=/[а-яё]/i.test(error.message||'')?error.message:'Не удалось запустить детектор на этом устройстве. Обновите браузер или повторите проверку позже.';postMessage({id,type:'error',error:text});}
 finally{if(session)await session.release().catch(()=>{});busy=false;}
});
