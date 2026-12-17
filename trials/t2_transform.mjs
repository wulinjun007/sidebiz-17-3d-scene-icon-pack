// T2 glTF-Transform 4.5.1：去重/焊接/量化/meshopt 压缩，对比体积与三角面
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, weld, quantize, prune, meshopt, inspect, flatten, join } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs'; import crypto from 'node:crypto';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const raw = JSON.parse(fs.readFileSync('t1_out.json', 'utf8'));
fs.mkdirSync('../models/q', { recursive: true }); fs.mkdirSync('../models/mo', { recursive: true });
function stats(doc) {
  let tris = 0, verts = 0, mats = new Set(), tex = doc.getRoot().listTextures().length;
  for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const idx = p.getIndices(); const pos = p.getAttribute('POSITION'); verts += pos.getCount();
    tris += (idx ? idx.getCount() : pos.getCount()) / 3; if (p.getMaterial()) mats.add(p.getMaterial().getName());
  }
  return { tris, verts, materials: [...mats].sort(), textures: tex };
}
const sha = b => crypto.createHash('sha256').update(b).digest('hex').slice(0, 16);
const out = { tool: '@gltf-transform 4.5.1 + meshoptimizer 1.3.0', at: new Date().toISOString(), assets: [] };
for (const a of raw.assets) {
  const src = '../models/raw/' + a.key + '.glb';
  const d0 = await io.read(src); const s0 = stats(d0);
  const t = performance.now();
  const dq = await io.read(src); await dq.transform(dedup(), weld(), prune(), quantize());
  const bq = await io.writeBinary(dq); fs.writeFileSync('../models/q/' + a.key + '.glb', bq);
  const dm = await io.read(src); await dm.transform(dedup(), weld(), prune(), quantize(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
  const bm = await io.writeBinary(dm); fs.writeFileSync('../models/mo/' + a.key + '.glb', bm);
  const ms = Math.round(performance.now() - t);
  const back = await io.readBinary(bm); const s2 = stats(back); const s1 = stats(await io.readBinary(bq));
  const dj = await io.read(src); const prim0 = dj.getRoot().listMeshes().reduce((n, m) => n + m.listPrimitives().length, 0); await dj.transform(dedup(), flatten(), join(), prune()); const prim1 = dj.getRoot().listMeshes().reduce((n, m) => n + m.listPrimitives().length, 0); const sj = stats(dj);
  const r = { key: a.key, drawCalls: prim0, drawCallsJoined: prim1, trisJoined: sj.tris, rawBytes: fs.statSync(src).size, qBytes: bq.byteLength, moBytes: bm.byteLength, tris: s0.tris, trisQ: s1.tris, trisMo: s2.tris, verts: s0.verts, vertsAfter: s2.verts, materials: s0.materials, textures: s0.textures, ms, shaQ: sha(bq), shaMo: sha(bm), blenderTrisMatch: s0.tris === a.tris };
  out.assets.push(r); console.log(JSON.stringify(r));
}
const sum = k => out.assets.reduce((s, a) => s + a[k], 0);
out.total = { raw: sum('rawBytes'), q: sum('qBytes'), mo: sum('moBytes'), tris: sum('tris') };
out.total.qPct = +(100 * (1 - out.total.q / out.total.raw)).toFixed(1); out.total.moPct = +(100 * (1 - out.total.mo / out.total.raw)).toFixed(1);
out.inspectSample = JSON.parse(JSON.stringify(inspect(await io.read('../models/raw/scene-cockpit.glb')).meshes.properties.slice(0, 3)));
fs.writeFileSync('t2_out.json', JSON.stringify(out, null, 1)); console.log(JSON.stringify(out.total));
