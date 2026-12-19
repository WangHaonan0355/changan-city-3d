import concurrent.futures
import json
import os
import requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"
ROOT = "/workspace/changan_fullscale"
CONTEXT = """现有 Blender 工程 /workspace/changan_fullscale/tang_changan_free_explore_v8_cinematic.blend：唐长安全城约 9.6×8.5 km、108 坊、约 19,482 栋住宅、4,620 个院落，1 Blender Unit=1m，约 27k 对象；太极宫位于宫城内，大明宫在东北城外并沿用既定北郭南界关系。已有东西市、坊宅街巷、水系、POI、四条路线和 12 个流式区块元数据，但 GLB 还是静态模型，没有引擎碰撞/NavMesh/动画。V8 宫殿近景仍是低模大屋顶/简单柱廊，城市街坊作为巨幅总览偏沙盘与空旷，用户明确要求超大、可探索、尽量超精细且电影级画质。只能建议基于现有 v8 另存新增版本，严禁覆盖原版；证据边界：历史名称/大体关系为文献锚点，具体殿宇尺寸/木构/铺地/园林/服饰/路线细节需标作低置信度游戏重建。反馈务必具体到能用 Blender Python 批量合批、性能可控、保持步行通道的步骤，不要声称自己修改了文件，不要泛泛鼓励。"""
ROLES = [
    ("唐代宫殿建筑视觉顾问", "针对太极宫和大明宫的近景主体，给出最重要的 8-12 个几何升级项：屋面曲线/瓦片/脊饰、斗栱、椽望、梁架、门窗和彩画、台基、龙尾道/双阁、庭院可读性；区分历史锚点和游戏重建，并建议怎样合批。"),
    ("开放世界环境美术指导", "用户要 9.6×8.5km 可探索、超细节城市。基于当前每坊屋宅已经很多、全城总览像沙盘且空旷，列出提升步行场景信息密度的 10 个具体高回报系统（市集、路面、院落、渠桥、树木、地标等），指出适合放置的 POI 节点和不要挡住的穿行空间。"),
    ("Blender技术美术与游戏优化师", "针对 27k 对象、约19k房屋的 Blender 项目，提出可执行的合批/共享mesh/LOD/批处理和静态GLB导出优化，清晰拆分远景与近景资源及引擎交接需要的碰撞/导航/12块流式元数据。重点警告可能失败的地方。"),
    ("电影摄影和灯光指导", "给出太极宫、大明宫、东西市、坊区街巷、全城概览五类镜头的具体机位/镜头焦距/日夜或晨昏/关键光和雾/材质色彩建议，目标超写实电影氛围但不宣称历史定论，并兼顾高分辨率静帧渲染耗时。")
]

def ask(item):
    role, task = item
    r = requests.post(API_URL,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={"model": MODEL, "thinking": {"type": "disabled"}, "max_tokens": 1000,
              "messages": [
                  {"role": "system", "content": f"你是资深{role}。用简体中文提供具体、简洁、可执行建议；不虚构史料，不宣称执行。"},
                  {"role": "user", "content": CONTEXT + "\n\n专项问题：" + task}
              ]}, timeout=120)
    r.raise_for_status()
    data = r.json()
    text = data["choices"][0]["message"].get("content", "").strip()
    if not text:
        raise RuntimeError(f"{role}: empty reply")
    return role, text

with concurrent.futures.ThreadPoolExecutor(max_workers=len(ROLES)) as pool:
    results = list(pool.map(ask, ROLES))
out = os.path.join(ROOT, "deepseek_v9_cinematic_world_review.md")
with open(out, "w", encoding="utf-8") as f:
    f.write("# 唐长安全城 V9 深化并行顾问审阅（DeepSeek Flash only）\n\n")
    f.write("\n\n".join(f"## {role}\n\n{text}" for role, text in results) + "\n")
print(json.dumps({"model": MODEL, "reviewers": len(results), "path": out}, ensure_ascii=False))
