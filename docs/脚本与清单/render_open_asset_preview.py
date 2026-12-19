import bpy
from pathlib import Path
from mathutils import Vector

ROOT=Path('/workspace/changan_fullscale')
PROJECT=ROOT/'tang_changan_free_explore_v2_open_assets.blend'
OUT=ROOT/'external_assets_CC0_preview.png'
bpy.ops.wm.open_mainfile(filepath=str(PROJECT))
map_scene=bpy.context.scene

table_src=next(o for o in map_scene.objects if o.get('AssetTitle')=='Chinese Tea Table')
tree_src=next(o for o in map_scene.objects if o.get('AssetTitle')=='Low-poly Tree')

demo=bpy.data.scenes.new('CC0 external asset showcase')
demo.render.engine='BLENDER_EEVEE'
demo.render.resolution_x=1600
demo.render.resolution_y=900
demo.render.resolution_percentage=100
demo.render.image_settings.file_format='PNG'
demo.render.filepath=str(OUT)
demo.view_settings.view_transform='Standard'
demo.view_settings.look='Medium High Contrast'
# Restrained studio environment.
world=bpy.data.worlds.new('CC0 showcase studio world')
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs['Color'].default_value=(0.13,0.16,0.20,1)
world.node_tree.nodes.get('Background').inputs['Strength'].default_value=0.35
demo.world=world

collection=bpy.data.collections.new('Asset showcase')
demo.collection.children.link(collection)
# Link the source mesh data without modifying the city objects or the saved v2 file.
table=bpy.data.objects.new('Poly Haven — Chinese Tea Table (CC0)',table_src.data)
collection.objects.link(table)
table.location=(-2.2,0,0)

tree=bpy.data.objects.new('OpenGameArt — Low-poly Tree (CC0)',tree_src.data)
collection.objects.link(tree)
tree.scale=(0.78,0.78,0.78)
min_z=min(v.co.z for v in tree.data.vertices)
tree.location=(1.35,0,-min_z*tree.scale.z)

# Ground plane.
mesh=bpy.data.meshes.new('showcase ground mesh')
mesh.from_pydata([(-6,-5,0),(6,-5,0),(6,5,0),(-6,5,0)],[],[(0,1,2,3)])
mesh.update()
ground=bpy.data.objects.new('showcase ground',mesh)
collection.objects.link(ground)
mat=bpy.data.materials.new('matte blue-grey ground')
mat.diffuse_color=(0.24,0.28,0.33,1)
mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(0.24,0.28,0.33,1)
mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=0.88
ground.data.materials.append(mat)

# Three broad area lights show the tabletop grain and faceted foliage.
def area_light(name,loc,energy,size):
    data=bpy.data.lights.new(name,'AREA'); data.energy=energy; data.shape='DISK'; data.size=size
    obj=bpy.data.objects.new(name,data); collection.objects.link(obj); obj.location=loc
    target=Vector((0,0,2.4)); obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj
area_light('soft key',(-4,-5,9),1500,6)
area_light('fill',(5,-1,6),800,5)
area_light('rim',(0,5,8),1100,4)

cam_data=bpy.data.cameras.new('CC0 preview camera')
cam=bpy.data.objects.new('CC0 preview camera',cam_data)
collection.objects.link(cam)
cam.location=(5,-13,7.4)
target=Vector((0,0,3.0))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.lens=52
cam_data.clip_end=100
demo.camera=cam
bpy.ops.render.render(write_still=True,scene=demo.name)
print('ASSET_PREVIEW_DONE',OUT,OUT.stat().st_size if OUT.exists() else 0,flush=True)
