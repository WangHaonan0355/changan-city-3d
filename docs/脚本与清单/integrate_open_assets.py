import bpy, csv, json, math, os
from pathlib import Path
from mathutils import Vector

ROOT=Path('/workspace/changan_fullscale')
BASE=ROOT/'tang_changan_free_explore_v1.blend'
OUT_BLEND=ROOT/'tang_changan_free_explore_v2_open_assets.blend'
OUT_GLB=ROOT/'tang_changan_free_explore_v2_open_assets.glb'
OUT_MANIFEST=ROOT/'free_explore_manifest_v2.json'
OUT_CSV=ROOT/'free_explore_external_asset_instances.csv'
TABLE_GLTF=ROOT/'external_assets/polyhaven_chinese_tea_table_1k/chinese_tea_table_1k.gltf'
TREE_OBJ=ROOT/'external_assets/opengameart_lowpoly_tree/unpacked/lowpoly_tree/obj/tree.obj'
TABLE_PAGE='https://polyhaven.com/a/chinese_tea_table'
TABLE_LICENSE='https://polyhaven.com/license'
TREE_PAGE='https://opengameart.org/content/low-poly-tree-1'
CC0_PAGE='https://creativecommons.org/publicdomain/zero/1.0/'

print('OPEN',BASE,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(BASE))
scene=bpy.context.scene

# Asset hierarchy stays separate from hand-built meshes, while placed object nodes are in the same world coordinates.
asset_root=bpy.data.collections.get('12_外部开放资产_CC0试用')
if asset_root is None:
    asset_root=bpy.data.collections.new('12_外部开放资产_CC0试用')
    scene.collection.children.link(asset_root)
table_col=bpy.data.collections.get('12A_中国茶桌_市铺室内摆设') or bpy.data.collections.new('12A_中国茶桌_市铺室内摆设')
tree_col=bpy.data.collections.get('12B_低模树_园林与院落变体') or bpy.data.collections.new('12B_低模树_园林与院落变体')
if table_col.name not in asset_root.children: asset_root.children.link(table_col)
if tree_col.name not in asset_root.children: asset_root.children.link(tree_col)


def bbox_min_z(mesh):
    if not mesh.vertices: return 0.0
    return min(v.co.z for v in mesh.vertices)

def mesh_dimensions(mesh):
    if not mesh.vertices: return (0.0,0.0,0.0)
    mins=[min(v.co[i] for v in mesh.vertices) for i in range(3)]
    maxs=[max(v.co[i] for v in mesh.vertices) for i in range(3)]
    return tuple(round(maxs[i]-mins[i],4) for i in range(3))


def import_gltf_mesh(filepath):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(filepath))
    imported=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in imported if o.type=='MESH']
    if not meshes: raise RuntimeError('No mesh in '+str(filepath))
    if len(meshes)>1:
        raise RuntimeError('Expected one table mesh, found '+str(len(meshes)))
    src=meshes[0]
    mesh=src.data
    mesh.transform(src.matrix_world)
    mesh.update()
    dims=mesh_dimensions(mesh)
    for o in imported:
        bpy.data.objects.remove(o,do_unlink=True)
    mesh.name='EXT_CC0_PolyHaven_ChineseTeaTable_1K_Mesh'
    return mesh,dims,bbox_min_z(mesh)


def import_obj_tree(filepath):
    before=set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(filepath))
    imported=[o for o in bpy.data.objects if o not in before]
    imported_names=[o.name for o in imported]
    meshes=[o for o in imported if o.type=='MESH']
    if not meshes: raise RuntimeError('No meshes in '+str(filepath))
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes: o.select_set(True)
    active=meshes[0]
    bpy.context.view_layer.objects.active=active
    bpy.ops.object.join()
    joined=bpy.context.view_layer.objects.active
    mesh=joined.data
    mesh.transform(joined.matrix_world)
    mesh.update()
    dims=mesh_dimensions(mesh)
    for name in imported_names:
        obj=bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj,do_unlink=True)
    mesh.name='EXT_CC0_OpenGameArt_LowPolyTree_Mesh'
    triangles=sum(max(0,len(p.vertices)-2) for p in mesh.polygons)
    return mesh,dims,bbox_min_z(mesh),triangles


