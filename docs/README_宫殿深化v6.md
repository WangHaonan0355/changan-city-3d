# 唐长安 v6｜太极宫与大明宫局部深化

## 交付

- `tang_changan_free_explore_v6_palaces.blend`：基于 v5 的可编辑增量工程；v5 原文件保持不变。
- `tang_changan_free_explore_v6_palaces.glb`：Draco 压缩 GLB，包含可见静态网格和对象证据属性。
- `tang_changan_v6_taiji_cinematic.png`：太极宫低机位轴线电影帧。
- `tang_changan_v6_daming_cinematic.png`：大明宫含元殿高台电影帧。
- `palace_expansion_v6_manifest.json`：范围、输出、来源和证据边界清单。
- `deepseek_palace_design_review.md`：4 位并行协作者审阅（仅 deepseek-flash）。

## 场景内容

- **太极宫**：保留现有宫城/皇城外墙与南部官署 v5 几何；细化承天门、前朝仪门、太极殿、两仪殿、甘露殿、配殿、廊庑、水庭和内苑树木。正式序列保持“承天门—太极殿—两仪殿—内廷”的可读节奏。
- **大明宫**：继续位于外郭城东北侧城外；共享南侧外郭北墙，不重复建墙。重建非共用夯土宫墙、丹凤门、含元殿高台和龙尾道、翔鸾/栖凤两侧楼阁意象、宣政殿、紫宸殿、太液池岛屿与岸边水榭。
- 两个宫苑都使用独立集合；旧宫殿代理移入 `00_V5_旧宫殿低模代理_保留可回退_不导出`，可在 Blender 中取消集合隐藏进行比对。

## 考古/复原边界

公开资料支持主要殿名、功能和空间序列；大明宫外置位置、共享南墙、含元殿的轴线地位与高台意象、北部太液池均作为场景锚点。所有逐殿精确坐标、开间数、柱网、屋顶形式、斗栱、颜色/金饰、台基具体标高与边界、园林岸线、岛形及配殿位置，均为电影化游戏复原，不应解释为遗址精确测绘。对象按 `Evidence`、`Confidence`、`EvidenceNote`、`SourceRef` 与 `GameID` 标记。

## 主要来源

1. 中国文化研究院，张珂《美轮美奂的唐三宫》（2020）：<https://chiculture.org.hk/sc/china-five-thousand-years/3442>。支持太极宫和大明宫的主要殿名、功能/序列和大明宫北部园林描述；不提供本模型的逐殿测绘坐标。
2. 文化和旅游部《唐大明宫含元殿遗址保护工程全面竣工》（2005）：<https://www.mct.gov.cn/whzx/whyw/201112/t20111201_707767.htm>。支持含元殿作为大明宫中轴第一座正殿、遗址保护与大朝会背景；文中提到殿址面积约 7 万平方米，模型没有把该报道数字等同于建筑净占地或复原建筑精确尺寸。
3. 大明宫墙基与水系统来源摘记：`research_water_walls_sources.md`、`daming_sources.md`。宫墙夯土和公开墙基数据为材质/边界参考；模型的可见墙高、墙顶、垛口均是游戏尺度。

## 复现

```bash
blender -b `tang_changan_free_explore_v5_water_system.blend` --python `build_palace_expansion_v6.py`
```

该脚本另存 v6，不覆盖 v5；生成两张电影近景、v6 Blend、压缩 GLB、JSON 清单。
