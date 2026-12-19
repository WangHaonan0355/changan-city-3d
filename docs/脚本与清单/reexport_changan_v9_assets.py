#!/usr/bin/env python3
import bpy, os, json, zipfile, gc
from mathutils import Vector
R='/workspace/changan_fullscale';BLEND=R+'/tang_changan_free_explore_v9_explorable_cinematic.blend'
GLB=R+'/tang_changan_free_explore_v9_full_world.glb';MAN=R+'/game_world_manifest_v9.json'
TILES=R+'/tiles_v9';ZIP=R+'/tang_changan_v9_world_tiles.zip'
bpy.ops.wm.open_mainfile(filepath=BLEND);scene=bpy.context.scene
# Re-export consolidated GLB with the denser geometry and corrected pond shader.
meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:o.select_set(True)
if not meshes:raise RuntimeError('No V9 export meshes')
bpy.context.view_layer.objects.active=meshes[0]
tmp=GLB[:-4]+'.tmp.glb'
print('V9_POLISH_FULL_GLB_START',len(meshes),flush=True)
bpy.ops.export_scene.gltf(filepath=tmp,export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
 export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
 export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
if not os.path.exists(tmp) or os.path.getsize(tmp)<1024*1024:raise RuntimeError('Bad V9 full GLB')
os.replace(tmp,GLB);print('V9_POLISH_FULL_GLB_DONE',os.path.getsize(GLB),flush=True)

# Clip large objects to each real tile; regular-scale objects are owned by bounds center.
def get_bounds(ob):
    pts=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    return (min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts))
def clip_plane(poly,axis,bound,less):
    if not poly:return []
    out=[]
    for i in range(len(poly)):
        a=poly[i-1];b=poly[i]
        ia=a[axis]<=bound+1e-6 if less else a[axis]>=bound-1e-6
        ib=b[axis]<=bound+1e-6 if less else b[axis]>=bound-1e-6
        if ia and ib:out.append(b)
        elif ia!=ib:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den;out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
            if ib:out.append(b)
    return out
def clip_to(poly,b):
    for axis,val,less in ((0,b['min_x'],False),(0,b['max_x'],True),(1,b['min_y'],False),(1,b['max_y'],True)):poly=clip_plane(poly,axis,val,less)
    return poly
def make_clip(ob,tileid,b,coll):
    src=ob.data
    if not src or not src.polygons:return None
    src.calc_loop_triangles();v=[];f=[];mis=[];mw=ob.matrix_world
    for tri in src.loop_triangles:
        p=clip_to([tuple(mw@src.vertices[i].co) for i in tri.vertices],b)
        if len(p)<3:continue
        mi=src.polygons[tri.polygon_index].material_index
        for i in range(1,len(p)-1):k=len(v);v.extend((p[0],p[i],p[i+1]));f.append((k,k+1,k+2));mis.append(mi)
    if not f:return None
    me=bpy.data.meshes.new('V9_TILECLIP_'+tileid+'_'+ob.name[:44]);me.from_pydata(v,[],f)
    source_mats=list(src.materials) or [None]
    for mat in source_mats:me.materials.append(mat)
    me.update()
    for p,mi in zip(me.polygons,mis):p.material_index=max(0,min(len(source_mats)-1,mi))
    new=bpy.data.objects.new('V9_TILECLIP_'+tileid+'_'+ob.name[:50],me);coll.objects.link(new);new['GameID']=str(ob.get('GameID',ob.name))+'_CLIPPED_'+tileid
    return new

with open(MAN,encoding='utf-8') as f:manifest=json.load(f)
market_stats={'西市':{'additional_stalls':28,'additional_static_figures':84},'东市':{'additional_stalls':28,'additional_static_figures':84}}
for name in ('西市','东市'):
    manifest['content_additions']['market_stats'][name]['stalls']=62
    manifest['content_additions']['market_stats'][name]['figures']=186
