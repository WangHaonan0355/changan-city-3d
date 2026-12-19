# 唐长安城自由探索地图 v2｜开放资产试用

城市按 **1 Blender 单位 = 1 米** 建模，范围约 **9.6 × 8.5 公里**。v2延续完整108坊与逐房屋对象结构，新增少量已核验的CC0现成模型，供美术与游戏内场景测试；v1保持为未替换资产的回退版。

## 城市与房屋细化

- 108个坊集合，按本工程编辑用途归入8个区域组；名称和分组不代表所有坊名已完成历史考证。
- 4,620个有院墙、院门的院落；每坊有主巷、支巷、坊墙门洞及院落进出口。
- 19,183栋坊内房屋、168间市场铺屋、131栋公共地块建筑；逐屋建筑登记册共19,482条。建筑仍是独立对象，带唯一`GameID`、坊号、院落号、角色、坐标、尺寸及证据/可信度字段；18个低模几何原型只共享网格以控制工程体量。
- 近市、近宫、工坊仓院、一般居住与园林邻里使用不同密度预设；商铺包含门面、雨棚和柜台，住宅原型包含石基、门窗格、梁檐及瓦顶轮廓。

## 现成模型试用

五个公开模型库筛查中，未找到页面证据能够认定为**唐代长安实证复原**的可直接下载建筑模型。v2因此没有用后世宫殿/寺庙模型替换唐代主体建筑；只将可直接下载、授权清楚的两种小资产用于场景试用：

| 资产 | 用法与验证 | 授权/历史说明 |
|---|---|---|
| [Chinese Tea Table](https://polyhaven.com/a/chinese_tea_table)，Poly Haven | 12件，放入西市与东市的铺屋内部；实测约0.841 × 0.836 × 0.499米、2,508三角面 | 页面标[CC0](https://polyhaven.com/license)；泛中国风格家具，无唐代断代依据 |
| [Low-poly Tree](https://opengameart.org/content/low-poly-tree-1)，OpenGameArt | 24件替换原程序树，原GameID与位置保留；合并后实测约3.684 × 3.684 × 7.544米、248三角面 | 页面标[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)；一般植被，不作唐代园林证据 |

Blender对象与GLB节点均保留资产来源网址及`CC0 1.0`字段；完整实例表见`free_explore_external_asset_instances.csv`，下载原件与来源说明见`external_assets_CC0_trial_pack.zip`。这些装饰资产是可撤回的美术试用，不是考古复原结论。

## 打开与进入引擎

打开`tang_changan_free_explore_v2_open_assets.blend`，默认落在坊级细节鸟瞰。Outliner按区域组和坊集合展开；搜索`H-`可定位逐屋对象，查看`GameID`、`WardID`、`CompoundID`、`Role`与`Evidence`等属性。外部资产在`12_外部开放资产_CC0试用`集合，茶桌和树的实例各自独立，并能按`GameID`或`AssetSourceURL`查询。

`tang_changan_free_explore_v2_open_assets.glb`为静态场景导出，包含21,492个网格节点、独立对象节点和对象扩展属性，可导入Blender、Unity或其他支持glTF的工具。进入引擎后仍需配置碰撞体、NavMesh、遮挡/LOD及室内屋顶隐藏规则；本工程目前不含任务、NPC、交互脚本或引擎导航数据。

## 历史边界

唐长安的城级道路网格、宫城/皇城层级与主要已知地标可由历史研究和考古资料约束；研究没有提供108坊逐栋住宅的实测坐标。因而，本工程的坊内支巷、院墙、单户坐标、宅院数量、非发掘地块内部布局以及个别装饰资产的具体摆放，均属于**低可信度游戏推定**，不是考古复原事实。住宅坊类型可参考Heng Chye Kiang关于唐长安城市住宅空间的[论文](https://doi.org/10.1525/jsah.2014.73.1.91)；遗址保存与坊址考古边界可参见[新华社报道](https://www.news.cn/local/20240524/175d23e65bcd411988ac6728942688d7)。

## 主要文件

| 文件 | 内容 |
|---|---|
| `tang_changan_free_explore_v2_open_assets.blend` / `.glb` | 可编辑Blender工程 / 静态游戏引擎导入文件 |
| `free_explore_manifest_v2.json` | 108坊、房屋与外部资产统计、证据策略及路径 |
| `free_explore_108_wards.csv` / `free_explore_house_registry.csv` | 逐坊统计 / 逐房屋坐标与属性 |
| `free_explore_external_asset_instances.csv` | 36个外部资产实例、父级、来源与许可字段 |
| `external_assets_CC0_trial_pack.zip` / `external_assets/CC0_ASSET_SOURCES.md` | 原始可用资产文件包 / 来源与许可说明 |
| `external_assets_CC0_preview.png` | 两件现成CC0资产的独立展示渲染 |
| `tang_changan_free_explore_v2_asset_detail.png` | v2坊内街角检查渲染 |
| `free_explore_source_notes.md` / `integrate_open_assets.py` | 外部研究依据 / v2资产导入脚本 |
| `render_open_asset_preview.py` | 重新生成独立资产预览图的脚本 |
| `tang_changan_free_explore_v1.blend` / `.glb` | 加入现成资产前的v1回退文件 |


## 现成塔院模型样板（2026-10-07）

`tang_changan_free_explore_v2_pagoda_asset_trial.blend` 是 v2 的独立试用副本，打开时相机会对准 S-08-03 大慈恩寺与大雁塔地块；它保留 v2 原有茶桌/树资产，只在样板副本中隐藏程序生成的七层塔占位模型，并加入一个可切换的 CC0 三层佛塔集合实例。正式 v1、v2 基线文件均未覆盖。快速预览见 `assets/previews/pagoda_asset_site_trial_v20001.png`，来源、比例和历史适用边界记在 `assets/asset_source_notes.md`。

塔楼独立引擎资产：`assets/exports/Chinese_temple_CC0_Blendswap24990_game_lite.glb` 为 5.5 MB Draco 版（需引擎支持`KHR_draco_mesh_compression`）；`assets/exports/Chinese_temple_CC0_Blendswap24990_game_lite_plain.glb` 为 17.2 MB 无 Draco 扩展版。两者都把原模型70组、每组2000个的草粒子降为每组100个；原始 `.blend` 和地图样板保留完整密度。
