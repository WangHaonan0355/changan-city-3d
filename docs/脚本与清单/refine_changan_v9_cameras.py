import bpy, os, json
from mathutils import Vector
R='/workspace/changan_fullscale';P=R+'/tang_changan_free_explore_v9_explorable_cinematic.blend';MAN=R+'/game_world_manifest_v9.json'
bpy.ops.wm.open_mainfile(filepath=P);scene=bpy.context.scene
# Retain the old V8 pagoda placeholders reversibly, but hide their duplicate stack from the V9 viewport/render/export.
dup=[o for o in scene.objects if o.name.startswith('S0803_塔身第') or o.name=='S0803_塔刹']
for o in dup:
    o.hide_render=True;o.hide_viewport=True;o['V9_ExcludedFromExport']=True
    o['V9_ExclusionReason']='Obsolete duplicate pagoda proxy offset from the V9 documented POI; preserved but hidden. V9 replacement: 2000,-2266.7m.'
print('V9_DUPLICATE_PAGODA_PROXY_HIDDEN',len(dup),[o.name for o in dup],flush=True)
def aim(cam,target):cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
# Close street-scale West Market view centered on three adjacent stalls, away from the empty market axis.
cam=bpy.data.objects['V9_Camera_西市_烟火街巷'];loc=(-2470,-916,8.5);target=(-2447,-893,4.5)
cam.location=loc;aim(cam,target);cam.data.lens=40;cam.data.dof.focus_object=None;cam.data.dof.focus_distance=(Vector(target)-Vector(loc)).length;cam.data.dof.aperture_fstop=5.6
# Tight hero view of the one V9 landmark tower anchored in the POI, excluding the legacy duplicate stack.
cam2=bpy.data.objects['V9_Camera_大雁塔_寺院入口仰视'];loc2=(1930,-2380,29);target2=(2000,-2266.67,39)
cam2.location=loc2;aim(cam2,target2);cam2.data.lens=40;cam2.data.dof.focus_object=None;cam2.data.dof.focus_distance=(Vector(target2)-Vector(loc2)).length;cam2.data.dof.aperture_fstop=6.3
scene.render.engine='CYCLES';scene.cycles.use_denoising=True;scene.render.use_persistent_data=True;scene.render.threads_mode='FIXED';scene.render.threads=8
for key,camname,filename,w,h,samples in [('market','V9_Camera_西市_烟火街巷','tang_changan_v9_west_market_cinematic_raw.png',1920,1080,64),('pagoda','V9_Camera_大雁塔_寺院入口仰视','tang_changan_v9_pagoda_cinematic_raw.png',1920,1080,64)]:
    scene.camera=bpy.data.objects[camname];scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100;scene.cycles.samples=samples;scene.render.filepath=os.path.join(R,filename)
    print('V9_REFRAME_RENDER_START',key,flush=True);bpy.ops.render.render(write_still=True);print('V9_REFRAME_RENDER_DONE',key,os.path.getsize(scene.render.filepath),flush=True)
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头'];scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=2200;scene.render.resolution_y=1375;scene.render.filepath=R+'/tang_changan_v9_city_cinematic_raw.png'
bpy.ops.wm.save_as_mainfile(filepath=P)
with open(MAN,encoding='utf-8') as f:d=json.load(f)
d.setdefault('content_additions',{})['duplicate_pagoda_proxy_excluded']={'objects_hidden_reversibly':len(dup),'reason':'A legacy 7-storey stack at a second, offset coordinate duplicated the V9 pagoda POI; retained in the Blender file but excluded from renders and game exports.','v9_poi_m':[2000,-2266.67]}
with open(MAN,'w',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
print('V9_REFRAMED_BLEND_SAVED',os.path.getsize(P),flush=True)
