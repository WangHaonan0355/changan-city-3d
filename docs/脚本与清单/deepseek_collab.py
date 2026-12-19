import concurrent.futures
import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"
CONTEXT = """我们在制作唐长安全城尺度的 Blender 3D 游戏地图。已确定外郭城工作边界约 9.6×8.5 km，1 Blender Unit=1m，11 条南北主街与14条东西主街形成网格；场景需有108个坊区、东市和西市、太极宫/宫城与皇城、大明宫、外郭城墙门楼、密集坊宅/院墙/巷道、绿地寺院、水景与城市主轴。此图是历史考据分层的游戏环境原型：城郭骨架和尺度尽量忠于公开研究；具体坊内街巷/宅院/部分地标坐标明确标作游戏推定；最终交付 .blend、适合引擎导入的 .glb 和总览预览图。用户反馈此前4×4km切片太粗糙，明确要求原比例和更像游戏地图。请勿把任何推定坐标说成考古实测。"""
ROLES = [
    ("城市规划审阅", "从尺度、坊区计数、路网连续性、宫城/皇城/市场/大明宫相对布局角度，指出 3-5 个最重要的实现检查点和最容易产生的错误。简洁、可执行。"),
    ("游戏关卡设计", "从游戏地图可玩性角度，设计 4-6 条能读懂的主路线/地标串联、边界入口与空间节奏；强调哪些关卡细节最能让地图不再像空白沙盘。不要虚构史实坐标。"),
    ("美术指导", "为这张全城唐代长安低多边形游戏地图提出一套统一的视觉分层：颜色、屋顶与墙体材质、城市轮廓、重点地标比例、如何让总览图一眼可读。给可直接建模的具体建议。"),
    ("Blender与引擎优化", "评估 Blender 程序化建模和 GLB 导出，给出适合这张 9.6×8.5km 静态环境的对象/合批分层、游戏导入、细节密度控制、验证清单。避免不现实的工作量。"),
]

def ask(item):
    role, task = item
    response = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "thinking": {"type": "disabled"},
            "max_tokens": 900,
            "messages": [
                {"role": "system", "content": f"你是独立的资深{role}。只给简洁、可执行的中文审阅建议，不要泛泛鼓励，不要声称已修改文件。"},
                {"role": "user", "content": CONTEXT + "\n\n你的专项任务：" + task},
            ],
        }, timeout=90)
    response.raise_for_status()
    data = response.json()
    choice = data["choices"][0]
    content = choice["message"].get("content") or ""
    if not content.strip():
        raise RuntimeError(f"{role} returned empty content; finish_reason={choice.get('finish_reason')}")
    return role, content.strip()

with concurrent.futures.ThreadPoolExecutor(max_workers=len(ROLES)) as pool:
    results = list(pool.map(ask, ROLES))

output = "# DeepSeek Flash 并行评审\n\n" + "\n\n".join(f"## {role}\n\n{text}" for role, text in results) + "\n"
out_path = "/workspace/changan_fullscale/deepseek_review.md"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(output)
print(output)
print(f"REVIEW_PATH={out_path}")
