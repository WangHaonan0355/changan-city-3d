import bpy, collections
bpy.ops.wm.open_mainfile(filepath='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_57_temple_full.blend')
th=[o.name for o in bpy.data.objects if o.name.startswith('TH_')]
print('TH_TOTAL',len(th),flush=True)
pref=collections.Counter(n.split('_')[1] for n in th)
print('PREFIX',pref.most_common(12),flush=True)
for n in sorted(th):
    if 'deck' in n or 'MOVE' in n:
        o=bpy.data.objects[n]
        print('DECK %s loc=(%.1f,%.1f,%.1f)'%(n,o.location.x,o.location.y,o.location.z),flush=True)
print('SAMPLE',[n for n in sorted(th) if 'MAIN' in n][:6],flush=True)
