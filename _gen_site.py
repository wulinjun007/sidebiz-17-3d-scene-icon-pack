# -*- coding: utf-8 -*-
import json, html, base64, sys, re, hashlib, io
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _content import R as RAW_REPOS, EXCLUDED
from _sections import S, RISKS, MODELS, EXTRA, BUD, CAT, cat
E = html.escape
C = dict(pl="#e9e7e1", pl2="#f6f5f1", pl3="#d9d6ce", ink="#232325", muted="#5d5d60", lime="#a8dc1e", limed="#4d6b00", ok="#3c6b1f", lim="#9a4a1c", rule="#bdb9b0")
MONO = "JetBrains Mono,DejaVu Sans Mono,Consolas,ui-monospace,monospace"
SANS = "PingFang SC,Noto Sans SC,Noto Sans CJK SC,Microsoft YaHei,sans-serif"
def J(p):
    f = ROOT/p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
RAWJ = J("samples/raw-info.json"); RAWI = {x["name"]: x for x in RAWJ["candidates"]}
T1 = J("trials/t1_out.json"); T1B = J("trials/t1b_out.json") or []; T1C = J("trials/t1c_out.json"); T2 = J("trials/t2_out.json"); T3 = J("trials/t3_out.json"); T4 = J("trials/t4_out.json")
T4S = T4.get("summary", {}); T3S = T3.get("summary", {}); TOT = T2.get("total", {})
ROUNDS = J("iterations/rounds.json") or []
A2 = {a["key"]: a for a in T2["assets"]}

repos = []
for r in RAW_REPOS:
    name, fit, collab, track, maint, status, mech, borrow, where, ev, cmd, ctrl, lic_note = r
    ri = RAWI[name]
    repos.append(dict(name=name, sha=ri["sha"][:7], full_sha=ri["sha"], date=ri["commit_date"][:10], stars=ri["stars"], lic=ri["license"] or "见仓库说明", lic_note=lic_note,
                      fit=fit, collab=collab, track=track, maint=maint, score=fit+collab+track+maint, status=status, mech=mech, borrow=borrow, where=where, ev=ev, cmd=cmd, ctrl=ctrl, archived=bool(ri.get("archived"))))
repos.sort(key=lambda x: (-x["score"], -x["stars"]))
for i, r in enumerate(repos, 1): r["rank"] = i
(ROOT/"samples"/"ranked-repos.json").write_text(json.dumps(repos, ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT/"samples"/"verified-repos.json").write_text(json.dumps({"queried_from": RAWJ.get("queried_from"), "queried_to": RAWJ.get("queried_to"), "tz": "Asia/Shanghai", "included": [{k: r[k] for k in ("rank", "name", "stars", "lic", "full_sha", "date", "score", "status")} for r in repos], "excluded": EXCLUDED}, ensure_ascii=False, indent=1), encoding="utf-8")

def wrap(t, n):
    toks = re.findall(r'[A-Za-z0-9_.\-/+:()=×]+ ?|.', t)
    out, cur, w = [], "", 0.0
    for tk in toks:
        tw = sum(0.56 if ord(c) < 128 else 1 for c in tk)
        if w + tw > n and cur: out.append(cur.rstrip()); cur, w = "", 0.0
        cur += tk; w += tw
    if cur: out.append(cur.rstrip())
    return out

def repo_svg(r):
    lanes = [x.split("：", 1)[-1] for x in r["where"].split(" / ")]
    heads = ["建模", "优化", "预览", "交付"]
    st_col = C["ok"] if r["status"] == "实测通过" else (C["lim"] if r["status"] == "实测受限" else C["muted"])
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-label="{E(r["name"])} 在资产包流水线中的位置" font-family="{SANS}">',
         '<defs><pattern id="h" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#cfcbc2" stroke-width="1"/></pattern></defs>',
         f'<rect width="720" height="300" fill="{C["pl2"]}"/><rect x="0" y="0" width="720" height="50" fill="url(#h)"/><line x1="0" y1="50" x2="720" y2="50" stroke="{C["ink"]}" stroke-width="1.5"/>',
         f'<circle cx="34" cy="25" r="16" fill="{C["ink"]}"/><text x="34" y="30" fill="{C["pl2"]}" font-size="13" font-weight="700" text-anchor="middle" font-family="{MONO}">{r["rank"]:02d}</text>',
         f'<text x="60" y="30" fill="{C["ink"]}" font-size="15" font-weight="700" font-family="{MONO}">{E(r["name"])}</text>',
         f'<text x="706" y="30" fill="{C["muted"]}" font-size="12" text-anchor="end" font-family="{MONO}">{r["sha"]} · {r["date"]}</text>']
    for k in range(4):
        x = 18 + k * 176; on = lanes[k] != "—"
        g.append(f'<rect x="{x+4}" y="72" width="156" height="100" fill="#cdc9c0" rx="8" opacity=".55"/>')
        g.append(f'<rect x="{x}" y="66" width="156" height="100" fill="{"#fff" if on else C["pl"]}" stroke="{C["ink"]}" stroke-width="1.4" rx="8"/>')
        g.append(f'<text x="{x+12}" y="86" fill="{C["ink"]}" font-size="12" font-weight="700">{k+1} {heads[k]}</text>')
        if on: g.append(f'<rect x="{x+120}" y="76" width="26" height="8" rx="4" fill="{C["lime"]}"/>')
        for j, ln in enumerate(wrap(lanes[k] if k < len(lanes) else "—", 11)[:4]):
            g.append(f'<text x="{x+12}" y="{108+j*16}" fill="{C["ink"] if on else C["muted"]}" font-size="12">{E(ln)}</text>')
    cx = 18
    for c in r["ctrl"]:
        w = 16 + sum(7.4 if ord(ch) < 128 else 12 for ch in c)
        g.append(f'<rect x="{cx}" y="182" width="{w:.0f}" height="22" fill="none" stroke="{C["ink"]}" rx="11"/>')
        g.append(f'<text x="{cx+8}" y="197" fill="{C["ink"]}" font-size="12" font-family="{MONO}">{E(c)}</text>')
        cx += w + 8
    bx = 18
    for lab, v, mx in [("适配", r["fit"], 40), ("协同", r["collab"], 30), ("追踪", r["track"], 20), ("维护", r["maint"], 10)]:
        g.append(f'<text x="{bx}" y="230" fill="{C["muted"]}" font-size="11">{lab} {v}/{mx}</text>')
        g.append(f'<rect x="{bx}" y="238" width="120" height="7" rx="3.5" fill="#dcd8cf"/><rect x="{bx}" y="238" width="{120*v/mx:.0f}" height="7" rx="3.5" fill="{C["ink"]}"/>')
        bx += 140
    g.append(f'<text x="588" y="250" fill="{C["ink"]}" font-size="26" font-weight="700" font-family="{MONO}">{r["score"]}</text>')
    g.append(f'<rect x="560" y="262" width="142" height="26" fill="{st_col}" rx="13"/>')
    g.append(f'<text x="631" y="280" fill="#fff" font-size="13" font-weight="700" text-anchor="middle">{E(r["status"])}</text>')
    g.append(f'<text x="18" y="282" fill="{C["muted"]}" font-size="11">★{r["stars"]:,} · {E(r["lic"])}</text></svg>')
    return "\n".join(g)
