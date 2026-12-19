#!/usr/bin/env python3
import bpy, math, os, json, zipfile, gc
from mathutils import Vector
R='/workspace/changan_fullscale'
BLEND=R+'/tang_changan_free_explore_v9_explorable_cinematic.blend'
MANIFEST=R+'/game_world_manifest_v9.json'
ZIP=R+'/tang_changan_v9_world_tiles.zip'
TILES=R+'/tiles_v9'
bpy.ops.wm.open_mainfile(filepath=BLEND)
scene=bpy.context.scene

def aim(cam,target): cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
def place(name,loc,target,lens,fstop=8):
    c=bpy.data.objects[name]; c.location=loc; aim(c,target); c.data.lens=lens
    c.data.dof.use_dof=True; c.data.dof.focus_object=None
    c.data.dof.focus_distance=(Vector(target)-Vector(loc)).length
    c.data.dof.aperture_fstop=fstop
    print('V9_REFRAME',name,tuple(round(v,2) for v in loc),tuple(round(v,2) for v in target),lens,flush=True)

# Raise human cameras above the ground mesh, and tilt down enough to expose roofs, storefronts and water.
place('V9_Camera_太极宫_人眼中轴',(-110,2900,58),(0,3230,43),37,7.1)
place('V9_Camera_大明宫_含元殿龙尾道人眼镜头',(3030,4550,38),(3200,4835,51),40,7.1)
place('V9_Camera_西市_烟火街巷',(-2380,-920,25),(-2400,-850,4),38,6.3)
place('V9_Camera_大雁塔_寺院入口仰视',(1930,-2380,29),(2000,-2266.67,50),32,6.3)
place('V9_Camera_坊内院落_日常近景',(-75,-75,13),(-85,-48,4),28,6.3)
place('V9_Camera_曲江池_水岸暮色',(3300,-2560,78),(3600,-2833.33,3),30,7.1)
scene.render.engine='CYCLES'; scene.cycles.samples=64; scene.cycles.use_denoising=True; scene.render.use_persistent_data=True
scene.render.threads_mode='FIXED'; scene.render.threads=8
raw={
 'taiji':('V9_Camera_太极宫_人眼中轴','tang_changan_v9_taiji_cinematic_raw.png',2560,1072),
 'daming':('V9_Camera_大明宫_含元殿龙尾道人眼镜头','tang_changan_v9_daming_cinematic_raw.png',2560,1072),
 'market':('V9_Camera_西市_烟火街巷','tang_changan_v9_west_market_cinematic_raw.png',1920,1080),
 'pagoda':('V9_Camera_大雁塔_寺院入口仰视','tang_changan_v9_pagoda_cinematic_raw.png',1920,1080),
 'courtyard':('V9_Camera_坊内院落_日常近景','tang_changan_v9_courtyard_cinematic_raw.png',1920,1080),
 'qujiang':('V9_Camera_曲江池_水岸暮色','tang_changan_v9_qujiang_cinematic_raw.png',1920,1080),
}
for key,(cam_name,file_name,w,h) in raw.items():
    scene.camera=bpy.data.objects[cam_name]
    scene.render.resolution_x=w; scene.render.resolution_y=h; scene.render.resolution_percentage=100
    scene.cycles.samples=72 if key in ('taiji','daming','pagoda') else 64
    scene.render.filepath=os.path.join(R,file_name)
    print('V9_RERENDER_START',key,scene.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
    print('V9_RERENDER_DONE',key,os.path.getsize(scene.render.filepath),flush=True)
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头']
scene.render.engine='BLENDER_EEVEE'; scene.render.resolution_x=2200; scene.render.resolution_y=1375
scene.render.filepath=os.path.join(R,'tang_changan_v9_city_cinematic_raw.png')
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('V9_REFIT_BLEND_SAVED',BLEND,flush=True)

# ---- Spatial triangle clipping helpers for 3 meaningful Daming north-extension chunks ----
def bounds(ob):
    pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    return (min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts))
