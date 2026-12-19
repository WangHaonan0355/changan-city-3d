#!/usr/bin/env python3
"""V10 evidence-led correction of high-confidence Tang Chang'an landmark dimensions.

Loads V9 as the immutable source, saves a new Blender file, and rebuilds the full
GLB plus the existing 12 spatial tiles. Unsupported superstructure remains an
explicit reconstruction hypothesis rather than a claimed 1:1 archaeological model.
"""
import bpy, json, math, os, zipfile, gc
from mathutils import Vector

ROOT = "/workspace/changan_fullscale"
SRC = os.path.join(ROOT, "tang_changan_free_explore_v9_explorable_cinematic.blend")
OUT = os.path.join(ROOT, "tang_changan_free_explore_v10_archaeology_scaled.blend")
GLB = os.path.join(ROOT, "tang_changan_free_explore_v10_full_world.glb")
TILES_DIR = os.path.join(ROOT, "tiles_v10")
TILES_ZIP = os.path.join(ROOT, "tang_changan_v10_world_tiles.zip")
MANIFEST_IN = os.path.join(ROOT, "game_world_manifest_v9.json")
MANIFEST_OUT = os.path.join(ROOT, "game_world_manifest_v10.json")

bpy.ops.wm.open_mainfile(filepath=SRC)
scene = bpy.context.scene
scene.name = "唐长安V10·考古尺度校准与证据分层"
scene["Version"] = "v10_archaeology_scale_evidence_layers"
scene["MetersPerBlenderUnit"] = 1.0
scene["EvidencePolicy"] = "Measured surviving fabric and measured/reported footprints are separated from historical spatial anchors, disputed superstructure reconstructions, and game interpretation. Unknown measurements stay unknown."
scene["CitySurveyFrame_m"] = "9721 x 8651; mid-20th-century survey-scale frame; local-origin overlay only, not a georeferenced full-city reconstruction."
scene["OuterCityModelStatus"] = "V9 urban layout retained as a game-scale reconstruction; whole-city geometry is not certified as fully surveyed 1:1."
scene["DamingPalaceRelation"] = "Separate northeast extension outside the outer wall; not merged into the walled city."
scene["HanyuanHallPlatform_m"] = "76.8 east-west x 43 north-south; platform footprint, not timber hall eaves. Reported in architectural-archaeology literature reviewing the 1995-1996 excavation."
scene["HanyuanHallPlatformHeightStatus"] = "10.5 m proxy based on excavation director interview recollection; not treated as a survey-table exact value."
scene["PagodaPresentHeightStatus"] = "64.5 m engineering proxy from TLS paper; Xinhua separately reports 64.1 m; exact datum conventions not reconciled."
scene["TangTaijiDianStatus"] = "Superstructure dimensions, column grid and roof are not confirmed by systematic archaeological excavation; keep as replaceable reconstruction."

scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"
scene.unit_settings.scale_length = 1.0


def collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    p = parent or scene.collection
    if c.name not in [x.name for x in p.children]:
        p.children.link(c)
    return c

ROOTCOL = collection("V10_考古证据与可切换复原层")
GUIDE = collection("V10_证据测量参考_不渲染不导出", ROOTCOL)
ARCH = collection("V10_含元殿尺度校准与龙尾道复原层", ROOTCOL)


def tag(ob, **props):
    for k, v in props.items():
        ob[k] = v


def world_transform_mesh(ob, fn):
    """Apply an affine transform to mesh vertices in world coordinates."""
    if ob.type != "MESH" or ob.data is None:
        return
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    mw = ob.matrix_world.copy()
    inv = mw.inverted_safe()
    for vert in ob.data.vertices:
        vert.co = inv @ fn(mw @ vert.co)
    ob.data.update()


def box_bounds(objs):
    pts = [ob.matrix_world @ Vector(corner) for ob in objs for corner in ob.bound_box]
    if not pts:
        return None
    return (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts),
            max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))


