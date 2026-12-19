import bpy
import json
import os
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
SOURCE = os.path.join(ROOT, "assets/sources/Chinese_temple_blendswap_24990.blend")
OUTPUT = os.path.join(ROOT, "tang_changan_free_explore_pagoda_asset_trial.blend")
SOURCE_URL = "https://blendswap.com/blend/24990"
CREATOR = "floppino"
LICENSE = "CC0"
TARGET_COLLECTION_NAME = "地块_08_03_大慈恩寺与大雁塔_细化推定"
SOURCE_ROOT_NAMES = ["third_floor", "second_floor", "first_floor", "forth_floor", "particle_grass", "garden"]

assert os.path.isfile(SOURCE), f"Missing asset: {SOURCE}"
scene = bpy.context.scene
site = bpy.data.collections.get(TARGET_COLLECTION_NAME)
assert site is not None, f"Missing target collection: {TARGET_COLLECTION_NAME}"

# Keep the original scene file untouched: this script is run on the source map,
# then writes a separate trial .blend as an alternate view of one landmark site.
old_tower = []
for obj in site.objects:
    if obj.get("AssetType") in {"pagoda_tier", "pagoda_finial"}:
        obj.hide_render = True
        obj.hide_set(True)
        obj["ReplacementNote"] = "Hidden only in CC0 asset trial; original remains in the baseline map file."
        old_tower.append(obj.name)

# Append the asset's geometry collections, omitting its original camera/lights.
with bpy.data.libraries.load(SOURCE, link=False) as (data_from, data_to):
    data_to.collections = [name for name in SOURCE_ROOT_NAMES if name in data_from.collections]
asset_roots = [collection for collection in data_to.collections if collection is not None]
assert asset_roots, "No source asset collections were appended."
source_collection = bpy.data.collections.new("ASSET_SOURCE_CC0_ChineseTemple_parts")
for collection in asset_roots:
    source_collection.children.link(collection)
source_collection["SourceURL"] = SOURCE_URL
source_collection["Creator"] = CREATOR
source_collection["License"] = LICENSE
source_collection["SourcePageTitle"] = "Chinese temple"
source_collection["HistoricalCaveat"] = "Generic Chinese temple/pagoda visual; not verified as a Tang-period archaeological reconstruction."

# Use one scaled collection instance to preserve the source model's internal object hierarchy.
# Target is the existing synthetic seven-tier pagoda location in cell 8,3.
target_x, target_y, ground_z = 2115.0, -2181.67, 2.20
scale = 3.8
source_min = Vector((-6.1748, -6.4200, -1.0281))
source_max = Vector((6.1818, 6.1203, 12.6633))
source_center = (source_min + source_max) * 0.5
instance = bpy.data.objects.new("S0803_CC0_三层佛塔_外部资产样板", None)
site.objects.link(instance)
instance.instance_type = "COLLECTION"
instance.instance_collection = source_collection
instance.location = (
    target_x - source_center.x * scale,
    target_y - source_center.y * scale,
    ground_z - source_min.z * scale,
)
instance.scale = (scale, scale, scale)
instance.rotation_euler.z = 0.0
instance.empty_display_type = "CUBE"
instance.empty_display_size = 12.0
approx_dimensions = [round((source_max.x-source_min.x)*scale, 2), round((source_max.y-source_min.y)*scale, 2), round((source_max.z-source_min.z)*scale, 2)]
instance["GameID"] = "PAGODA-08-03-ASSET-TRIAL"
instance["AssetType"] = "pagoda_asset_instance"
instance["SourceURL"] = SOURCE_URL
instance["Creator"] = CREATOR
instance["License"] = LICENSE
instance["ScaleFactor"] = scale
instance["ApproxDimensions_m"] = approx_dimensions
instance["PlacementNote"] = "Game-visual sample at the existing Da Ci'en Temple / Big Wild Goose Pagoda inferred site; not an archaeological placement claim."

# Add a dedicated close-up camera so opening this trial file immediately shows the test site.
preview_collection = bpy.data.collections.new("99_寺院塔院样板视角")
scene.collection.children.link(preview_collection)
cam_data = bpy.data.cameras.new("CAM_CC0_Pagoda_Trial")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 145.0
cam_data.clip_start = 0.1
cam_data.clip_end = 20000.0
cam = bpy.data.objects.new("CAM_CC0_Pagoda_Trial", cam_data)
preview_collection.objects.link(cam)
target = Vector((target_x, target_y, ground_z + 25.0))
cam.location = (target_x + 120.0, target_y - 155.0, ground_z + 88.0)
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x = 1280
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene["AssetTrial"] = True
scene["AssetTrialSource"] = SOURCE_URL
scene["AssetTrialLicense"] = LICENSE
scene["AssetTrialOriginalTowerObjectsHidden"] = json.dumps(old_tower, ensure_ascii=False)

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUTPUT)
print("PAGODA_ASSET_TRIAL", json.dumps({
    "output": OUTPUT,
    "source": SOURCE,
    "target_collection": TARGET_COLLECTION_NAME,
    "hidden_placeholder_objects": old_tower,
    "instance_object": instance.name,
    "instance_scale": scale,
    "approx_dimensions_m": approx_dimensions,
    "source_collections": [c.name for c in asset_roots],
    "camera": cam.name,
}, ensure_ascii=False))
