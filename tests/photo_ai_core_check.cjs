'use strict';
const assert=require('node:assert/strict'),ai=require('../photo-ai-core.js');
function image(width,height,noise=false){let seed=1234567;const data=new Uint8ClampedArray(width*height*4);for(let y=0;y<height;y++)for(let x=0;x<width;x++){const i=(y*width+x)*4;for(let c=0;c<3;c++){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;data[i+c]=noise?seed&255:Math.round(100+60*Math.sin(x*.05)+50*Math.cos(y*.08));}data[i+3]=255;}return {width,height,data};}
const normal=image(500,500),quality=ai.inputQuality(normal);
assert.equal(quality.usable,true);
assert.equal(ai.inputQuality(image(50,50)).reason,'small');
assert.equal(ai.inputQuality(image(1000,100)).reason,'aspect');
const flat=image(100,100);flat.data.fill(255);assert.equal(ai.inputQuality(flat).reason,'flat');
assert.equal(ai.inputQuality(image(100,100,true)).reason,'noise');
assert.equal(ai.verdict(.999,{usable:true,degraded:true}),'uncertain');
assert.equal(ai.verdict(.99,{usable:true,degraded:false}),'signals');
assert.equal(ai.verdict(.01,{usable:true,degraded:false}),'no_signals');
assert.equal(ai.verdict(.5,{usable:true,degraded:false}),'uncertain');
assert.throws(()=>ai.verdict(NaN,quality));assert.throws(()=>ai.verdict(1.1,quality));
assert.equal(ai.preprocess(normal,ai.META).length,3*384*384);
assert.equal(ai.preprocessNative(normal,ai.META).length,3*384*384);
assert.equal(ai.preprocessFit(image(160,160),ai.META).length,3*384*384);
assert.equal(ai.calibrate(-1000,ai.META),0);assert.equal(ai.calibrate(1000,ai.META),1);
function chunk(tag,data){const header=Buffer.alloc(8);header.writeUInt32BE(data.length);header.write(tag,4);return Buffer.concat([header,data,Buffer.alloc(4)]);}
const sig=Buffer.from([137,80,78,71,13,10,26,10]),end=chunk('IEND',Buffer.alloc(0));
const tag=(key,value)=>Buffer.concat([sig,chunk('tEXt',Buffer.from(key+'\0'+value)),end]);
assert.equal(ai.sniffMetadata(tag('parameters','Steps: 30, Sampler: Euler, Seed: 42')).hit,true);
assert.equal(ai.sniffMetadata(tag('parameters','A physical camera exposure setting')).hit,false);
assert.equal(ai.sniffMetadata(tag('prompt','{"5":{"class_type":"KSampler"}}')).hit,true);
assert.equal(ai.sniffMetadata(tag('prompt','{"text":"A news photo about OpenAI"}')).hit,false);
assert.equal(ai.sniffMetadata(Buffer.concat([sig,end,Buffer.from('trainedAlgorithmicMedia parameters\0Steps: 30, Seed: 1')])).hit,false);
assert.equal(ai.sniffMetadata(Buffer.concat([Buffer.from([255,216,255,217]),Buffer.from('http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia')])).hit,false);
const broken=tag('parameters','Steps: 30, Seed: 1');broken.writeUInt32BE(0x7fffffff,8);assert.equal(ai.sniffMetadata(broken).hit,false);
console.log('Photo AI: preprocessing dimensions, degenerate/degraded abstention, score states and structural metadata passed');
