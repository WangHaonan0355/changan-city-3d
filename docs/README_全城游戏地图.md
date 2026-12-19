# 唐长安城全比例游戏地图

这是一个可编辑的 Blender 低模游戏地图底图。外郭城按约 **9.6 × 8.5 公里**建模，场景采用 **1 Blender 单位 = 1 米**；它是比例正确的关卡布局，不是逐处考古测绘复原，也不是已经完成贴图、碰撞与导航的最终商业美术资产。

总览图中，长安郭城保持方形；**大明宫单独接在城郭东北外侧**，位于画面右上方，宫苑南界与长安北城墙共址。宫苑多边形约 **3.745 平方公里**，与西安科普网／西安学习平台公布的约 3.74 平方公里范围相符；该资料也将大明宫定位于“郭城外东北”，并指出其南墙借用北城墙一段（[西安科普网](https://www.xakpw.com/single/21626)）。含元殿沿大明宫南北中轴布置，宫门—御道—正殿关系参考文化和旅游部的含元殿资料（[文化和旅游部](https://www.mct.gov.cn/whzx/whyw/201112/t20111201_707767.htm)）。

城内按 **108 坊**组织，并另设东西市、宫城／皇城和 40 处公共、寺观或园林类地块。坊内宅院、未能精确落位的殿址、园林以及部分游戏动线是为了关卡可读性作的示意布局，不代表已证实的考古坐标。边界假设见 [`daming_sources.md`](daming_sources.md)。

![郭城和右上城外大明宫总览](tang_changan_fullscale_3d.png)

![大明宫宫墙、三大殿轴线与园林近景](tang_changan_damingpalace_closeup.png)

## 交付文件

| 文件 | 用途 |
| --- | --- |
| [`tang_changan_fullscale_96x85km.blend`](tang_changan_fullscale_96x85km.blend) | 可继续编辑的 Blender 工程；默认保留全城斜俯相机，并附正射、宫苑和含元殿近景相机。 |
| [`tang_changan_fullscale_96x85km.glb`](tang_changan_fullscale_96x85km.glb) | 游戏引擎静态场景导出，含环境网格与材质；不包含相机、灯光和地图文字标签。 |
| [`tang_changan_fullscale_topdown.png`](tang_changan_fullscale_topdown.png) | 全城正射标注总览。 |
| [`tang_changan_fullscale_3d.png`](tang_changan_fullscale_3d.png) | 郭城加东北外接大明宫的斜俯总览。 |
| [`tang_changan_damingpalace_closeup.png`](tang_changan_damingpalace_closeup.png) | 大明宫宫苑近景。 |
| [`tang_changan_damingpalace_axis_player_scale.png`](tang_changan_damingpalace_axis_player_scale.png) | 含元殿中轴及侧院的游戏尺度图。 |
| [`tang_changan_hanyuan_low_oblique.png`](tang_changan_hanyuan_low_oblique.png) | 含元殿低空斜俯细节图。 |
| [`tang_changan_outer_wall_gate_detail.png`](tang_changan_outer_wall_gate_detail.png) | 外郭城门、巡墙道、垛口与敌台的低空近景核验图。 |
| [`build_fullscale_map.py`](build_fullscale_map.py) | 可从头生成模型、预览和 GLB 的 Blender Python 脚本。 |

城墙中心线仍按约 **9.6 × 8.5 公里**定位；为保证游戏总览可读，模型采用 28 m 夯土墙身、42 m 石质基座、36 m 巡墙顶道、约 16 m 节奏的双侧垛口，以及 38 座、约 800 m 节奏的敌台。上述墙高、垛口和敌台均属**游戏表达**，不作为考古测绘尺寸。

在 Blender 中打开 `.blend` 即可继续编辑；当前工程主视图保持在包含全城和城外大明宫的斜俯相机。GLB 可导入支持 glTF 2.0 的游戏引擎，作为静态环境底图继续添加碰撞、导航、任务逻辑和最终美术资源。