def mesh_outline(name, coords, note):
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(coords, [(i, (i + 1) % len(coords)) for i in range(len(coords))], [])
    me.update()
    ob = bpy.data.objects.new(name, me)
    GUIDE.objects.link(ob)
    ob.display_type = "WIRE"
    ob.hide_render = True
    tag(ob, EvidenceClass="survey_reference_overlay", Export="false", EvidenceNote=note)
    return ob

# --- Unit and survey overlays: visible in Blender for inspection, absent from renders/GLBs. ---
city_w, city_d = 9721.0, 8651.0
mesh_outline("V10_参考框_外郭城调查范围_9721x8651m", [
    (-city_w/2, -city_d/2, 2.25), (city_w/2, -city_d/2, 2.25),
    (city_w/2, city_d/2, 2.25), (-city_w/2, city_d/2, 2.25)],
    "20世纪50年代调查所载外郭城总体范围控制值；位置为V9本地坐标系示意，不是地理配准。")
mesh_outline("V10_参考框_V9游戏城界约9600x8500m", [
    (-4800, -4250, 2.35), (4800, -4250, 2.35),
    (4800, 4250, 2.35), (-4800, 4250, 2.35)],
    "V9当前游戏坐标范围示意，不能冒充遗址实测墙线。")
for width, y in [(130.0, -70.0), (150.0, -112.0), (155.0, -154.0)]:
    mesh_outline(f"V10_朱雀大街候选路面宽_{width:.0f}m_不含路沟", [
        (-width/2, y-12, 2.4), (width/2, y-12, 2.4),
        (width/2, y+12, 2.4), (-width/2, y+12, 2.4)],
        "宽度候选并列：约130m为结合桥址/水沟的近期推算；约150m为史籍换算；150-155m见早期勘探/研究口径。不能平均或称唯一实测。")

# Mark separate palace extension; position is intentionally unchanged.
for ob in bpy.data.objects:
    if ob.type == "EMPTY" and ("大明宫" in ob.name or "Daming" in ob.name):
        tag(ob, SpatialRule="separate_northeast_extension_outside_outer_wall")

# --- Hanyuan Hall: measured platform plan corrected; upper timber architecture remains a hypothesis. ---
CX, CY = 3200.0, 4835.0
sx = 76.8 / 182.4
sy = 43.0 / 100.86
plaza_z = 2.6
old_base_z = 19.0
old_top_z = 24.5
new_top_z = plaza_z + 10.5
zbase_ratio = 10.5 / (old_top_z - old_base_z)

def podium_fn(p):
    return Vector((CX + (p.x-CX)*sx, CY + (p.y-CY)*sy,
                   plaza_z + (p.z-old_base_z)*zbase_ratio))

