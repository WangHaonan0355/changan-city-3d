import bpy
PROJ='F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC=PROJ+'tang_changan_free_explore_v10_57_temple_full.blend'
DST=PROJ+'tang_changan_free_explore_v10_57b_temple_full.blend'
bpy.ops.wm.open_mainfile(filepath=SRC)
# S码 -> 目标 hall_y
TARGET={'S01':(-2266.67,430,0.0,95),'S03':(-1133.33,300,-80.0,70),
        'S04':(-2266.67,310,0.0,60),'S05':(566.67,300,0.0,60)}
for sc_,(cy,d,dy,off) in TARGET.items():
    dc_=sc_.replace('S','D')
    deck=bpy.data.objects.get('TH_%s_MAIN_deck'%dc_)
    if not deck:
        print('MISS',dc_,flush=True); continue
    y0=cy+dy-d/2
    target=y0+off
    delta=target-deck.location.y
    moved=0
    for o in bpy.data.objects:
        if o.name.startswith('TH_%s_'%dc_):
            o.location.y+=delta
            moved+=1
    print('MOVE %s→%s hall_y %.1f→%.1f delta %.1f objs %d'%(dc_,sc_,deck.location.y-delta,target,delta,moved),flush=True)
# 重命名 D->S 统一
for sc_ in TARGET:
    dc_=sc_.replace('S','D')
    for o in list(bpy.data.objects):
        if o.name.startswith('TH_%s_'%dc_):
            o.name=o.name.replace('TH_%s_'%dc_,'TH_%s_'%sc_,1)
print('RENAMED',flush=True)
# 校验：主殿与塔间距
import collections
for sc_,(cy,d,dy,off) in TARGET.items():
    deck=bpy.data.objects.get('TH_%s_MAIN_deck'%sc_)
    print('V %s hall_y=%.1f 塔y=%.1f 间距=%.1f'%(sc_,deck.location.y,cy,deck.location.y-cy),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=DST,compress=False)
print('SAVED',DST,flush=True)
