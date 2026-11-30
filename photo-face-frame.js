/* Isolated WebGL runtime. Photos are never included in a network request. */
'use strict';
let busy=false;
const assets=new Set(['face_mesh.binarypb','face_mesh_solution_packed_assets_loader.js','face_mesh_solution_packed_assets.data','face_mesh_solution_simd_wasm_bin.js','face_mesh_solution_simd_wasm_bin.wasm','face_mesh_solution_wasm_bin.js','face_mesh_solution_wasm_bin.wasm','face_mesh_solution_simd_wasm_bin.data']);
addEventListener('message',async event=>{
 if(event.source!==parent||event.origin!==location.origin||event.data?.type!=='analyse-photo'||busy||!(event.data.photo instanceof Blob))return;
 busy=true;const {id,photo}=event.data;let mesh,bitmap;
 const reply=value=>parent.postMessage({type:'photo-face-result',id,...value},location.origin);
 try{
  await new Promise((resolve,reject)=>{const script=document.createElement('script');script.src='vendor/face_mesh/face_mesh.js';script.onload=resolve;script.onerror=()=>reject(Error('Модель лица недоступна.'));document.head.append(script);});
  bitmap=await createImageBitmap(photo);
  const canvas=document.createElement('canvas');canvas.width=bitmap.width;canvas.height=bitmap.height;canvas.getContext('2d').drawImage(bitmap,0,0);bitmap.close();bitmap=null;
  mesh=new FaceMesh({locateFile:name=>{if(!assets.has(name))throw Error('Неизвестный ресурс модели.');return new URL('vendor/face_mesh/'+name,location.href).href;}});
  mesh.setOptions({maxNumFaces:5,refineLandmarks:false,enableFaceGeometry:true,minDetectionConfidence:.6,minTrackingConfidence:.6});
  let result=null;
  mesh.onResults(value=>{result={faces:(value.multiFaceLandmarks||[]).map(face=>face.map(p=>({x:p.x,y:p.y,z:p.z}))),poses:(value.multiFaceGeometry||[]).map(g=>matrixDataToMatrix(g.getPoseTransformMatrix()))};});
  await mesh.send({image:canvas});
  if(!result)throw Error('Модель не вернула результат.');
  await mesh.close();mesh=null;canvas.width=canvas.height=1;
  reply(result);
 }catch{reply({error:'Распознавание лиц недоступно в этом браузере. Проверено только освещение кадра.'});}
 finally{bitmap?.close();try{await mesh?.close();}catch{/* Frame is discarded by parent. */}}
});
parent.postMessage({type:'photo-face-ready'},location.origin);