table_mesh,table_dims,table_min_z=import_gltf_mesh(TABLE_GLTF)
tree_mesh,tree_dims,tree_min_z,tree_tris=import_obj_tree(TREE_OBJ)
table_tris=sum(max(0,len(p.vertices)-2) for p in table_mesh.polygons)
print('TABLE_DIMENSIONS',table_dims,'TRIS',table_tris,'MIN_Z',table_min_z,flush=True)
print('TREE_DIMENSIONS',tree_dims,'TRIS',tree_tris,'MIN_Z',tree_min_z,flush=True)

instance_rows=[]
# Twelve tea tables, six in each market, placed just inside the open south doorway of small market shops.
shops=[o for o in scene.objects if o.type=='MESH' and o.get('AssetType')=='market_shop']
selected_shops=[]
for market in ('西市','东市'):
    group=sorted([o for o in shops if o.get('MarketName')==market],key=lambda o:str(o.get('GameID','')))
    if not group: continue
    indices=sorted(set(round(i*(len(group)-1)/5) for i in range(min(6,len(group)))))
    selected_shops.extend(group[i] for i in indices)
if len(selected_shops)<8:
    raise RuntimeError(f'Expected market shops for table placement; found {len(selected_shops)} selected')
for i,shop in enumerate(selected_shops,1):
    gid=f'EXT-PH-TEATABLE-{i:03d}'
    obj=bpy.data.objects.new(f'{gid}_中国茶桌_CC0',table_mesh)
    table_col.objects.link(obj)
    # Shop template ground-floor surface is 0.4 m above the host object's local origin.
    local_x=(-0.55 if i%2 else 0.55)
    local_y=(-0.8 if i%3 else 0.25)
    c,s=math.cos(shop.rotation_euler.z),math.sin(shop.rotation_euler.z)
    wx=shop.location.x+local_x*c-local_y*s
    wy=shop.location.y+local_x*s+local_y*c
    obj.location=(wx,wy,shop.location.z+0.42-table_min_z)
    obj.rotation_euler.z=shop.rotation_euler.z + (math.pi/2 if i%2 else 0)
    obj['GameID']=gid; obj['AssetType']='external_furniture_prop'
    obj['ParentGameID']=str(shop.get('GameID',''))
    obj['WardID']='market'; obj['CompoundID']='market_shop_interior'
    obj['Evidence']='C_game_reconstruction'; obj['Confidence']='low'
    obj['AssetProvider']='Poly Haven'; obj['AssetTitle']='Chinese Tea Table'
    obj['AssetAuthor']='Kirill Sannikov'; obj['AssetLicense']='CC0 1.0'
    obj['AssetSourceURL']=TABLE_PAGE; obj['LicenseURL']=TABLE_LICENSE
    obj['HistoricalStatus']='generic Chinese-style furniture; no Tang-specific dating claim'
    obj['SourceMeshTriangles']=table_tris
    instance_rows.append({'GameID':gid,'AssetTitle':'Chinese Tea Table','Provider':'Poly Haven',
                          'Author':'Kirill Sannikov','License':'CC0 1.0','SourceURL':TABLE_PAGE,
                          'LicenseURL':TABLE_LICENSE,'ParentGameID':str(shop.get('GameID','')),
                          'Placement':'inside market shop shell','HistoricalStatus':'generic Chinese-style furniture; undated',
                          'Triangles':table_tris,'Dimensions_m':str(table_dims)})

# Replace a limited, evenly distributed set of placeholder cone trees with a real open-license low-poly OBJ.
old_trees=sorted([o for o in scene.objects if o.type=='MESH' and o.get('AssetType') in ('courtyard_tree','garden_tree')],
                 key=lambda o:str(o.get('GameID','')))
replace_n=min(24,len(old_trees))
if replace_n:
    indices=sorted(set(round(i*(len(old_trees)-1)/max(1,replace_n-1)) for i in range(replace_n)))
    chosen=[old_trees[i] for i in indices]
else:
    chosen=[]
