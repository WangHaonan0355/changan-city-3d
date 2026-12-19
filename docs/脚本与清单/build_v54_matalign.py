import bpy
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_53b_foguang.blend'
DST = PROJ + 'tang_changan_free_explore_v10_54_foguang_final.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# 城市配色基准（来自 v10.45 已确认值）
CITY = {
    'tang_wall':    (0.745, 0.718, 0.655, 1.0),   # 白壁
    'tang_wood_zhu': (0.460, 0.130, 0.080, 1.0),  # 朱红柱
    'tang_tile':    (0.155, 0.170, 0.165, 1.0),   # 深灰瓦
    'tang_ridge':   (0.120, 0.135, 0.130, 1.0),   # 脊 更深
    'tang_lattice': (0.265, 0.175, 0.100, 1.0),   # 直棂木窗
    'tang_stone':   (0.500, 0.480, 0.435, 1.0),   # 石台基
    'tang_deck':    (0.500, 0.480, 0.435, 1.0),
    'tang_dougong': (0.520, 0.290, 0.150, 1.0),   # 斗栱 略暖于柱
    'tang_jiaoliang': (0.520, 0.290, 0.150, 1.0),
    'tang_rafter':  (0.400, 0.220, 0.120, 1.0),   # 椽
}

for name, col in CITY.items():
    m = bpy.data.materials.get(name)
    if m is None or not m.use_nodes:
        print('MAT_MISSING', name, flush=True)
        continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        print('NO_BSDF', name, flush=True)
        continue
    old = tuple(round(v, 3) for v in b.inputs['Base Color'].default_value)
    if b.inputs['Base Color'].is_linked:
        # 断开贴图链，改为纯色（该资产本无贴图，但防御性处理）
        for lk in list(b.inputs['Base Color'].links):
            m.node_tree.links.remove(lk)
    b.inputs['Base Color'].default_value = col
    if 'Roughness' in b.inputs and not b.inputs['Roughness'].is_linked:
        b.inputs['Roughness'].default_value = 0.75 if 'tile' in name or 'stone' in name else 0.55
    print('ALIGN', name, old, '->', col, flush=True)

# 太阳朝向：让南立面（主立面）受光
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name == '长安暖日光':
        o.rotation_euler = (0.62, 0.0, 2.95)
        print('SUN azimuth -> 2.95 (南向受光)', flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

# 渲染
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
cd = bpy.data.cameras.new('C54')
cd.clip_end = 20000
cd.clip_start = 0.1
co = bpy.data.objects.new('C54', cd)
sc.collection.objects.link(co)
sc.camera = co

VIEWS = [
    ('hero', (1180 - 55, -2347 - 82, 22.0), (1180, -2347, 9.5), 40, 1200, 750),
    ('compound', (1180 + 12, -2347 - 180, 100.0), (1180, -2347, 4.0), 42, 1200, 750),
    ('ward', (1180 - 150, -2347 - 210, 45.0), (1200, -2320, 12.0), 45, 1200, 750),
]
for nm, pos, look, lens, rx, ry in VIEWS:
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    cd.lens = lens
    co.location = Vector(pos)
    co.rotation_euler = (Vector(look) - Vector(pos)).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = WORK + 'fh54_' + nm + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', nm, flush=True)
print('DONE', flush=True)
