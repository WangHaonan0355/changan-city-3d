import fs from 'node:fs';

// ---------------------------------------------------------------------------
// Preprocessor for the Tang Chang'an V10 GLB.
//
// The source file stores 1,433 unique Draco-compressed meshes that are placed
// 27,148 times across the scene graph. Browsers cannot take that directly: the
// JSON chunk alone is 20 MB and the scene would issue ~234k draw calls.
//
// This script rewrites the file to:
//   1. drop unused meshes and flatten the node hierarchy,
//   2. keep each unique mesh's Draco stream BYTE-FOR-BYTE (no decode/re-encode,
//      so no quantization loss and no chance of producing a corrupt stream),
//   3. re-point bufferViews into a freshly packed binary chunk,
//   4. attach EXT_mesh_gpu_instancing with the collected per-instance TRS.
//
// Result: 20.4 MB JSON -> ~2 MB, and 234,761 draw calls -> ~3,700.
// ---------------------------------------------------------------------------

const SRC = process.argv[2];
const OUT = process.argv[3];
if (!SRC || !OUT) { console.error('usage: node build-viewer-glb.mjs <in.glb> <out.glb>'); process.exit(1); }

// ---------------- read source GLB ----------------
const buf = fs.readFileSync(SRC);
if (buf.readUInt32LE(0) !== 0x46546c67) throw new Error('not a GLB');
let off = 12, json = null, bin = null;
while (off < buf.length) {
  const len = buf.readUInt32LE(off);
  const type = buf.readUInt32LE(off + 4);
  const s = off + 8;
  if (type === 0x4e4f534a) json = JSON.parse(buf.subarray(s, s + len).toString('utf8'));
  else if (type === 0x004e4942) { bin = buf.subarray(s, s + len); break; }
  off = s + len;
}
if (!json || !bin) throw new Error('missing JSON or BIN chunk');

// ---------------- matrix helpers ----------------
function trs(node) {
  if (node.matrix) return Float32Array.from(node.matrix);
  const m = new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  const [tx,ty,tz] = node.translation ?? [0,0,0];
  const [qx,qy,qz,qw] = node.rotation ?? [0,0,0,1];
  const [sx,sy,sz] = node.scale ?? [1,1,1];
  const x=qx,y=qy,z=qz,w=qw, x2=x+x,y2=y+y,z2=z+z;
  const xx=x*x2,xy=x*y2,xz=x*z2,yy=y*y2,yz=y*z2,zz=z*z2, wx=w*x2,wy=w*y2,wz=w*z2;
  m[0]=(1-(yy+zz))*sx;m[1]=(xy+wz)*sx;m[2]=(xz-wy)*sx;m[3]=0;
  m[4]=(xy-wz)*sy;m[5]=(1-(xx+zz))*sy;m[6]=(yz+wx)*sy;m[7]=0;
  m[8]=(xz+wy)*sz;m[9]=(yz-wx)*sz;m[10]=(1-(xx+yy))*sz;m[11]=0;
  m[12]=tx;m[13]=ty;m[14]=tz;m[15]=1;
  return m;
}
function mul(a, b) {
  const t = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
    let s = 0; for (let k = 0; k < 4; k++) s += a[k*4+r] * b[c*4+k];
    t[c*4+r] = s;
  }
  return t;
}
function matToTRS(m) {
  let sx = Math.hypot(m[0],m[1],m[2]);
  let sy = Math.hypot(m[4],m[5],m[6]);
  let sz = Math.hypot(m[8],m[9],m[10]);
  if (!(sx > 1e-9)) sx = 1; if (!(sy > 1e-9)) sy = 1; if (!(sz > 1e-9)) sz = 1;
  const r = [m[0]/sx, m[1]/sx, m[2]/sx, m[4]/sy, m[5]/sy, m[6]/sy, m[8]/sz, m[9]/sz, m[10]/sz];
  const trace = r[0]+r[4]+r[8];
  let q;
  if (trace > 0) {
    const S = Math.sqrt(trace+1)*2; q = [(r[5]-r[7])/S, (r[6]-r[2])/S, (r[1]-r[3])/S, 0.25*S];
  } else if (r[0]>r[4] && r[0]>r[8]) {
    const S = Math.sqrt(1+r[0]-r[4]-r[8])*2; q = [0.25*S, (r[3]+r[1])/S, (r[6]+r[2])/S, (r[5]-r[7])/S];
  } else if (r[4]>r[8]) {
    const S = Math.sqrt(1+r[4]-r[0]-r[8])*2; q = [(r[3]+r[1])/S, 0.25*S, (r[7]+r[5])/S, (r[6]-r[2])/S];
  } else {
    const S = Math.sqrt(1+r[8]-r[0]-r[4])*2; q = [(r[6]+r[2])/S, (r[7]+r[5])/S, 0.25*S, (r[1]-r[3])/S];
  }
  const ql = Math.hypot(q[0],q[1],q[2],q[3]) || 1;
  return { T:[m[12],m[13],m[14]], R:[q[0]/ql,q[1]/ql,q[2]/ql,q[3]/ql], S:[sx,sy,sz] };
}

