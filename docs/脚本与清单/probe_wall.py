import bpy, collections
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_50_contrast.blend')
for nm in ['W020_坊墙_四门_游戏推定_重建','W001_坊墙_四门_游戏推定_重建']:
    o=bpy.data.objects.get(nm)
    if o is None: print('PW missing', nm, flush=True); continue
    slots=[s.material.name if s.material else None for s in o.material_slots]
    print('PW', nm, 'slots', slots, 'polys', len(o.data.polygons), flush=True)
    cnt=collections.Counter()
    for p in o.data.polygons:
        cnt[p.material_index]+=1
    for mi,c in sorted(cnt.items()):
        print('PW  idx', mi, slots[mi] if mi<len(slots) else '?', 'faces', c, flush=True)
    # 各材质覆盖面的 z 范围（判断是不是勒脚）
    import math
    for mi in sorted(cnt.keys()):
        zs=[]
        for p in o.data.polygons:
            if p.material_index!=mi: continue
            zs.append(p.center.z)
        if zs:
            print('PW  idx', mi, 'z_min %.2f z_max %.2f'%(min(zs),max(zs)), 'n', len(zs), flush=True)
