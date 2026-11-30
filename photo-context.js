/* One upload, automatic on-device visual observations, no external service. */
(()=>{
 'use strict';
 const $=id=>document.getElementById(id),panel=$('photoPanel');if(!panel)return;
 let run=0,worker=null,frame=null,previewURL=null,workerPending=null,cancelModel=null,report=null;
 const node=(tag,text,cls)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;};
 function stop(){
  worker?.terminate();worker=null;
  if(workerPending){clearTimeout(workerPending.timer);workerPending.reject(Error('cancelled'));workerPending=null;}
  cancelModel?.();cancelModel=null;frame?.remove();frame=null;
 }
 function job(action,payload={}){
  return new Promise((resolve,reject)=>{
   if(!window.Worker||!window.OffscreenCanvas||!window.createImageBitmap){reject(Error('Для анализа фото обновите браузер.'));return;}
   if(!worker){worker=new Worker('photo-image-worker.js?v=20261130');worker.onmessage=event=>{const task=workerPending;if(!task||task.id!==event.data.id)return;workerPending=null;clearTimeout(task.timer);event.data.error?task.reject(Error(event.data.error)):task.resolve(event.data.result);};worker.onerror=()=>{const task=workerPending;workerPending=null;if(task){clearTimeout(task.timer);task.reject(Error('Не удалось обработать фото. Попробуйте другое изображение.'));}};}
   const id=run+'-'+action,timer=setTimeout(()=>{workerPending=null;reject(Error('Обработка фото заняла слишком много времени. Попробуйте файл поменьше.'));},30000);
   workerPending={id,resolve,reject,timer};worker.postMessage({id,action,...payload});
  });
 }
 function faces(photo,id){
  return new Promise(resolve=>{
   frame=document.createElement('iframe');frame.hidden=true;frame.title='Локальная модель лица';frame.src='photo-face-frame.html';
   let settled=false;const finish=result=>{if(settled)return;settled=true;clearTimeout(timer);removeEventListener('message',receive);frame?.remove();frame=null;cancelModel=null;resolve(result);};
   const receive=event=>{if(event.origin!==location.origin||event.source!==frame?.contentWindow)return;
    if(event.data?.type==='photo-face-ready')frame.contentWindow.postMessage({type:'analyse-photo',id,photo},location.origin);
    if(event.data?.type==='photo-face-result'&&event.data.id===id)finish(event.data);
   };
   const timer=setTimeout(()=>finish({error:'Модель лица не завершила обработку. Проверено только освещение кадра.'}),60000);
   cancelModel=()=>finish({cancelled:true});frame.onerror=()=>finish({error:'Модель лица недоступна. Проверено только освещение кадра.'});
   addEventListener('message',receive);document.body.append(frame);
  });
 }
 function render(result,modelError){
  report=result;const content=$('photoFindings');content.replaceChildren();$('photoOverlay').replaceChildren();
  if(modelError)content.append(node('p',modelError,'photo-partial'));
  else content.append(node('p',result.faces.length?`Распознано лиц: ${result.faces.length}${result.faces.length===5?' (предел пилота)':''}.`:'Лица не распознаны. Проверено освещение кадра.','photo-summary'));
  for(const signal of result.signals){
   const card=node('article',undefined,'photo-evidence-card');card.dataset.signal=signal.id;card.append(node('h3',signal.label),node('p',signal.explanation));content.append(card);
  }
  if(!result.signals.length)content.append(node('p',modelError?'Выраженных потерь деталей из-за теней и пересвета не найдено. Лицо и ракурс не проверены.':'Выраженных признаков по текущим правилам не найдено. Это не подтверждает нейтральность или подлинность фото.','photo-summary'));
  result.faces.forEach((face,index)=>{
   if(!result.signals.some(s=>s.face_index===index))return;
   const box=node('span',String(index+1),'photo-face-box');box.style.left=face.box.x*100+'%';box.style.top=face.box.y*100+'%';box.style.width=face.box.width*100+'%';box.style.height=face.box.height*100+'%';$('photoOverlay').append(box);
  });
  if(result.faces.some(f=>f.small))content.append(node('p','Лицо слишком маленькое для надёжной оценки рта и ракурса.','photo-summary'));
  $('photoResult').hidden=false;$('photoState').textContent=modelError?'Анализ выполнен частично.':'Анализ завершён.';
 }
 $('photoUpload').addEventListener('click',()=>$('photoFile').click());
 $('photoFile').addEventListener('change',async()=>{
  const file=$('photoFile').files[0];$('photoFile').value='';if(!file)return;
  const current=++run;stop();report=null;$('photoResult').hidden=true;$('photoError').hidden=true;$('photoPreview').hidden=true;
  if(previewURL){URL.revokeObjectURL(previewURL);previewURL=null;}$('photoImage').removeAttribute('src');
  panel.setAttribute('aria-busy','true');$('photoState').textContent='Подготавливаем фото…';
  try{
   const prepared=await job('inspect',{file});if(current!==run)return;
   previewURL=URL.createObjectURL(prepared.preview);$('photoImage').src=previewURL;$('photoPreview').style.setProperty('--photo-ratio',prepared.width/prepared.height);$('photoPreview').hidden=false;
   $('photoState').textContent='Проверяем лицо, ракурс и освещение на вашем устройстве…';
   const model=await faces(prepared.preview,current);if(current!==run||model.cancelled)return;
   const result=await job('analyse',{faces:model.faces||[],poses:model.poses||[],faceStatus:model.error?'unavailable':'complete'});if(current!==run)return;
   render(result,model.error);
  }catch(error){if(current===run){$('photoError').textContent=error.message;$('photoError').hidden=false;$('photoState').textContent='';}}
  finally{if(current===run){stop();panel.setAttribute('aria-busy','false');}}
 });
 function cancel(){run++;stop();panel.setAttribute('aria-busy','false');if(!report)$('photoState').textContent='';}
 new MutationObserver(()=>{if(panel.hidden)cancel();}).observe(panel,{attributes:true,attributeFilter:['hidden']});
 addEventListener('pagehide',()=>{cancel();if(previewURL)URL.revokeObjectURL(previewURL);});
})();