# Identify only the center hall, its immediate linked palace towers, and explicit hall detail meshes.
changed_hanyuan = 0
hidden_obsolete_steps = 0
for ob in list(bpy.data.objects):
    if ob.type != "MESH":
        continue
    nm = ob.name
    is_lower = nm == "含元殿_大朝正殿复原_台基下层"
    is_upper = nm == "含元殿_大朝正殿复原_台基上层"
    is_core = nm.startswith("含元殿_大朝正殿复原_")
    is_v7_detail = nm.startswith("V7_含元殿_")
    is_v9_detail = nm.startswith("V9_含元殿_") or nm.startswith("V9_V9_含元殿_")
    pavilion = ("翔鸾阁" in nm or "栖凤阁" in nm)
    if not (is_lower or is_upper or is_core or is_v7_detail or is_v9_detail or pavilion):
        continue

    # Retire unsupported straight axial stairways and the previous 3 straight ramp groups.
    if "南向踏步" in nm or "龙尾道_" in nm:
        ob.hide_render = True
        ob.hide_set(True)
        tag(ob, V10_Status="archived_not_exported", EvidenceClass="superseded_game_geometry",
            EvidenceNote="V9 straight axial stair/straight ramps replaced in V10; excavation interpretation does not support a central southern processional stair, and exact winding path is not metrically established.")
        hidden_obsolete_steps += 1
        continue
    if "台基望柱栏板合批" in nm:
        ob.hide_render = True
        ob.hide_set(True)
        tag(ob, V10_Status="archived_not_exported", EvidenceClass="low_confidence_game_detail",
            EvidenceNote="Prior perimeter balustrade is retained for rollback but hidden because the consulted evidence does not establish this full railing layout.")
        continue
    if "御道" in nm or "石板与磨蚀" in nm:
        # Large forecourt decoration has no surveyed full boundary; retain as game dressing.
        tag(ob, EvidenceClass="game_inference", MeasurementStatus="not_surveyed",
            EvidenceNote="Forecourt paving and wear are visual game dressing; not used to define the archaeological platform.")
        continue

    # Platforms and pavilions: use only the measured Hanyuan main platform for the exact rectangular anchor.
    if is_lower or is_upper:
        world_transform_mesh(ob, podium_fn)
        tag(ob, EvidenceClass="archaeological_footprint_reported_in_secondary_archaeology_review",
            MeasurementScope="Hanyuan Hall main platform plan, not timber hall or eaves",
            EastWest_m=76.8, NorthSouth_m=43.0, EvidenceConfidence="reported dimension; primary 1997 excavation report not retrieved",
            EvidenceSource="Xue Mengqi 2011 review of Tang Daming Palace Hanyuan Hall archaeological reconstruction debate; cites An Jiayao & Li Chunlin 1997 excavation report",
            MeasurementStatus="plan scale calibrated; tier edges beyond the reported plan remain interpretive",
            HeightProxy_m=10.5, HeightSource="excavation director interview recollection; not a survey-table measurement")
        changed_hanyuan += 1
        continue

    if pavilion:
        # Compress the earlier game-only inter-pavilion spacing around the central axis; geometry remains interpretive.
        is_pod = "台基" in nm or "基座" in nm
        pav_base = 19.0
        pav_top_old = 23.2
        pav_top_new = plaza_z + (pav_top_old-pav_base)*zbase_ratio
        if is_pod:
            fn = lambda p: Vector((CX+(p.x-CX)*sx, CY+(p.y-CY)*sy,
                                   plaza_z+(p.z-pav_base)*zbase_ratio))
        else:
            fn = lambda p: Vector((CX+(p.x-CX)*sx, CY+(p.y-CY)*sy,
                                   pav_top_new+(p.z-pav_top_old)*0.78))
        world_transform_mesh(ob, fn)
        tag(ob, EvidenceClass="disputed_reconstruction_or_game_inference",
            MeasurementStatus="no verified exact pavilion dimensions or full upper structure",
            EvidenceNote="Linked to Hanyuan Hall by the archaeological/layout discussion; upper timber, exact size, spacing and roofs are not measured. V10 scales the presentation relative to the measured central platform but does not claim 1:1 pavilion reconstruction.")
        changed_hanyuan += 1
        continue

    # Main hall timber/facade/roof details are scaled to sit coherently over the measured platform.
    fn = lambda p: Vector((CX+(p.x-CX)*sx, CY+(p.y-CY)*sy,
                           new_top_z+(p.z-old_top_z)*0.78))
    world_transform_mesh(ob, fn)
    tag(ob, EvidenceClass="disputed_reconstruction_or_game_inference",
        MeasurementStatus="upper timber superstructure not directly measurable from surviving foundations",
        EvidenceNote="V10 preserves a detailed replaceable reconstruction above the reported 76.8 x 43 m platform; column bay widths, eaves, roof tiers, brackets, doors and total hall height are not verified archaeological measurements.",
        Variant="V9-derived two-tier cinematic roof hypothesis; alternative roof interpretations remain open")
    changed_hanyuan += 1