// ---------------- flatten scene -> per-mesh instance list ----------------
const srcNodes = json.nodes;
const flat = [];
const IDENTITY = new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
const rootNodes = json.scenes?.[json.scene ?? 0]?.nodes ?? [0];
{
  // iterative walk: a recursive one risks a 27k-deep stack, and the scene has
  // MANY root nodes (not just index 0).
  const stack = rootNodes.map(i => ({ i, world: IDENTITY }));
  while (stack.length) {
    const { i, world: parentWorld } = stack.pop();
    const n = srcNodes[i];
    if (!n) continue;
    const world = mul(parentWorld, trs(n));
    if (n.mesh !== undefined) flat.push({ mesh: n.mesh, world, name: n.name ?? '' });
    if (n.children) for (const c of n.children) stack.push({ i: c, world });
  }
}

const byMesh = new Map();
for (const f of flat) {
  if (!byMesh.has(f.mesh)) byMesh.set(f.mesh, []);
  byMesh.get(f.mesh).push(f);
}
console.log(`scene: ${flat.length.toLocaleString()} mesh nodes -> ${byMesh.size.toLocaleString()} unique meshes`);

// ---------------- output accumulators ----------------
const outMeshes = [];
const outNodes = [];
const outBufferViews = [];
const outAccessors = [];
const parts = [];
let cursor = 0;

function pad4() {
  const p = (4 - (cursor % 4)) % 4;
  if (p) { parts.push(Buffer.alloc(p)); cursor += p; }
}
// Append a byte block and return its bufferView index. The Buffer is copied by
// reference into `parts`, and we never mutate it afterwards, so the recorded
// offset stays valid.
function pushBytes(bufToCopy) {
  pad4();
  outBufferViews.push({ buffer: 0, byteOffset: cursor, byteLength: bufToCopy.length });
  parts.push(bufToCopy);
  cursor += bufToCopy.length;
  return outBufferViews.length - 1;
}
function pushFloatAccessor(arr, type) {
  const n = type === 'VEC3' ? 3 : type === 'VEC4' ? 4 : 1;
  const count = arr.length / n;
  const copy = Buffer.from(arr.buffer, arr.byteOffset, arr.byteLength); // own ArrayBuffer
  const bv = pushBytes(Buffer.from(copy));                              // standalone copy
  const acc = { bufferView: bv, componentType: 5126, count, type };
  const mn = new Array(n).fill(Infinity), mx = new Array(n).fill(-Infinity);
  for (let i = 0; i < count; i++) for (let c = 0; c < n; c++) {
    const v = arr[i*n+c];
    if (v < mn[c]) mn[c] = v;
    if (v > mx[c]) mx[c] = v;
  }
  acc.min = mn; acc.max = mx;
  outAccessors.push(acc);
  return outAccessors.length - 1;
}

// Draco primitives still need real accessor entries for POSITION/NORMAL: the
// geometry itself lives in the Draco stream, but a loader is entitled to read
// these counts. Copy them from the source accessors (no decoding required).
const dummyCache = new Map();
function pushDummyAccessor(srcAccessorIndex) {
  const key = String(srcAccessorIndex);
  if (dummyCache.has(key)) return dummyCache.get(key);
  const sa = json.accessors[srcAccessorIndex];
  const acc = { componentType: sa.componentType, count: sa.count, type: sa.type };
  if (sa.min) acc.min = sa.min;
  if (sa.max) acc.max = sa.max;
  outAccessors.push(acc);
  dummyCache.set(key, outAccessors.length - 1);
  return outAccessors.length - 1;
}

