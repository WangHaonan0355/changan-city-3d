import concurrent.futures
import json
import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"  # user-requested Flash model only
CONTEXT = """正在修订一份 Blender 唐长安全比例游戏地图（外郭城 9.6×8.5 km、108 坊、大明宫在东北城外，1 BU=1m）。用户反馈总览几乎看不到水，并问到曲江池与城内河渠，以及大明宫城墙为何不同。
已打开来源：史念海《长安八水——汉唐长安城与生态环境》 https://www.unesco-hist.org/index.php?r=article/info&id=2252 。其文述唐代引潏水永安渠、清明渠，浐水龙首渠、义谷水黄渠，黄渠注入曲江并从曲江溢出至西北附近诸坊；另有西市—大明宫太液池漕渠。其中特别强调“八水绕长安”是城外区域水系，不能把八水都画进城市。大明宫由黄土夯筑；南宫墙与郭城北墙共用一段，公开报道称露地墙根厚约9.8m，共用北城墙对照段；东/北/西宫墙约10.5m，包砖主要在门处：https://news.qq.com/rain/a/20210508A09UZL00 。一篇大众文章给曲江池约1.7km南北、0.6km东西的历史范围，但不是本图的实测考古平面：https://www.sohu.com/a/364377836_662487 。当前曲江池模型只是一个约280×209m的小规则水面，位于东南方向；大明宫墙面材质呈红色，外郭墙是夯土灰褐色。现有边界：保留108坊及全城主要几何，所有新增路线视为“游戏重建/低置信”，明确不声称考古精确定位。
"""
ROLES = [
    ("唐长安水系史地研究者", "依据给出的已读来源，提炼最稳妥的城内渠系表达策略：哪些渠道可标名、相对走向/去向如何描述，哪些只应画成含糊示意；针对曲江池尺度与黄渠两端水路给出有边界的建议。特别避免把八水画入城内、避免将推定路线写成实测。"),
    ("Blender 城市地图技术美术", "针对现有1 BU=1m、超大单体街区与GLB静态场景，建议一个轻量、可开关、易导出的水网增量方案：水面层/河渠几何、水面深度、材质、如何减少与108坊步行空间碰撞。另建议宫墙与外郭城夯土墙的统一视觉处理。"),
    ("游戏环境艺术与可读性设计师", "提出不牺牲现有城市网格和步行空间前提下，让全城正射/斜俯总览明显‘有水’的构图方案；说明如何使曲江池成为东南地标、使其它主要渠道清楚但不夸张；区分考据依据与游戏推定。"),
]
def ask(item):
    role, question = item
    response = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "thinking": {"type": "disabled"},
            "max_tokens": 700,
            "messages": [
                {"role": "system", "content": f"你是资深{role}。请用中文给出简洁、可执行且证据边界清楚的建议；你不能声称已经修改了模型。"},
                {"role": "user", "content": CONTEXT + "\n\n专项问题：" + question},
            ],
        },
        timeout=120,
    )
    response.raise_for_status()
    text = response.json()["choices"][0]["message"].get("content", "").strip()
    if not text:
        raise RuntimeError(f"{role}: empty response")
    return role, text

with concurrent.futures.ThreadPoolExecutor(max_workers=len(ROLES)) as executor:
    results = list(executor.map(ask, ROLES))
output_path = "/workspace/changan_fullscale/deepseek_water_walls_review.md"
with open(output_path, "w", encoding="utf-8") as handle:
    handle.write("# 长安水系与大明宫墙体增量审阅（DeepSeek Flash）\n\n")
    handle.write("\n\n".join(f"## {role}\n\n{content}" for role, content in results) + "\n")
print(json.dumps({"model": MODEL, "collaborators": len(results), "path": output_path}, ensure_ascii=False))
