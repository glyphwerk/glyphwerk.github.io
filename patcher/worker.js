// Reads the ROM and applies the patch, off the main thread. Nothing is uploaded.
const TABLE = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
const crc = d => { let c = -1; for (let i = 0; i < d.length; i++) c = TABLE[(c ^ d[i]) & 255] ^ (c >>> 8); return ((c ^ -1) >>> 0).toString(16).padStart(8, '0'); };
let rom = null;

// The first .gba file in a zip archive.
async function unzip(d) {
  const v = new DataView(d.buffer, d.byteOffset, d.byteLength);
  let end = d.length - 22;
  while (end >= 0 && v.getUint32(end, true) !== 0x06054b50) end--;
  if (end < 0) return null;
  let p = v.getUint32(end + 16, true);
  for (let n = v.getUint16(end + 10, true); n > 0 && v.getUint32(p, true) === 0x02014b50; n--) {
    const len = v.getUint16(p + 28, true), name = new TextDecoder().decode(d.subarray(p + 46, p + 46 + len));
    if (/\.gba$/i.test(name) && !/__MACOSX|(^|\/)\._/.test(name)) {
      const method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), local = v.getUint32(p + 42, true);
      const start = local + 30 + v.getUint16(local + 26, true) + v.getUint16(local + 28, true), data = d.subarray(start, start + size);
      if (method === 0) return data.slice();
      if (method !== 8) return null;
      return new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
    }
    p += 46 + len + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
  }
  return null;
}

function apply(src, patch) {
  let p = 4;
  const num = () => { let r = 0, s = 1; for (;;) { const x = patch[p++]; r += (x & 127) * s; if (x & 128) return r; s *= 128; r += s; } };
  const signed = () => { const n = num(), half = Math.floor(n / 2); return n % 2 ? -half : half; };
  // A cut off download would read past its end.
  if (crc(patch.subarray(0, -4)) !== new DataView(patch.buffer).getUint32(patch.length - 4, true).toString(16).padStart(8, '0')) throw Error('patch');
  if (num() !== src.length) throw Error('size');
  const out = new Uint8Array(num()), note = num();
  p += note;
  let o = 0, s = 0, t = 0;
  const end = patch.length - 12;
  while (p < end) {
    const n = num(), len = Math.floor(n / 4) + 1;
    switch (n % 4) {
      case 0: out.set(src.subarray(o, o + len), o); o += len; break;
      case 1: out.set(patch.subarray(p, p + len), o); p += len; o += len; break;
      case 2: s += signed(); out.set(src.subarray(s, s + len), o); s += len; o += len; break;
      default: t += signed(); for (let i = 0; i < len; i++) out[o++] = out[t++];
    }
  }
  return out;
}

onmessage = async ({ data: m }) => {
  try {
    if (m.file) {
      rom = null;
      let d = new Uint8Array(await m.file.arrayBuffer());
      const sig = [...d.subarray(0, 4)].map(x => x.toString(16).padStart(2, '0')).join('');
      if (sig === '377abcaf' || sig === '52617221') return postMessage({ id: m.id, problem: 'packed' });
      if (sig === '504b0304') { d = await unzip(d); if (!d) return postMessage({ id: m.id, problem: 'nozip' }); }
      const gba = d.length > 0xc0 && d[0xb2] === 0x96;
      rom = d;
      postMessage({ id: m.id, crc: crc(d), code: gba ? String.fromCharCode(...d.subarray(0xac, 0xb0)) : '', rev: gba ? d[0xbc] : 0 });
    } else {
      const out = apply(rom, new Uint8Array(m.patch));
      if (crc(out) !== m.target) return postMessage({ id: m.id, problem: 'broken' });
      postMessage({ id: m.id, rom: out.buffer }, [out.buffer]);
    }
  } catch {
    postMessage({ id: m.id, problem: m.file ? 'nogba' : 'broken' });
  }
};
