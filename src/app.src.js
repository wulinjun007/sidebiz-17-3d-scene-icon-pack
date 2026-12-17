// 方向 17 · 3D 资产预览台（源码；esbuild 打包为 ../app.js）
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const PACK = window.PACK, GLB = (window.GLB = window.GLB || {});
const VER = { raw: { name: '源文件版', file: 'models-raw.js', note: '未压缩，Blender 可直接再编辑，保留分件' }, q: { name: 'Web 量化版', file: 'models-q.js', note: 'KHR_mesh_quantization，网页直接加载，Blender 也能导入' }, mo: { name: '高压缩版', file: 'models-mo.js', note: 'EXT_meshopt_compression，需要 meshopt 解码器；本机 Blender 5.3 轮子无法导入' } };
const THEMES = {
  plaster: { name: '石膏', mat_base: '#dcd9d1', mat_dark: '#1d1d1f', mat_accent: '#a8dc1e', bg: '#ebe9e3', em: 0 },
  charcoal: { name: '炭黑', mat_base: '#4a4b4f', mat_dark: '#141416', mat_accent: '#c6f03a', bg: '#2a2b2e', em: 0 },
  paper: { name: '灰阶线稿', mat_base: '#f4f2ec', mat_dark: '#8b8984', mat_accent: '#cfccc4', bg: '#fbfaf7', em: 0 },
  night: { name: '座舱夜间', mat_base: '#262b31', mat_dark: '#0c0e11', mat_accent: '#8ff04c', bg: '#101317', em: 1.4 },
};
const LIGHTS = {
  soft: { name: '工作室柔光', env: 1.0, hemi: 0.5, key: [2.2, [3, 6, 4]], rim: [0.3, [-4, 3, -5]], shadow: 0.22 },
  top: { name: '顶光', env: 0.5, hemi: 0.25, key: [3.2, [0.2, 8, 0.4]], rim: [0, [0, 1, 0]], shadow: 0.35 },
  rim: { name: '轮廓逆光', env: 0.25, hemi: 0.15, key: [0.6, [4, 3, 5]], rim: [4.0, [-3, 4, -6]], shadow: 0.12 },
  dark: { name: '低照度', env: 0.08, hemi: 0.06, key: [0.35, [2, 5, 3]], rim: [0.8, [-3, 3, -4]], shadow: 0.08 },
};
const S = { key: PACK.assets[0].key, ver: 'q', theme: 'plaster', light: 'soft', spin: true, wire: false };
let renderer, scene, camera, controls, root = null, hemi, key, rim, ground, pmrem, envTex, hovered = null, ready, info = {};
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
const b64 = s => { const bin = atob(s), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };
const fmtKB = n => (n / 1024).toFixed(1) + ' KB';
function loadScript(src) { return new Promise((res, rej) => { const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = () => rej(new Error(src)); document.head.appendChild(s); }); }
async function bytesOf(k, v) { if (!GLB[v]) await loadScript(VER[v].file); return b64(GLB[v][k]); }
function meta(k) { return PACK.assets.find(a => a.key === k); }

