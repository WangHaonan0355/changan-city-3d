import concurrent.futures, json, os, requests

API_KEY = os.environ["DEEPSEEK_API_KEY"]
API_URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-flash"  # Only the user-requested Flash model.
CONTEXT = """唐长安自由探索地图 v2，Blender 1 BU=1m。全城9.6×8.5km，108坊、4620院落、约19183栋坊屋、唯一GameID，但房屋几何目前共用18个低模原型。建筑已有夯土/木构/屋顶轮廓、部分门窗格、檐线；院落有矮墙门、巷网，少量井、树和市铺茶桌。用户反馈大致轮廓已有，希望尽可能精细。必须保留v2不动并输出新版本。要提高步行近景丰富度、模型辨识度和性能：考虑共享网格细节、屋瓦/檐口/门窗/构件、院落日常道具、铺市陈设、巷面微细节、材质与分层LOD；避免假称房屋坐标是考古事实，全部称游戏重建/推定。场景将导出GLB且保持玩家可穿行空间，Blender工程要便于检查。"""
ROLES = [
 ("Blender程序化建模技术美术", "针对本项目已有18个共享屋体网格、19k实例，设计一轮可控开销的细节升级清单；指出怎样把屋瓦、屋脊、檐口、椽子、门窗格等增量加到共享mesh并兼容缩放。给明确几何/性能建议，不写代码。"),
 ("环境美术与场景叙事设计师", "为步行近景提出一套院落、市肆、巷道的高辨识度细节层级；从玩家视点指出每种细节放哪里、哪些可重复、怎样避免无意义堆物和挡路。"),
 ("游戏关卡优化师", "根据108坊、4620院落、约19k房屋与静态GLB，给低成本、高观感且保持自由穿行的细节升级优先级、LOD/可见性建议和验收标准。"),
]
def ask(item):
 role, question=item
 r=requests.post(API_URL,headers={"Authorization":f"Bearer {API_KEY}","Content-Type":"application/json"},json={"model":MODEL,"thinking":{"type":"disabled"},"max_tokens":650,"messages":[{"role":"system","content":f"你是资深{role}。用中文简洁给可执行建议。不能声称修改了项目。注意历史证据边界。"},{"role":"user","content":CONTEXT+"\n\n专项问题："+question}]},timeout=120)
 r.raise_for_status(); data=r.json(); text=data["choices"][0]["message"].get("content","").strip()
 if not text: raise RuntimeError(f"{role}: empty reply")
 return role,text
with concurrent.futures.ThreadPoolExecutor(max_workers=len(ROLES)) as pool:
 results=list(pool.map(ask,ROLES))
out="/workspace/changan_fullscale/deepseek_detail_review.md"
with open(out,"w",encoding="utf-8") as f:
 f.write("# 自由探索地图细节深化专项协作审阅（DeepSeek Flash）\n\n"+"\n\n".join(f"## {role}\n\n{body}" for role,body in results)+"\n")
print(json.dumps({"model":MODEL,"roles":len(results),"path":out},ensure_ascii=False))
