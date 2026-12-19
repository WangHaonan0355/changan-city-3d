# 唐长安城 · 全城尺度三维复原

> 用 Blender 程序化搭建的唐长安城：约 **9.6 × 8.5 km**、**108 坊**、19,482 栋房屋底图、4,620 个院落、12 块空间瓦片。附带一个浏览器里自由飞的三维查看器。

**在线浏览：** <https://wanghaonan0355.github.io/changan-city-3d/>

![全城鸟瞰](renders/city_cinematic.jpg)

## 这是什么

一个全城尺度的唐长安复原项目（Blender 4.5，1 单位 = 1 米）。城市按里坊制排布：108 个坊、逐屋建筑登记、宫城（太极宫 / 大明宫）、东西两市、曲江池、大雁塔与寺院，每栋建筑都带 `GameID`、坊号、院落号、角色与证据字段。

模型本身用代码生成，重要建筑做了**考古尺度校准与证据分层**：

- 大明宫含元殿主殿台基平面校准到 **76.8 m × 43 m**，台基高 10.5 m（场景代理值）
- 大雁塔按现状七层塔校准：塔基底边 **25.5 m**、总高 64.5 m（工程代理值）
- 文档中明确区分 **实测 / 争议复原 / 游戏表现**，不把推断说成定论

| 全城轴测 | 太极宫 | 大明宫 |
|---|---|---|---|
| ![全城轴测](renders/fullscale_3d.jpg) | ![太极宫](renders/taiji_cinematic.jpg) | ![大明宫](renders/daming_cinematic.jpg) |

| 西市 | 曲江 | 院落 |
|---|---|---|---|
| ![西市](renders/west_market_cinematic.jpg) | ![曲江](renders/qujiang_cinematic.jpg) | ![院落](renders/courtyard_cinematic.jpg) |

## 在线查看器

仓库根目录的 `index.html` 就是查看器，加载 `assets/changan_batched.glb`（34 MB 合并模型）。支持鼠标旋转 / 缩放 / 平移，带聚合后的建筑批次与 Draco 解码。

**本地运行**（GLB 用 fetch 加载，需要静态服务器）：

```bash
node serve.cjs
# 或 python -m http.server 8080
# 打开 http://127.0.0.1:8899/
```

带 `?sample` 参数可以加载 1 MB 的示例模型快速预览：`http://127.0.0.1:8899/?sample`

## 目录

```
changan-city-3d/
├── index.html              三维查看器
├── assets/
│   ├── changan_batched.glb 合并后的全城模型（34 MB）
│   └── sample.glb          小示例模型
├── vendor/                 three.js + Draco 解码器
├── renders/                渲染图（JPG 压缩版）
├── docs/                   考据与工程文档
│   ├── README_长安V10考古尺度校准.md
│   ├── HANDOFF_2026-10-16.md
│   ├── 自由探索 / 宫殿 / 市坊 等版本说明
│   ├── 考据笔记、来源列表、坊名总表
│   └── 脚本与清单/         全城生成与校准脚本、manifest
├── build-viewer-glb.mjs    从模型生成查看器 GLB 的脚本
├── serve.cjs               本地静态服务器
└── README.md
```

## 未放进仓库的内容

| 内容 | 大小 | 说明 |
|---|---|---|
| V10 `.blend` 成品场景 | 3.6 GB | 4 个定稿场景 |
| GLB 导出 / 瓦片包 / Unity 工程 | 1.5 GB+ | 全城导出与游戏引擎工程 |
| 渲染原图 | 377 MB | 这里只放了压缩后的 10 张 |

仓库里的 34 MB GLB 是**合并压缩版**，够浏览用；完整源工程体量太大，见 `docs/` 里的交接说明。

## 许可

代码与文档以 MIT 许可开源，见 [LICENSE](LICENSE)。外部素材来源与授权见 `docs/` 中的 `free_explore_external_asset_instances.csv` 与各版本 README。

---

*一次「用代码复原一座城」的长跑：从街巷尺度校准到全城生成，每一步都留下了可复查的文档和数值。*