# Add two winding, walkable interpretation routes. Geometry/path width are deliberately marked as hypotheses.
stone = bpy.data.materials.get("V9_砂岩细纹台基") or bpy.data.materials.get("V9_踏痕旧石板")
if stone is None:
    stone = bpy.data.materials.new("V10_龙尾道复原石材示意")
    stone.diffuse_color = (0.40, 0.37, 0.32, 1)

def make_winding_ramp(name, side, observed_side=False):
    sign = 1 if side == "east" else -1
    # 8 turns; plan is a visual interpretation, not a metrically surveyed trace.
    offs = [(180,-230),(148,-196),(163,-170),(122,-142),(136,-111),(92,-83),
            (106,-54),(62,-31),(40,-21)]
    if sign < 0:
        offs = [(-x,y) for x,y in offs]
    pts = [(CX+ox* (1 if abs(ox)>50 else 1), CY+oy, plaza_z) for ox,oy in offs]
    # progression is based on plan length, ending at the measured top-level platform edge.
    lens=[0.0]
    for a,b in zip(pts[:-1],pts[1:]):
        lens.append(lens[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    total=lens[-1]
    path=[]
    for i,(x,y,_z) in enumerate(pts):
        path.append((x,y,plaza_z+(new_top_z-plaza_z)*lens[i]/total))
    half_width=4.0
    left=[]; right=[]
    for i,(x,y,z) in enumerate(path):
        a=path[max(0,i-1)]; b=path[min(len(path)-1,i+1)]
        dx=b[0]-a[0]; dy=b[1]-a[1]; length=max(1e-6,math.hypot(dx,dy))
        nx=-dy/length; ny=dx/length
        left.append((x+nx*half_width,y+ny*half_width,z))
        right.append((x-nx*half_width,y-ny*half_width,z))
    verts=[]
    for l,r in zip(left,right):
        verts.extend([l,r,(r[0],r[1],r[2]-0.65),(l[0],l[1],l[2]-0.65)])
    faces=[]
    for i in range(len(path)-1):
        k=i*4; n=(i+1)*4
        faces.extend([(k,n,n+1,k+1),(k,k+1,k+2,k+3),
                      (k+3,k+2,n+2,n+3),(k,k+3,n+3,n)])
    faces.extend([(0,1,2,3),((len(path)-1)*4,(len(path)-1)*4+1,(len(path)-1)*4+2,(len(path)-1)*4+3)])
    me=bpy.data.meshes.new(name+"_mesh"); me.from_pydata(verts,[],faces); me.materials.append(stone); me.update()
    ob=bpy.data.objects.new(name,me); ARCH.objects.link(ob)
    tag(ob, GameID="V10_HANYUAN_LONGWEI_"+side.upper(), EvidenceClass=("archaeological_location_anchor_plus_inferred_geometry" if observed_side else "inferred_symmetric_reconstruction"),
        EvidenceConfidence=("medium for a ramp locus reported below the Qifeng Pavilion; low for this exact line and dimensions" if observed_side else "low; mirrored interpretation where the archaeological trace is not preserved"),
        MeasurementStatus="route centerline, width, segment angles and slope are illustrative, not surveyed",
        Width_m=8.0, HeightSpanProxy_m=10.5, EvidenceNote="Interpretation of winding Longwei access routes beside the flanking towers; no central southern axial ramp is shown. The excavated side and paired symmetry interpretation are kept distinct.", Collision="visual_walkable_proxy")
    return ob

ramp_east = make_winding_ramp("V10_含元殿_龙尾道东侧_位置有据线路推定", "east", True)
ramp_west = make_winding_ramp("V10_含元殿_龙尾道西侧_对称推定线路", "west", False)

# --- Great Wild Goose Pagoda: calibrate the present-day tower proxy to published TLS dimensions. ---
PAG_X, PAG_Y = 2000.0, -2266.67
base = bpy.data.objects.get("V9_大雁塔_多层石台基与压沿")
if base is None:
    raise RuntimeError("Could not locate Great Wild Goose Pagoda base mesh")
base_bounds = box_bounds([base])
base_min_z, base_max_z = base_bounds[4], base_bounds[5]
base_h = base_max_z - base_min_z
base_xy_scale = 25.5 / max(base.dimensions.x, base.dimensions.y)
base_z_scale = 4.2 / base_h
base_fn = lambda p: Vector((PAG_X+(p.x-PAG_X)*base_xy_scale,
                            PAG_Y+(p.y-PAG_Y)*base_xy_scale,
                            base_min_z+(p.z-base_min_z)*base_z_scale))
world_transform_mesh(base, base_fn)
tag(base, EvidenceClass="present_day_TLS_measured_reference_proxy",
    EvidenceSource="Lin, Xue & Wang 2024, ACM Journal on Computing and Cultural Heritage 17(2), DOI 10.1145/3639932",
    MeasurementScope="present-day pagoda base/plinth bottom edge and base height, not the Tang founding-period tower",
    BottomSide_m=25.5, Height_m=4.2, EvidenceConfidence="published TLS paper values; survey definition is source-specific",
    InnerTiersStatus="scaled illustrative courses; dimensions of upper courses not listed in the accessible paper text")

# Base top after calibration: 2.16 + 4.2 m. Scale rest of the present seven-storey profile to total reported 64.5 m.
base_top_new = base_min_z + 4.2
old_total_objects = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("V9_大雁塔_") and o != base]
old_tower_bounds = box_bounds(old_total_objects + [base])
old_roof_top = old_tower_bounds[5]
old_base_top = base_max_z
upper_scale_z = (64.5 - 4.2) / max(1e-6, old_roof_top-old_base_top)
upper_scale_xy = 25.5 / 29.24  # V9 brick-body reported geometry width; the first roof eave may overhang the base.
for ob in old_total_objects:
    fn = lambda p: Vector((PAG_X+(p.x-PAG_X)*upper_scale_xy,
                           PAG_Y+(p.y-PAG_Y)*upper_scale_xy,
                           base_top_new+(p.z-old_base_top)*upper_scale_z))
    world_transform_mesh(ob, fn)
    tag(ob, EvidenceClass="present_day_form_reconstruction_from_TLS_outline",
        EvidenceSource="TLS paper reports current seven-storey form; only selected overall values are calibrated in V10",
        MeasurementStatus="current profile proxy; individual storey dimensions/eaves are not claimed surveyed by this model",
        HistoricalWarning="Current seven-storey appearance is not the Tang 652 founding-period form; later repair history is incorporated.")

# Tag the Taiji Palace/Taiji Hall as a spatial-anchor reconstruction, not as a measured building.
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    if "太极殿" in ob.name or "两仪殿" in ob.name or "承天门" in ob.name:
        tag(ob, EvidenceClass="literary_spatial_anchor_plus_inferred_superstructure",
            HistoricalLocationStatus="palace axial/functional relationship is a research anchor",
            MeasurementStatus="exact Chang'an building footprint, column grid, roof and timber dimensions not confirmed in reviewed archaeological sources",
            EvidenceNote="2024 Han Jianhua archaeology review states Taiji Palace lacked systematic archaeological work; do not transfer Luoyang Taiji Hall measurements.")

# Store important palace relations as metadata (Daming remains a separate northeast extension).
scene["DamingPalaceAnchor_m"] = "center (3200, 4835) in local model coordinates; local placement anchor, not GIS surveyed coordinates"
scene["DamingPalaceSeparateExtension"] = True
scene["DamingPalaceOutsideSurveyNorthEdge"] = True

# Set V10 metadata/version on new objects and update viewport to the Daming/ Hanyuan close view.
for ob in [ramp_east, ramp_west]:
    ob.hide_render = False
cam = bpy.data.objects.get("V9_Camera_大明宫_含元殿龙尾道人眼镜头")
if cam and cam.type == "CAMERA":
    cam.location = (3200.0, 4635.0, 3.0)
    target = Vector((3200.0, 4835.0, 26.0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 34
    cam.data.dof.use_dof = False
    scene.camera = cam
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 2200
scene.render.resolution_y = 1375
scene.render.resolution_percentage = 100
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_floor = False
            try: area.spaces.active.shading.type = "MATERIAL"
            except Exception: area.spaces.active.shading.type = "SOLID"

# Validate principal directly supported dimensions before saving/exporting.
bpy.context.view_layer.update()
platform = bpy.data.objects.get("含元殿_大朝正殿复原_台基下层")
if platform is None:
    raise RuntimeError("Missing Hanyuan platform lower mesh")
assert abs(platform.dimensions.x-76.8) < 0.03, ("Hanyuan platform EW", platform.dimensions.x)
assert abs(platform.dimensions.y-43.0) < 0.03, ("Hanyuan platform NS", platform.dimensions.y)
bpy.context.view_layer.update()
assert abs(base.dimensions.x-25.5) < 0.03 and abs(base.dimensions.y-25.5) < 0.03, ("Pagoda base", tuple(base.dimensions))
assert abs(base.dimensions.z-4.2) < 0.03, ("Pagoda base height", base.dimensions.z)
new_tower_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("V9_大雁塔_") and not o.hide_render]
tower_bounds = box_bounds(new_tower_objs)
actual_h = tower_bounds[5] - tower_bounds[4]
assert abs(actual_h-64.5) < 0.25, ("Pagoda total height", actual_h, tower_bounds)

scene["V10_Validation"] = "PASS: Hanyuan main platform 76.8 x 43.0 m; present-day pagoda base 25.5 x 25.5 x 4.2 m and total-height proxy 64.5 m. Other wooden superstructures remain explicitly reconstructed."
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("V10_BLEND_SAVED", OUT, os.path.getsize(OUT), flush=True)
print("V10_HANYUAN_PLATFORM", tuple(round(v,3) for v in platform.dimensions), "changed", changed_hanyuan, "retired_stairs", hidden_obsolete_steps, flush=True)
print("V10_PAGODA", tuple(round(v,3) for v in base.dimensions), "bounds", tuple(round(v,3) for v in tower_bounds), "total_height", round(actual_h,3), flush=True)

# --- Full static GLB export; evidence reference guides and archived geometry stay out. ---
def is_guide(ob):
    return any(c.name.startswith("V10_证据测量参考") for c in ob.users_collection)
export_objs=[]
for ob in scene.objects:
    if ob.type != "MESH" or ob.hide_render or is_guide(ob):
        continue
    if any(c.name.startswith("00_V5_旧宫殿低模代理") for c in ob.users_collection):
        continue
    export_objs.append(ob)
if not export_objs:
    raise RuntimeError("V10 GLB export found no meshes")
bpy.ops.object.select_all(action="DESELECT")
for ob in export_objs:
    ob.select_set(True)
bpy.context.view_layer.objects.active = export_objs[0]
bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", use_selection=True,
    export_cameras=False, export_lights=False, export_extras=True,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    export_draco_position_quantization=16, export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12, export_draco_color_quantization=8,
    export_draco_generic_quantization=12)
if not os.path.exists(GLB) or os.path.getsize(GLB) < 1024*1024:
    raise RuntimeError("V10 full-world GLB missing or too small")
print("V10_FULL_GLB", GLB, os.path.getsize(GLB), "mesh_objects", len(export_objs), flush=True)

# --- Rebuild 12 spatial tiles from the previous manifest, preserving its grid and bounds. ---
with open(MANIFEST_IN, encoding="utf-8") as f:
    manifest=json.load(f)
os.makedirs(TILES_DIR, exist_ok=True)

def get_bounds(ob):
    pts=[ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts),min(p.z for p in pts),max(p.z for p in pts))

