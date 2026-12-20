'use strict';
const assert = require('node:assert/strict');
const core = require('../photo-context-core.js');

function png(width, height) {
  const bytes = new Uint8Array(33), view = new DataView(bytes.buffer);
  bytes.set([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82]);
  view.setUint32(16, width); view.setUint32(20, height); return bytes;
}
assert.equal(core.headerInfo(png(516, 519).buffer).width, 516);
assert.throws(() => core.headerInfo(png(12000, 12000).buffer), /24 мегапиксел/);
assert.throws(() => core.headerInfo(new TextEncoder().encode('<svg onload="alert(1)"></svg>').buffer), /JPEG, PNG и WebP/);
assert.throws(() => core.headerInfo(new ArrayBuffer(core.MAX_BYTES + 1)), /12 МБ/);
const animated = new Uint8Array(45); animated.set(png(10, 10)); animated.set([0,0,0,0,97,99,84,76], 33);
assert.throws(() => core.headerInfo(animated.buffer), /анимированные/);
const webp = new Uint8Array(30);
webp.set(new TextEncoder().encode('RIFF'), 0); webp.set(new TextEncoder().encode('WEBPVP8X'), 8);
webp[24] = 159; webp[27] = 119;
assert.equal(core.headerInfo(webp.buffer).format, 'WebP');
assert.equal(core.headerInfo(webp.buffer).width, 160);
assert.equal(core.headerInfo(webp.buffer).height, 120);
webp[20] = 2; assert.throws(() => core.headerInfo(webp.buffer), /анимированные/);

// EXIF date/rotation are read as untrusted metadata; no GPS data is extracted.
const jpeg = new Uint8Array(100), j = new DataView(jpeg.buffer);
jpeg.set([255,216,255,225,0,76,69,120,105,102,0,0,73,73,42,0,8,0,0,0]);
j.setUint16(20, 2, true); // IFD entries
j.setUint16(22, 0x0112, true); j.setUint16(24, 3, true); j.setUint32(26, 1, true); j.setUint16(30, 6, true);
j.setUint16(34, 0x8769, true); j.setUint16(36, 4, true); j.setUint32(38, 1, true); j.setUint32(42, 34, true);
j.setUint16(46, 1, true); j.setUint16(48, 0x9003, true); j.setUint16(50, 2, true); j.setUint32(52, 20, true); j.setUint32(56, 48, true);
jpeg.set(new TextEncoder().encode('2026:11:20 18:00:00\0'), 60);
jpeg.set([255,192,0,11,8,0,120,0,160,1,1,17,0,255,217], 80);
const meta = core.headerInfo(jpeg.buffer);
assert.equal(meta.orientation, 6); assert.equal(meta.captured_at, '2026:11:20 18:00:00');
assert.equal(meta.width, 160); assert.equal(meta.height, 120); assert.ok(!('gps' in meta));
j.setUint32(56, 0xffffff, true); assert.equal(core.headerInfo(jpeg.buffer).captured_at, null);

const flat=(value,width=200,height=200)=>({width,height,data:Uint8ClampedArray.from({length:width*height*4},(_,i)=>i%4===3?255:value)});
assert.deepEqual(core.analyseVisual(flat(100)).signals,[]);
assert.equal(core.analyseVisual(flat(0)).signals[0].id,'dark');
const split=flat(0);
split.data.fill(255,200*100*4);
const mixed=core.analyseVisual(split);
assert.deepEqual(mixed.signals.map(s=>s.id),['dark','bright']);
assert.ok(mixed.exposure.mask[2]>mixed.exposure.mask[0]);
assert.ok(mixed.exposure.mask.at(-4)>mixed.exposure.mask.at(-2));
assert.equal(core.analyseVisual(flat(100)).exposure,null);
assert.equal(core.analyseVisual(flat(255)).signals[0].id,'bright');
// A dark skin-tone-like flat midtone alone is not a lighting finding.
assert.deepEqual(core.analyseVisual(flat(48)).signals,[]);
const points=Array.from({length:468},(_,i)=>({x:i%2?.25:.75,y:i%3?.25:.75,z:0}));
points[61]={x:.35,y:.55};points[291]={x:.65,y:.55};points[13]={x:.5,y:.52};points[14]={x:.5,y:.58};
for(const i of [0,17,37,267,84,314])points[i]={x:.5,y:.55};
const pose=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
let result=core.analyseVisual(flat(100),[points],[pose]);
assert.equal(result.faces.length,1);assert.equal(result.signals[0].id,'mouth');
const lips=result.signals[0].region;
assert.ok(lips.width<result.faces[0].box.width&&lips.height<result.faces[0].box.height*.4);
assert.ok(lips.x<.35&&lips.x+lips.width>.65&&lips.y<.52&&lips.y+lips.height>.58);
assert.ok(!result.signals.some(s=>['yaw','pitch','roll'].includes(s.id)));
points[14]={x:.5,y:.521};assert.deepEqual(core.analyseVisual(flat(100),[points],[pose]).signals,[]);
const a=Math.PI/4,turned=[[Math.cos(a),0,Math.sin(a),0],[0,1,0,0],[-Math.sin(a),0,Math.cos(a),0],[0,0,0,1]];
assert.equal(core.analyseVisual(flat(100),[points],[turned]).signals[0].id,'yaw');
const rolled=[[Math.cos(a),-Math.sin(a),0,0],[Math.sin(a),Math.cos(a),0,0],[0,0,1,0],[0,0,0,1]];
assert.equal(core.analyseVisual(flat(100),[points],[rolled]).signals[0].id,'roll');
const pitched=[[1,0,0,0],[0,Math.cos(a),-Math.sin(a),0],[0,Math.sin(a),Math.cos(a),0],[0,0,0,1]];
assert.equal(core.analyseVisual(flat(100),[points],[pitched]).signals[0].id,'pitch');
assert.ok(core.analyseVisual(flat(100,32,32),[points],[pose]).faces[0].small);
assert.deepEqual(core.analyseVisual(flat(100,32,32),[points],[turned]).signals,[]);
assert.equal(core.faceMetrics([],pose,200,200),null);
assert.equal(core.analyseVisual(flat(100),[points],[pose],'unavailable').face_status,'unavailable');
assert.equal(core.analyseVisual(flat(100),[points],[pose],'unavailable').faces.length,0);
assert.ok(!('rating_weight' in result));
console.log('Photo core: mouth, 3-axis pose, exposure, small faces, partial results, no tone/intent inference, bounded JPEG/PNG/WebP decoding passed');