roof_detail_count=sum(1 for o in scene.objects if o.type=='MESH' and str(o.get('GameID','')).endswith('_DENSE_TILE_RIBS'))
font_count=sum(1 for o in scene.objects if o.type=='FONT' and o.hide_render)
manifest['content_additions']['dense_market_additions']=market_stats
manifest['content_additions']['fine_roof_systems']=roof_detail_count
manifest['content_additions']['floating_font_labels_hidden_in_renders']=font_count
bounds_cache={o.name:get_bounds(o) for o in meshes}
records=[]
for tile in manifest['tiles']:
    tid=tile['tile_id'];b=tile['bounds_m'];chosen=[];clipped=[]
    tempcol=bpy.data.collections.new('TEMP_EXPORT_'+tid);scene.collection.children.link(tempcol)
    for ob in meshes:
        x0,x1,y0,y1=bounds_cache[ob.name]
        if x1<b['min_x'] or x0>b['max_x'] or y1<b['min_y'] or y0>b['max_y']:continue
        crosses=x0<b['min_x']-1e-5 or x1>b['max_x']+1e-5 or y0<b['min_y']-1e-5 or y1>b['max_y']+1e-5
        if crosses and max(x1-x0,y1-y0)>80:
            q=make_clip(ob,tid,b,tempcol)
            if q:clipped.append(q)
        else:
            cx=(x0+x1)*.5;cy=(y0+y1)*.5
            if b['min_x']<=cx<=b['max_x'] and b['min_y']<=cy<=b['max_y']:chosen.append(ob)
    bpy.ops.object.select_all(action='DESELECT')
    for o in chosen:o.select_set(True)
    for o in clipped:o.select_set(True)
    sel=chosen+clipped
    if not sel:raise RuntimeError('Empty tile: '+tid)
    bpy.context.view_layer.objects.active=sel[0]
    out=os.path.join(TILES,tid+'.glb');print('V9_POLISH_TILE_START',tid,'base',len(chosen),'clip',len(clipped),flush=True)
    bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
      export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
      export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
    if not os.path.exists(out) or os.path.getsize(out)<1024:raise RuntimeError('Tile export error '+tid)
    tile['mesh_object_count']=len(sel);tile['clipped_large_mesh_count']=len(clipped);tile['glb_bytes']=os.path.getsize(out)
    records.append({'tile_id':tid,'path':os.path.join(R,tile['glb_path']),'bytes':os.path.getsize(out),'objects':len(sel),'clipped':len(clipped)})
    bpy.ops.object.select_all(action='DESELECT')
    for o in clipped:
        me=o.data;bpy.data.objects.remove(o,do_unlink=True)
        if me and me.users==0:bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tempcol);gc.collect();print('V9_POLISH_TILE_DONE',tid,flush=True)
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as zf:
    for t in manifest['tiles']:
        p=os.path.join(R,t['glb_path']);zf.write(p,arcname=t['glb_path'])
manifest['world']['actual_glb_tile_count']=len(records);manifest['world']['macro_streaming_tiles']=len(records)
manifest['content_additions']['new_streaming_tiles']=len(records);manifest['content_additions']['tile_files']=records
manifest['content_additions']['combined_glb_bytes']=os.path.getsize(GLB);manifest['content_additions']['tile_archive_bytes']=os.path.getsize(ZIP)
manifest['tile_export_policy']='12 non-empty Draco-compressed spatial GLBs: nine city blocks plus three contiguous slices for the northeastern Daming Palace extension. Long meshes are triangle-clipped at tile bounds; small objects are center-owned. Keep adjacent tiles loaded and verify edge continuity in the target engine.'
manifest['project_files']['combined_glb']=GLB;manifest['project_files']['tiles_archive']=ZIP
with open(MAN,'w',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
# Final save keeps the world camera, interactive Eevee viewport, revised render cameras and font annotations hidden only in render.
scene.camera=bpy.data.objects['V9_Camera_长安全城_斜俯建立镜头'];scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=2200;scene.render.resolution_y=1375
bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('V9_POLISH_COMPLETE',json.dumps({'blend_bytes':os.path.getsize(BLEND),'glb_bytes':os.path.getsize(GLB),'tiles':len(records),'tile_zip_bytes':os.path.getsize(ZIP),'market':market_stats,'fine_roofs':roof_detail_count},ensure_ascii=False),flush=True)
