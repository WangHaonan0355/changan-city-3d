#!/usr/bin/env python3
"""Build a game-engine handoff manifest for the preserved Tang Chang'an v5/v6 map.
All exact waypoints/routes below are gameplay anchors, not archaeological survey coordinates.
"""
import json
import math
import os

ROOT = "/workspace/changan_fullscale"
SOURCE = os.path.join(ROOT, "free_explore_manifest_v5_water.json")
OUT = os.path.join(ROOT, "game_world_manifest_v7.json")
with open(SOURCE, encoding="utf-8") as f:
    source = json.load(f)
wards = source["per_ward"]
assert len(wards) == 108

# Readable POI anchors for editors and runtime map UI. Precision is gameplay-level only.
pois = [
    ("POI_TAIJI_CHENGTIAN", "太极宫·承天门", "gate", 0, 2620, 2.2, "C_game_reconstruction"),
    ("POI_TAIJI_HALL", "太极宫·太极殿", "palace_hall", 0, 3230, 2.4, "B_documented_name_sequence_C_reconstructed_geometry"),
    ("POI_LIANGYI_HALL", "太极宫·两仪殿", "palace_hall", 0, 3650, 2.35, "B_documented_name_sequence_C_reconstructed_geometry"),
    ("POI_DAMING_DANFENG", "大明宫·丹凤门", "gate", 3200, 4258, 2.25, "B_documented_sequence_C_reconstructed_geometry"),
    ("POI_DAMING_HANYUAN", "大明宫·含元殿", "palace_hall", 3200, 4835, 19, "B_archaeological_site_anchor_C_reconstructed_geometry"),
    ("POI_DAMING_XUANZHENG", "大明宫·宣政殿", "palace_hall", 3200, 5420, 2.45, "B_documented_name_sequence_C_reconstructed_geometry"),
    ("POI_DAMING_ZICHEN", "大明宫·紫宸殿", "palace_hall", 3200, 5890, 2.45, "B_documented_name_sequence_C_reconstructed_geometry"),
    ("POI_TAIYE_POND", "大明宫·太液池", "garden_water", 3240, 6250, 2.58, "B_documented_north_garden_C_reconstructed_shoreline"),
    ("POI_WEST_MARKET", "西市", "market", -2400, -850, 2.1, "B_documented_market_C_reconstructed_layout"),
    ("POI_EAST_MARKET", "东市", "market", 2400, -850, 2.1, "B_documented_market_C_reconstructed_layout"),
    ("POI_BIG_WILD_GOOSE_PAGODA", "大慈恩寺·大雁塔", "temple_pagoda", 2000, -2266.67, 2.1, "B_documented_site_C_reconstructed_layout"),
    ("POI_XINGQING_PALACE", "兴庆宫", "palace_garden", 2000, 850, 2.1, "B_documented_site_C_reconstructed_layout"),
    ("POI_QUJIANG_POND", "曲江池园林", "garden_water", 3600, -2833.33, 2.2, "B_documented_area_C_reconstructed_shoreline"),
    ("POI_ZHUQUE_AVENUE", "朱雀大街", "avenue", 0, 0, 2.1, "B_documented_axis_C_reconstructed_detail"),
]
# Outer gates match the project base's existing game map gate layout.
for side, x, y in [
    ("SOUTH_W",-3200,-4250),("SOUTH_C",0,-4250),("SOUTH_E",3200,-4250),
    ("NORTH_W",-3200,4250),("NORTH_C",0,4250),("NORTH_E",3200,4250),
    ("WEST_S",-4800,-1983.33),("WEST_C",-4800,0),("WEST_N",-4800,1983.33),
    ("EAST_S",4800,-1983.33),("EAST_C",4800,0),("EAST_N",4800,1983.33),
]:
    pois.append((f"POI_GATE_{side}", f"外郭城门·{side}", "outer_gate", x, y, 2.0, "B_city_wall_and_gate_sequence_C_game_scale"))

# Twelve macro-tiles give a practical starting point for open-world streaming.
# The 3x4 grid covers the 9.6x8.5 km city and the separate NE Daming Palace extension.
TILE = 3200.0
x0, y0 = -4800.0, -4800.0
wards_by_tile = {}
for w in wards:
    x, y = float(w["X_center_m"]), float(w["Y_center_m"])
    ix = max(0, min(2, math.floor((x - x0) / TILE)))
    iy = max(0, min(3, math.floor((y - y0) / TILE)))
    wards_by_tile.setdefault((ix, iy), []).append(int(w["WardID"]))
