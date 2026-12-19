import bpy
import json
import os
from mathutils import Vector

OUT = "/workspace/changan_fullscale/assets/blendswap_chinese_temple_inspection.json"
objs = list(bpy.data.objects)
mesh_objs = [o for o in objs if o.type == "MESH"]
scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
mins = Vector((float("inf"),) * 3)
maxs = Vector((float("-inf"),) * 3)
entries = []
total_polys = 0
total_verts = 0
for obj in mesh_objs:
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    poly_count = len(mesh.polygons)
    vert_count = len(mesh.vertices)
    total_polys += poly_count
    total_verts += vert_count
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    for p in corners:
        mins.x = min(mins.x, p.x); mins.y = min(mins.y, p.y); mins.z = min(mins.z, p.z)
        maxs.x = max(maxs.x, p.x); maxs.y = max(maxs.y, p.y); maxs.z = max(maxs.z, p.z)
    entries.append({
        "name": obj.name,
        "vertices": vert_count,
        "polygons": poly_count,
        "dimensions": [round(float(v), 4) for v in obj.dimensions],
        "materials": [m.name for m in obj.data.materials if m],
        "has_uv": bool(mesh.uv_layers),
        "modifiers": [m.type for m in obj.modifiers],
        "location": [round(float(v), 4) for v in obj.location],
    })
    eval_obj.to_mesh_clear()
material_report = []
for mat in bpy.data.materials:
    image_nodes = []
    if mat.use_nodes and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                image_nodes.append({"image": n.image.name, "packed": bool(n.image.packed_file), "filepath": n.image.filepath})
    material_report.append({"name": mat.name, "use_nodes": bool(mat.use_nodes), "images": image_nodes})
report = {
    "source": "/workspace/changan_fullscale/assets/sources/Chinese_temple_blendswap_24990.blend",
    "site_title": "Chinese temple",
    "creator": "floppino",
    "license": "CC0, as declared on BlendSwap",
    "blender_version_file": bpy.app.version_string,
    "scene": scene.name,
    "object_count": len(objs),
    "mesh_object_count": len(mesh_objs),
    "total_mesh_vertices_evaluated": total_verts,
    "total_mesh_polygons_evaluated": total_polys,
    "world_bounds_min": [round(float(v), 4) for v in mins] if mesh_objs else None,
    "world_bounds_max": [round(float(v), 4) for v in maxs] if mesh_objs else None,
    "world_dimensions": [round(float(v), 4) for v in (maxs - mins)] if mesh_objs else None,
    "materials": material_report,
    "objects": entries,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("ASSET_INSPECTION", json.dumps({k: report[k] for k in ("blender_version_file", "object_count", "mesh_object_count", "total_mesh_vertices_evaluated", "total_mesh_polygons_evaluated", "world_dimensions")}, ensure_ascii=False))