for f in (ROOT/"diagrams").glob("repo-*.svg"): f.unlink()
for r in repos: (ROOT/"diagrams"/f"repo-{r['rank']:02d}.svg").write_text(repo_svg(r), encoding="utf-8")

NODES = {"in":(20,150,"参数化脚本|定预算与材质槽"),"gen":(170,150,"Blender 无头|建模·导出·渲染"),"opt":(320,150,"glTF-Transform|量化·meshopt"),
         "chk":(500,150,"读产物|Validator+门禁"),"gate":(660,150,"人看渲染图|风格是否一致"),"out":(820,150,"打包|GLB×3·PNG·授权"),
         "fb":(320,40,"压缩交给|glTF-Transform"),"regen":(500,270,"只重做|不合格的资产")}
EDGES = [("in","gen","n t r"),("gen","opt","n r"),("opt","chk","n t r"),("chk","gate","n t r"),("gate","out","n t r"),
         ("gen","fb","t"),("fb","chk","t"),("gate","regen","r"),("regen","chk","r")]
NOTE = {"n":"正常执行：脚本建模 → Blender 导出源文件版并出渲染图 → glTF-Transform 出量化版和压缩版 → Validator 与门禁读文件检查 → 人看渲染图 → 打包。",
        "t":"压缩没生效：Blender 勾选 Draco 不报错却没压缩（t1c），meshopt 桥接库也缺。门禁读文件里的扩展列表发现后，Blender 只出未压缩的源文件版，压缩全部交给 glTF-Transform。",
        "r":"门禁退回：某个资产超面数、超体积、材质名不规范，或人看渲染图觉得风格跑偏，只重做这一个资产，再走一遍检查，其他资产不动。"}
def branch_svg():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 340" role="img" aria-label="正常执行 / 压缩没生效 / 门禁退回 三分支总图" class="branch-svg" font-family="{SANS}">',
         f'<rect width="960" height="340" fill="{C["pl2"]}"/><line x1="0" y1="330" x2="960" y2="330" stroke="{C["ink"]}" stroke-width="1.5"/>']
    for a, b, cls in EDGES:
        x1, y1, _ = NODES[a]; x2, y2, _ = NODES[b]
        if a == "gen" and b == "fb": X1, Y1, X2, Y2 = x1+60, y1, x2, y2+20
        elif a == "fb": X1, Y1, X2, Y2 = x1+120, y1+20, x2+60, y2
        elif a == "gate" and b == "regen": X1, Y1, X2, Y2 = x1+60, y1+40, x2+120, y2+20
        elif a == "regen": X1, Y1, X2, Y2 = x1+60, y1, x2+60, y2+40
        else: X1, Y1, X2, Y2 = x1+120, y1+20, x2, y2+20
        o.append(f'<line class="e {cls}" data-a="{a}" data-b="{b}" x1="{X1}" y1="{Y1}" x2="{X2}" y2="{Y2}" stroke="#8d8a83" stroke-width="2"/>')
    for k, (x, y, t) in NODES.items():
        o.append(f'<g class="nd" data-n="{k}"><rect x="{x}" y="{y}" width="120" height="40" fill="#fff" stroke="{C["ink"]}" stroke-width="1.4" rx="6"/>')
        for j, ln in enumerate(t.split("|")[:2]):
            o.append(f'<text x="{x+60}" y="{y+17+j*15}" font-size="{11 if j == 0 else 12}" text-anchor="middle" fill="{C["ink"]}" font-weight="{700 if j == 0 else 400}">{E(ln)}</text>')
        o.append('</g>')
    o.append('</svg>'); return "".join(o)