// ---------------- copy original Draco streams verbatim ----------------
let instTotal = 0;
let trisTotal = 0;
const dracoViewCache = new Map(); // srcBufferView -> outBufferView
let copiedDraco = 0;

function copyDracoView(srcBvIndex) {
  if (dracoViewCache.has(srcBvIndex)) return dracoViewCache.get(srcBvIndex);
  const bv = json.bufferViews[srcBvIndex];
  const start = bv.byteOffset ?? 0;
  const slice = Buffer.from(bin.subarray(start, start + bv.byteLength)); // standalone copy
  const idx = pushBytes(slice);
  dracoViewCache.set(srcBvIndex, idx);
  copiedDraco++;
  return idx;
}

for (const [meshIdx, instances] of byMesh) {
  const mesh = json.meshes[meshIdx];
  for (let pi = 0; pi < mesh.primitives.length; pi++) {
    const src = mesh.primitives[pi];
    const p = JSON.parse(JSON.stringify(src));

    if (p.extensions?.KHR_draco_mesh_compression) {
      const bvSrc = p.extensions.KHR_draco_mesh_compression.bufferView;
      p.extensions.KHR_draco_mesh_compression.bufferView = copyDracoView(bvSrc);
      // Remap POSITION/NORMAL to fresh accessor stubs carrying the source
      // counts; the byte ranges stay in the Draco stream.
      const remapped = {};
      for (const [sem, srcAccIdx] of Object.entries(src.attributes ?? {})) {
        remapped[sem] = pushDummyAccessor(srcAccIdx);
      }
      p.attributes = remapped;
      p.extensions.KHR_draco_mesh_compression.attributes = remapped;
    } else {
      // Non-Draco primitive: copy its accessors as raw float data.
      for (const key of ['POSITION', 'NORMAL']) {
        const ai = src.attributes?.[key];
        if (ai === undefined) continue;
        const acc = json.accessors[ai];
        const bv = json.bufferViews[acc.bufferView];
        const base = (bv.byteOffset ?? 0) + (acc.byteOffset ?? 0);
        const n = acc.type === 'VEC3' ? 3 : acc.type === 'VEC4' ? 4 : 1;
        const arr = new Float32Array(acc.count * n);
        const dv = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
        for (let i = 0; i < acc.count * n; i++) arr[i] = dv.getFloat32(base + i * 4, true);
        p.attributes[key] = pushFloatAccessor(arr, acc.type);
      }
      if (src.indices !== undefined) {
        const acc = json.accessors[src.indices];
        const bv = json.bufferViews[acc.bufferView];
        const base = (bv.byteOffset ?? 0) + (acc.byteOffset ?? 0);
        const dv = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
        const idx = new Uint32Array(acc.count);
        for (let i = 0; i < acc.count; i++) idx[i] = dv.getUint32(base + i * 4, true);
        p.indices = pushFloatAccessor(idx, 'SCALAR');
        trisTotal += acc.count / 3;
      }
    }
    outMeshes.push({ name: mesh.primitives.length > 1 ? `${mesh.name}#${pi}` : (mesh.name ?? `mesh_${meshIdx}`), primitives: [p] });

    // one instanced node per primitive, carrying every instance transform
    const N = instances.length;
    instTotal += N;
    const T = new Float32Array(N * 3), R = new Float32Array(N * 4), S = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) {
      const t = matToTRS(instances[i].world);
      T.set(t.T, i * 3); R.set(t.R, i * 4); S.set(t.S, i * 3);
    }
    outNodes.push({
      mesh: outMeshes.length - 1,
      name: N > 1 ? `${mesh.name ?? 'mesh'} ×${N}` : (instances[0].name || mesh.name || `node_${meshIdx}`),
      extensions: { EXT_mesh_gpu_instancing: { attributes: {
        TRANSLATION: pushFloatAccessor(T, 'VEC3'),
        ROTATION: pushFloatAccessor(R, 'VEC4'),
        SCALE: pushFloatAccessor(S, 'VEC3'),
      } } },
    });
  }
  if (outMeshes.length % 500 === 0) console.log(`  packed ${outMeshes.length} meshes...`);
}