def clip_plane(poly, axis, bound, keep_less):
    if not poly: return []
    out=[]
    for i in range(len(poly)):
        a=poly[i-1]; b=poly[i]
        ina=(a[axis] <= bound+1e-6) if keep_less else (a[axis] >= bound-1e-6)
        inb=(b[axis] <= bound+1e-6) if keep_less else (b[axis] >= bound-1e-6)
        if ina and inb: out.append(b)
        elif ina and not inb:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den; out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
        elif (not ina) and inb:
            den=b[axis]-a[axis]
            if abs(den)>1e-9:
                t=(bound-a[axis])/den; out.append(tuple(a[k]+t*(b[k]-a[k]) for k in range(3)))
            out.append(b)
    return out

def clip_poly_to_tile(poly, b):
    poly=clip_plane(poly,0,b["min_x"],False)
    poly=clip_plane(poly,0,b["max_x"],True)
    poly=clip_plane(poly,1,b["min_y"],False)
    poly=clip_plane(poly,1,b["max_y"],True)
    return poly

def clipped_obj_for_tile(ob, tileid, bounds, coll):
    src=ob.data
    if not src or len(src.polygons)==0: return None
    src.calc_loop_triangles()
    outv=[]; outf=[]; outmi=[]; matrix=ob.matrix_world
    for tri in src.loop_triangles:
        poly=[tuple(matrix@src.vertices[vi].co) for vi in tri.vertices]
        poly=clip_poly_to_tile(poly,bounds)
        if len(poly)<3: continue
        mi=src.polygons[tri.polygon_index].material_index
        for i in range(1,len(poly)-1):
            k=len(outv); outv.extend([poly[0],poly[i],poly[i+1]])
            outf.append((k,k+1,k+2)); outmi.append(mi)
    if not outf: return None
    me=bpy.data.meshes.new("V10_TILECLIP_"+ob.name[:58]+"_mesh")
    me.from_pydata(outv,[],outf)
    mats=list(src.materials) or [stone]
    for mat in mats: me.materials.append(mat)
    me.update()
    for p,mi in zip(me.polygons,outmi): p.material_index=max(0,min(len(mats)-1,mi))
    new=bpy.data.objects.new("V10_TILECLIP_"+ob.name[:64]+"_"+tileid,me)
    coll.objects.link(new)
    tag(new, GameID=str(ob.get("GameID",ob.name))+"_CLIPPED_"+tileid,
        EvidenceClass=ob.get("EvidenceClass",ob.get("Evidence","game_reconstruction")),
        EvidenceNote=ob.get("EvidenceNote",""), SourceObject=ob.name)
    return new