def score_chart():
    h = 26 * len(repos) + 30
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" role="img" aria-label="20 个项目加权得分" font-family="{SANS}"><rect width="760" height="{h}" fill="{C["pl2"]}"/>']
    for i, r in enumerate(repos):
        y = 14 + i * 26; col = C["lime"] if r["status"] == "实测通过" else ("#d9a383" if r["status"] == "实测受限" else "#bcb8ae")
        o.append(f'<text x="250" y="{y+13}" font-size="12" text-anchor="end" fill="{C["ink"]}" font-family="{MONO}">{E(r["name"])}</text>')
        o.append(f'<rect x="260" y="{y}" width="{r["score"]*4.4:.0f}" height="16" rx="3" fill="{col}" stroke="{C["ink"]}" stroke-width=".8"/><text x="{266+r["score"]*4.4:.0f}" y="{y+13}" font-size="12" fill="{C["ink"]}" font-family="{MONO}">{r["score"]}</text>')
    o.append(f'<g font-size="11" fill="{C["muted"]}"><rect x="260" y="{h-12}" width="10" height="8" fill="{C["lime"]}"/><text x="274" y="{h-5}">实测通过</text><rect x="340" y="{h-12}" width="10" height="8" fill="#d9a383"/><text x="354" y="{h-5}">实测受限</text><rect x="420" y="{h-12}" width="10" height="8" fill="#bcb8ae"/><text x="434" y="{h-5}">文档核验</text></g></svg>')
    return "".join(o)

# —— 数据文件 ——
from PIL import Image
sha = lambda p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
VROW = {(x["key"], x["ver"]): x for x in T3["rows"]}
assets = []
for a in T1["assets"]:
    k = a["key"]; t2 = A2[k]; c = cat(k)
    assets.append(dict(key=k, zh=a["zh"], cat=c, tris=t2["tris"], verts=t2["verts"], drawCalls=t2["drawCalls"], drawCallsJoined=t2["drawCallsJoined"], textures=t2["textures"], materials=t2["materials"],
                       bytes={"raw": t2["rawBytes"], "q": t2["qBytes"], "mo": t2["moBytes"]}, sha={v: sha(f"models/{v}/{k}.glb") for v in ("raw", "q", "mo")},
                       validator={v: {"errors": VROW[(k, v)]["errors"], "warnings": VROW[(k, v)]["warnings"]} for v in ("raw", "q", "mo")}))
budgets = {k: {"name": f"{CAT[k]}：≤{v[0]:,} 面 / ≤{v[1]} KB", "tris": v[0], "kb": v[1], "tex": 0} for k, v in BUD.items()}
PACK = {"assets": assets, "budgets": budgets, "blender": T1["blender"], "generated": T2.get("at")}
(ROOT/"samples"/"pack-manifest.json").write_text(json.dumps(PACK, ensure_ascii=False, indent=1), encoding="utf-8")
(ROOT/"pack-meta.js").write_text("window.PACK=" + json.dumps(PACK, ensure_ascii=False) + ";\n", encoding="utf-8")
for v in ("q", "mo", "raw"):
    d = {a["key"]: base64.b64encode((ROOT/f"models/{v}/{a['key']}.glb").read_bytes()).decode() for a in T1["assets"]}
    (ROOT/f"models-{v}.js").write_text(f"window.GLB=window.GLB||{{}};window.GLB.{v}=" + json.dumps(d) + ";\n", encoding="utf-8")
th = {}
for a in T1["assets"]:
    im = Image.open(ROOT/"trials"/"renders"/f"{a['key']}.png").convert("RGB").resize((180, 180)); b = io.BytesIO(); im.save(b, "JPEG", quality=78)
    th[a["key"]] = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
(ROOT/"thumbs.js").write_text("window.THUMB=" + json.dumps(th) + ";\n", encoding="utf-8")
for k, f in [("hero", "assets/hero-sm.jpg"), ("desk", "assets/desk-sm.jpg"), ("cockpit", "assets/cockpit-sm.jpg"), ("sheet", "assets/renders-sheet.jpg")]:
    b = base64.b64encode((ROOT/f).read_bytes()).decode()
    (ROOT/f"assets-data-{k}.js").write_text(f'window.IMG=window.IMG||{{}};window.IMG["{k}"]="data:image/jpeg;base64,{b}";\n')
(ROOT/"branch-note.js").write_text("window.BRANCH_NOTE=" + json.dumps(NOTE, ensure_ascii=False) + ";\n", encoding="utf-8")

def blocks(bs):
    o = []
    for b in bs:
        t = b[0]
        if t == "h3": o.append(f"<h3>{E(b[1])}</h3>")
        elif t == "p": o.append(f"<p>{E(b[1])}</p>")
        elif t == "note": o.append(f'<p class="note">{E(b[1])}</p>')
        elif t in ("ul", "ol"): o.append(f"<{t}>" + "".join(f"<li>{E(x)}</li>" for x in b[1]) + f"</{t}>")
        elif t == "table": o.append('<div class="tw"><table class="ledger"><thead><tr>' + "".join(f"<th>{E(h)}</th>" for h in b[1]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in row) + "</tr>" for row in b[2]) + "</tbody></table></div>")
    return "".join(o)
