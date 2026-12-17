// T3 Khronos glTF-Validator 2.0.0-dev.3.10：原始/量化/meshopt 三版 + 2 个负对照
import validator from 'gltf-validator'; import fs from 'node:fs';
const keys = JSON.parse(fs.readFileSync('t1_out.json', 'utf8')).assets.map(a => a.key);
const out = { tool: 'gltf-validator ' + validator.version(), at: new Date().toISOString(), rows: [], negative: [] };
async function v(path, bytes) {
  const r = await validator.validateBytes(new Uint8Array(bytes ?? fs.readFileSync(path)), { maxIssues: 50 });
  return { errors: r.issues.numErrors, warnings: r.issues.numWarnings, infos: r.issues.numInfos, codes: [...new Set(r.issues.messages.filter(m => m.severity <= 1).map(m => m.code))], ext: r.info?.extensionsUsed ?? [] };
}
for (const k of keys) for (const ver of ['raw', 'q', 'mo']) { const r = await v('../models/' + ver + '/' + k + '.glb'); out.rows.push({ key: k, ver, ...r }); }
const b = fs.readFileSync('../models/raw/icon-spark.glb');
out.negative.push({ case: '截断 GLB（只留前 60%）', ...(await v(null, b.subarray(0, Math.floor(b.length * 0.6)))) });
const j = Buffer.from(b); const len = j.readUInt32LE(12); const js = JSON.parse(j.subarray(20, 20 + len).toString());
js.accessors[0].count += 999; let s = JSON.stringify(js); while (Buffer.byteLength(s) < len) s += ' ';
let neg2 = null; if (Buffer.byteLength(s) === len) { Buffer.from(s).copy(j, 20); neg2 = await v(null, j); }
out.negative.push({ case: '改写 accessor.count（+999，越界）', ...(neg2 ?? { skipped: 'json 长度变化' }) });
out.summary = { files: out.rows.length, errorFiles: out.rows.filter(r => r.errors).length, warnFiles: out.rows.filter(r => r.warnings).length };
fs.writeFileSync('t3_out.json', JSON.stringify(out, null, 1));
console.log(JSON.stringify(out.summary)); console.log(JSON.stringify(out.rows.filter(r => r.warnings || r.errors).slice(0, 6))); console.log(JSON.stringify(out.negative));
