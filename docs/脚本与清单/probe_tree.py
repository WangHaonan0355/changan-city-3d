import bpy
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_56_precinct.blend')
cands=[o for o in bpy.data.objects if o.type=='MESH' and ('树' in o.name or '乔木' in o.name)]
print('TREE_CANDS',len(cands),flush=True)
seen=set()
for o in cands[:40]:
    key=(o.data.name,len(o.data.polygons))
    print('T %-46s polys=%-6d verts=%-6d mesh=%s'%(o.name[:46],len(o.data.polygons),len(o.data.vertices),o.data.name[:30]),flush=True)
# 统计最多的那类
import collections
c=collections.Counter(o.data.name for o in cands)
print('TREE_TOP',c.most_common(6),flush=True)