def H(s): return f'<header class="sh"><span class="no">{s["no"]}</span><div><h2>{E(s["title"])}</h2><p class="lead">{E(s["lead"])}</p></div></header>'
def stcls(s): return {"实测通过": "ok", "实测受限": "lim"}.get(s, "doc")
def pg(inner, sid): return f'<section class="pg" id="{sid}">{inner}</section>'
UNIFIED = dict(task="把一个自制 3D 资产从脚本做到可以卖：参数化建模 → 导出 GLB → 出 Web 版 → 校验 → 预算门禁 → 渲染图和预览 → 打包（含授权说明），任何一步不合格只重做这一个资产。",
    deliver=["生成脚本（能证明原创）", "GLB 三个版本：源文件 / Web 量化 / 高压缩", "校验报告（glTF-Validator）", "PNG 渲染图", "预览页 + 嵌入代码 + LICENSE"],
    passc=["Validator 0 错误", "面数、体积不超过本类上限", "材质名只用 mat_base / mat_dark / mat_accent", "三个工具算出的面数一致", "不含他人模型、贴图、字体和品牌标识"])
fmt = lambda n: "{:,}".format(n)
B1 = {(x["ver"], x["key"]): x for x in T1B}
def verify_html():
    rows = [
        ["GitHub 20 个项目", f"repo: 精确检索 + listCommits，{RAWJ.get('queried_from','')}–{RAWJ.get('queried_to','')[11:]}（上海时间）", "samples/raw-info.json、verified-repos.json"],
        ["建模（t1）", f"Blender {T1.get('blender')}（pip 包 bpy，无头）生成 8 个资产，合计 {fmt(TOT.get('tris',0))} 面；每个 0.05–0.15 s，Cycles 渲染每张 0.4–0.7 s", "trials/t1_out.json"],
        ["回读与 Draco（t1b / t1c）", f"导回 Blender：源文件版 {sum(1 for x in T1B if x['ver']=='raw' and x['ok'])}/8、量化版 {sum(1 for x in T1B if x['ver']=='q' and x['ok'])}/8 成功，高压缩版 {sum(1 for x in T1B if x['ver']=='mo' and x['ok'])}/8；Draco 勾选后文件 {fmt(T1C.get('draco',{}).get('bytes',0))} 字节、无 Draco 扩展；trimesh 面数一致 {sum(1 for x in T1C.get('trimesh',{}).get('rows',[]) if x['match'])}/{len(T1C.get('trimesh',{}).get('rows',[]))}", "trials/t1b_out.json、t1c_out.json"],
        ["优化（t2）", f"{fmt(TOT.get('raw',0))} → {fmt(TOT.get('q',0))}（−{TOT.get('qPct')}%）→ {fmt(TOT.get('mo',0))} 字节（−{TOT.get('moPct')}%），三角面不变", "trials/t2_out.json"],
        ["校验（t3）", f"{T3S.get('files')} 个文件，有错误的 {T3S.get('errorFiles')} 个，有警告的 {T3S.get('warnFiles')} 个；负对照 2 个都报错", "trials/t3_out.json"],
        ["预览台（t4）", f"{T4S.get('passed','-')}/{T4S.get('checks','-')} 项通过；axe：" + "、".join(f"{k} {v}" for k, v in (T4S.get('axe') or {}).items()), "trials/t4_out.json"],
    ]
    return ('<div class="tw"><table class="ledger"><thead><tr><th>检查</th><th>结果</th><th>文件</th></tr></thead><tbody>' + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>" +
        "<h3>证据口径</h3><ul>" + "".join(f"<li>{E(x)}</li>" for x in [
            "8 个资产全部由 trials/t1_blender.py 脚本生成：没有下载、改动或参考任何他人模型，没有贴图和字体。",
            "「实测通过」只指开源工具在本机跑过（t1–t4）；面数、体积、耗时都来自 out.json。",
            "本机没有 Blender 可执行文件，用的是 PyPI 上的 bpy 5.3.1（Blender 作为 Python 模块）；它缺 Draco 和 meshopt 桥接库，这是这个轮子的情况，不代表桌面版 Blender。",
            "Spline 需要账号，本次没有注册、也没有生成 Spline 链接，标为受限。",
            "价格、面数体积上限、成功线和止损线都是建议值或假设；薪资区间是推断；三类买家的触发点是推断。",
            "小红书只引用任务书里的已知数据（设计素材类中位 2.99 元；底纹样本 7.9 元 / 累计已售约 1.5 万，第三方榜单口径），本次没有打开小红书。",
            "3 张场景图为 AI 生成，无品牌；资产渲染图是本机 Blender 渲染的，不是 AI 图。",
            "没有发帖、上架、私信或联系任何人；没有读取或展示任何凭据。"]) + "</ul>")