function init() {
  const cv = $('#cv'); if (!cv) return false;
  try { renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true }); }
  catch (e) { $('#pvMsg').textContent = '这个浏览器没有开启 WebGL，预览台无法渲染；仍可下载 GLB。'; return false; }
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
  scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(35, 4 / 3, 0.05, 100);
  pmrem = new THREE.PMREMGenerator(renderer); envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture; scene.environment = envTex;
  hemi = new THREE.HemisphereLight(0xffffff, 0x8a877f, 0.5); scene.add(hemi);
  key = new THREE.DirectionalLight(0xffffff, 2); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 6; key.shadow.bias = -0.0004; scene.add(key);
  const sc = key.shadow.camera; sc.left = sc.bottom = -4; sc.right = sc.top = 4; sc.near = 0.5; sc.far = 30;
  rim = new THREE.DirectionalLight(0xf4ffe0, 0.3); scene.add(rim);
  ground = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.22 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; ground.name = '__ground'; scene.add(ground);
  controls = new OrbitControls(camera, cv); controls.enableDamping = true; controls.autoRotate = true; controls.autoRotateSpeed = 1.2; controls.minDistance = 0.8; controls.maxDistance = 14;
  cv.addEventListener('pointermove', onHover); cv.addEventListener('pointerleave', () => setHover(null));
  cv.addEventListener('keydown', e => { const m = { ArrowLeft: [0.12, 0], ArrowRight: [-0.12, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key]; if (!m) return; e.preventDefault(); rotateBy(m[0], m[1]); });
  new ResizeObserver(resize).observe(cv.parentElement); resize();
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
  return true;
}
function rotateBy(az, pol) { const off = camera.position.clone().sub(controls.target), sp = new THREE.Spherical().setFromVector3(off); sp.theta += az; sp.phi = Math.min(Math.PI - 0.1, Math.max(0.1, sp.phi - pol)); camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(sp)); }
function resize() { const w = renderer.domElement.parentElement.clientWidth, h = Math.round(w * 0.72); renderer.setSize(w, h, false); renderer.domElement.style.width = '100%'; renderer.domElement.style.height = 'auto'; camera.aspect = w / h; camera.updateProjectionMatrix(); }
function onHover(e) { if (!root) return; const r = renderer.domElement.getBoundingClientRect(); mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(mouse, camera); const hit = ray.intersectObject(root, true)[0]; setHover(hit ? hit.object : null); }
function setHover(o) {
  if (hovered === o) return; if (hovered) hovered.material.emissive.copy(hovered.userData.em0), hovered.material.emissiveIntensity = hovered.userData.ei0;
  hovered = o; const tip = $('#pvHover');
  if (o) { o.userData.em0 = o.material.emissive.clone(); o.userData.ei0 = o.material.emissiveIntensity; o.material.emissive.set('#a8dc1e'); o.material.emissiveIntensity = 0.35; const n = o.geometry.index ? o.geometry.index.count / 3 : o.geometry.attributes.position.count / 3; tip.textContent = '悬停：' + (o.name || '未命名') + ' · ' + o.userData.mat + ' · ' + n + ' 面'; }
  else tip.textContent = '把指针移到模型上，查看部件名和面数';
}
function applyTheme() {
  const t = THEMES[S.theme]; scene.background = new THREE.Color(t.bg);
  if (root) root.traverse(o => { if (!o.isMesh) return; const m = o.material, n = o.userData.mat; if (t[n]) m.color.set(t[n]); m.emissive.set(n === 'mat_accent' && t.em ? t[n] : '#000000'); m.emissiveIntensity = n === 'mat_accent' ? t.em : 0; m.wireframe = S.wire; o.userData.em0 = m.emissive.clone(); o.userData.ei0 = m.emissiveIntensity; });
  $$('[data-theme]').forEach(b => b.setAttribute('aria-pressed', b.dataset.theme === S.theme));
}
function applyLight() {
  const L = LIGHTS[S.light]; scene.environmentIntensity = L.env; hemi.intensity = L.hemi; key.intensity = L.key[0]; key.position.set(...L.key[1]); rim.intensity = L.rim[0]; rim.position.set(...L.rim[1]); ground.material.opacity = L.shadow;
  $$('[data-light]').forEach(b => b.setAttribute('aria-pressed', b.dataset.light === S.light));
}
async function load(k = S.key, v = S.ver) {
  S.key = k; S.ver = v; const u8 = await bytesOf(k, v), m = meta(k), loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const t0 = performance.now(); const gltf = await loader.parseAsync(u8.buffer.slice(0), ''); const ms = performance.now() - t0;
  if (root) { scene.remove(root); root.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } }); }
  root = gltf.scene; hovered = null; let tris = 0, verts = 0, meshes = 0; const mats = new Set();
  root.traverse(o => { if (!o.isMesh) return; meshes++; o.castShadow = o.receiveShadow = true; o.userData.mat = o.material.name; mats.add(o.material.name); o.material = o.material.clone(); o.material.name = o.userData.mat;
    tris += o.geometry.index ? o.geometry.index.count / 3 : o.geometry.attributes.position.count / 3; verts += o.geometry.attributes.position.count; });
  const box = new THREE.Box3().setFromObject(root), size = box.getSize(new THREE.Vector3()), ctr = box.getCenter(new THREE.Vector3());
  root.position.sub(new THREE.Vector3(ctr.x, box.min.y, ctr.z)); scene.add(root);
  const r = Math.max(size.x, size.y, size.z); controls.target.set(0, size.y * 0.45, 0); camera.position.set(r * 1.25, r * 0.95 + size.y * 0.4, r * 1.7); camera.near = r / 100; camera.far = r * 40; camera.updateProjectionMatrix();
  key.shadow.camera.left = key.shadow.camera.bottom = -r * 1.5; key.shadow.camera.right = key.shadow.camera.top = r * 1.5; key.shadow.camera.updateProjectionMatrix();
  applyTheme(); applyLight(); renderer.render(scene, camera);
  info = { key: k, ver: v, tris, verts, meshes, materials: [...mats].sort(), bytes: u8.byteLength, parseMs: Math.round(ms), drawCalls: renderer.info.render.calls, size: [size.x, size.y, size.z].map(x => +x.toFixed(3)), ext: gltf.parser.json.extensionsUsed || [] };
  stats(); $$('[data-asset]').forEach(b => b.setAttribute('aria-pressed', b.dataset.asset === k)); $$('[data-ver]').forEach(b => b.setAttribute('aria-pressed', b.dataset.ver === v));
  return info;
}
function gate(m, i) { const B = PACK.budgets[m.cat], webBytes = m.bytes.q; return [{ n: '三角面', v: i.tris, max: B.tris, ok: i.tris <= B.tris, s: i.tris.toLocaleString() + ' / ≤' + B.tris.toLocaleString() }, { n: 'Web 版体积', v: webBytes, max: B.kb * 1024, ok: webBytes <= B.kb * 1024, s: fmtKB(webBytes) + ' / ≤' + B.kb + ' KB' }, { n: '贴图', v: m.textures, ok: m.textures <= B.tex, s: m.textures + ' 张 / ≤' + B.tex }, { n: '材质槽', v: i.materials.length, ok: i.materials.every(x => /^mat_(base|dark|accent)$/.test(x)), s: i.materials.join(' · ') }, { n: 'glTF-Validator', ok: m.validator[i.ver].errors === 0, s: m.validator[i.ver].errors + ' 错误 · ' + m.validator[i.ver].warnings + ' 警告' }]; }
function stats() {
  const m = meta(info.key), g = gate(m, info);
  $('#pvStats').innerHTML = '<table class="mini"><tbody>' + [['资产', m.zh + '（' + m.key + '）'], ['版本', VER[info.ver].name + ' · ' + VER[info.ver].note], ['文件', fmtKB(info.bytes) + ' · 解析 ' + info.parseMs + ' ms'], ['三角面 / 顶点', info.tris.toLocaleString() + ' / ' + info.verts.toLocaleString()], ['部件 / 每帧绘制', info.meshes + ' 个 / ' + info.drawCalls + ' 次（含阴影通道；join 后 ' + m.drawCallsJoined + ' 个部件）'], ['尺寸（m）', info.size.join(' × ')], ['贴图', m.textures + ' 张（纯材质色，无贴图授权问题）'], ['扩展', info.ext.length ? info.ext.join(', ') : '无']].map(r => '<tr><td>' + r[0] + '</td><td>' + r[1] + '</td></tr>').join('') + '</tbody></table>' +
    '<p class="gate-h">进包门禁（' + PACK.budgets[m.cat].name + '）</p><ul class="gate">' + g.map(x => '<li class="' + (x.ok ? 'ok' : 'bad') + '"><b>' + (x.ok ? '✓' : '✕') + '</b> ' + x.n + '：' + x.s + '</li>').join('') + '</ul>';
  $('#pvSizes').innerHTML = ['raw', 'q', 'mo'].map(v => '<tr' + (v === info.ver ? ' class="cur"' : '') + '><td>' + VER[v].name + '</td><td>' + fmtKB(m.bytes[v]) + '</td><td>' + (v === 'raw' ? '—' : '−' + (100 * (1 - m.bytes[v] / m.bytes.raw)).toFixed(0) + '%') + '</td></tr>').join('');
  $('#pvEmbed').textContent = embed(m, info.ver);
}
function embed(m, v) { const f = m.key + (v === 'raw' ? '' : '-' + v) + '.glb'; return v === 'mo' ? '// three.js：高压缩版需要 meshopt 解码器\nimport { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";\nimport { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";\nnew GLTFLoader().setMeshoptDecoder(MeshoptDecoder).load("./' + f + '", g => scene.add(g.scene));' : '<!-- model-viewer：拖拽旋转，无需写 three.js -->\n<script type="module" src="https://unpkg.com/@google/model-viewer@4/dist/model-viewer.min.js"></' + 'script>\n<model-viewer src="./' + f + '" camera-controls auto-rotate shadow-intensity="0.6" alt="' + m.zh + '" style="width:100%;height:360px"></model-viewer>'; }
async function sha256(u8) { if (!crypto.subtle) return null; const h = await crypto.subtle.digest('SHA-256', u8); return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join(''); }
async function download() {
  const m = meta(S.key), u8 = await bytesOf(S.key, S.ver), name = m.key + (S.ver === 'raw' ? '' : '-' + S.ver) + '.glb', h = await sha256(u8);
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([u8], { type: 'model/gltf-binary' })); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  const ok = h ? h === m.sha[S.ver] : null; $('#pvDl').textContent = name + ' · ' + fmtKB(u8.byteLength) + (h ? ' · SHA-256 ' + h.slice(0, 12) + '… ' + (ok ? '与清单一致' : '与清单不一致') : ''); window.PREVIEW.lastDownload = { name, bytes: u8.byteLength, sha: h, match: ok }; return window.PREVIEW.lastDownload;
}
function bind() {
  $$('[data-asset]').forEach(b => b.addEventListener('click', () => load(b.dataset.asset, S.ver)));
  $$('[data-ver]').forEach(b => b.addEventListener('click', () => load(S.key, b.dataset.ver)));
  $$('[data-theme]').forEach(b => b.addEventListener('click', () => { S.theme = b.dataset.theme; applyTheme(); }));
  $$('[data-light]').forEach(b => b.addEventListener('click', () => { S.light = b.dataset.light; applyLight(); }));
  $('#pvSpin').addEventListener('change', e => { S.spin = controls.autoRotate = e.target.checked; });
  $('#pvWire').addEventListener('change', e => { S.wire = e.target.checked; applyTheme(); });
  $('#pvReset').addEventListener('click', () => load());
  $('#pvDlBtn').addEventListener('click', download);
  $('#pvCopy').addEventListener('click', async () => { try { await navigator.clipboard.writeText($('#pvEmbed').textContent); $('#pvCopy').textContent = '已复制'; } catch (e) { $('#pvCopy').textContent = '复制失败，请手动选择'; } setTimeout(() => $('#pvCopy').textContent = '复制嵌入代码', 1600); });
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) { $('#pvSpin').checked = false; S.spin = controls.autoRotate = false; }
}
function thumbs() { $$('img[data-thumb]').forEach(im => { const d = (window.THUMB || {})[im.dataset.thumb]; if (d) im.src = d; }); $$('img[data-img]').forEach(im => { const d = (window.IMG || {})[im.dataset.img]; if (d) im.src = d; }); }
function branch() {
  const root = $('#branch'); if (!root) return; const NOTE = window.BRANCH_NOTE || {}, btns = $$('.tabs button[data-b]', root); let cur = 'n', timer = null;
  const show = b => { cur = b; btns.forEach(x => { const on = x.dataset.b === b; x.classList.toggle('on', on); x.setAttribute('aria-selected', on ? 'true' : 'false'); }); $$('.e', root).forEach(e => e.classList.toggle('on', e.classList.contains(b))); $$('.nd', root).forEach(n => { const k = n.dataset.n; n.classList.toggle('on', $$('.e.' + b, root).some(e => e.dataset.a === k || e.dataset.b === k)); }); $('#branchNote').textContent = NOTE[b] || ''; };
  btns.forEach(x => x.addEventListener('click', () => show(x.dataset.b)));
  $('#stepBtn').addEventListener('click', () => { const es = $$('.e.' + cur, root); let i = 0; clearInterval(timer); $$('.e', root).forEach(e => e.classList.remove('on')); timer = setInterval(() => { if (i >= es.length) return clearInterval(timer); es[i++].classList.add('on'); }, 450); });
  show('n');
}
thumbs(); branch();
window.PREVIEW = { S, load, download, info: () => info, THEMES, LIGHTS, setTheme: t => { S.theme = t; applyTheme(); }, setLight: l => { S.light = l; applyLight(); }, hoverAt: (x, y) => { const r = renderer.domElement.getBoundingClientRect(); onHover({ clientX: r.left + x * r.width, clientY: r.top + y * r.height }); return hovered ? hovered.name : null; }, renderer: () => renderer };
if (init()) { bind(); window.PREVIEW.ready = load(); } else window.PREVIEW.ready = Promise.resolve(null);
