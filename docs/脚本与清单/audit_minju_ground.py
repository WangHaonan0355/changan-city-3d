import bpy, collections, json, re

BLEND = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_45_aiuv.blend'
OUT = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/minju_ground_audit.json'

bpy.ops.wm.open_mainfile(filepath=BLEND)

m = bpy.data.materials.get('MINJU_STD_地面_亮')
users = [o for o in bpy.data.objects if o.type == 'MESH' and any(s.material == m for s in o.material_slots)]
print('AUD3 total_objects', len(users), flush=True)

# 按对象名后缀归类（去掉编号前缀）
suffix = collections.Counter()
for o in users:
    nm = re.sub(r'^[A-Za-z0-9\-]+_', '', o.name)
    suffix[nm] += 1
print('AUD3 suffixes', suffix.most_common(30), flush=True)

# 地面语义候选
GROUND_WORDS = ['地面', '路径', '庭院', '地块', '铺地', '场', '台阶', '散水', '甬道']
cand = [o for o in users if any(w in o.name for w in GROUND_WORDS)]
non = [o for o in users if not any(w in o.name for w in GROUND_WORDS)]
print('AUD3 ground_semantic', len(cand), 'other', len(non), flush=True)
print('AUD3 cand_sample', [o.name for o in cand[:12]], flush=True)
print('AUD3 other_sample', [o.name for o in non[:12]], flush=True)

# 这些候选对象上，该材质覆盖了哪些槽，槽里还有哪些别的材质
slot_ctx = collections.Counter()
for o in cand[:400]:
    for s in o.material_slots:
        if s.material:
            slot_ctx[s.material.name] += 1
print('AUD3 cand_slot_mats', slot_ctx.most_common(12), flush=True)

# 检查候选对象的 mesh 是否共享（共享则必须用 slot.link='OBJECT'）
shared = sum(1 for o in cand if o.data.users > 1)
print('AUD3 cand_shared_mesh', shared, 'of', len(cand), flush=True)

# 该材质在同一 mesh 上是否同时用于非地面面（同槽混合）
print('AUD3 mat_users_datablock', m.users, flush=True)

json.dump({'total': len(users), 'ground_semantic': len(cand), 'other': len(non),
           'suffixes': suffix.most_common(30),
           'cand_sample': [o.name for o in cand[:40]],
           'other_sample': [o.name for o in non[:40]],
           'cand_slot_mats': slot_ctx.most_common(20)},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('AUD3 DONE', flush=True)