def page():
    sec = {s["id"]: s for s in S}
    rows = "".join(f'<tr class="{"hot" if r["rank"]<=3 else ""}"><td class="n">{r["rank"]:02d}</td><td><a href="#r{r["rank"]:02d}">{E(r["name"])}</a><br><span class="small">★{r["stars"]:,} · {E(r["lic"])}</span></td><td class="mono">{r["sha"]}<br><span class="small">{r["date"]}</span></td><td class="mono"><b>{r["score"]}</b></td><td><span class="st st-{stcls(r["status"])}">{E(r["status"])}</span></td><td>{E(r["mech"])}</td></tr>' for r in repos)
    cards = "".join(f'<article class="card" id="r{r["rank"]:02d}"><img src="diagrams/repo-{r["rank"]:02d}.svg" alt="{E(r["name"])} 在资产包流水线中的位置：{E(r["where"])}" width="720" height="300" loading="lazy"><dl><dt>仓库</dt><dd><a href="https://github.com/{r["name"]}">github.com/{E(r["name"])}</a> · <a href="https://github.com/{r["name"]}/commit/{r["full_sha"]}">commit {r["sha"]}</a></dd><dt>核心机制</dt><dd>{E(r["mech"])}</dd><dt>能借给资产包什么</dt><dd>{E(r["borrow"])}</dd><dt>证据</dt><dd>{E(r["ev"])}</dd>' + (f'<dt>许可</dt><dd>{E(r["lic_note"])}</dd>' if r["lic_note"] else '') + f'<dt>试跑指令</dt><dd><code>{E(r["cmd"])}</code></dd></dl></article>' for r in repos)
    gh = sec["github"]; dr = T1C.get("draco", {})
    gh_html = H(gh) + f'''
<div class="unified"><h3>统一样题</h3><p>{E(UNIFIED["task"])}</p>
<div class="two"><div><h4>交付物</h4><ul>{"".join(f"<li>{E(x)}</li>" for x in UNIFIED["deliver"])}</ul></div>
<div><h4>通过标准</h4><ol>{"".join(f"<li>{E(x)}</li>" for x in UNIFIED["passc"])}</ol></div></div>
<ul class="small"><li>查询方式：按建模（Blender 与 glTF 导出插件）、优化（glTF-Transform / meshoptimizer / Draco / KTX）、校验（glTF-Validator / trimesh / 规范）、预览（three.js / model-viewer / R3F / drei / Babylon / PlayCanvas / f3d / Sample-Viewer）、交付（Spline）列候选，用 repo: 精确核验 Stars、许可证和归档状态，再用 listCommits 取最新 commit。</li><li>候选 30 个，实纳 20 个。排除 10 个：<ul>{"".join(f"<li>{E(k)}：{E(v)}</li>" for k, v in EXCLUDED.items())}</ul></li><li>评分：业务适配 40 + 协同 30 + 运行追踪恢复 20 + 维护许可 10；Stars 只在同分时排序。「协同」指能不能直接吃上一步的产物；「追踪恢复」指能不能重跑、能不能定位到出问题的资产。</li></ul></div>
<h3>加权得分</h3><div class="chart">{score_chart()}</div>
<h3>排名总表</h3>
<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>项目</th><th>commit</th><th>得分</th><th>状态</th><th>核心机制</th></tr></thead><tbody>{rows}</tbody></table></div>
<h3>三分支总图：出一个资产</h3>
<div class="branch" id="branch"><div class="tabs" role="tablist" aria-label="分支">
<button class="on" data-b="n" role="tab" aria-selected="true">正常执行</button><button data-b="t" role="tab" aria-selected="false">压缩没生效</button><button data-b="r" role="tab" aria-selected="false">门禁退回</button></div>
<div class="tabs"><button class="step" id="stepBtn" type="button">逐步播放 ▸</button></div>
<div class="svgwrap">{branch_svg()}</div>
<p id="branchNote" class="note" aria-live="polite"></p></div>
<h3>Top 3 试跑结果（另补测预览台和 3 个配套工具）</h3>
<div class="tw"><table class="ledger"><thead><tr><th class="n">#</th><th>项目</th><th>做了什么</th><th>结果</th></tr></thead><tbody>
<tr><td class="n">01</td><td>donmccurdy/glTF-Transform 4.5.1</td><td>对 8 个源文件版依次做 dedup → weld → prune → quantize，再加一版 meshopt；回读统计面数；另做 flatten + join 看绘制调用</td><td><span class="st st-ok">实测通过</span> 合计 {fmt(TOT.get("raw",0))} → {fmt(TOT.get("q",0))} 字节（−{TOT.get("qPct")}%）→ {fmt(TOT.get("mo",0))} 字节（−{TOT.get("moPct")}%）；三角面 {fmt(TOT.get("tris",0))} 三版一致；座舱小样绘制调用 {A2["scene-cockpit"]["drawCalls"]} → {A2["scene-cockpit"]["drawCallsJoined"]}。</td></tr>
<tr><td class="n">02</td><td>blender/blender {E(T1.get("blender",""))}（bpy）</td><td>本机没有 blender 可执行文件，pip 安装 bpy 后无头运行：bmesh 挤出、倒角修改器、曲线转网格，导出 GLB，Cycles CPU 出 360 px 缩略图；再把 8 个资产的三个版本全部导回 Blender，试 Draco 导出</td><td><span class="st st-ok">实测通过</span> 8 个资产每个生成 0.05–0.15 s，渲染每张 0.4–0.7 s。源文件版、量化版 16/16 导回后面数、材质名不变；高压缩版 8/8 导回失败，报「Meshopt decoder library not found」。勾选 Draco 导出没有报错，但文件 {fmt(dr.get("bytes",0))} 字节，与未压缩相同，扩展列表为空。</td></tr>
<tr><td class="n">03</td><td>KhronosGroup/glTF-Validator {E(T3.get("tool","").replace("gltf-validator ",""))}</td><td>校验三个版本共 24 个文件；负对照：截断一个 GLB，另一个把 accessor.count 改大 999</td><td><span class="st st-ok">实测通过</span> {T3S.get("files")} 个文件 0 错误 0 警告。负对照分别报 GLB_UNEXPECTED_END_OF_CHUNK_DATA，以及 ACCESSOR_TOO_LONG、MESH_PRIMITIVE_UNEQUAL_ACCESSOR_COUNT，两处故意改坏的文件都被拦下。</td></tr>
<tr><td class="n">+</td><td>本页预览台（three.js）+ model-viewer + axe-core</td><td>8 个资产 × 3 个版本逐个加载，核对面数；切主题、切灯光看像素变化；悬停拾取；下载后比对 SHA-256；手机宽度；model-viewer 加载量化版</td><td><span class="st st-ok">实测通过</span> {T4S.get("passed","-")}/{T4S.get("checks","-")}；axe 违规：{"、".join(f"{k} {v}" for k, v in (T4S.get("axe") or {}).items())}（反向对照：故意插入的无 alt 图片被报出）。</td></tr>
<tr><td class="n">+</td><td>trimesh 5.2.5 / meshoptimizer 1.3.0</td><td>trimesh 读 16 个 GLB 交叉核对面数；meshoptimizer 在 t2 编码、t4 浏览器解码</td><td><span class="st st-ok">实测通过</span> 面数 {sum(1 for x in T1C.get("trimesh",{}).get("rows",[]) if x["match"])}/{len(T1C.get("trimesh",{}).get("rows",[]))} 一致。</td></tr>
</tbody></table></div>
<p class="note">最值得移植的一项机制：<b>读产物的进包门禁</b>。导出对话框、命令行退出码都可能「看起来成功」：这次 Blender 勾了 Draco，没报错，文件却没压缩。门禁不看过程，只读最终文件：扩展列表、面数、体积、材质名、Validator 结果，逐项对照预算，不合格就退回这一个资产。座舱 HMI 项目里的 3D 资源、图标、动效包交给研发前，也可以用同一张表把关。</p>
<h3>逐项图解与试跑指令</h3><div class="cards">{cards}</div>
'''
    risks_html = H(dict(no="07", title="20 项风险：方向 17 × HMI 主线", lead="每一项写本方向的做法，以及在 HMI 主线工作里的对应。")) + '<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>风险</th><th>本方向做法</th><th>HMI 主线对照</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">{i+1:02d}</td><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td></tr>' for i, (a, b, c) in enumerate(RISKS)) + '</tbody></table></div>'
    models_html = H(dict(no="08", title="20 个思维模型核对", lead="逐项对照网站内容；原清单缺少复现和命名方面的模型，补充 6 个。")) + '<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>模型</th><th>在方向 17 的落点</th><th>在哪里看</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">{i+1:02d}</td><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td></tr>' for i, (a, b, c) in enumerate(MODELS)) + '</tbody></table></div><h3>补充模型</h3><ul>' + "".join(f"<li><b>{E(a)}</b>：{E(b)}</li>" for a, b in EXTRA) + '</ul>'
    rounds_html = H(dict(no="09", title="去 AI 味：5 轮迭代记录", lead="每轮写发现、改动和检查结果。原始记录见 iterations/ROUND_LOG.md。")) + '<ol class="rounds">' + "".join(f'<li><b>R{x["r"]} · {E(x["title"])}</b><p>发现：{E(x["found"])}</p><p>改动：{E(x["change"])}</p><p class="mono small">检查：{E(x["check"])} → {E(x["result"])}</p></li>' for x in ROUNDS) + '</ol>'
    alist = "".join(f'<button type="button" class="asset" data-asset="{a["key"]}" aria-pressed="false"><img data-thumb="{a["key"]}" alt="" width="90" height="90"><span>{E(a["zh"])}<small>{fmt(a["tris"])} 面 · {a["bytes"]["q"]/1024:.0f} KB</small></span></button>' for a in assets)
    seg = lambda attr, items: "".join(f'<button type="button" data-{attr}="{k}" aria-pressed="false">{E(v)}</button>' for k, v in items)
    tool_html = f'''<header class="sh"><span class="no">05</span><div><h2>3D 资产预览台</h2><p class="lead">8 个自制资产（7 个图标与小件 + 1 个无品牌座舱小样），每个有源文件、Web 量化、高压缩三个版本。拖拽旋转、指针悬停看部件，切材质主题和灯光，右侧实时显示面数、体积和进包门禁，下载的 GLB 会和清单比对 SHA-256。全部在浏览器本地运行。</p></div></header>
<div class="pv">
<div class="pv-list" role="group" aria-label="选择资产">{alist}</div>
<div class="pv-stage">
<div class="cvwrap"><canvas id="cv" tabindex="0" aria-label="3D 预览画布：拖拽旋转，滚轮缩放；聚焦后可用方向键旋转"></canvas></div>
<p id="pvHover" class="hover" aria-live="polite">把指针移到模型上，查看部件名和面数</p><p id="pvMsg" class="warn"></p>
<div class="ctl"><span class="ctl-l">版本</span><div class="seg" role="group" aria-label="版本">{seg("ver", [("raw","源文件"),("q","Web 量化"),("mo","高压缩")])}</div></div>
<div class="ctl"><span class="ctl-l">材质</span><div class="seg" role="group" aria-label="材质主题">{seg("theme", [("plaster","石膏"),("charcoal","炭黑"),("paper","灰阶线稿"),("night","座舱夜间")])}</div></div>
<div class="ctl"><span class="ctl-l">灯光</span><div class="seg" role="group" aria-label="灯光预设">{seg("light", [("soft","工作室柔光"),("top","顶光"),("rim","轮廓逆光"),("dark","低照度")])}</div></div>
<div class="ctl"><label class="chk"><input type="checkbox" id="pvSpin" checked> 自动旋转</label><label class="chk"><input type="checkbox" id="pvWire"> 线框</label><button type="button" class="btn ghost" id="pvReset">重置视角</button></div>
</div>
<aside class="pv-side" aria-label="资产数据">
<div id="pvStats" aria-live="polite"></div>
<table class="mini sizes"><thead><tr><th>版本</th><th>体积</th><th>比源文件</th></tr></thead><tbody id="pvSizes"></tbody></table>
<button type="button" class="btn" id="pvDlBtn">下载当前版本 GLB</button><p id="pvDl" class="small mono" aria-live="polite"></p>
<p class="small"><b>嵌入代码</b>（按当前版本）</p><pre id="pvEmbed" class="code" tabindex="0"></pre><button type="button" class="btn ghost" id="pvCopy">复制嵌入代码</button>
</aside></div>
<h3 id="renders">Blender 渲染图（本机 t1，Cycles 360 px）</h3>
<figure class="sheet"><img data-img="sheet" alt="8 个资产的 Blender Cycles 渲染图：芯片、星芒、盾牌、电池、信号、叠片、手机、座舱小样" width="1440" height="720" loading="lazy"><figcaption>本机渲染，不是 AI 图；正式交付建议 2048 px 透明底。</figcaption></figure>'''
    toc = "".join(f'<a href="#{a}">{b}</a>' for a, b in [("tool","05 预览台"),("brief","01 需求"),("salary","02 年薪"),("github","03 GitHub"),("principles","04 七问"),("scale","06 百倍"),("risks","07 风险"),("models","08 模型"),("rounds","09 迭代"),("verify","10 验证")])
    n_pass = sum(1 for r in repos if r["status"] == "实测通过")
    hero = f'''<section id="top" class="hero"><div class="hero-txt"><p class="kicker"><span>SIDEBIZ · 17</span>PLASTER STUDIO · 3D PACK</p>
<h1>八件石膏白小件，<br>每件都<span class="hl">称过重</span></h1>
<p>给 AI 落地页、科技演示和座舱概念用的轻量 3D 图标与小场景。全部用 Blender 脚本自制，不碰他人模型；每件都有面数和体积上限，过了校验才进包。下面的预览台可以直接转、直接下载。</p>
<ul class="facts"><li><b>{fmt(TOT.get("tris",0))}</b><span>个三角面<br>8 件合计（t1/t2）</span></li><li><b>−{TOT.get("qPct")}%</b><span>Web 版比源文件小<br>Validator 0 错误（t3）</span></li><li><b>{n_pass}</b><span>个开源项目<br>本机实测（共 20）</span></li></ul>
<nav class="toc" aria-label="目录">{toc}</nav></div>
<figure class="hero-img"><img data-img="hero" alt="AI 生成示意图：石膏工作台上的白色 3D 图标和炭笔草图" width="1280" height="720"><figcaption>示意图（AI 生成，无品牌；不进资产包）</figcaption></figure></section>'''
    body = [hero, pg(tool_html, "tool"),
            pg(H(sec["brief"]) + blocks(sec["brief"]["blocks"]) + '<figure class="inline"><img data-img="desk" alt="AI 生成示意图：笔记本电脑上的落地页放着一个白色 3D 星芒图标" width="720" height="540" loading="lazy"><figcaption>示意图（AI 生成）：落地页设计师的使用场景</figcaption></figure>', "brief"),
            pg(H(sec["salary"]) + blocks(sec["salary"]["blocks"]), "salary"),
            pg(gh_html, "github"),
            pg(H(sec["principles"]) + blocks(sec["principles"]["blocks"]) + '<figure class="inline"><img data-img="cockpit" alt="AI 生成示意图：石膏质感的无品牌座舱概念模型，中控屏亮着青柠色方块" width="720" height="405" loading="lazy"><figcaption>示意图（AI 生成，虚构无品牌座舱）；预览台里的座舱小样是脚本自制的</figcaption></figure>', "principles"),
            pg(H(sec["scale"]) + blocks(sec["scale"]["blocks"]), "scale"),
            pg(risks_html, "risks"), pg(models_html, "models"), pg(rounds_html, "rounds"),
            pg(H(dict(no="10", title="验证与证据口径", lead="本页所有数字的出处和检查方式。")) + verify_html(), "verify")]
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>制作档案｜Plaster Studio · 轻量 3D 图标资产包</title>
<meta name="description" content="Blender 脚本自制的 8 个轻量 3D 资产：三种 GLB 版本、面数体积门禁、glTF-Validator 校验，附 3D 预览台和 20 个 GitHub 项目核验。">
<link rel="icon" href="data:,"><link rel="stylesheet" href="styles.css">
<style>.archive-top{position:sticky;top:0;z-index:30;display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 20px;background:#232325;color:#f6f5f1;font:600 13px/1.4 var(--sans)}.archive-top a{color:#a8dc1e;text-decoration:none}.archive-top span{color:#b9b7b2;font-weight:500}</style></head><body>
<a class="archive-top" href="./"><span aria-hidden="true">← 返回 Plaster Studio</span><span>完整制作档案 · 研究长文</span></a>
<a class="skip" href="#tool">跳到预览台</a>
<main>
{"".join(body)}
</main>
<footer><span>方向 17 · 2026-12-17 · 资产全部自制 · 证据口径见 #verify</span><a href="#top">回到顶部 ↑</a></footer>
<script src="pack-meta.js"></script><script src="models-q.js"></script><script src="thumbs.js"></script><script src="branch-note.js"></script><script src="assets-data-hero.js"></script><script src="assets-data-desk.js"></script><script src="assets-data-cockpit.js"></script><script src="assets-data-sheet.js"></script><script type="module" src="app.js"></script></body></html>'''
def a11y(h):
    n = iter(range(1, 999))
    h = re.sub(r'<div class="tw">', lambda m: f'<div class="tw" tabindex="0" role="region" aria-label="表格 {next(n)}，可横向滚动">', h)
    h = h.replace('<div class="svgwrap">', '<div class="svgwrap" tabindex="0" role="region" aria-label="三分支图，可横向滚动">')
    h = h.replace('<pre id="pvEmbed" class="code" tabindex="0">', '<pre id="pvEmbed" class="code" tabindex="0" role="region" aria-label="嵌入代码">')
    return h
(ROOT/"research.html").write_text(a11y(page()), encoding="utf-8")

md = ["# 方向 17｜Blender / Spline 轻量 3D 交互场景与科技感图标资产包 — 完整报告", "", "在线：https://wulinjun007.github.io/sidebiz-17-3d-scene-icon-pack/", "", "> 资产全部由脚本自制。「实测通过」只指开源工具在本机跑过。价格与阈值为建议值或假设。", ""]
def md_blocks(bs):
    o = []
    for b in bs:
        t = b[0]
        if t == "h3": o += ["", "### " + b[1]]
        elif t == "p": o += ["", b[1]]
        elif t == "note": o += ["", "> " + b[1]]
        elif t == "ul": o += [""] + ["- " + x for x in b[1]]
        elif t == "ol": o += [""] + [f"{i+1}. {x}" for i, x in enumerate(b[1])]
        elif t == "table": o += ["", "| " + " | ".join(b[1]) + " |", "|" + "---|" * len(b[1])] + ["| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in b[2]]
    return o
for s in S:
    md += ["", f"## {s['no']} {s['title']}", "", s["lead"]] + md_blocks(s["blocks"])
    if s["id"] == "github":
        md += ["", "| # | 项目 | Stars | 许可 | commit | 日期 | 得分 | 状态 |", "|---|---|---|---|---|---|---|---|"] + [f"| {r['rank']} | {r['name']} | {r['stars']} | {r['lic']} | {r['sha']} | {r['date']} | {r['score']} | {r['status']} |" for r in repos]
        md += ["", "排除：", ""] + [f"- {k}：{v}" for k, v in EXCLUDED.items()]
        md += ["", "### Top 3 试跑", f"- glTF-Transform：{TOT.get('raw')} → {TOT.get('q')}（−{TOT.get('qPct')}%）→ {TOT.get('mo')} 字节（−{TOT.get('moPct')}%），面数不变；cockpit 绘制调用 {A2['scene-cockpit']['drawCalls']} → {A2['scene-cockpit']['drawCallsJoined']}。",
               f"- Blender {T1.get('blender')}（bpy）：8 个资产每个 0.05–0.15 s，渲染 0.4–0.7 s；源文件/量化版可导回，meshopt 版导回失败；Draco 勾选后没有压缩（{dr_bytes} 字节，无扩展）。" if (dr_bytes := T1C.get('draco',{}).get('bytes')) else "",
               f"- glTF-Validator：{T3S.get('files')} 个文件 0 错误 0 警告；2 个负对照都报错。",
               f"- 预览台：{T4S.get('passed','-')}/{T4S.get('checks','-')}；axe {T4S.get('axe')}。", "", "最值得移植：读产物的进包门禁。", ""]
md += ["", "## 05 3D 资产预览台", "见在线页面；清单 samples/pack-manifest.json，模型 models/（raw / q / mo）。", "", "## 07 风险", "", "| # | 风险 | 做法 | HMI 对照 |", "|---|---|---|---|"] + [f"| {i+1} | {a} | {b} | {c} |" for i, (a, b, c) in enumerate(RISKS)]
md += ["", "## 08 思维模型", ""] + [f"{i+1}. **{a}**：{b}（{c}）" for i, (a, b, c) in enumerate(MODELS)] + [""] + [f"- 补充 · **{a}**：{b}" for a, b in EXTRA]
md += ["", "## 09 去 AI 味", ""] + [f"- R{x['r']} {x['title']}：{x['found']} → {x['change']}（{x['result']}）" for x in ROUNDS]
md += ["", "## 10 验证", "", "见页面 #verify；所有时间为上海时间。"]
(ROOT/"report.md").write_text("\n".join(md), encoding="utf-8")
print("built", len(repos), "top3", [r["name"] for r in repos[:3]], len((ROOT/"research.html").read_text()), "rounds", len(ROUNDS))
