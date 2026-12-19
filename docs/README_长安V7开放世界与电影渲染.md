# 唐长安 V7｜开放世界细化与电影渲染

## 可回退版本
- V7 从 V6 另存构建；V6 从 V5 水系版增量构建。**V5 与 V6 文件均未覆盖**。
- 基线保留约 9.6 × 8.5 km 外郭城、108 坊、既有坊宅/市肆/渠系，以及太极宫在北部宫城内、大明宫独立位于东北外侧并共用北郭南界的关系。

## 本版升级
- 太极宫、大明宫主要殿宇增加成批檐椽细节、微翘檐口与台基栏板；保留双宫可切换集合、殿名锚点和证据标签。
- 坊宅共享细节网格按原 3 个造型变体配用灰陶/暖陶材质变体，不为 1.9 万栋房屋逐栋复制高模。
- 增加低数量、可替换的仪仗旗幡和静态人物比例参照；人物仅是无碰撞/无动画占位，不能当作成品 NPC。
- 新增可搜索 POI 锚点、4 条示意探索路线、12 个建议流式分区索引，支持后续接入 Unity/Unreal。
- 输出城市全景与双宫电影级静帧，便于审阅地图规模、空间关系及宫殿近景。

## 交付
- `tang_changan_free_explore_v7_ultra_world.blend`：可编辑 Blender 主工程，打开即为全城斜俯视镜头。
- `tang_changan_free_explore_v7_ultra_world.glb`：Draco 压缩 GLB 全城静态网格，适用于引擎导入/地图浏览。
- `tang_changan_v7_city_cinematic_raw.png`、`tang_changan_v7_taiji_cinematic_raw.png`、`tang_changan_v7_daming_cinematic_raw.png`：渲染原帧（后续另做标题/色彩精修版）。
- `game_world_manifest_v7.json`：108 坊、26 个 POI、探索路线、分区 bounds、游戏引擎落地边界。
- `build_free_explore_v7_cinematic.py`、`build_exploration_manifest_v7.py`：可重复构建脚本。

## 证据与限制
公开资料支持历史名称、功能、若干城界/遗址与大体空间序列；具体坐标、细分开间、屋顶、颜色、旗幡、人物、游览路线及园林景观是低置信度游戏复原。不要把本工程解读为考古精测复原。

目前仍是静态 3D 世界与导览数据：**碰撞、NavMesh、玩家出生/传送、NPC 绑定动画、LOD/遮挡剔除与运行时分区加载需要在目标游戏引擎完成**。V7 已提供适配该流程的 POI、路线和分区数据，未谎称已烘焙成可运行游戏。
