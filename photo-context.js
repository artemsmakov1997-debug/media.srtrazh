/* One upload, automatic on-device visual observations, no external service. */
(()=>{
 'use strict';
 const $=id=>document.getElementById(id),panel=$('photoPanel');if(!panel)return;
 let run=0,worker=null,frame=null,previewURL=null,workerPending=null,cancelModel=null,report=null;
 let aiWorker=null,aiTimer=null,aiFile=null,aiToken=0;
 const node=(tag,text,cls)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;};
 function stop(){
  worker?.terminate();worker=null;
  if(workerPending){clearTimeout(workerPending.timer);workerPending.reject(Error('cancelled'));workerPending=null;}
  cancelModel?.();cancelModel=null;frame?.remove();frame=null;
 }
 function stopAI(message=''){
  aiToken++;aiWorker?.terminate();aiWorker=null;clearTimeout(aiTimer);aiTimer=null;
  $('photoAI').setAttribute('aria-busy','false');$('photoAIStart').disabled=false;$('photoAICancel').hidden=true;
  if(message)$('photoAIState').textContent=message;
 }
 function resetAI(file){
  stopAI();aiFile=file;$('photoAIOutput').replaceChildren();$('photoAIState').textContent='';$('photoAINote').hidden=false;
  $('photoAI').removeAttribute('data-verdict');
 }
 function renderAI(value){
  const titles={signals:'Модель видит признаки генерации',no_signals:'Модель не нашла признаков генерации',uncertain:'Происхождение не определено',not_analysed:'Для оценки недостаточно данных'};
  const descriptions={signals:'Изображение похоже на генерации, которые распознаёт модель. Это не доказательство: проверьте источник и другие версии кадра.',no_signals:'Отрицательный результат не подтверждает подлинность: новые генераторы и обработка могут остаться незамеченными.',uncertain:value.quality?.degraded?'Сильное сжатие или увеличение мешают оценке. Нужен исходный файл лучшего качества.':'Сигнал модели неоднозначен. По этому фото нельзя уверенно определить происхождение.',not_analysed:{small:'Разрешение слишком мало. Нужен исходный снимок, а не увеличенная миниатюра.',flat:'В кадре почти нет различимых деталей для проверки.',noise:'В кадре слишком много шума для надёжной проверки.',aspect:'Слишком вытянутый кадр. Модель не может надёжно оценить его целиком.'}[value.quality?.reason]||'Изображение не подходит для проверки этой моделью.'};
  const output=$('photoAIOutput');output.replaceChildren(node('h4',titles[value.verdict]||'Происхождение не определено'),node('p',descriptions[value.verdict]||'Проверку нужно повторить.'));
  const details=node('details'),summary=node('summary','Как получен результат');details.append(summary);
  details.append(node('p','Sieve 0.14 / w5810 · локальная модель, проверка пикселей исходного файла. Ошибки возможны на снимках экрана, рисунках и обработанных фото.'));
  if(Number.isFinite(value.score))details.append(node('p','Сигнал модели: '+value.score.toFixed(3)+'. Это не вероятность подлинности. Для выраженного результата используются границы 0,15 и 0,85; между ними ответ неопределённый.'));
  details.append(node('p',value.metadata?.hit?'В служебных данных есть отметка о генерации или использовании ИИ. Эти данные можно изменить; цифровая подпись не проверялась. Отметка не подменяет оценку модели.':'Служебные отметки генерации не распознаны. Они могли отсутствовать или быть удалены.'));
  const source=node('a','Модель и исходный код');source.href='https://github.com/Phineas1500/sieve-ai-image-detector/tree/e7ed6842c597c180e6512e4cd1941b5fb978da95';source.target='_blank';source.rel='noopener noreferrer';details.append(source);
  output.append(details);$('photoAI').dataset.verdict=value.verdict;$('photoAINote').hidden=true;$('photoAIState').textContent='Проверка генерации завершена.';
 }
 $('photoAIStart').addEventListener('click',()=>{
  if(!aiFile)return;stopAI();const current=aiToken;
  $('photoAIOutput').replaceChildren();$('photoAI').removeAttribute('data-verdict');$('photoAI').setAttribute('aria-busy','true');
  $('photoAIStart').disabled=true;$('photoAICancel').hidden=false;$('photoAIState').textContent='Подготавливаем проверку генерации…';
  const fail=text=>{stopAI();$('photoAIState').textContent=text;};
  try{
   aiWorker=new Worker('photo-ai-worker.js?v=20261211');
   aiWorker.onmessage=event=>{
    if(current!==aiToken||event.data.id!==current)return;
    if(event.data.type==='progress'){$('photoAIState').textContent=event.data.text;return;}
    if(event.data.type==='result'){stopAI();renderAI(event.data.result);}
    else fail(event.data.error||'Проверка генерации недоступна. Повторите позже.');
   };
   aiWorker.onerror=()=>{if(current===aiToken)fail('Не удалось запустить локальный детектор. Проверьте соединение и повторите.');};
   aiTimer=setTimeout(()=>{if(current===aiToken)fail('Проверка заняла слишком много времени. Повторите на более быстром соединении или устройстве.');},180000);
   aiWorker.postMessage({id:current,file:aiFile});
  }catch{fail('Для проверки генерации обновите браузер.');}
 });
 $('photoAICancel').addEventListener('click',()=>stopAI('Проверка генерации отменена. Её можно запустить снова.'));
 function job(action,payload={}){
  return new Promise((resolve,reject)=>{
   if(!window.Worker||!window.OffscreenCanvas||!window.createImageBitmap){reject(Error('Для анализа фото обновите браузер.'));return;}
   if(!worker){const owned=new Worker('photo-image-worker.js?v=20261130');worker=owned;owned.onmessage=event=>{if(worker!==owned)return;const task=workerPending;if(!task||task.id!==event.data.id)return;workerPending=null;clearTimeout(task.timer);event.data.error?task.reject(Error(event.data.error)):task.resolve(event.data.result);};owned.onerror=()=>{if(worker!==owned)return;const task=workerPending;workerPending=null;if(task){clearTimeout(task.timer);task.reject(Error('Не удалось обработать фото. Попробуйте другое изображение.'));}};}
   const id=run+'-'+action,timer=setTimeout(()=>{if(workerPending?.id!==id)return;workerPending=null;reject(Error('Обработка фото заняла слишком много времени. Попробуйте файл поменьше.'));},30000);
   workerPending={id,resolve,reject,timer};worker.postMessage({id,action,...payload});
  });
 }
 function faces(photo,id){
  return new Promise(resolve=>{
   const owned=document.createElement('iframe');frame=owned;owned.hidden=true;owned.title='Локальная модель лица';owned.src='photo-face-frame.html';
   let settled=false;const finish=result=>{if(settled)return;settled=true;clearTimeout(timer);removeEventListener('message',receive);owned.remove();if(frame===owned){frame=null;cancelModel=null;}resolve(result);};
   const receive=event=>{if(event.origin!==location.origin||event.source!==owned.contentWindow)return;
    if(event.data?.type==='photo-face-ready')owned.contentWindow.postMessage({type:'analyse-photo',id,photo},location.origin);
    if(event.data?.type==='photo-face-result'&&event.data.id===id)finish(event.data);
   };
   const timer=setTimeout(()=>finish({error:'Модель лица не завершила обработку. Проверено только освещение кадра.'}),60000);
   cancelModel=()=>finish({cancelled:true});owned.onerror=()=>finish({error:'Модель лица недоступна. Проверено только освещение кадра.'});
   addEventListener('message',receive);document.body.append(owned);
  });
 }
 function render(result,modelError){
  report=result;const content=$('photoFindings');content.replaceChildren(node('h3','Кадр и освещение','photo-visual-title'));$('photoOverlay').replaceChildren();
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
  $('photoResult').hidden=false;$('photoState').textContent=modelError?'Проверка кадра выполнена частично.':'Проверка кадра завершена.';
 }
 $('photoUpload').addEventListener('click',()=>$('photoFile').click());
 $('photoFile').addEventListener('change',async()=>{
  const file=$('photoFile').files[0];$('photoFile').value='';if(!file)return;
  const current=++run;stop();resetAI(null);report=null;$('photoResult').hidden=true;$('photoError').hidden=true;$('photoPreview').hidden=true;
  if(previewURL){URL.revokeObjectURL(previewURL);previewURL=null;}$('photoImage').removeAttribute('src');
  panel.setAttribute('aria-busy','true');$('photoState').textContent='Подготавливаем фото…';
  try{
   const prepared=await job('inspect',{file});if(current!==run)return;aiFile=file;
   previewURL=URL.createObjectURL(prepared.preview);$('photoImage').src=previewURL;$('photoPreview').style.setProperty('--photo-ratio',prepared.width/prepared.height);$('photoPreview').hidden=false;
   $('photoState').textContent='Проверяем лицо, ракурс и освещение на вашем устройстве…';
   const model=await faces(prepared.preview,current);if(current!==run||model.cancelled)return;
   const result=await job('analyse',{faces:model.faces||[],poses:model.poses||[],faceStatus:model.error?'unavailable':'complete'});if(current!==run)return;
   render(result,model.error);
  }catch(error){if(current===run){$('photoError').textContent=error.message;$('photoError').hidden=false;$('photoState').textContent='';}}
  finally{if(current===run){stop();panel.setAttribute('aria-busy','false');}}
 });
 function cancel(){run++;stop();stopAI(aiWorker?'Проверка генерации отменена. Её можно запустить снова.':'');panel.setAttribute('aria-busy','false');if(!report)$('photoState').textContent='';}
 new MutationObserver(()=>{if(panel.hidden)cancel();}).observe(panel,{attributes:true,attributeFilter:['hidden']});
 addEventListener('pagehide',()=>{cancel();aiFile=null;if(previewURL)URL.revokeObjectURL(previewURL);});
})();
