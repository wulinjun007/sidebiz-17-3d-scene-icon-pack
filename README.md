# 方向 17｜Blender / Spline 轻量 3D 交互场景与科技感图标资产包

在线页面：https://wulinjun007.github.io/sidebiz-17-3d-scene-icon-pack/

8 个用 Blender 脚本自制的轻量 3D 资产（7 个图标与小件 + 1 个无品牌座舱小样），每个出三个 GLB 版本（源文件 / Web 量化 / 高压缩），过 glTF-Validator 和面数体积门禁后进包。页面里有 3D 预览台（three.js），可以旋转、悬停、切材质主题和灯光，下载 GLB 时会比对 SHA-256。

## 目录

- `index.html` / `styles.css` / `app.js`：页面；`app.js` 由 `src/app.src.js` 用 esbuild 打包（含 three.js）
- `pack-meta.js`、`models-q.js`、`models-mo.js`、`models-raw.js`：资产清单和 base64 内嵌的 GLB（仓库只接收文本文件）
- `samples/pack-manifest.json`：每个资产的面数、字节数、SHA-256、校验结果
- `samples/raw-info.json`、`verified-repos.json`、`ranked-repos.json`：GitHub 30 个候选的核验记录（20 个纳入）
- `trials/`：t1 Blender 建模与渲染（bpy）、t1b 导回、t1c Draco 与 trimesh、t2 glTF-Transform、t3 glTF-Validator、t4 预览台测试、shot17 页面检查
- `iterations/`：5 轮去 AI 味记录
- `report.md`：完整报告

## 重跑

```bash
cd trials
python3 -m venv .venv && .venv/bin/pip install bpy==5.3.1 trimesh pillow
.venv/bin/python t1_blender.py && .venv/bin/python t1b_reimport.py && .venv/bin/python t1c_draco_trimesh.py
npm i three@0.187.0 @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 @gltf-transform/functions@4.5.1 meshoptimizer@1.3.0 gltf-validator @google/model-viewer@4.4.0 playwright-core axe-core
node t2_transform.mjs && node t3_validate.mjs
cd .. && python _gen_site.py
```

## 口径

- 资产全部自制，无第三方模型、贴图、字体；3 张场景图为 AI 生成，只做页面示意，不进资产包。
- 「实测通过」只指开源工具在本机跑过。价格、阈值是假设或建议值；薪资区间是推断。
- Spline 需要账号，本次未做（受限）。资产授权条款见 `LICENSE-ASSETS.md`（草稿，未生效）。