poi_by_tile = {}
for p in pois:
    _, _, _, x, y, *_ = p
    ix = max(0, min(2, math.floor((x - x0) / TILE)))
    iy = max(0, min(3, math.floor((y - y0) / TILE)))
    poi_by_tile.setdefault((ix, iy), []).append(p[0])

tiles = []
for iy in range(4):
    for ix in range(3):
        tid = f"CA_V7_X{ix:02d}_Y{iy:02d}"
        tiles.append({
            "tile_id": tid,
            "bounds_m": {"min_x": x0+ix*TILE, "max_x": x0+(ix+1)*TILE,
                          "min_y": y0+iy*TILE, "max_y": y0+(iy+1)*TILE,
                          "min_z": -20, "max_z": 180},
            "ward_ids": sorted(wards_by_tile.get((ix, iy), [])),
            "poi_ids": poi_by_tile.get((ix, iy), []),
            "recommended_runtime_policy": "stream by player position; retain neighboring tiles; camera/labels/light rigs excluded",
            "glb_path": f"tiles/{tid}.glb",
        })

routes = [
    {"route_id":"ROUTE_TAIJI_CEREMONIAL_AXIS", "name":"太极宫中轴", "poi_ids":["POI_TAIJI_CHENGTIAN","POI_TAIJI_HALL","POI_LIANGYI_HALL"], "evidence":"B_documented_sequence_C_reconstructed_distances"},
    {"route_id":"ROUTE_DAMING_COURT_AND_GARDEN", "name":"大明宫·朝会至太液池", "poi_ids":["POI_DAMING_DANFENG","POI_DAMING_HANYUAN","POI_DAMING_XUANZHENG","POI_DAMING_ZICHEN","POI_TAIYE_POND"], "evidence":"B_documented_sequence_C_reconstructed_distances"},
    {"route_id":"ROUTE_MARKET_TO_MARKET", "name":"东西市商贸路线（示意）", "poi_ids":["POI_WEST_MARKET","POI_ZHUQUE_AVENUE","POI_EAST_MARKET"], "evidence":"B_documented_market_sites_C_gameplay_route"},
    {"route_id":"ROUTE_TEMPLE_PALACE_GARDEN", "name":"寺观—宫苑—曲江游线（示意）", "poi_ids":["POI_BIG_WILD_GOOSE_PAGODA","POI_XINGQING_PALACE","POI_QUJIANG_POND"], "evidence":"B_documented_sites_C_gameplay_route"},
]

manifest = {
    "project":"唐长安自由探索地图 V7 游戏交付元数据",
    "baseline":"Preserves v5 water/ward/city layout and v6 palace expansion; original v5 files unchanged.",
    "coordinate_system":{"units":"meters","scale":"1 Blender Unit = 1 m","x":"east","y":"north","z":"up","origin":"project city-map origin"},
    "world":{"footprint_m":[9600,8500],"wards":108,"house_objects":source["house_objects"],"courtyards":sum(int(w["CourtyardCount"]) for w in wards),"macro_streaming_tiles":len(tiles)},
    "pois":[{"id":p[0],"name":p[1],"type":p[2],"position_m":[p[3],p[4],p[5]],"evidence":p[6],"gameplay_anchor":True} for p in pois],
    "routes":routes,
    "tiles":tiles,
    "walkability":{"status":"static 3D reconstruction; engine NavMesh/collision not baked","policy":"use street and courtyard gateways as candidate paths; exclude water, walls, house interiors unless explicitly authored","interactive_data":"POIs and schematic route nodes are provided; validate/author navigation in target engine"},
    "evidence_policy":"Documented city/ward/landmark names and broad sequences are separated from low-confidence reconstructed exact positions, architecture, roads and garden geometry. Routes are game navigation aids, not surveyed itineraries.",
    "source_manifest":os.path.basename(SOURCE),
}
with open(OUT,"w",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)
print(f"Wrote {OUT}: {len(wards)} wards, {len(pois)} POIs, {len(routes)} routes, {len(tiles)} streaming tiles")
