/* Evidence-only photo helpers, shared by the local worker and regression checks. */
((root) => {
  'use strict';
  const MAX_BYTES = 12 * 1024 * 1024, MAX_PIXELS = 24000000;
  const ascii = (bytes, start, length) => String.fromCharCode(...bytes.subarray(start, start + length));
  function headerInfo(buffer) {
    const bytes = new Uint8Array(buffer), view = new DataView(buffer);
    const info = {format: '', width: 0, height: 0, orientation: 1, captured_at: null, software: null};
    if (!bytes.length || bytes.length > MAX_BYTES) throw Error('Выберите фото размером до 12 МБ.');
    function exif(start, end) {
      try {
        const little = ascii(bytes, start, 2) === 'II';
        if (!little && ascii(bytes, start, 2) !== 'MM') return;
        const u16 = pos => { if (pos < start || pos + 2 > end) throw Error(); return view.getUint16(pos, little); };
        const u32 = pos => { if (pos < start || pos + 4 > end) throw Error(); return view.getUint32(pos, little); };
        if (u16(start + 2) !== 42) return;
        function ifd(offset, nested = false) {
          const position = start + offset, count = Math.min(u16(position), 200);
          for (let index = 0; index < count; index++) {
            const entry = position + 2 + index * 12, tag = u16(entry), type = u16(entry + 2), length = u32(entry + 4);
            if (!nested && tag === 0x8769 && type === 4 && length === 1) ifd(u32(entry + 8), true);
            if (tag === 0x0112 && type === 3 && length === 1) {
              const value = u16(entry + 8); if (value >= 1 && value <= 8) info.orientation = value;
            }
            if (type !== 2 || length < 2 || length > 256) continue;
            const valueAt = length <= 4 ? entry + 8 : start + u32(entry + 8);
            if (valueAt < start || valueAt + length > end) continue;
            const value = ascii(bytes, valueAt, length).replace(/\0.*$/s, '').replace(/[\x00-\x1f]/g, '').slice(0, 128);
            if (tag === 0x9003 && /^\d{4}:\d{2}:\d{2} \d{2}:\d{2}:\d{2}$/.test(value)) info.captured_at = value;
            if (tag === 0x0131) info.software = value;
          }
        }
        ifd(u32(start + 4));
      } catch { /* Invalid optional metadata must not become a claim about the image. */ }
    }
    if (bytes.length >= 33 && ascii(bytes, 1, 3) === 'PNG' && bytes[0] === 137 &&
        bytes[4] === 13 && bytes[5] === 10 && bytes[6] === 26 && bytes[7] === 10 && ascii(bytes, 12, 4) === 'IHDR') {
      info.format = 'PNG'; info.width = view.getUint32(16); info.height = view.getUint32(20);
      for (let offset = 8; offset + 12 <= bytes.length;) {
        const length = view.getUint32(offset), tag = ascii(bytes, offset + 4, 4);
        if (tag === 'acTL') throw Error('Выберите статичное фото: анимированные изображения пока не поддерживаются.');
        if (length > bytes.length - offset - 12) break;
        if (tag === 'eXIf') exif(offset + 8, offset + 8 + length);
        offset += length + 12;
      }
    } else if (bytes.length > 4 && bytes[0] === 255 && bytes[1] === 216) {
      info.format = 'JPEG';
      for (let offset = 2; offset + 4 <= bytes.length;) {
        if (bytes[offset] !== 255) break;
        while (bytes[offset] === 255) offset++;
        const tag = bytes[offset++];
        if (tag === 0xda || tag === 0xd9) break;
        if (tag === 1 || tag >= 0xd0 && tag <= 0xd7) continue;
        if (offset + 2 > bytes.length) break;
        const length = view.getUint16(offset);
        if (length < 2 || offset + length > bytes.length) break;
        if ([0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf].includes(tag) && length >= 8) {
          info.height = view.getUint16(offset + 3); info.width = view.getUint16(offset + 5);
        }
        if (tag === 0xe1 && ascii(bytes, offset + 2, 6) === 'Exif\0\0') exif(offset + 8, offset + length);
        offset += length;
      }
    } else if (bytes.length >= 30 && ascii(bytes, 0, 4) === 'RIFF' && ascii(bytes, 8, 4) === 'WEBP') {
      info.format = 'WebP';
      const tag = ascii(bytes, 12, 4);
      if (tag === 'VP8X') {
        if (bytes[20] & 2) throw Error('Выберите статичное фото: анимированные изображения пока не поддерживаются.');
        const uint24 = offset => bytes[offset] + (bytes[offset + 1] << 8) + (bytes[offset + 2] << 16);
        info.width = uint24(24) + 1; info.height = uint24(27) + 1;
      } else if (tag === 'VP8 ' && ascii(bytes, 23, 3) === '\x9d\x01\x2a') {
        info.width = view.getUint16(26, true) & 0x3fff; info.height = view.getUint16(28, true) & 0x3fff;
      } else if (tag === 'VP8L' && bytes[20] === 0x2f) {
        const bits = view.getUint32(21, true); info.width = (bits & 0x3fff) + 1; info.height = ((bits >>> 14) & 0x3fff) + 1;
      }
    }
    if (!info.format || !info.width || !info.height) throw Error('Не удалось прочитать фото. Поддерживаются JPEG, PNG и WebP.');
    if (info.width > 12000 || info.height > 12000 || info.width * info.height > MAX_PIXELS) {
      throw Error('Слишком большое разрешение. Уменьшите фото до 24 мегапикселей и 12 000 пикселей по стороне.');
    }
    return info;
  }

  function lightMetrics(image, region = {x:0,y:0,width:1,height:1}) {
    const {width,height,data}=image;
    const x0=Math.max(0,Math.floor(region.x*width)), y0=Math.max(0,Math.floor(region.y*height));
    const x1=Math.min(width,Math.ceil((region.x+region.width)*width)), y1=Math.min(height,Math.ceil((region.y+region.height)*height));
    let count=0,sum=0,shadow=0,highlight=0,edge=0,edges=0,left=0,right=0,nl=0,nr=0;
    const luma=(x,y)=>{const k=(y*width+x)*4;return .2126*data[k]+.7152*data[k+1]+.0722*data[k+2];};
    for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
      const value=luma(x,y);count++;sum+=value;shadow+=value<12;highlight+=value>246;
      if(x<(x0+x1)/2){left+=value;nl++;}else{right+=value;nr++;}
      if(x+1<x1){edge+=Math.abs(value-luma(x+1,y));edges++;}
      if(y+1<y1){edge+=Math.abs(value-luma(x,y+1));edges++;}
    }
    return {mean:sum/(count||1),shadow:shadow/(count||1),highlight:highlight/(count||1),detail:edge/(edges||1),side_difference:Math.abs(left/(nl||1)-right/(nr||1))};
  }
  // Coordinates use the same normalized, orientation-corrected space as the preview.
  const clamp = n => Math.max(0, Math.min(1, n));
  function bounds(points, padX=0, padY=0) {
    const xs=points.map(p=>p.x), ys=points.map(p=>p.y);
    const x=clamp(Math.min(...xs)-padX), y=clamp(Math.min(...ys)-padY);
    return {x,y,width:clamp(Math.max(...xs)+padX)-x,height:clamp(Math.max(...ys)+padY)-y};
  }

  // Only pixels that contributed to a lighting finding are painted. A bright
  // background, for example, must not make the entire face glow.
  function exposureMask(image, signals) {
    const {width,height,data}=image;
    const mask=new Uint8ClampedArray(width*height*4);
    for(const signal of signals) {
      const area=signal.region;
      const shadow=['dark','face_shadow','face_light'].includes(signal.id);
      const highlight=['bright','face_highlight','face_light'].includes(signal.id);
      if(!shadow&&!highlight)continue;
      for(let y=Math.floor(area.y*height);y<Math.min(height,Math.ceil((area.y+area.height)*height));y++){
        for(let x=Math.floor(area.x*width);x<Math.min(width,Math.ceil((area.x+area.width)*width));x++){
          const i=4*(y*width+x);
          const light=.2126*data[i]+.7152*data[i+1]+.0722*data[i+2];
          if(shadow&&light<12)mask.set([91,184,255,110],i);
          if(highlight&&light>246)mask.set([255,159,47,116],i);
        }
      }
    }
    return {width,height,mask};
  }
  function faceMetrics(points,pose,width,height){
    if(!Array.isArray(points)||points.length<468||points.some(p=>!Number.isFinite(p.x)||!Number.isFinite(p.y)))return null;
    const box=bounds(points);
    if(!box.width||!box.height)return null;
    const distance=(a,b)=>Math.hypot((points[a].x-points[b].x)*width,(points[a].y-points[b].y)*height);
    const mouth=distance(13,14)/Math.max(1,distance(61,291));
    let yaw=null,pitch=null,roll=null;
    if(Array.isArray(pose)&&pose.length===4&&pose.every(row=>Array.isArray(row)&&row.length===4&&row.every(Number.isFinite))){
      const deg=180/Math.PI;
      yaw=Math.atan2(-pose[2][0],Math.hypot(pose[0][0],pose[1][0]))*deg;
      pitch=Math.atan2(pose[2][1],pose[2][2])*deg;roll=Math.atan2(pose[1][0],pose[0][0])*deg;
    }
    return {box,mouth,yaw,pitch,roll,small:Math.min(box.width*width,box.height*height)<70};
  }
  function analyseVisual(image,landmarks=[],poses=[],faceStatus='complete'){
    const light=lightMetrics(image),signals=[],faces=[];
    const add=(id,label,explanation,face_index=null,region={x:0,y:0,width:1,height:1},line=null)=>
      signals.push({id,label,explanation,face_index,region,line});
    if(light.shadow>.4&&light.detail<9)add('dark','Много глубоких теней',`Около ${Math.round(light.shadow*100)}% кадра почти чёрные; детали могут теряться. Это может быть освещение сцены, а не обработка.`);
    if(light.highlight>.4&&light.detail<9)add('bright','Много светлых участков без деталей',`Около ${Math.round(light.highlight*100)}% кадра близки к белому. Проверьте, не теряются ли важные детали; светлый фон тоже даёт такой результат.`);
    if(faceStatus==='complete')landmarks.slice(0,5).forEach((points,index)=>{
      const face=faceMetrics(points,poses[index],image.width,image.height);if(!face)return;
      faces.push(face);const {box}=face;
      if(face.small)return;
      const prefix=landmarks.length>1?`Лицо ${index+1}. `:'';
      const lips=bounds([61,291,0,17,13,14,37,267,84,314].map(i=>points[i]),box.width*.035,box.height*.025);
      const line=(...ids)=>ids.map(i=>({x:clamp(points[i].x),y:clamp(points[i].y)}));
      if(face.mouth>=.10&&lips.width&&lips.height)add('mouth',prefix+(face.mouth>=.28?'Открытый рот':'Приоткрытый рот'),'На кадре губы разомкнуты. Это бывает при речи или улыбке; одиночный кадр может менять впечатление о человеке. Сопоставьте с серией снимков.',index,lips);
      if(face.yaw!==null&&Math.abs(face.yaw)>=30)add('yaw',prefix+'Нефронтальный ракурс',`Оценочный поворот лица — ${Math.round(Math.abs(face.yaw))}°. Такой кадр меняет видимые пропорции; это не устанавливает неудачный выбор или намерение редакции.`,index,box,line(234,1,454));
      if(face.pitch!==null&&Math.abs(face.pitch)>=28)add('pitch',prefix+'Выраженный наклон лица',`Оценочный наклон вверх или вниз — ${Math.round(Math.abs(face.pitch))}°. По одному фото нельзя разделить позу человека и положение камеры.`,index,box,line(10,1,152));
      if(face.roll!==null&&Math.abs(face.roll)>=18)add('roll',prefix+'Наклон головы или камеры',`Линия лица наклонена примерно на ${Math.round(Math.abs(face.roll))}°. Проверьте другие кадры, прежде чем оценивать выбор ракурса.`,index,box,line(33,263));
      const inner={x:box.x+box.width*.18,y:box.y+box.height*.22,width:box.width*.64,height:box.height*.62};
      const lighting=lightMetrics(image,inner);face.light=lighting;
      if(lighting.side_difference>55&&(lighting.shadow>.10||lighting.highlight>.10))add('face_light',prefix+'Неравномерное освещение лица','Яркость сторон лица заметно отличается, часть деталей близка к провалу в тени или пересвету. Причиной может быть свет на месте съёмки.',index,inner);
      if(lighting.shadow>.35&&lighting.detail<7)add('face_shadow',prefix+'Детали лица теряются в тени','В области лица много почти чёрных пикселей и мало различимых деталей. Это описание освещения, а не оценка внешности или состояния человека.',index,inner);
      if(lighting.highlight>.35&&lighting.detail<7)add('face_highlight',prefix+'Светлые детали лица теряются','В области лица много почти белых пикселей. Проверьте исходный файл и освещение сцены.',index,inner);
      if(box.x<.012||box.y<.012||box.x+box.width>.988||box.y+box.height>.988)add('edge',prefix+'Лицо у границы кадра','Часть лица близка к границе изображения. Без исходника нельзя установить, было ли фото обрезано и что осталось за рамкой.',index,box);
    });
    const exposure=signals.filter(s=>['bright','dark','face_light','face_shadow','face_highlight'].includes(s.id));
    return {method:'photo-visible-features-1.1',face_status:faceStatus,signals,faces,light,
      exposure:exposure.length?exposureMask(image,exposure):null};
  }
  const api={MAX_BYTES,MAX_PIXELS,headerInfo,lightMetrics,faceMetrics,analyseVisual};
  root.PhotoContext=Object.freeze(api);
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(globalThis);
