import bpy
import json
import os

ROOT = "/workspace/changan_fullscale"
OUTPUT = os.path.join(ROOT, "assets/exports/Chinese_temple_CC0_Blendswap24990_game_lite.glb")
SOURCE_URL = "https://blendswap.com/blend/24990"
CREATOR = "floppino"
os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)

mesh_objects = [obj for obj in bpy.data.objects if obj.type == "MESH"]
assert mesh_objects, "No mesh objects found in source blend."
particle_systems = [ps for obj in bpy.data.objects for ps in obj.particle_systems]
original_counts = [ps.settings.count for ps in particle_systems]
for ps in particle_systems:
    ps.settings.count = 100
reduced_total = sum(ps.settings.count for ps in particle_systems)

# Preserve provenance in glTF node extras while exporting only asset meshes.
for obj in mesh_objects:
    obj["AssetSourceURL"] = SOURCE_URL
    obj["AssetCreator"] = CREATOR
    obj["AssetLicense"] = "CC0"
    obj["AssetNote"] = "Game-lite export; grass particle count reduced to 100 per emitter. Original Blender source retains full density."

bpy.ops.object.select_all(action="DESELECT")
for obj in mesh_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = mesh_objects[0]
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
print("GLB_GAME_LITE_EXPORT", json.dumps({
    "output": OUTPUT,
    "mesh_objects": len(mesh_objects),
    "particle_systems": len(particle_systems),
    "original_particle_count_per_system": sorted(set(original_counts)),
    "reduced_particle_count_per_system": 100,
    "reduced_total_particles": reduced_total,
    "draco": True,
}, ensure_ascii=False))
