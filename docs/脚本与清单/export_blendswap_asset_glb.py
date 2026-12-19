import bpy
import json
import os

ROOT = "/workspace/changan_fullscale"
OUTPUT = os.path.join(ROOT, "assets/exports/Chinese_temple_CC0_Blendswap24990_draco.glb")
os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]
assert meshes, "No mesh objects found in source blend."
bpy.ops.object.select_all(action="DESELECT")
for obj in meshes:
    obj.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
# Preserve the object/material structure, but compress vertex/index data for game delivery.
bpy.ops.export_scene.gltf(
    filepath=OUTPUT,
    export_format="GLB",
    use_selection=True,
    export_cameras=False,
    export_lights=False,
    export_extras=True,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
)
print("GLB_EXPORT", json.dumps({"output": OUTPUT, "mesh_objects_selected": len(meshes), "draco": True}, ensure_ascii=False))
