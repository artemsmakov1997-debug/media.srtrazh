/* Adapted numerical and metadata helpers from Sieve (MIT), commit e7ed6842c597c180e6512e4cd1941b5fb978da95.
 * Copyright 2026 Sriram Kiron. See third_party/SIEVE-LICENSE.txt and PHOTO-AI-NOTICE.txt.
 * No extension APIs, telemetry, reporting or remote image fetching are included. */
((root)=>{'use strict';
const META=Object.freeze({version:'sieve-0.14.0-w5810',input_size:384,resize_shorter_side:440,norm_mean:[.485,.456,.406],norm_std:[.229,.224,.225],calibration:{temperature:1,bias:.2}});
function resamplePIL(src, dw, dh) {
  const pass = (data, sw, sh, dsize, horizontal) => {
    const srcSize = horizontal ? sw : sh;
    const scale = srcSize / dsize;
    const filterscale = Math.max(scale, 1.0);
    const support = filterscale; // triangle support = 1.0 * filterscale
    const ow = horizontal ? dsize : sw;
    const oh = horizontal ? sh : dsize;
    const out = new Float32Array(ow * oh * 4);
    const bounds = [];
    for (let i = 0; i < dsize; i++) {
      const center = (i + 0.5) * scale;
      const lo = Math.max(0, Math.floor(center - support));
      const hi = Math.min(srcSize, Math.ceil(center + support));
      const w = new Float32Array(hi - lo);
      let sum = 0;
      for (let k = lo; k < hi; k++) {
        const t = Math.abs((k + 0.5 - center) / filterscale);
        const v = t < 1 ? 1 - t : 0;
        w[k - lo] = v;
        sum += v;
      }
      if (sum > 0) for (let k = 0; k < w.length; k++) w[k] /= sum;
      bounds.push([lo, w]);
    }
    for (let y = 0; y < oh; y++) {
      for (let x = 0; x < ow; x++) {
        const [lo, w] = bounds[horizontal ? x : y];
        let r = 0, g = 0, b = 0;
        for (let k = 0; k < w.length; k++) {
          const j = horizontal ? (y * sw + lo + k) * 4 : ((lo + k) * sw + x) * 4;
          r += data[j] * w[k];
          g += data[j + 1] * w[k];
          b += data[j + 2] * w[k];
        }
        const o = (y * ow + x) * 4;
        out[o] = r; out[o + 1] = g; out[o + 2] = b; out[o + 3] = 255;
      }
    }
    return out;
  };
  let d = pass(src.data, src.width, src.height, dw, true);
  d = pass(d, dw, src.height, dh, false);
  const clamped = new Uint8ClampedArray(dw * dh * 4);
  for (let i = 0; i < d.length; i++) clamped[i] = Math.round(d[i]);
  return { data: clamped, width: dw, height: dh };
}

function cropRGBA(src, x0, y0, C) {
  const out = new Uint8ClampedArray(C * C * 4);
  for (let y = 0; y < C; y++) {
    const s = ((y0 + y) * src.width + x0) * 4;
    out.set(src.data.subarray(s, s + C * 4), y * C * 4);
  }
  return out;
}

function imageDataToTensor(data, C, meta) {
  const [mr, mg, mb] = meta.norm_mean;
  const [sr, sg, sb] = meta.norm_std;
  const n = C * C;
  const out = new Float32Array(3 * n);
  for (let i = 0; i < n; i++) {
    const j = i * 4;
    out[i] = (data[j] / 255 - mr) / sr;
    out[n + i] = (data[j + 1] / 255 - mg) / sg;
    out[2 * n + i] = (data[j + 2] / 255 - mb) / sb;
  }
  return out;
}

function preprocess(img, meta) {
  const S = meta.resize_shorter_side, C = meta.input_size;
  const scale = S / Math.min(img.width, img.height);
  const rw = Math.max(C, Math.round(img.width * scale));
  const rh = Math.max(C, Math.round(img.height * scale));
  const resized = resamplePIL(img, rw, rh);
  const data = cropRGBA(resized, Math.floor((rw - C) / 2), Math.floor((rh - C) / 2), C);
  return imageDataToTensor(data, C, meta);
}

function preprocessFit(img, meta) {
  const C = meta.input_size;
  const scale = C / Math.min(img.width, img.height);
  const rw = Math.max(C, Math.round(img.width * scale));
  const rh = Math.max(C, Math.round(img.height * scale));
  const resized = resamplePIL(img, rw, rh);
  const data = cropRGBA(resized, Math.floor((rw - C) / 2), Math.floor((rh - C) / 2), C);
  return imageDataToTensor(data, C, meta);
}

function preprocessNative(img, meta) {
  const C = meta.input_size;
  const data = cropRGBA(img, Math.floor((img.width - C) / 2), Math.floor((img.height - C) / 2), C);
  return imageDataToTensor(data, C, meta);
}

function degradationStats(img) {
  const { data, width, height } = img;
  if (width < 24 || height < 24) return { block: 1, d12: 1 };
  const L = (i) => 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
  const sy = Math.max(1, Math.floor(height / 192));
  let dxAll = 0, dxN = 0, dxB = 0, dxBN = 0, dyAll = 0, dyN = 0, dyB = 0, dyBN = 0, d2All = 0;
  for (let y = 1; y < height - 1; y += sy) {
    const row = y * width * 4, dn = (y + 1) * width * 4;
    let prev = L(row);
    for (let x = 1; x < width - 1; x++) {
      const i = row + x * 4;
      const c = L(i), r = L(i + 4), d = L(dn + x * 4);
      const dx = Math.abs(r - c), dy = Math.abs(d - c);
      dxAll += dx; dxN++; dyAll += dy; dyN++;
      d2All += Math.abs(r - prev);
      if (x % 8 === 7) { dxB += dx; dxBN++; }
      if (y % 8 === 7) { dyB += dy; dyBN++; }
      prev = c;
    }
  }
  const bx = dxBN ? (dxB / dxBN) / (dxAll / dxN + 1e-6) : 1;
  const by = dyBN ? (dyB / dyBN) / (dyAll / dyN + 1e-6) : 1;
  return { block: (bx + by) / 2, d12: (dxAll / dxN) / (d2All / dxN + 1e-6) };
}

function degenerateReason(img) {
  const { data, width, height } = img;
  const sy = Math.max(1, height >> 7); // sample ~128 rows
  let n = 0, sum = 0, sum2 = 0;
  let m = 0, sa = 0, sb = 0, sab = 0, sa2 = 0, sb2 = 0;
  for (let y = 0; y < height; y += sy) {
    const row = y * width * 4;
    let prev = -1;
    for (let x = 0; x < width; x++) {
      const i = row + x * 4;
      const l = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
      n++; sum += l; sum2 += l * l;
      if (prev >= 0) { m++; sa += prev; sb += l; sab += prev * l; sa2 += prev * prev; sb2 += l * l; }
      prev = l;
    }
  }
  const varL = sum2 / n - (sum / n) ** 2;
  if (varL < 4) return "flat"; // luma std < 2 of 255
  const cov = sab / m - (sa / m) * (sb / m);
  const denom = Math.sqrt(Math.max((sa2 / m - (sa / m) ** 2) * (sb2 / m - (sb / m) ** 2), 1e-9));
  if (cov / denom < 0.15) return "noise";
  return null;
}

function calibrate(logit, meta) {
  const c = meta.calibration || { temperature: 1.0, bias: 0.0 };
  const z = logit / (c.temperature || 1.0) + (c.bias || 0.0);
  return 1 / (1 + Math.exp(-z));
}

function ascii(s) {
  const out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i) & 0xff;
  return out;
}

// C2PA digitalSourceType URIs — only ever appear inside content-credential
// manifests (JPEG APP11 JUMBF / PNG caBX).
const C2PA_MARKERS = [
  { pat: ascii("http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"), reason: "c2pa:trainedAlgorithmicMedia" },
  { pat: ascii("compositeWithTrainedAlgorithmicMedia"), reason: "c2pa:compositeWithTrainedAlgorithmicMedia" },
];

function indexOfBytes(hay, pat) {
  const n = hay.length - pat.length;
  const first = pat[0];
  outer: for (let i = 0; i <= n; i++) {
    if (hay[i] !== first) continue;
    for (let j = 1; j < pat.length; j++) {
      if (hay[i + j] !== pat[j]) continue outer;
    }
    return i;
  }
  return -1;
}

function sniffC2PA(data) {
  for (const { pat, reason } of C2PA_MARKERS) {
    if (indexOfBytes(data, pat) !== -1) return { hit: true, reason };
  }
  return null;
}

const PNG_SIG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

// Walk PNG chunks up to `cap`. Chunk keywords are case-sensitive per spec and
// match the generators exactly: Stable Diffusion WebUI writes "parameters",
// ComfyUI embeds its node graph as JSON under "prompt"/"workflow".
function sniffPNG(b, cap) {
  let o = PNG_SIG.length;
  while (o + 12 <= cap) {
    const len = ((b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]) >>> 0;
    const type = String.fromCharCode(b[o + 4], b[o + 5], b[o + 6], b[o + 7]);
    if (type === "IEND") break; // trailing bytes after IEND are not metadata
    if (len > cap - o - 12) break;
    const data = b.subarray(o + 8, o + 8 + len);
    if (type === "tEXt" || type === "iTXt") {
      const nul = data.indexOf(0);
      if (nul > 0) {
        const kw = String.fromCharCode(...data.subarray(0, Math.min(nul, 80)));
        if (kw === "parameters" && /Steps:\s*\d+/.test(new TextDecoder().decode(data)) && /(?:Sampler|Seed):/.test(new TextDecoder().decode(data))) return { hit: true, reason: "png:sd-parameters" };
        if (kw === "prompt" || kw === "workflow") {
          // tEXt payload must look like ComfyUI's JSON graph; iTXt carries
          // compression/language headers; a recognizable graph is still required.
          const json = data[nul + 1] === 0x7b && data[nul + 2] === 0x22; // {"
          if ((type === "iTXt" || json) && /"(?:class_type|type)"\s*:\s*"(?:KSampler(?:Advanced)?|SamplerCustom|CheckpointLoaderSimple|CLIPTextEncode)"/.test(new TextDecoder().decode(data))) return { hit: true, reason: `png:comfyui-${kw}` };
        }
        // IPTC digitalSourceType also ships as plain XMP without a full
        // C2PA manifest.
        if (type === "iTXt" && kw === "XML:com.adobe.xmp") {
          const c2pa = sniffC2PA(data);
          if (c2pa) return c2pa;
        }
      }
    }
    if (type === "caBX") {
      const c2pa = sniffC2PA(data);
      if (c2pa) return c2pa;
    }
    o += 12 + len;
  }
  return { hit: false };
}

// Walk JPEG segments up to the scan data; C2PA lives in APP11 (0xFFEB) JUMBF
// payloads. A manifest spanning several APP11 segments can split a marker
// across a boundary — an acceptable miss, the model still runs.
function sniffJPEG(b, cap) {
  let o = 2;
  while (o + 4 <= cap) {
    if (b[o] !== 0xff) break; // desynced — stop rather than scan pixel data
    const marker = b[o + 1];
    if (marker === 0xff) { o++; continue; } // fill byte
    if (marker === 0xd9 || marker === 0xda) break; // EOI / start of scan
    if (marker >= 0xd0 && marker <= 0xd8) { o += 2; continue; } // standalone
    const len = (b[o + 2] << 8) | b[o + 3];
    if (len < 2 || o + 2 + len > cap) break;
    // APP11 carries JUMBF/C2PA manifests; APP1 carries XMP, where the IPTC
    // digitalSourceType URI ships without a full manifest.
    if (marker === 0xeb || marker === 0xe1) {
      const c2pa = sniffC2PA(b.subarray(o + 4, Math.min(o + 2 + len, cap)));
      if (c2pa) return c2pa;
    }
    o += 2 + len;
  }
  return { hit: false };
}

/**
 * @param {Uint8Array} bytes raw image file bytes
 * @returns {{hit: boolean, reason?: string}}
 */
function sniffMetadata(bytes) {
  // Cap the scan: metadata lives in the head of the file. 512KB covers even
  // bloated XMP/C2PA blocks while keeping worst-case cost trivial.
  const cap = Math.min(bytes.length, 524288);
  if (bytes.length >= 16 && PNG_SIG.every((v, i) => bytes[i] === v)) {
    return sniffPNG(bytes, cap);
  }
  if (bytes.length >= 4 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) {
    return sniffJPEG(bytes, cap);
  }
  // Other containers (WebP/AVIF/GIF): no structural parser — no metadata
  // declaration. Pixel inference remains separate and can abstain on poor input.
  return { hit: false };
}

function inputQuality(image){
 if(Math.min(image.width,image.height)<96)return {usable:false,reason:'small'};
 if(Math.max(image.width,image.height)/Math.min(image.width,image.height)>4)return {usable:false,reason:'aspect'};
 const reason=degenerateReason(image);if(reason)return {usable:false,reason};
 const stats=degradationStats(image);
 return {usable:true,degraded:stats.block>=1.8||stats.d12<.528,...stats};
}
function verdict(score,quality){
 if(!Number.isFinite(score)||score<0||score>1)throw Error('Некорректный результат модели.');
 if(!quality.usable)return 'not_analysed';
 if(quality.degraded)return 'uncertain';
 return score>=.85?'signals':score<=.15?'no_signals':'uncertain';
}
const api={META,resamplePIL,cropRGBA,preprocess,preprocessFit,preprocessNative,calibrate,inputQuality,verdict,sniffMetadata};
root.PhotoAI=Object.freeze(api);if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(globalThis);
