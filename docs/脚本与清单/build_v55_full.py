import bpy, json
from mathutils import Vector, Euler

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
CITY = PROJ + 'tang_changan_free_explore_v10_52_shadow.blend'
HALL = 'F:/WorkBuddy/2026-10-18-23-20-39/out/tang_hall.blend'
DST = PROJ + 'tang_changan_free_explore_v10_55_temple_axis.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'
RAD = 3.141592653589793 / 180.0
GROUND_Z = 2.13
DEC_RATIO = 0.12

bpy.ops.wm.open_mainfile(filepath=CITY)
sc = bpy.context.scene
print('CITY_OBJS', len(bpy.data.objects), flush=True)

# ---------- 1) 追加资产，记录对象名->网格 的映射 ----------
before = set(bpy.data.objects.keys())
with bpy.data.libraries.load(HALL, link=False) as (src, dst):
    dst.objects = [n for n in src.objects]
added = [o for o in bpy.data.objects if o.name not in before]
parts = [o for o in added if o.type == 'MESH' and not o.name.startswith('ground')]

PARTS = []
for o in parts:
    PARTS.append({'obj': o.name, 'mesh': o.data, 'loc': o.location.copy(),
                  'rot': tuple(o.rotation_euler), 'polys': len(o.data.polygons)})
    print('PART', o.name, '-> mesh', o.data.name, 'polys', len(o.data.polygons),
          'loc', [round(v, 2) for v in o.location], flush=True)

for o in list(added):
    bpy.data.objects.remove(o, do_unlink=True)

# ---------- 2) 配殿减面 ----------
low_by_obj = {}
for p in PARTS:
    me = p['mesh'].copy()
    tmp = bpy.data.objects.new('_tmpdec', me)
    sc.collection.objects.link(tmp)
    m = tmp.modifiers.new('d', 'DECIMATE')
    m.ratio = DEC_RATIO
    dg = bpy.context.evaluated_depsgraph_get()
    nm = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    nm.name = 'TH_low_' + p['obj']
    low_by_obj[p['obj']] = nm
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.meshes.remove(me)
    print('DEC', p['obj'], p['polys'], '->', len(nm.polygons), flush=True)

# ---------- 3) 材质对齐城市调色板 ----------
CITY_COL = {
    'tang_wall': (0.745, 0.718, 0.655, 1.0),
    'tang_wood_zhu': (0.460, 0.130, 0.080, 1.0),
    'tang_tile': (0.155, 0.170, 0.165, 1.0),
    'tang_ridge': (0.120, 0.135, 0.130, 1.0),
    'tang_lattice': (0.265, 0.175, 0.100, 1.0),
    'tang_stone': (0.500, 0.480, 0.435, 1.0),
    'tang_deck': (0.500, 0.480, 0.435, 1.0),
    'tang_dougong': (0.520, 0.290, 0.150, 1.0),
    'tang_jiaoliang': (0.520, 0.290, 0.150, 1.0),
    'tang_rafter': (0.400, 0.220, 0.120, 1.0),
}
for n, col in CITY_COL.items():
    mm = bpy.data.materials.get(n)
    if not mm or not mm.use_nodes:
        print('MATMISS', n, flush=True)
        continue
    b = next((x for x in mm.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if not b:
        continue
    for lk in list(b.inputs['Base Color'].links):
        mm.node_tree.links.remove(lk)
    b.inputs['Base Color'].default_value = col
print('MAT_ALIGNED', len(CITY_COL), flush=True)

# ---------- 4) 净空搜索 ----------
dg = bpy.context.evaluated_depsgraph_get()

def clear_at(x, y, hw, hd):
    hits = 0
    for dx in (-hw, 0, hw):
        for dy in (-hd, 0, hd):
            ok, loc, nrm, idx, obj, mat = sc.ray_cast(dg, Vector((x + dx, y + dy, 400.0)), Vector((0, 0, -1)))
            if ok and loc.z > 2.6:
                hits += 1
    return hits

def find_spot(px, py, hw, hd):
    """优先中轴（dx=0），其次 ±12/±24 横移；沿 -Y 逐步远离塔"""
    for dy in range(-70, -330, -4):
        for dx in (0, -12, 12, -24, 24):
            if clear_at(px + dx, py + dy, hw, hd) == 0:
                return px + dx, py + dy, dx, dy
    return px, py - 150, 0, -150

# ---------- 5) 布点 ----------
coll = bpy.data.collections.new('TH_唐殿_寺院大殿原型')
sc.collection.children.link(coll)

def place(tag, x, y, rot_deg, scale, low):
    rad = rot_deg * RAD
    rmat = Euler((0, 0, rad), 'XYZ').to_matrix()
    for p in PARTS:
        me = low_by_obj[p['obj']] if low else p['mesh']
        off = rmat @ (Vector(p['loc']) * scale)
        ob = bpy.data.objects.new('TH_%s_%s' % (tag, p['obj'].replace('foguang_', '')), me)
        ob.location = Vector((x, y, GROUND_Z)) + off
        ob.rotation_euler = Euler((0, 0, rad), 'XYZ')
        ob.scale = (scale, scale, scale)
        coll.objects.link(ob)

SITES = [
    ('D01', 1200, -2267, 95, '大兴善寺（史载尽占靖善坊一坊）'),
    ('D02', 2000, -2267, 78, '大慈恩寺（史载占晋昌坊之半）'),
    ('D03', 1200, -1133, 70, '荐福寺（史载占开化坊南半，塔院在安仁坊）'),
    ('D04', 3600, -2267, 55, '青龙寺（史载占新昌坊四分之一）'),
    ('D05', -2800, 567, 55, '西明寺（史载占延康坊四分之一）'),
]
log = []
for tag, px, py, half, label in SITES:
    hx, hy, dx, dy = find_spot(px, py, 18.0, 30.0)
    place(tag + '_MAIN', hx, hy, -90, 1.0, False)          # 立面朝南
    place(tag + '_EAST', hx + half, hy - 5, 180, 0.52, True)  # 东配殿朝西
    place(tag + '_WEST', hx - half, hy - 5, 0, 0.52, True)    # 西配殿朝东
    log.append({'code': tag, 'temple': label, 'hall_x': hx, 'hall_y': hy,
                'offset_dx': dx, 'offset_dy': dy, 'side_half': half})
    print('PLACED', tag, label, '(%d,%d)' % (hx, hy), 'dx', dx, 'dy', dy, flush=True)

fh = [o for o in coll.objects if o.type == 'MESH']
print('ASSERT_objs', len(fh), 'unique_meshes', len(set(o.data.name for o in fh)), flush=True)
print('ASSERT_faces', sum(len(o.data.polygons) for o in fh), flush=True)

json.dump(log, open(WORK + 'temple_axis_placement.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
print('DONE', flush=True)
