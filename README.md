# Plaster Studio｜方向 17 · 轻量 3D 图标与小场景资产包

在线页面：https://wulinjun007.github.io/sidebiz-17-3d-scene-icon-pack/

8 个用 Blender 脚本自制的轻量 3D 资产（5 个图标、2 个几何/设备小件、1 个无品牌座舱白模）。每个资产有源文件 / Web 量化 / 高压缩三个 GLB 版本，全部通过 glTF-Validator 与面数体积门禁。Web 量化版整包 165.8 KB，比源文件小 45.4%。

## 页面结构

- `index.html` / `site.css` / `site.js`：新版产品发布页（Apple Slides 式大图叙事 + Bento 网格）。首屏与资产墙使用真实模型渲染图（`assets/render-*.webp`），3D 预览台按需懒加载 `pack-meta.js`、`models-q.js` 与 `app.js`。
- `research.html` / `styles.css`：完整制作档案（原研究长文），由 `_gen_site.py` 生成，保留需求推演、定价假设、风险清单、20 个 GitHub 项目核验与迭代记录。
- `app.js`：three.js 3D 预览台（源码 `src/app.src.js`）；`index.html` 与 `research.html` 共用。
- `pack-meta.js`、`models-q.js`、`models-mo.js`、`models-raw.js`：资产清单与 base64 内嵌 GLB（仓库只接收文本文件）。
- `samples/pack-manifest.json`：每个资产的面数、字节数、SHA-256、校验结果。
- `samples/raw-info.json`、`verified-repos.json`、`ranked-repos.json`：GitHub 30 个候选的核验记录（20 个纳入）。
- `trials/`：t1 Blender 建模与渲染、t1b 导回、t1c Draco 与 trimesh、t2 glTF-Transform、t3 glTF-Validator、t4 预览台测试、shot17 页面检查。
- `iterations/`、`report.md`：5 轮去 AI 味记录与完整报告。

## 设计与动效口径

- 视觉参考：`appleslides.com` 的发布会大图叙事、Apple Keynote 的 Bento 信息层级；配色沿用石膏白、炭黑与青柠色。
- 动效规则参考 GitHub Primer Motion 与 Apple HIG Motion：只做有意义的反馈；控件过渡 120–320ms，入场 450–750ms；只动 `transform` / `opacity`；遵守 `prefers-reduced-motion`，减弱动效时关闭倾斜、位移、自动旋转与平滑滚动。
- 全球坐标：3dicons、Shapefest、Spline；开源底座来自 8 个本机实测通过的 GitHub 项目（glTF-Transform、Blender、glTF-Validator、three.js、glTF-Blender-IO、meshoptimizer、model-viewer、trimesh）。
- 页面不加载任何外部字体、图片或脚本。

## 重跑

```bash
cd trials
python3 -m venv .venv && .venv/bin/pip install bpy==5.3.1 trimesh pillow
.venv/bin/python t1_blender.py && .venv/bin/python t1b_reimport.py && .venv/bin/python t1c_draco_trimesh.py
npm i three@0.187.0 @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 @gltf-transform/functions@4.5.1 meshoptimizer@1.3.0 gltf-validator @google/model-viewer@4.4.0 playwright-core axe-core
node t2_transform.mjs && node t3_validate.mjs
cd .. && python _gen_site.py   # 只重生成 research.html、模型数据与 report.md，不会覆盖新版 index.html
```

## 口径

- 资产全部自制，无第三方模型、贴图、字体；`research.html` 里的 3 张场景图为 AI 生成，只做历史档案示意，不进资产包，也不用于新版首页。
- 「实测通过」只指开源工具在本机跑过。价格、阈值是假设或建议值；薪资区间是推断。
- Spline 需要账号，本次未做（受限）。资产授权条款见 `LICENSE-ASSETS.md`（草稿，未生效）。
- 页面上的 Stars、许可与 commit 核验快照日期：2026-12-17。