def clip(poly,axis,bound,less):
    if not poly:return []
    out=[]
    for i in range(len(poly)):
        a=poly[i-1]; b=poly[i]
        ia=a[axis]<=bound+1e-6 if less else a[axis]>=bound-1e-6
        ib=b[axis]<=bound+1e-6 if less else b[axis]>=bound-1e-6
        if ia and ib:out.append(b)
        elif ia!=ib:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den; p=tuple(a[k]+t*(b[k]-a[k]) for k in range(3)); out.append(p)
            if ib:out.append(b)
    return out
def clip_tile(poly,b):
    for axis,val,less in ((0,b['min_x'],False),(0,b['max_x'],True),(1,b['min_y'],False),(1,b['max_y'],True)):
        poly=clip(poly,axis,val,less)
    return poly
def clipped_mesh(ob,tile_id,b,coll):
    src=ob.data
    if not src or not src.polygons:return None
    src.calc_loop_triangles(); v=[]; f=[]; mats=[]; mw=ob.matrix_world
    for tri in src.loop_triangles:
        p=[tuple(mw@src.vertices[i].co) for i in tri.vertices]; p=clip_tile(p,b)
        if len(p)<3:continue
        mi=src.polygons[tri.polygon_index].material_index
        for i in range(1,len(p)-1):
            k=len(v); v.extend((p[0],p[i],p[i+1])); f.append((k,k+1,k+2)); mats.append(mi)
    if not f:return None
    me=bpy.data.meshes.new('V9_CLIP_'+ob.name[:55]+'_'+tile_id); me.from_pydata(v,[],f)
    srcm=list(src.materials) or [None]
    for m in srcm:me.materials.append(m)
    me.update()
    for face,mi in zip(me.polygons,mats):face.material_index=max(0,min(len(srcm)-1,mi))
    new=bpy.data.objects.new('V9_CLIP_'+ob.name[:62]+'_'+tile_id,me); coll.objects.link(new)
    new['GameID']=str(ob.get('GameID',ob.name))+'_CLIPPED_'+tile_id; new['SourceObject']=ob.name
    return new

