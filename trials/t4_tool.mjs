// T4 预览台：8 资产 × 3 版本加载与面数核对、主题/灯光像素变化、悬停、键盘、下载 SHA-256、门禁、手机宽度、axe、model-viewer
import { chromium } from 'playwright-core';
import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const HERE = path.dirname(fileURLToPath(import.meta.url)); const require = createRequire(import.meta.url);
const BASE = (process.env.URLX || 'http://127.0.0.1:8917/').replace(/index\.html$/, '');
const OUT = process.env.T4OUT || path.join(HERE, 't4_out.json');
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const man = JSON.parse(fs.readFileSync(path.join(HERE, '../samples/pack-manifest.json'), 'utf8'));
const checks = []; const ok = (name, pass, info = '') => { checks.push({ name, pass: !!pass, info: String(info).slice(0, 400) }); };
const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
await p.goto(BASE + 'index.html'); await p.waitForFunction(() => window.PREVIEW && window.PREVIEW.ready); const first = await p.evaluate(() => window.PREVIEW.ready);
ok('WebGL 预览台初始化并加载默认资产', first && first.tris === man.assets[0].tris, JSON.stringify(first));
await p.evaluate(() => { document.getElementById('pvSpin').click(); });
const loads = []; for (const a of man.assets) for (const v of ['raw', 'q', 'mo']) { const i = await p.evaluate(([k, v]) => window.PREVIEW.load(k, v), [a.key, v]); loads.push({ key: a.key, ver: v, tris: i.tris, want: a.tris, bytes: i.bytes, wantBytes: a.bytes[v], ext: i.ext, ms: i.parseMs, dc: i.drawCalls }); }
const bad = loads.filter(x => x.tris !== x.want || x.bytes !== x.wantBytes);
ok('24 次加载：面数、字节数与清单一致', loads.length === 24 && bad.length === 0, bad.length ? JSON.stringify(bad) : '24/24');
ok('量化版含 KHR_mesh_quantization、压缩版含 EXT_meshopt_compression', loads.filter(x => x.ver === 'q').every(x => x.ext.includes('KHR_mesh_quantization')) && loads.filter(x => x.ver === 'mo').every(x => x.ext.includes('EXT_meshopt_compression')) && loads.filter(x => x.ver === 'raw').every(x => !x.ext.length));
const pix = async () => p.evaluate(() => { const c = document.getElementById('cv'), g = document.createElement('canvas'); g.width = 64; g.height = 46; const x = g.getContext('2d'); x.drawImage(c, 0, 0, 64, 46); const d = x.getImageData(0, 0, 64, 46).data; let s = 0, nz = new Set(); for (let i = 0; i < d.length; i += 4) { s += d[i] + d[i + 1] + d[i + 2]; nz.add((d[i] >> 4) + ',' + (d[i + 1] >> 4) + ',' + (d[i + 2] >> 4)); } return { mean: s / (d.length / 4) / 3, colors: nz.size }; });
const settle = () => p.waitForTimeout(250);
await p.evaluate(() => window.PREVIEW.load('scene-cockpit', 'q')); await settle(); const p0 = await pix();
ok('画布有内容（非空白）', p0.colors > 12, JSON.stringify(p0));
await p.click('[data-theme="night"]'); await settle(); const p1 = await pix();
await p.click('[data-theme="plaster"]'); await p.click('[data-light="rim"]'); await settle(); const p2 = await pix();
await p.click('[data-light="soft"]'); await settle();
ok('切到「座舱夜间」画面明显变暗', p1.mean < p0.mean - 40, p0.mean.toFixed(1) + ' → ' + p1.mean.toFixed(1));
ok('切到「轮廓逆光」画面亮度变化', Math.abs(p2.mean - p0.mean) > 2, p0.mean.toFixed(1) + ' → ' + p2.mean.toFixed(1));
const nightAccent = await p.evaluate(() => { window.PREVIEW.setTheme('night'); return window.PREVIEW.THEMES.night.em; }); await p.evaluate(() => window.PREVIEW.setTheme('plaster'));
ok('夜间主题强调色自发光', nightAccent > 0);
let hov = null; for (const [x, y] of [[0.5, 0.5], [0.45, 0.55], [0.55, 0.45], [0.4, 0.5], [0.6, 0.6]]) { hov = await p.evaluate(([x, y]) => window.PREVIEW.hoverAt(x, y), [x, y]); if (hov) break; }
const tip = await p.locator('#pvHover').textContent();
ok('悬停拾取到部件并显示名称与面数', !!hov && tip.includes(hov) && /面/.test(tip), tip);
await p.locator('#cv').focus(); const k0 = await pix(); for (let i = 0; i < 6; i++) await p.keyboard.press('ArrowLeft'); await settle(); const k1 = await pix();
ok('键盘方向键旋转视角（画面变化）', Math.abs(k1.mean - k0.mean) > 0.3 || k1.colors !== k0.colors, k0.mean.toFixed(2) + ' → ' + k1.mean.toFixed(2));
const dl = []; for (const v of ['q', 'mo', 'raw']) { await p.click('[data-ver="' + v + '"]'); await p.waitForTimeout(150); const [d] = await Promise.all([p.waitForEvent('download'), p.click('#pvDlBtn')]); const buf = fs.readFileSync(await d.path()); const h = crypto.createHash('sha256').update(buf).digest('hex'); const a = man.assets.find(x => x.key === 'scene-cockpit'); dl.push({ v, name: d.suggestedFilename(), bytes: buf.length, ok: h === a.sha[v] && buf.length === a.bytes[v], magic: buf.subarray(0, 4).toString() }); }
const pageMatch = await p.evaluate(() => window.PREVIEW.lastDownload && window.PREVIEW.lastDownload.match);
ok('下载 3 个版本 GLB：SHA-256 与清单一致，页面也显示一致', dl.every(x => x.ok && x.magic === 'glTF') && pageMatch === true, JSON.stringify(dl));
const gates = []; for (const a of man.assets) { await p.evaluate(k => window.PREVIEW.load(k, 'q'), a.key); gates.push([a.key, await p.locator('.gate li.ok').count(), await p.locator('.gate li.bad').count()]); }
ok('8 个资产进包门禁全部通过（每个 5 项）', gates.every(g => g[1] === 5 && g[2] === 0), JSON.stringify(gates));
await p.click('[data-ver="q"]'); await p.waitForTimeout(100); const emb = await p.locator('#pvEmbed').textContent(); await p.click('[data-ver="mo"]'); await p.waitForTimeout(150); const emb2 = await p.locator('#pvEmbed').textContent();
ok('嵌入代码随版本变化（量化版给 model-viewer，压缩版给 meshopt 解码器）', emb.includes('<model-viewer') && emb2.includes('MeshoptDecoder'));
await p.click('#branch button[data-b="t"]'); const bn = await p.locator('#branchNote').textContent();
ok('三分支图切换说明', bn.includes('Draco'), bn.slice(0, 40));
ok('页面无脚本错误', errs.length === 0, errs.join(' | '));
await p.addScriptTag({ content: AXE }); const ax = await p.evaluate(async () => { const r = await axe.run(document, { resultTypes: ['violations'] }); const c = { critical: 0, serious: 0, moderate: 0, minor: 0 }; r.violations.forEach(v => c[v.impact] = (c[v.impact] || 0) + v.nodes.length); return { c, ids: r.violations.map(v => v.id + ':' + v.nodes.length) }; });
ok('axe 无 critical / serious 违规', ax.c.critical === 0 && ax.c.serious === 0, JSON.stringify(ax));
const neg = await p.evaluate(async () => { const im = document.createElement('img'); im.src = 'data:,'; document.querySelector('main').appendChild(im); const r = await axe.run(im, { runOnly: ['image-alt'] }); im.remove(); return r.violations.length; });
ok('axe 反向对照：插入无 alt 图片会被报出', neg === 1);
const m = await ctx.newPage(); await m.setViewportSize({ width: 390, height: 844 }); await m.goto(BASE + 'index.html'); await m.waitForFunction(() => window.PREVIEW && window.PREVIEW.ready); await m.evaluate(() => window.PREVIEW.ready);
const mob = await m.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.getElementById('cv').getBoundingClientRect().width, btn: document.getElementById('pvDlBtn').getBoundingClientRect().width }));
ok('手机 390 px：无横向溢出，画布宽度 ≥ 300 px', mob.sw <= 390 && mob.cw >= 300, JSON.stringify(mob));
const mv = await ctx.newPage(); await mv.goto((process.env.MVBASE || 'http://127.0.0.1:8917/') + 'trials/mv.html'); /* model-viewer 从本机 node_modules 加载，线上不部署 node_modules */ let mvr = null; try { await mv.waitForFunction(() => window.MV.loaded || window.MV.err, null, { timeout: 20000 }); mvr = await mv.evaluate(() => ({ ...window.MV, ver: customElements.get('model-viewer') ? 'defined' : 'missing', loadedProp: document.getElementById('mv').loaded })); } catch (e) { mvr = { timeout: true }; }
ok('model-viewer 4.4.0 加载量化版 icon-spark（load 事件、loaded=true）', mvr && mvr.loaded && mvr.loadedProp === true, JSON.stringify(mvr));
const summary = { checks: checks.length, passed: checks.filter(c => c.pass).length, axe: ax.c, loads: loads.length, parseMsMedian: loads.map(x => x.ms).sort((a, b) => a - b)[12] };
fs.writeFileSync(OUT, JSON.stringify({ at: new Date().toISOString(), base: BASE, summary, checks, loads, downloads: dl, gates, modelViewer: mvr, axeIds: ax.ids }, null, 1));
console.log(JSON.stringify(summary)); for (const c of checks) if (!c.pass) console.log('FAIL', c.name, c.info);
await b.close();
