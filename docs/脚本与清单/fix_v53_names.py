import bpy, json
from mathutils import Vector

PROJ = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = PROJ + 'tang_changan_free_explore_v10_53_foguang.blend'
DST = PROJ + 'tang_changan_free_explore_v10_53b_foguang.blend'
WORK = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/'

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# ---------- 1) 重命名，避开 AI 保护关键词 ----------
SITE_CODE = {'大兴善寺': 'S01', '大雁塔': 'S02', '小雁塔': 'S03', '青龙寺': 'S04', '西明寺': 'S05'}
KIND_CODE = {'主殿': 'MAIN', '东配殿': 'EAST', '西配殿': 'WEST'}
fh = [o for o in bpy.data.objects if o.name.startswith('FH_')]
renamed = 0
for o in fh:
    nm = o.name
    for cn, code in SITE_CODE.items():
        nm = nm.replace(cn, code)
    for cn, code in KIND_CODE.items():
        nm = nm.replace(cn, code)
    if nm != o.name:
        o.name = nm
        renamed += 1
print('RENAMED', renamed, flush=True)

fh = [o for o in bpy.data.objects if o.name.startswith('FH_')]
AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺',
           '西明寺', '含元殿', '太极宫', 'V9_', 'V10_', 'V7_', 'V6_', 'MAT_DY_', 'EXT_CC0', 'IL_', 'DM_']
conflict = [o.name for o in fh if any(k in o.name for k in AI_KEYS)]
print('ASSERT_conflict_after_rename', len(conflict), conflict[:5], flush=True)
print('ASSERT_sample_names', [o.name for o in fh[:4]], flush=True)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)

# ---------- 2) 渲染验证 ----------
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = 1200
sc.render.resolution_y = 750
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
cd = bpy.data.cameras.new('C53')
cd.clip_end = 20000
cd.clip_start = 0.1
co = bpy.data.objects.new('C53', cd)
sc.collection.objects.link(co)
sc.camera = co

VIEWS = [
    ('hero', (1180 - 52, -2347 - 78, 20.0), (1180, -2347, 9.0), 40),
    ('compound', (1180 + 10, -2347 - 175, 95.0), (1180, -2347, 4.0), 42),
    ('city', (300.0, -3600.0, 1100.0), (1100.0, -1600.0, 0.0), 34),
]
for nm, pos, look, lens in VIEWS:
    cd.lens = lens
    co.location = Vector(pos)
    co.rotation_euler = (Vector(look) - Vector(pos)).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = WORK + 'fh53_' + nm + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', nm, flush=True)

# ---------- 3) 落地检查：是否插进既有建筑 ----------
dg = bpy.context.evaluated_depsgraph_get()
for nm, x, y in [('S01大兴善寺', 1180, -2347), ('S02大雁塔', 1980, -2347),
                 ('S03小雁塔', 1180, -1213), ('S04青龙寺', 3540, -2347),
                 ('S05西明寺', -2900, 647)]:
    ok, loc, nrm, idx, obj, mat = sc.ray_cast(dg, Vector((x, y, 400.0)), Vector((0, 0, -1)))
    print('LAND', nm, 'hit_z', round(loc.z, 2) if ok else None,
          'obj', obj.name if ok else None, flush=True)
print('DONE', flush=True)