renderable=export_objs
object_bounds={ob.name:get_bounds(ob) for ob in renderable}
source_tiles=list(manifest.get("tiles",[]))
if len(source_tiles) != 12:
    raise RuntimeError("Expected 12 inherited spatial tiles; got "+str(len(source_tiles)))
tile_results=[]
for idx,tile in enumerate(source_tiles,1):
    oldid=tile.get("tile_id","tile")
    tileid=oldid.replace("V9","V10")
    bounds=tile["bounds_m"]
    tb=(bounds["min_x"],bounds["max_x"],bounds["min_y"],bounds["max_y"])
    picked=[]; clipped=[]
    temp=collection("V10_TEMP_EXPORT_"+tileid)
    for ob in renderable:
        bx0,bx1,by0,by1,bz0,bz1=object_bounds[ob.name]
        if bx1<tb[0] or bx0>tb[1] or by1<tb[2] or by0>tb[3]: continue
        crosses=(bx0<tb[0]-1e-4 or bx1>tb[1]+1e-4 or by0<tb[2]-1e-4 or by1>tb[3]+1e-4)
        large=(bx1-bx0>80 or by1-by0>80)
        if crosses and large:
            new=clipped_obj_for_tile(ob,tileid,bounds,temp)
            if new: clipped.append(new)
        else:
            cx=(bx0+bx1)*.5; cy=(by0+by1)*.5
            if bounds["min_x"]<=cx<=bounds["max_x"] and bounds["min_y"]<=cy<=bounds["max_y"]:
                picked.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in picked+clipped: ob.select_set(True)
    selected=picked+clipped
    if not selected:
        raise RuntimeError("Empty V10 tile: "+tileid)
    bpy.context.view_layer.objects.active=selected[0]
    tile_path=os.path.join(TILES_DIR,tileid+".glb")
    print("V10_TILE_START",idx,"/12",tileid,"objects",len(picked),"clipped",len(clipped),flush=True)
    bpy.ops.export_scene.gltf(filepath=tile_path,export_format="GLB",use_selection=True,
        export_cameras=False,export_lights=False,export_extras=True,
        export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,
        export_draco_position_quantization=16,export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,export_draco_color_quantization=8,
        export_draco_generic_quantization=12)
    if not os.path.exists(tile_path) or os.path.getsize(tile_path)<1024:
        raise RuntimeError("V10 tile export failed: "+tileid)
    tile["tile_id"]=tileid
    tile["glb_path"]="tiles_v10/"+tileid+".glb"
    tile["mesh_object_count"]=len(selected)
    tile["clipped_large_mesh_count"]=len(clipped)
    tile["glb_bytes"]=os.path.getsize(tile_path)
    tile_results.append({"tile_id":tileid,"path":tile_path,"bytes":os.path.getsize(tile_path),"objects":len(selected),"clipped":len(clipped)})
    bpy.ops.object.select_all(action="DESELECT")
    for ob in clipped:
        me=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        if me and me.users==0: bpy.data.meshes.remove(me)
    bpy.data.collections.remove(temp)
    gc.collect()
    print("V10_TILE_DONE",idx,"/12",tileid,flush=True)