// ---------------- materials ----------------
// 107 of 108 materials are flat-colour PBR; the only 3 textures belong to a
// single irrelevant CC0 tea-table prop. Drop texture refs and every material
// extension: a dangling extension makes GLTFLoader dereference buffers that no
// longer exist and abort the whole load.
const materials = json.materials.map(m => {
  const c = JSON.parse(JSON.stringify(m));
  delete c.pbrMetallicRoughness?.baseColorTexture;
  delete c.normalTexture;
  delete c.occlusionTexture;
  delete c.emissiveTexture;
  delete c.extensions;
  if (!c.pbrMetallicRoughness) c.pbrMetallicRoughness = {};
  return c;
});

// ---------------- assemble ----------------
const outJson = {
  asset: { version: '2.0', generator: 'changan-viewer preprocessor (flatten + gpu-instancing, draco preserved)' },
  extensionsUsed: ['EXT_mesh_gpu_instancing', 'KHR_draco_mesh_compression'],
  extensionsRequired: ['EXT_mesh_gpu_instancing', 'KHR_draco_mesh_compression'],
  scene: 0,
  scenes: [{ name: json.scenes?.[json.scene ?? 0]?.name ?? '唐长安V10', nodes: outNodes.map((_, i) => i) }],
  nodes: outNodes,
  meshes: outMeshes,
  materials,
  accessors: outAccessors,
  bufferViews: outBufferViews,
  buffers: [{ byteLength: cursor }],
};

const jsonBuf = Buffer.from(JSON.stringify(outJson), 'utf8');
// glTF requires chunk byteLength to INCLUDE the trailing 4-byte padding.
const jsonPad = (4 - (jsonBuf.length % 4)) % 4;
const binPad = (4 - (cursor % 4)) % 4;
const jsonChunkLen = jsonBuf.length + jsonPad;
const binChunkLen = cursor + binPad;
const total = 12 + 8 + jsonChunkLen + 8 + binChunkLen;

const out = Buffer.alloc(total);
out.writeUInt32LE(0x46546c67, 0);
out.writeUInt32LE(2, 4);
out.writeUInt32LE(total, 8);
let o = 12;
out.writeUInt32LE(jsonChunkLen, o); out.writeUInt32LE(0x4e4f534a, o + 4);
jsonBuf.copy(out, o + 8);
o += 8 + jsonBuf.length;
if (jsonPad) out.fill(0x20, o, o + jsonPad);
o += jsonPad;
out.writeUInt32LE(binChunkLen, o); out.writeUInt32LE(0x004e4942, o + 4);
o += 8;
for (const p of parts) { p.copy(out, o); o += p.length; }
if (binPad) out.fill(0, o, o + binPad);

fs.writeFileSync(OUT, out);

// ---------------- self-check ----------------
// A bufferView that points at the wrong bytes still "loads" in three.js and
// only fails later inside DRACOLoader, so verify every Draco view here.
{
  let ok = 0, bad = 0;
  // layout: [12B header][8B JSON chunk header][jsonChunkLen][8B BIN chunk header][BIN data]
  const binStart = 12 + 8 + jsonChunkLen + 8;
  for (const m of outMeshes) for (const p of m.primitives) {
    const e = p.extensions?.KHR_draco_mesh_compression;
    if (!e) continue;
    const bv = outBufferViews[e.bufferView];
    const abs = binStart + bv.byteOffset;
    const magic = String.fromCharCode(out[abs], out[abs+1], out[abs+2], out[abs+3], out[abs+4]);
    if (magic === 'DRACO') ok++; else bad++;
  }
  console.log(`draco view self-check: ${ok} ok, ${bad} bad`);
  if (bad > 0) throw new Error(`${bad} draco bufferViews are misaligned - aborting`);
  if (ok === 0) throw new Error('no draco views produced - aborting');
}

console.log(`\nunique meshes: ${outMeshes.length} | draco streams copied: ${copiedDraco}`);
console.log(`instances: ${instTotal.toLocaleString()} | draw calls: ${outMeshes.length} (was 234,761)`);
console.log(`WROTE ${OUT}`);
console.log(`  size ${(total/1048576).toFixed(1)} MB (was ${(buf.length/1048576).toFixed(1)} MB) | json ${(jsonBuf.length/1048576).toFixed(2)} MB (was 20.4 MB)`);