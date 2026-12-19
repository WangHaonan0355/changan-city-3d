import bpy, json, os

BLEND = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_47_road.blend'
OUT = 'F:/WorkBuddy/2026-10-25-14-44-10/agent_room/ground_diag.json'
os.makedirs(os.path.dirname(OUT), exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)

TARGETS = [
    'MINJU_STD_地面_亮',      # v10.45 原地面（dirt）
    'GROUND_路网',            # v10.45 原主路网（dirt），v47 后应 0 用户
    'GROUND_路网_石板v47',    # v47 新版
    'GROUND_地台_石板v47',
    'S0404_地面_石板v47',
]


def img_stats(img):
    """平均线性亮度 + 中位数近似（抽样）"""
    if img is None:
        return None
    w, h = img.size
    if w == 0 or h == 0:
        return None
    px = list(img.pixels)
    ch = img.channels
    n = 0
    s = 0.0
    # 抽样，避免 1k 图全量遍历太慢
    step = max(1, (w * h) // 20000)
    for i in range(0, w * h, step):
        b = i * ch
        s += 0.2126 * px[b] + 0.7152 * px[b + 1] + 0.0722 * px[b + 2]
        n += 1
    return {'size': [w, h], 'channels': ch, 'mean_luma_linear': round(s / n, 4) if n else None,
            'colorspace': img.colorspace_settings.name}


def dump_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        return {'name': name, 'exists': False}
    d = {'name': name, 'exists': True, 'users': m.users, 'use_nodes': m.use_nodes,
         'blend_method': getattr(m, 'blend_method', None)}
    if not m.use_nodes:
        return d
    nt = m.node_tree
    nodes = []
    for n in nt.nodes:
        e = {'name': n.name, 'type': n.type, 'label': n.label}
        if n.type == 'TEX_IMAGE' and n.image:
            e['image'] = n.image.name
            e['image_stats'] = img_stats(n.image)
            e['projection'] = getattr(n, 'projection', None)
            e['extension'] = getattr(n, 'extension', None)
            e['interpolation'] = getattr(n, 'interpolation', None)
            e['tex_coord_source'] = None
        elif n.type in ('MIX_RGB', 'MIX'):
            e['blend_type'] = getattr(n, 'blend_type', None)
            try:
                e['fac'] = n.inputs['Fac'].default_value
            except Exception:
                pass
            try:
                e['color2'] = list(n.inputs[2].default_value)
            except Exception:
                pass
        elif n.type == 'BSDF_PRINCIPLED':
            bs = {}
            for key in ('Base Color', 'Roughness', 'Metallic', 'Specular IOR Level', 'IOR'):
                if key in n.inputs:
                    inp = n.inputs[key]
                    try:
                        v = list(inp.default_value) if hasattr(inp.default_value, '__len__') else inp.default_value
                    except Exception:
                        v = None
                    bs[key] = {'linked': inp.is_linked, 'value': v}
            e['bsdf'] = bs
        elif n.type == 'MAPPING':
            try:
                e['scale'] = list(n.inputs['Scale'].default_value)
                e['location'] = list(n.inputs['Location'].default_value)
            except Exception:
                pass
        nodes.append(e)
        # 找纹理坐标源
        if n.type == 'TEX_IMAGE':
            for l in nt.links:
                if l.to_node == n and l.to_socket.name == 'Vector':
                    nodes[-1]['tex_coord_source'] = '%s.%s' % (l.from_node.type, l.from_socket.name)
    links = ['%s.%s -> %s.%s' % (l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
             for l in nt.links]
    d['nodes'] = nodes
    d['links'] = links
    return d


report = {'blend': BLEND, 'view_transform': None, 'materials': []}
sc = bpy.context.scene
report['view_transform'] = [sc.view_settings.view_transform, sc.view_settings.look]
report['world'] = []
if sc.world and sc.world.use_nodes:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            report['world'].append({'color': list(n.inputs[0].default_value),
                                    'strength': n.inputs[1].default_value})
report['lights'] = []
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        report['lights'].append({'name': o.name, 'energy': o.data.energy,
                                 'type': o.data.type, 'hide_render': o.hide_render,
                                 'rot': [round(a, 3) for a in o.rotation_euler]})

for t in TARGETS:
    report['materials'].append(dump_mat(t))

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print('DUMPED', OUT, flush=True)
for m in report['materials']:
    if not m.get('exists'):
        print('MISSING', m['name'], flush=True)
        continue
    print('MAT', m['name'], 'users', m['users'], flush=True)
    for n in m.get('nodes', []):
        if n['type'] == 'TEX_IMAGE':
            print('   TEX', n.get('image'), n.get('image_stats'), 'src', n.get('tex_coord_source'), flush=True)
        if n['type'] == 'BSDF_PRINCIPLED':
            print('   BSDF base', n['bsdf'].get('Base Color'), 'rough', n['bsdf'].get('Roughness'), flush=True)