with open(MANIFEST,encoding='utf-8') as f: data=json.load(f)
os.makedirs(TILES,exist_ok=True)
# The three empty original Y03 slots are not real geometry. Replace the single 3.2km-high palace extension with three usable streaming blocks.
new_tiles=[
 ('CA_V9_X02_Y03A',4800.0,5500.0,['POI_DAMING_HANYUAN','POI_DAMING_XUANZHENG']),
 ('CA_V9_X02_Y03B',5500.0,6200.0,['POI_DAMING_XUANZHENG','POI_DAMING_ZICHEN']),
 ('CA_V9_X02_Y03C',6200.0,8000.0,['POI_TAIYE_POND']),
]
objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]
obs={o.name:bounds(o) for o in objects}
records=[]
for tileid,ymin,ymax,pois in new_tiles:
    b={'min_x':1600.0,'max_x':4800.0,'min_y':ymin,'max_y':ymax,'min_z':-20.0,'max_z':180.0}
    coll=bpy.data.collections.new('TEMP_'+tileid); scene.collection.children.link(coll)
    originals=[]; clipped=[]
    for ob in objects:
        x0,x1,y0,y1=obs[ob.name]
        if x1<b['min_x'] or x0>b['max_x'] or y1<ymin or y0>ymax: continue
        crosses=x0<b['min_x']-1e-5 or x1>b['max_x']+1e-5 or y0<ymin-1e-5 or y1>ymax+1e-5
        if crosses and max(x1-x0,y1-y0)>80:
            q=clipped_mesh(ob,tileid,b,coll)
            if q:clipped.append(q)
        else:
            cx=(x0+x1)*.5; cy=(y0+y1)*.5
            if b['min_x']<=cx<=b['max_x'] and ymin<=cy<=ymax:originals.append(ob)
    bpy.ops.object.select_all(action='DESELECT')
    for o in originals:o.select_set(True)
    for o in clipped:o.select_set(True)
    selected=originals+clipped
    if not selected:raise RuntimeError('No geometry in new tile '+tileid)
    bpy.context.view_layer.objects.active=selected[0]
    fp=os.path.join(TILES,tileid+'.glb')
    print('V9_EXT_TILE_START',tileid,'objects',len(originals),'clipped',len(clipped),flush=True)
    bpy.ops.export_scene.gltf(filepath=fp,export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
        export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
        export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
    if not os.path.exists(fp) or os.path.getsize(fp)<1024:raise RuntimeError('Invalid tile '+tileid)
    records.append({'tile_id':tileid,'glb_path':'tiles_v9/'+tileid+'.glb','bounds_m':b,'objects':len(selected),'clipped_large_mesh_count':len(clipped),'glb_bytes':os.path.getsize(fp)})
    bpy.ops.object.select_all(action='DESELECT')
    for o in clipped:
        me=o.data; bpy.data.objects.remove(o,do_unlink=True)
        if me and me.users==0:bpy.data.meshes.remove(me)
    bpy.data.collections.remove(coll); gc.collect()
    print('V9_EXT_TILE_DONE',tileid,os.path.getsize(fp),flush=True)

# Remove the original single tall extension block; its geometry is now represented in the three clipped child files.
parent=os.path.join(TILES,'CA_V9_X02_Y03.glb')
if os.path.exists(parent):os.remove(parent)
base_tiles=[t for t in data.get('tiles',[]) if t.get('tile_id','').startswith('CA_V9_') and t.get('tile_id')!='CA_V9_X02_Y03' and os.path.exists(os.path.join(R,t.get('glb_path','')))]
for t in base_tiles:
    t['tile_id']=t['tile_id'].replace('CA_V9_','CA_V9_')
    t['recommended_runtime_policy']='Stream by player position; keep adjacent tile loaded; visual GLB only.'
for tileid,ymin,ymax,pois in new_tiles:
    tile_record=next(r for r in records if r['tile_id']==tileid)
    base_tiles.append({'tile_id':tileid,'bounds_m':tile_record['bounds_m'],'ward_ids':[],'poi_ids':pois,
      'recommended_runtime_policy':'Northern external Daming Palace extension sub-tile; stream with CA_V9_X02_Y02 and sibling Y03 blocks; verify cross-tile continuity.',
      'glb_path':tile_record['glb_path'],'mesh_object_count':tile_record['objects'],'clipped_large_mesh_count':tile_record['clipped_large_mesh_count'],'glb_bytes':tile_record['glb_bytes']})
if len(base_tiles)!=12:raise RuntimeError('Expected 12 actual nonempty GLB tiles, got '+str(len(base_tiles)))
data['tiles']=base_tiles
data['world']['macro_streaming_tiles']=12
data['world']['actual_glb_tile_count']=len(base_tiles)
data['content_additions']['new_streaming_tiles']=len(base_tiles)
data['content_additions']['tile_files']=[{'tile_id':t['tile_id'],'path':os.path.join(R,t['glb_path']),'bytes':os.path.getsize(os.path.join(R,t['glb_path'])),'objects':t.get('mesh_object_count',t.get('mesh_object_count',0)),'clipped':t.get('clipped_large_mesh_count',0)} for t in base_tiles]
data['tile_export_policy']='12 non-empty Draco-compressed spatial GLBs: nine 3.2 km city blocks plus three contiguous sub-blocks for the northeastern Daming Palace extension. Large crossing meshes are triangle-clipped at tile boundaries; small objects are assigned by bounds center. Keep neighbor tiles loaded and verify edge continuity in the target engine.'
data['project_files']['tiles_archive']=ZIP
with open(MANIFEST,'w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as zf:
    for t in base_tiles:
        fp=os.path.join(R,t['glb_path']); zf.write(fp,arcname=t['glb_path'])
print('V9_FINAL_12_TILES',len(base_tiles),os.path.getsize(ZIP),flush=True)
print('V9_CAMERA_AND_TILES_COMPLETE',flush=True)
