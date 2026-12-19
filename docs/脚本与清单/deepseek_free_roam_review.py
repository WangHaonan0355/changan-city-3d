import concurrent.futures
import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"  # User explicitly asked that all DeepSeek collaborators use Flash.
CONTEXT = """项目：唐长安全城尺度自由探索游戏地图，Blender，1 BU=1m。现有城郭约9.6×8.5km、108个坊、宫城/皇城、东市西市、大明宫等基础骨架。旧坊模型每坊仅一个合并代理网格，无法逐屋检查或编辑。用户明确要求细化每一区域和每栋房屋。计划保留已定全城尺度和坊数，建设可编辑、密集、可读的坊内巷网、院落墙门、独立ID房屋模型、市场商铺与公共地块细节，并生成可审阅清单。历史证据只足以支撑总体格局及少量遗址；多数坊内房屋的精确坐标并非考古事实，因此所有宅院/房屋的落位必须标成“游戏推定/重建”，不声称精确复原。学术文章 Heng Chye Kiang (2014) 将坊区分类与居住密度、宅地分割、住宅院落类型联系起来；新华社2024报道也指出多数坊址与细节很难精确描述。"""
ROLES = [
    ("住宅区规划师", "建议一套可适用于108个坊的有差异街巷—院落—房屋布局系统；说明怎样形成密度变化、可探索路径，避免把推定布局说成史实。"),
    ("唐代建筑模块设计师", "提出低多边形唐代民居/门屋/侧屋/商铺的可识别但节制的逐屋形制组件，重点是屋顶、门窗、院落面向和少量层级，不要虚构精确尺寸。"),
    ("游戏关卡设计师", "针对9.6×8.5km城市，提出玩家步行探索的巷道层级、坊门入口、视线锚点、区域密度对比和可导航方法。"),
    ("Blender技术美术", "给出10k左右独立房屋对象的高效可维护组织、实例化/材质、批量GLB导出和验证建议，须让房屋保留唯一ID与区域属性。"),
]

def ask(item):
    role, task = item
    r = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "thinking": {"type": "disabled"},
            "max_tokens": 800,
            "messages": [
                {"role": "system", "content": f"你是资深{role}。用中文给短而可执行的建议，不要声称已修改文件；历史推定内容必须明确区分史实。"},
                {"role": "user", "content": CONTEXT + "\n\n专项问题：" + task},
            ],
        }, timeout=90)
    r.raise_for_status()
    data = r.json()
    text = data["choices"][0]["message"].get("content", "").strip()
    if not text:
        raise RuntimeError(f"{role} returned empty content")
    return role, text

with concurrent.futures.ThreadPoolExecutor(max_workers=len(ROLES)) as pool:
    results = list(pool.map(ask, ROLES))

out_path = "/workspace/changan_fullscale/deepseek_free_roam_review.md"
text = "# 深化方案专项协作审阅（DeepSeek Flash）\n\n" + "\n\n".join(f"## {role}\n\n{content}" for role, content in results) + "\n"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(text)
print(text)
print(f"REVIEW_PATH={out_path}")
