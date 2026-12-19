# 唐长安自由探索地图 v4｜坊巷地表深化

本版从 v3 细节版另存生成；v3 文件保持不变，仍可回退。场景继续使用 **1 Blender 单位 = 1 米**，保留 108 坊、4,620 院落、19,183 栋坊内房屋及其 GameID。

## 本轮新增

- 每坊 1 个合批视觉层，共 **108 个坊级批次**；不逐段创建大量独立对象。
- 主巷、十字横巷外侧的间断浅排水/沉积线；支巷外沿少量视觉线段。
- 主巷局部双辙磨耗、支巷零星夯土磨耗和贴地补石面片。
- 所有细节均为贴地视觉面片（约 4 mm 高差），`Collision=none_visual_only`；不移动或替换 v3 步行网格、院门、院墙、房屋或巷道净宽。Unity 内仍需单独生成碰撞、NavMesh 与 LOD。
- 新增细节统一标注 `Evidence=C_game_reconstruction`、`Confidence=low`；它们是游戏美术推定，不是考古实测、考古复原或史实定位。

## 文件

- `tang_changan_free_explore_v4_streetscape.blend`：可编辑工程，打开时聚焦街巷检查视角。
- `tang_changan_free_explore_v4_streetscape.glb`：Draco 压缩版（使用 `KHR_draco_mesh_compression`）。
- `tang_changan_free_explore_v4_streetscape_plain.glb`：无 Draco 的兼容导入版。
- `free_explore_manifest_v4.json`：继承 v3 清单并记录 v4 新增范围、计数、证据标签和路径。
- `free_explore_v4_streetscape_registry.csv`：逐坊新增地表批次、面数和组件计数。
- `tang_changan_free_explore_v4_street_preview.png`：街巷交叉口近景检查图。
- `build_free_explore_v4_streetscape.py`：可重复运行的 Blender 构建脚本。

## 边界与下一步

本版没有声称每条巷沟、车辙或铺补石的位置来自考古材料。当前是可编辑的静态游戏场景；引擎中的导航网格、碰撞层、遮挡/LOD、屋顶隐藏与交互仍需在 Unity 等引擎中单独配置。
