# 长安坊区细化的外部依据与边界

- Heng Chye Kiang, “Visualizing Everyday Life in the City: A Categorization System for Residential Wards in Tang Chang’an,” *Journal of the Society of Architectural Historians* 73(1), 2014, pp. 91–117, [DOI: 10.1525/jsah.2014.73.1.91](https://doi.org/10.1525/jsah.2014.73.1.91). 论文摘要称长安住宅坊的内部结构此前研究不够充分，并按形态、面积和内容提出分类框架；讨论宅地分割、居住密度、住宅院落布局，并以永宁坊以及太平、醴泉、平康等坊作数字重建。它支持“不同坊应采用不同空间类型”的方法，不提供108坊逐栋房屋的实测坐标。
- 新华社《长安寻“坊”十四载》，2024-05-24，[原文](https://www.news.cn/local/20240524/175d23e65bcd411988ac6728942688d7/c.html)。报道介绍研究团队结合考古报告、文献和实地踏勘辨析坊址；受遗址保存与城市建设等限制，至今没有完整揭示一座坊的全部遗址，除已发掘并保护的点位外，许多坊的具体位置与细节只能大致描述。这是本项目不将程序生成的宅院坐标称为考古复原的直接理由。
- Chen et al., “A Case Study of Chang’an City in the Sui and Tang Dynasties,” *Remote Sensing* 15(12), 2023, [原文](https://www.mdpi.com/2072-4292/15/12/2962)。文中概述郭城约9.6 km × 8.5 km、宫城/皇城/外郭城层级及街道网格；用于城市尺度骨架参照。不同研究对于城界定义和局部街道宽度可能有差异，具体以项目现存底图的工作边界为准。

## 对模型的约束

城市尺度框架、宫城/皇城、市场与大明宫的层级属于较高可信度的底图参照；坊内支巷、院墙、院落类型、房屋数量、房屋形制变体、建筑坐标及非发掘地块的内部布置属于本项目的游戏推定。108个编号、8个实际含坊的游戏区域组、院落与房屋ID是编辑和关卡组织标识，不应被解释为历史坊名或考古坐标。


# 外部模型库筛选记录（2026-10-07）

本轮实际打开模型页与许可页；下列“唐代”判断仅针对页面提供的年代证据，不把风格相似等同于断代。

- **Poly Haven**：其[中国茶桌页面](https://polyhaven.com/a/chinese_tea_table)标为CC0，列示宽0.8米、约3K tris；[官方许可页](https://polyhaven.com/license)说明3D模型均为CC0，可商业使用、修改和分发，无需署名；[官方文件API](https://api.polyhaven.com/files/chinese_tea_table)提供1K glTF、bin和贴图直链，普通下载不要求登录。v2导入Blender实测模型包围盒约0.841×0.836×0.499米，2,508三角面。它是泛中国家具，没有唐代断代，仅作为游戏室内摆设。
- **OpenGameArt**：[Low-poly Tree页面](https://opengameart.org/content/low-poly-tree-1)标明CC0、OBJ/FBX，直接提供[OBJ压缩包](https://opengameart.org/sites/default/files/lowpoly_tree.zip)；[CC0说明](https://creativecommons.org/publicdomain/zero/1.0/deed.en)允许商业复制、修改与分发。v2合并导入并校正OBJ轴向后，实测包围盒约3.684×3.684×7.544米、248三角面；作为普通植被变体，不代表唐代园林考据。
- **Sketchfab**：[Chinese Temple](https://sketchfab.com/3d-models/chinese-temple-0ffd9067916642779ae1c270d083d77f)是泛中国寺庙，CC BY 4.0，页面约14.2K tris；[Chinese Pagoda](https://sketchfab.com/3d-models/chinese-pagoda-9368be07f47949e2b6eaa962ea9c58ad)同为泛中国造型但约542K tris；[Small Chinese Imperial Style Building](https://sketchfab.com/3d-models/small-chinese-imperial-style-building-631615777ba4421a98814559dc2d4c5a)带明/清宫廷风格标签且约682K tris。三者页面需Sketchfab账号下载，许可允许的集成/改编需要署名并链接许可；本轮未下载，不纳入场景。
- **Blend Swap**：[Chinese temple](https://blendswap.com/blend/24990)与[Chinese bridge](https://blendswap.com/blend/23566)页面标CC0但需免费账号下载；官方[站点说明](https://blendswap.com/about)写明免费用户每天最多5个下载。Temple作者提示部分物体顶点过多且网格不够干净。页面未给唐代断代，暂不纳入。
- **CGTrader**：[Free Chinese Ancient Architecture模型页](https://www.cgtrader.com/free-3d-models/architectural/other/chinese-ancient-architecture-ea6e7b11-e87d-49e0-b9b9-e4f37c7c2da7)有OBJ/glTF，官方[Royalty Free条款](https://help.cgtrader.com/hc/en-us/articles/360015124437-Royalty-Free-License)允许作为游戏内嵌资产，但页面/许可并未明确授予该候选的修改权；另一个低模寺庙页为收费模型。本轮因此不列为可用推荐。
- **OpenGameArt排除项**：[Modular Temple](https://opengameart.org/content/modular-temple-3d-models)具体页未标清许可；[Chinese Temple Tileset](https://opengameart.org/content/minimalist-chinese-temple-tileset)是2D PNG，不是3D建筑；许可不明确或媒介不符，均不下载。

实际已取得并校验1K茶桌glTF及其`.bin`、纹理依赖（依据官方API的MD5），以及OpenGameArt低模树zip。选取这些资产是为测试低模室内道具和植被变体，不代表任何具体唐代建筑形制。
