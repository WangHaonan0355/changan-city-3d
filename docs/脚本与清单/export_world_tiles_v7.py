#!/usr/bin/env python3
"""Export spatially grouped V7 GLB tiles from the preserved world-space Blender scene.
Objects crossing tile bounds are duplicated at seams; all exports use a documented tile origin.
"""
import bpy, json, os, math, zipfile
from mathutils import Matrix, Vector

ROOT="/workspace/changan_fullscale"
BLEND=os.path.join(ROOT,"tang_changan_free_explore_v7_ultra_world.blend")
MANIFEST=os.path.join(ROOT,"game_world_manifest_v7.json")
TILE_DIR=os.path.join(ROOT,"tiles_v7")
ZIP_PATH=os.path.join(ROOT,"tang_changan_v7_streaming_tiles.zip")
INDEX_PATH=os.path.join(ROOT,"tang_changan_v7_tile_index.json")
os.makedirs(TILE_DIR,exist_ok=True)
with open(MANIFEST,encoding="utf-8") as f: manifest=json.load(f)
bpy.ops.wm.open_mainfile(filepath=BLEND)
scene=bpy.context.scene
mesh_objects=[o for o in scene.objects if o.type=="MESH" and not o.hide_render]

def world_bounds(obj):
    pts=[obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts)

bounds={o:world_bounds(o) for o in mesh_objects}
originals={}
results=[]
for tile in manifest.get("tiles",[]):
    b=tile["bounds_m"]; minx,maxx,miny,maxy=b["min_x"],b["max_x"],b["min_y"],b["max_y"]
    chosen=[]
    for o in mesh_objects:
        ox0,ox1,oy0,oy1=bounds[o]
        if ox1>=minx and ox0<=maxx and oy1>=miny and oy0<=maxy:
            # Avoid exporting the same completely external asset into unrelated empty sectors.
            if tile.get("ward_ids") or tile.get("poi_ids") or (o.get("AssetType") not in ("static_character_scale_reference",)):
                chosen.append(o)
    if not chosen:
        print("TILE_SKIP_EMPTY",tile["tile_id"],flush=True); continue
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in chosen:
        if o not in originals: originals[o]=o.matrix_world.copy()
        o.matrix_world=Matrix.Translation(Vector((-minx,-miny,0))) @ originals[o]
        o.select_set(True)
    bpy.context.view_layer.objects.active=chosen[0]
    out_path=os.path.join(TILE_DIR,tile["tile_id"]+".glb")
    print("TILE_EXPORT_START",tile["tile_id"],"objects",len(chosen),"origin",(minx,miny),flush=True)
    bpy.ops.export_scene.gltf(filepath=out_path,export_format="GLB",use_selection=True,export_cameras=False,export_lights=False,export_extras=True,
        export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,export_draco_position_quantization=16,
        export_draco_normal_quantization=10,export_draco_texcoord_quantization=12,export_draco_color_quantization=8,export_draco_generic_quantization=12)
    size=os.path.getsize(out_path) if os.path.exists(out_path) else 0
    if size<1024: raise RuntimeError(f"Tile missing/too small: {out_path} ({size})")
    tile["load_origin_m"]=[minx,miny,0]
    tile["glb_path"]=os.path.relpath(out_path,ROOT)
    tile["objects_including_seam_overlaps"]=len(chosen)
    tile["file_size_bytes"]=size
    tile["coordinate_note"]="Translate this local GLB by load_origin_m to recover project world coordinates; neighboring tiles overlap at mesh bounds."
    results.append({"tile_id":tile["tile_id"],"path":tile["glb_path"],"origin_m":tile["load_origin_m"],"bytes":size,"objects":len(chosen),"ward_ids":tile.get("ward_ids",[]),"poi_ids":tile.get("poi_ids",[])})
    print("TILE_EXPORT_DONE",tile["tile_id"],size,flush=True)
    for o in chosen: o.select_set(False)
    for o,mat in originals.items(): o.matrix_world=mat

# Restore in-memory matrices before any cleanup or follow-up work.
for o,mat in originals.items(): o.matrix_world=mat
manifest["tile_exports"]={"directory":os.path.relpath(TILE_DIR,ROOT),"index":os.path.basename(INDEX_PATH),"zip":os.path.basename(ZIP_PATH),"exported_count":len(results),"note":"Spatially grouped GLBs; meshes crossing bounds are repeated to avoid seams. Tile bounds and origins are documented; engine collision/navmesh/streaming remains to be authored."}
manifest["tiles"]=[t for t in manifest.get("tiles",[]) if any(r["tile_id"]==t["tile_id"] for r in results)]
with open(MANIFEST,"w",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)
index={"project":"唐长安 V7 流式地图 GLB 分区索引","coordinate_system":manifest.get("coordinate_system"),"tiles":results,"limitations":"Meshes crossing tile bounds are duplicated rather than geometrically clipped; tiles are engine import/streaming starting points, not pre-baked collision/NavMesh."}
with open(INDEX_PATH,"w",encoding="utf-8") as f: json.dump(index,f,ensure_ascii=False,indent=2)
with zipfile.ZipFile(ZIP_PATH,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    z.write(INDEX_PATH,os.path.basename(INDEX_PATH)); z.write(MANIFEST,os.path.basename(MANIFEST))
    for r in results: z.write(os.path.join(ROOT,r["path"]),r["path"])
print("TILE_EXPORTS_DONE",len(results),"ZIP",ZIP_PATH,os.path.getsize(ZIP_PATH),flush=True)