with zipfile.ZipFile(TILES_ZIP,"w",zipfile.ZIP_DEFLATED,compresslevel=1) as zf:
    for rec in tile_results:
        zf.write(rec["path"],arcname="tiles_v10/"+os.path.basename(rec["path"]))
manifest["version"]="v10_archaeology_scale_evidence_layers"
manifest["build_note"]="V9 preserved. Hanyuan main platform footprint calibrated to 76.8x43m; current Great Wild Goose Pagoda present-day proxy calibrated to published TLS values. Taiji Hall and lost timber superstructures remain explicitly inferred. Daming Palace retained as separate northeast extension outside the outer wall."
manifest["evidence_policy"]={
    "unit":"1 Blender Unit = 1 m; metric scene units",
    "city_extent_reference_m":{"east_west":9721,"north_south":8651,"status":"mid-20th-century survey-scale control frame; local coordinate overlay, not full-city GIS reconstruction"},
    "hanyuan_platform":{"east_west":76.8,"north_south":43.0,"scope":"main hall platform plan only, not timber hall or eaves","height_proxy_m":10.5,"height_note":"excavation director interview recollection; not an original survey table"},
    "pagoda_present_day":{"base_bottom_side_m":25.5,"base_height_m":4.2,"total_height_proxy_m":64.5,"alternative_reported_total_height_m":64.1,"warning":"present-day seven-storey form; not Tang founding-period 652 form"},
    "taiji_hall":"Exact Chang'an Taiji Hall base, grid, timber and roof not confirmed in reviewed systematic archaeology; V10 keeps a tagged replaceable reconstruction.",
    "daming_palace":"Separate northeast extension outside outer wall; retained as an independent object group.",
    "general":"Do not label unsupported wooden upper structures or unsurveyed city fabric as verified exact 1:1 reconstruction."
}
manifest["tile_export_archive"]="tang_changan_v10_world_tiles.zip"
with open(MANIFEST_OUT,"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)
print("V10_TILE_ARCHIVE",TILES_ZIP,os.path.getsize(TILES_ZIP),"count",len(tile_results),flush=True)
print("V10_MANIFEST",MANIFEST_OUT,"tiles",len(tile_results),flush=True)
