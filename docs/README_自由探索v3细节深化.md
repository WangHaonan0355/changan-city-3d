# 唐长安自由探索地图 v3｜细节深化版

本版由 v2 开放资产版另存生成，未覆盖 v2。场景仍按 1 Blender 单位 = 1 米，保留 108 坊、4,620 院落、逐屋 GameID、东市/西市与既有 CC0 资产。

## 本轮新增

- **共享屋型精雕**：将 14 个原始共享屋型升级为 42 个共享细节网格变体；每栋仍保留原 GameID，按稳定哈希分配不同屋瓦节奏。增加瓦垄/瓦缝、分段正脊、脊端饰、檐口板、椽木/檐下斜撑、木柱分间、窗棂横档与开启窗板、门板外开、门钉/铺首感金属件。
- **院落细节**：逐院新增墙头压顶、门柱盖石、门槛、4块低起伏踏石、1大1小陶器；约四成院落额外得到竹筐、柴堆或石臼之一。全部合批为每坊一个细节对象，保留路径与门洞。
- **东市/西市**：铺面新增条纹棚布、支柱、无文字招牌、柜台小陶器/货碗；沿铺檐加货坛与货篮，摊位货篮贴边放置，保留中央通道。
- **可追溯与性能**：新增对象和注册表标注 `C_game_reconstruction` / `low`；不把逐户坐标或装饰说成考古事实。屋面细节在共享 mesh 上，院落与市肆小物按坊/市场合批，减少独立节点膨胀。

## 导出体积与导入

主 GLB 使用 `KHR_draco_mesh_compression` 和 16 位位置量化以控制全城细节体积；请确认目标引擎/查看器支持该扩展。需要无扩展兼容时使用 `tang_changan_free_explore_v3_detail_plain.glb`。

## 验收边界

新文件为 Blender 可编辑工程与静态 GLB；入口保持敞开，路径上的踏石与地面齐平。GLB 仍需在游戏引擎内配置碰撞、NavMesh、LOD/遮挡、室内屋顶隐藏与交互逻辑。本轮并未虚构建筑铭文或未经核实的唐代商号。

### 文件

- `tang_changan_free_explore_v3_detail.blend` / `tang_changan_free_explore_v3_detail.glb`：v3 细节版工程 / Draco 压缩引擎导入；`tang_changan_free_explore_v3_detail_plain.glb`：不压缩兼容版（若已生成）。
- `free_explore_v3_detail_registry.csv`：逐院新增细节、坐标、证据级别清单。
- `tang_changan_free_explore_v3_courtyard_detail.png` / `tang_changan_free_explore_v3_market_detail.png`：院落近景 / 市肆近景检查图。
- `free_explore_manifest_v3.json`：更新版机器可读清单。
