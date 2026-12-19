# 太极宫与大明宫｜电影级深化 V8

## 交付文件

- `tang_changan_free_explore_v8_cinematic.blend`：V8 可编辑 Blender 主工程，默认以长安全城斜俯镜头打开；太极宫、大明宫电影镜头与分组细节可在场景中继续调整。
- `tang_changan_free_explore_v7_ultra_world.glb`：与 V8 几何相同的 Draco 压缩静态全城 GLB。V8 只更新相机、光线和渲染表现，没有改动网格，因此继续使用 V7 对应的 GLB。
- `tang_changan_v8_taiji_cinematic.png`、`tang_changan_v8_daming_cinematic.png`：两宫宽银幕终稿静帧（2560 × 1072），已做电影色彩与标题设计。
- `tang_changan_v8_palace_cinematic_triptych.png`：全城概览、太极宫、大明宫三联展示图。
- `tang_changan_v8_city_cinematic.png`：全城概览独立成片。
- `game_world_manifest_v8.json`：全城 POI、探索路线、12 个建议流式区块与坐标元数据，沿用 V7 的游戏地图内容并引用 V8 主工程/最终成片。
- `render_palaces_cinematic_v8.py`、`finish_cinematic_stills_v8.py`：V8 镜头渲染与成片后期脚本。

## 空间与细节

V8 从 V7 继续另存，未覆盖 v5 水系基线，也未覆盖 v6/v7。全城仍保留约 **9.6 × 8.5 km 外郭城、108 坊**；**太极宫处于北部宫城内**，**大明宫作为东北侧城外宫苑独立展开，并沿用既有北郭南界关系**。

宫殿细节含殿名与轴线锚点、殿宇台基和南向踏步、柱网/门窗/檐下木构、瓦垄/正脊/檐角、台基栏板、可替换旗幡和静态人物比例参照。电影机位为太极宫南向礼仪轴线、以及大明宫含元殿与前后院落的宽银幕斜视构图。

## 证据与限制

- 公开材料和遗址信息用于标示历史名称、功能、主要空间序列、边界关系与已知遗址锚点。
- 殿宇精确坐标、尺寸/开间、柱网、屋顶形态、构件比例、颜色、庭院与园林细节、旗幡人物和镜头氛围属于**低置信度游戏视觉复原**，不是考古实测、遗址复原认证或唐代原貌定论。
- 本工程与 GLB 是静态 3D 场景，不是已经打包运行的游戏；目标引擎中的碰撞、NavMesh、LOD、运行时分区加载、NPC 动画及控制器仍需另行集成。

## 主要来源

1. 中国文化研究院《美轮美奂的唐三宫》（2020）：<https://chiculture.org.hk/sc/china-five-thousand-years/3442>，用于名称、功能与大体空间序列参考。
2. 文化和旅游部《唐大明宫含元殿遗址保护工程全面竣工》：<https://www.mct.gov.cn/whzx/whyw/201112/t20111201_707767.htm>，用于含元殿遗址与中轴核心地位参考。
3. 项目墙址/水系笔记：`research_water_walls_sources.md`、`daming_sources.md`。
