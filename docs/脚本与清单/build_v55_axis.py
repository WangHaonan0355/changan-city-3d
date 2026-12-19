import bpy, json
from mathutils import Vector, Euler

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_54_foguang_final.blend'
DST = PROJ + 'tang_changan_free_explore_v10_55_temple_axis.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
GROUND_Z = 2.13
RAD = 3.141592653589793 / 180.0

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

# ---------- 1) 清掉上一版错误摆放的 FH_ 对象（保留已对齐的 tang_* 材质与网格） ----------
old = [o for o in bpy.data.objects if o.name.startswith('FH_')]
print('REMOVING_OLD', len(old), flush=True)
for o in old:
    bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if c.name.startswith('FH_'):
        bpy.data.collections.remove(c)

# 取每个部件的原始网格与相对变换（从已存在的网格数据重建）
PART_MESH = {}
for me in bpy.data.meshes:
    if me.name in ('foguang_deck', 'foguang_dougong', 'foguang_jiaoliang', 'foguang_latt',
                   'foguang_rafter', 'foguang_ridge', 'foguang_stone', 'foguang_tile',
                   'foguang_wall', 'foguang_wood'):
        PART_MESH[me.name] = me
    elif me.name.startswith('FH_low_foguang_'):
        PART_MESH[me.name] = me
print('MESH_FULL', sorted(k for k in PART_MESH if not k.startswith('FH_low')), flush=True)
print('MESH_LOW ', sorted(k for k in PART_MESH if k.startswith('FH_low')), flush=True)

# 原始局部偏移（来自 tang_hall.blend 实测）
LOCAL = {
    'foguang_deck': (0.0, 0.0, 0.0),
    'foguang_dougong': (8.83, -17.0, 6.43),
    'foguang_jiaoliang': (0.0, 0.0, 0.0),
    'foguang_latt': (6.43, 16.98, 2.33),
    'foguang_rafter': (0.0, 0.0, 0.0),
    'foguang_ridge': (0.0, 0.0, 0.0),
    'foguang_stone': (8.83, -17.0, 1.36),
    'foguang_tile': (0.0, 0.0, 0.0),
    'foguang_wall': (0.0, 0.0, 0.0),
    'foguang_wood': (8.83, -17.0, 1.36),
}

# ---------- 2) 净空检查（轴向搜索：只沿中轴前后移动，不横向漂移） ----------
def clear_at(x, y, half_w, half_d):
    pts = []
    for dx in (-half_w, 0, half_w):
        for dy in (-half_d, 0, half_d):
            pts.append((x + dx, y + dy))
    hits = 0
    for px, py in pts:
        ok, loc, nrm, idx, obj, mat = sc.ray_cast(dg, Vector((px, py, 400.0)), Vector((0, 0, -1)))
        if ok and loc.z > 2.6:
            hits += 1
    return hits

def find_axis_spot(px, py, half_w, half_d, ymin, ymax):
    """沿中轴 x=px 从 ymin 到 ymax 找第一个净空位置，优先靠近塔"""
    best = None
    for dy in range(ymin, ymax, 6):
        y = py + dy
        if clear_at(px, y, half_w, half_d) == 0:
            best = y
            break
    return best

# ---------- 3) 重建 ----------
coll = bpy.data.collections.new('TH_唐殿_寺院大殿原型')
sc.collection.children.link(coll)

def place(tag, x, y, rot_deg, scale, low):
    rad = rot_deg * RAD
    rmat = Euler((0, 0, rad), 'XYZ').to_matrix()
    for pname, me_full in PART_MESH.items():
        base = pname
        if low:
            if not pname.startswith('FH_low_foguang_'):
                continue
            base = pname.replace('FH_low_', '')
        else:
            if pname.startswith('FH_low_'):
                continue
        if base not in LOCAL:
            continue
        off = rmat @ (Vector(LOCAL[base]) * scale)
        ob = bpy.data.objects.new('TH_%s_%s' % (tag, base.replace('foguang_', '')), me_full)
        ob.location = Vector((x, y, GROUND_Z)) + off
        ob.rotation_euler = Euler((0, 0, rad), 'XYZ')
        ob.scale = (scale, scale, scale)
        coll.objects.link(ob)

# 各寺：塔坐标（沿用项目既有 AI 塔位）、占坊比例
SITES = [
    # name, pagoda_x, pagoda_y, 配殿半开间, 说明
    ('D01', 1200, -2267, 95, '大兴善寺（尽占一坊）'),
    ('D02', 2000, -2267, 78, '大慈恩寺（占半坊）'),
    ('D03', 1200, -1133, 70, '荐福寺（占南半坊）'),
    ('D04', 3600, -2267, 55, '青龙寺（占四分之一坊）'),
    ('D05', -2800, 567, 55, '西明寺（占四分之一坊）'),
]

log = []
for tag, px, py, hall_off_x, label in SITES:
    hy = find_axis_spot(px, py, 18.0, 30.0, -60, -320)
    if hy is None:
        hy = py - 110
        note = 'no-free-spot, fallback'
    else:
        note = 'axis-clear'
    # 主殿：立面朝南
    place(tag + '_MAIN', px, hy, -90, 1.0, False)
    # 东西配殿：立面朝内（东配殿朝西=180°，西配殿朝东=0°）
    place(tag + '_EAST', px + hall_off_x, hy - 5, 180, 0.52, True)
    place(tag + '_WEST', px - hall_off_x, hy - 5, 0, 0.52, True)
    log.append({'code': tag, 'temple': label, 'axis_x': px, 'hall_y': hy,
                'pagoda_y': py, 'side_half': hall_off_x, 'status': note})
    print('PLACED', tag, label, 'axis_x', px, 'hall_y', hy, note, flush=True)

# ---------- 4) 校验 ----------
fh = [o for o in coll.objects if o.type == 'MESH']
print('ASSERT_objs', len(fh), 'unique_meshes', len(set(o.data.name for o in fh)), flush=True)
print('ASSERT_faces', sum(len(o.data.polygons) for o in fh), flush=True)

# 主殿立面朝向校验：取主殿 ridge 网格，确认立面法线方向
for tag, *_ in SITES:
    ob = bpy.data.objects.get('TH_%s_MAIN_wall' % tag)
    if ob:
        print('ASSERT_rot', tag, round(ob.rotation_euler.z / RAD, 1), flush=True)

json.dump(log, open(WORK + 'temple_axis_placement.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
print('DONE', flush=True)
