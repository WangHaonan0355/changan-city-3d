import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_55_temple_axis.blend')
SITES=[('D01 大兴善寺',1200,-2337,95),('D02 大慈恩寺',2000,-2337,78),('D03 荐福寺',1200,-1203,70),('D04 青龙寺',3600,-2337,55),('D05 西明寺',-2800,497,55)]
for nm,cx,cy,half in SITES:
    # 寺院院落范围：宽 2*half+60，进深 230（含塔）
    hw=half+30; hd=150
    cnt=0; faces=0
    for o in bpy.data.objects:
        if o.type!='MESH' or o.name.startswith('TH_'): continue
        if len(o.data.polygons)>50000: continue   # 跳过地面/路网等巨型对象
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        xs=[p.x for p in bb]; ys=[p.y for p in bb]
        if max(xs)>cx-hw and min(xs)<cx+hw and max(ys)>cy-hd and min(ys)<cy+hd:
            cnt+=1; faces+=len(o.data.polygons)
    print('CLEAR %s 范围内民居对象 %d 个 / %d 面' % (nm,cnt,faces), flush=True)
