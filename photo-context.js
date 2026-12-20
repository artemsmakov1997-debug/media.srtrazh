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
   if(!worker){const owned=new Worker('photo-image-worker.js?v=scan1');worker=owned;owned.onmessage=event=>{if(worker!==owned)return;const task=workerPending;if(!task||task.id!==event.data.id)return;workerPending=null;clearTimeout(task.timer);event.data.error?task.reject(Error(event.data.error)):task.resolve(event.data.result);};owned.onerror=()=>{if(worker!==owned)return;const task=workerPending;workerPending=null;if(task){clearTimeout(task.timer);task.reject(Error('Не удалось обработать фото. Попробуйте другое изображение.'));}};}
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
 const overlay=$('photoOverlay'), preview=$('photoPreview'), tools=preview.querySelector('.photo-tools');
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const sweep=preview.querySelector('.photo-sweep');
 function showOriginal(original){
  overlay.hidden=original;
  $('photoOriginal').setAttribute('aria-pressed',String(original));
  $('photoOriginal').textContent=original?'Показать метки':'Скрыть метки';
 }
 function finishScan(){
  preview.classList.remove('scanning');
 }
 function scan(){
  if(reduced.matches)return;
  showOriginal(false);
  preview.classList.add('scanning');
  for(const motion of sweep.getAnimations({subtree:true}))motion.currentTime=0;
 }
 sweep.addEventListener('animationend',event=>{if(event.animationName==='photo-pass')finishScan();});
 reduced.addEventListener('change',finishScan);
 $('photoReplay').addEventListener('click',scan);
 $('photoOriginal').addEventListener('click',()=>{finishScan();showOriginal(!overlay.hidden);});

 function regionBox(box,cls){
  const el=node('span',undefined,cls);
  Object.assign(el.style,{left:box.x*100+'%',top:box.y*100+'%',width:box.width*100+'%',height:box.height*100+'%'});
  return el;
 }
 function guide(points){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 1000 1000');
  svg.setAttribute('preserveAspectRatio','none');
  const line=document.createElementNS(svg.namespaceURI,'polyline');
  line.setAttribute('points',points.map(p=>p.x*1000+','+p.y*1000).join(' '));
  line.setAttribute('vector-effect','non-scaling-stroke');
  svg.append(line);
  return svg;
 }
 // Numbered callouts sit beside the measured area. Offset close neighbours
 // vertically so multiple findings on a single face remain distinguishable.
 function drawSignals(result){
  const layers=[], occupied=[];
  if(result.exposure){
   const {mask,width,height}=result.exposure;
   const canvas=node('canvas');canvas.width=width;canvas.height=height;
   canvas.getContext('2d').putImageData(new ImageData(mask,width,height),0,0);
   overlay.append(canvas);
  }
  for(const [index,signal] of result.signals.entries()){
   const layer=node('div',undefined,'photo-layer');
   layer.dataset.region=signal.id;
   const r=signal.region;
   if(signal.face_index!==null){
    const box=regionBox(r,'photo-face-box');
    if(signal.id==='edge'){
     for(const [edge,gap] of Object.entries({left:r.x,top:r.y,right:1-r.x-r.width,bottom:1-r.y-r.height})){
      if(gap<.012)box.style.setProperty('border-'+edge,'4px solid currentColor');
     }
    }
    layer.append(box);
   }
   if(signal.line)layer.append(guide(signal.line));
   const right=r.x+r.width/2<=.5;
   const point={x:right?r.x+r.width:r.x, y:r.y+r.height/2};
   // Exposure of the whole image has no face anchor.
   if(signal.face_index===null)point.y=signal.id==='dark' ? .12 : .88;
   const x=right ? .925 : .075;
   let y=Math.max(.08,Math.min(.92,point.y));
   for(let i=1;i<=12&&occupied.some(p=>p.x===x&&Math.abs(p.y-y)<.105);i++){
    const offset=Math.ceil(i/2)*.11*(i%2?1:-1);
    if(point.y+offset>=.075&&point.y+offset<=.925)y=point.y+offset;
   }
   occupied.push({x,y});
   const badge=node('button',String(index+1),'photo-number');
   badge.type='button';
   badge.setAttribute('aria-label','Показать пояснение '+(index+1)+' · '+signal.label);
   badge.style.left=x*100+'%';badge.style.top=y*100+'%';
   if(signal.face_index!==null){
    const connector=guide([point,{x,y}]);
    connector.classList.add('photo-leader');
    layer.append(connector);
   }
   layer.append(badge);
   layers.push(layer);overlay.append(layer);
  }
  return layers;
 }
 function render(result,modelError){
  const content=$('photoFindings');
  content.replaceChildren(node('h3','Кадр и освещение','photo-visual-title'));
  const layers=drawSignals(result);
  const buttons=[];
  function select(index){
   finishScan();showOriginal(false);
   layers.forEach((layer,i)=>{
    layer.classList.toggle('selected',i===index);
    layer.hidden=layers.length>4&&i!==index;
    buttons[i].setAttribute('aria-pressed',String(i===index));
   });
  }
  if(modelError)content.append(node('p',modelError,'photo-partial'));
  else content.append(node('p',result.faces.length?`Распознано лиц: ${result.faces.length}${result.faces.length===5?' (предел пилота)':''}.`:'Лица не распознаны. Проверено освещение кадра.','photo-summary'));
  for(const [index,signal] of result.signals.entries()){
   const card=node('button',undefined,'photo-evidence-card');
   card.type='button';card.dataset.signal=signal.id;
   card.setAttribute('aria-pressed',String(index===0));
   card.append(node('span',String(index+1),'photo-number'),node('strong',signal.label),node('span',signal.explanation,'photo-copy'));
   card.addEventListener('click',()=>{
    select(index);
    if(preview.getBoundingClientRect().bottom<80)preview.scrollIntoView({block:'start'});
   });
   layers[index].querySelector('button').addEventListener('click',()=>{
    select(index);
    card.focus({preventScroll:true});
    const rect=card.getBoundingClientRect();
    if(rect.top<0||rect.bottom>innerHeight)card.scrollIntoView({block:'nearest'});
   });
   buttons.push(card);
   layers[index].classList.toggle('selected',index===0);
   layers[index].hidden=layers.length>4&&index!==0;
   content.append(card);
  }
  if(!result.signals.length)content.append(node('p',modelError?'Выраженных потерь деталей из-за теней и пересвета не найдено. Лицо и ракурс не проверены.':'Выраженных признаков по текущим правилам не найдено. Это не подтверждает нейтральность или подлинность фото.','photo-summary'));
  if(result.faces.some(f=>f.small))content.append(node('p','Лицо слишком маленькое для надёжной оценки рта и ракурса.','photo-summary'));
  $('photoOriginal').hidden=!layers.length;tools.hidden=false;
  report=result;
  $('photoResult').hidden=false;$('photoAI').hidden=false;
  $('photoState').textContent=modelError?'Проверка кадра выполнена частично.':'Проверка кадра завершена.';
 }
 function clearPreview(){
  finishScan();showOriginal(false);
  panel.classList.remove('has-photo');
  $('photoUpload').textContent='Загрузите фото';
  tools.hidden=true;overlay.replaceChildren();
  $('photoFindings').replaceChildren();$('photoResult').hidden=true;$('photoAI').hidden=true;
  preview.hidden=true;
  if(previewURL){URL.revokeObjectURL(previewURL);previewURL=null;}
  $('photoImage').removeAttribute('src');
 }
 $('photoUpload').addEventListener('click',()=>$('photoFile').click());
 $('photoFile').addEventListener('change',async()=>{
  const file=$('photoFile').files[0];$('photoFile').value='';if(!file)return;
  const current=++run;stop();resetAI(null);report=null;clearPreview();$('photoError').hidden=true;
  panel.setAttribute('aria-busy','true');$('photoState').textContent='Подготавливаем фото…';
  try{
   const prepared=await job('inspect',{file});if(current!==run)return;aiFile=file;
   previewURL=URL.createObjectURL(prepared.preview);$('photoImage').src=previewURL;$('photoPreview').style.setProperty('--photo-ratio',prepared.width/prepared.height);await $('photoImage').decode();
   if(current!==run)return;
   panel.classList.add('has-photo');$('photoUpload').textContent='Выбрать другое фото';
   preview.hidden=false;scan();
   $('photoState').textContent='Проверяем лицо, ракурс и освещение на вашем устройстве…';
   const model=await faces(prepared.preview,current);if(current!==run||model.cancelled)return;
   const result=await job('analyse',{faces:model.faces||[],poses:model.poses||[],faceStatus:model.error?'unavailable':'complete'});if(current!==run)return;
   render(result,model.error);
  }catch(error){if(current===run){clearPreview();$('photoError').textContent=error.message;$('photoError').hidden=false;$('photoState').textContent='';}}
  finally{if(current===run){stop();panel.setAttribute('aria-busy','false');}}
 });
 function cancel(){run++;stop();stopAI(aiWorker?'Проверка генерации отменена. Её можно запустить снова.':'');panel.setAttribute('aria-busy','false');finishScan();if(!report){clearPreview();$('photoState').textContent='';}}
 new MutationObserver(()=>{if(panel.hidden)cancel();}).observe(panel,{attributes:true,attributeFilter:['hidden']});
 addEventListener('pagehide',()=>{cancel();aiFile=null;if(previewURL)URL.revokeObjectURL(previewURL);});
})();