for i,old in enumerate(chosen,1):
    old_props={k:old[k] for k in old.keys()}
    loc=old.location.copy(); rot=old.rotation_euler.copy()
    scale=max(0.75,min(1.45,float(old.scale.x)*0.98))
    old_name=old.name
    obj=bpy.data.objects.new(f"{old_props.get('GameID',f'EXT-OGA-TREE-{i:03d}')} _CC0低模树",tree_mesh)
    tree_col.objects.link(obj)
    obj.location=(loc.x,loc.y,loc.z-tree_min_z*scale)
    obj.rotation_euler=rot
    obj.scale=(scale,scale,scale)
    for k,v in old_props.items(): obj[k]=v
    obj['PreviousProceduralObject']=old_name
    obj['AssetType']=str(old_props.get('AssetType','courtyard_tree'))
    obj['AssetProvider']='OpenGameArt'; obj['AssetTitle']='Low-poly Tree'
    obj['AssetAuthor']='Mitylernal'; obj['AssetLicense']='CC0 1.0'
    obj['AssetSourceURL']=TREE_PAGE; obj['LicenseURL']=CC0_PAGE
    obj['HistoricalStatus']='non-specific vegetation; not archaeological evidence'
    obj['SourceMeshTriangles']=tree_tris
    instance_rows.append({'GameID':str(old_props.get('GameID','')),'AssetTitle':'Low-poly Tree','Provider':'OpenGameArt',
                          'Author':'Mitylernal','License':'CC0 1.0','SourceURL':TREE_PAGE,
                          'LicenseURL':CC0_PAGE,'ParentGameID':str(old_props.get('CompoundID','')),
                          'Placement':'replaced procedural tree at same courtyard/garden location',
                          'HistoricalStatus':'generic vegetation; not historical building evidence',
                          'Triangles':tree_tris,'Dimensions_m':str(tree_dims),'PreviousObject':old_name})
    bpy.data.objects.remove(old,do_unlink=True)

# Pack the low-resolution texture dependencies into the Blender file, while preserving downloaded source files separately.
try:
    bpy.ops.file.pack_all()
except Exception as exc:
    print('PACK_WARNING',str(exc),flush=True)
scene['ExternalAssets']='CC0 licensed Poly Haven Chinese Tea Table + OpenGameArt Low-poly Tree'
scene['ExternalAssetPlacement']='12 market-interior tea tables; up to 24 tree meshes replace hand-built tree placeholders; see external asset registry'
scene['ExternalAssetHistoricalBoundary']='These props are generic decorative game assets, not Tang dynasty archaeological evidence'

with open(OUT_CSV,'w',newline='',encoding='utf-8-sig') as f:
    fields=list(dict.fromkeys(key for row in instance_rows for key in row))
    writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(instance_rows)

# Export meshes with unique nodes and custom-property extras.
bpy.ops.object.select_all(action='DESELECT')
mesh_objects=[]
for obj in scene.objects:
    if obj.type=='MESH' and not obj.name.startswith('比例尺_'):
        obj.select_set(True); mesh_objects.append(obj)
if mesh_objects:
    bpy.context.view_layer.objects.active=mesh_objects[0]
    bpy.ops.export_scene.gltf(filepath=str(OUT_GLB),export_format='GLB',use_selection=True,
                              export_cameras=False,export_lights=False,export_yup=True,export_extras=True)
print('EXPORTED',OUT_GLB,'MESH_OBJECTS',len(mesh_objects),flush=True)

# Save as a new version; the v1 source is preserved as a clean rollback.
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_floor=False
            area.spaces.active.overlay.show_axis_x=False
            area.spaces.active.overlay.show_axis_y=False
scene.camera=bpy.data.objects.get('Camera_自由探索坊区细化鸟瞰') or scene.camera
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

manifest_path=ROOT/'free_explore_manifest.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
manifest['project']='唐长安城全尺度自由探索地图 v2（加入已核验CC0环境/家具资产）'
manifest['external_asset_instances']={'Chinese Tea Table':len(selected_shops),'Low-poly Tree':len(chosen)}
manifest['external_asset_policy']='CC0 decorative props only; not treated as Tang-period historical building evidence'
manifest['files']['blend']=str(OUT_BLEND); manifest['files']['glb']=str(OUT_GLB)
manifest['files']['external_asset_csv']=str(OUT_CSV)
manifest['external_assets']=[
 {'title':'Chinese Tea Table','provider':'Poly Haven','author':'Kirill Sannikov','license':'CC0 1.0',
  'source_url':TABLE_PAGE,'license_url':TABLE_LICENSE,'instances':len(selected_shops),'triangles':table_tris,
  'dimensions_m':table_dims,'historical_status':'generic Chinese-style furniture; undated'},
 {'title':'Low-poly Tree','provider':'OpenGameArt','author':'Mitylernal','license':'CC0 1.0',
  'source_url':TREE_PAGE,'license_url':CC0_PAGE,'instances':len(chosen),'triangles':tree_tris,
  'dimensions_m':tree_dims,'historical_status':'generic vegetation; not historical building evidence'}]
OUT_MANIFEST.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print('SAVED',OUT_BLEND,'TABLES',len(selected_shops),'TREE_REPLACEMENTS',len(chosen),'rows',len(instance_rows),flush=True)
