import bpy, json
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_55_temple_axis.blend'
bpy.ops.wm.open_mainfile(filepath=SRC)

AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺',
           '西明寺', '含元殿', '太极宫', 'V9_', 'V10_', 'V7_', 'V6_', 'MAT_DY_', 'EXT_CC0', 'IL_', 'DM_']
KEEP_KEYS = ['坊墙', '地台', '路网', '地面', '巷', '树', '渠', '水']

def is_ai(n):
    return any(k in n for k in AI_KEYS)

def is_keep(n):
    return n.startswith('TH_') or any(k in n for k in KEEP_KEYS)

# 寺院用地（w × d，可选 y 偏移）
SITES = [
    ('S01', '大兴善寺', 1200.0, -2266.67, 620, 430, 0.0, '史载尽占靖善坊一坊'),
    ('S02', '大慈恩寺', 2000.0, -2266.67, 600, 450, 0.0, '史载占晋昌坊之半'),
    ('S03', '荐福寺',   1200.0, -1133.33, 620, 300, -80.0, '史载占开化坊南半'),
    ('S04', '青龙寺',   3600.0, -2266.67, 460, 310, 0.0, '史载占新昌坊四分之一'),
    ('S05', '西明寺',  -2800.0,   566.67, 440, 300, 0.0, '史载占延康坊四分之一'),
]

print('=== 各寺院用地内的民居存量 ===', flush=True)
plan = []
for code, name, cx, cy, w, d, dy, note in SITES:
    y0 = cy + dy
    x_min, x_max = cx - w / 2, cx + w / 2
    y_min, y_max = y0 - d / 2, y0 + d / 2
    victims, kept = [], []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if is_ai(o.name) or is_keep(o.name):
            if is_ai(o.name):
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
                mx = sum(p.x for p in bb) / 8; my = sum(p.y for p in bb) / 8
                if x_min <= mx <= x_max and y_min <= my <= y_max:
                    kept.append(o.name)
            continue
        if len(o.data.polygons) > 60000:
            continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mx = sum(p.x for p in bb) / 8; my = sum(p.y for p in bb) / 8
        if x_min <= mx <= x_max and y_min <= my <= y_max:
            victims.append(o.name)
    print('P %s %-6s 占地 %dx%d 待清 %d 栋，保留AI资产 %d 个: %s'
          % (code, name, w, d, len(victims), len(kept), kept[:4]), flush=True)
    plan.append({'code': code, 'name': name, 'x_min': x_min, 'x_max': x_max,
                 'y_min': y_min, 'y_max': y_max, 'w': w, 'd': d, 'note': note,
                 'victims': victims, 'kept_ai': kept})

tot = sum(len(p['victims']) for p in plan)
print('TOTAL_VICTIMS', tot, flush=True)
json.dump([{k: v for k, v in p.items() if k != 'victims'} | {'victim_count': len(p['victims'])}
           for p in plan],
          open('F:/WorkBuddy/2026-10-25-14-44-10/agent_room/precinct_plan.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('DONE', flush=True)
