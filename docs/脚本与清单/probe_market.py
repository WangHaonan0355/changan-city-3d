import bpy, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_57b_temple_full.blend')
# 项目市场范围（建城脚本）：东市 cols8-9 rows5-6 -> x1600..3200 y-1417..-283
def region(x0,x1,y0,y1):
    cnt=collections.Counter(); objs=[]
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        mx=sum(p.x for p in bb)/8; my=sum(p.y for p in bb)/8
        if x0<=mx<=x1 and y0<=my<=y1:
            cnt[o.name.split('_')[0]]+=1; objs.append(o.name)
    return cnt,objs
c,o=region(1600,3200,-1417,-283)
print('EASTMKT objs',len(o),flush=True)
print('EASTMKT prefixes',c.most_common(10),flush=True)
print('EASTMKT sample',sorted(o)[:12],flush=True)
# 坊墙是否带门：查一个坊墙对象的面数与开口
w=bpy.data.objects.get('W020_坊墙_四门_游戏推定_重建')
if w:
    print('WALL polys',len(w.data.polygons),flush=True)
# 是否存在十字街/市署
for kw in ['市署','平准','井字','十字街','坊门']:
    hits=[x for x in bpy.data.objects if kw in x.name]
    print('KW',kw,len(hits),hits[:4],flush=True)
