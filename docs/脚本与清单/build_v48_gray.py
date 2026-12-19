import bpy, json

SRC = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_45_aiuv.blend'
DST = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_48_gray.blend'

GRANITE_D = 'F:/新建文件夹/yyz_photos/tex/granite_tile_Diffuse_1k.jpg'
GRANITE_R = 'F:/新建文件夹/yyz_photos/tex/granite_tile_Rough_1k.jpg'
GRANITE_N = 'F:/新建文件夹/yyz_photos/tex/granite_tile_nor_gl_1k.jpg'

GAIN = 1.15
LIFT = 0.02
CEIL = 0.85

bpy.ops.wm.open_mainfile(filepath=SRC)

AI_KEYS = ['DanfengAI', '大雁塔', '雁塔', '市楼', 'JL_东市', '酒楼', '荐福寺', '大兴善寺', '青龙寺', '西明寺',
           '含元殿', '太极宫', 'V10_', 'V7_', 'V6_', 'W062_', 'EXT_CC0', 'IL_', 'DM_']


def is_ai(name):
    if 'V9_' in name or 'V4_' in name and '坊巷' not in name:
        return True
    return any(k in name for k in AI_KEYS)


def make_gray(src_name, new_name):
    """复制材质 -> 石板贴图 -> 显式线性灰度(R=G=B) -> 增益/抬底 -> Base Color。
    不改投影方式、不改坐标源、不动 Image 色彩空间。"""
    src = bpy.data.materials.get(src_name)
    if src is None or not src.use_nodes:
        print('SKIP_SRC', src_name, flush=True)
        return None
    m = src.copy()
    m.name = new_name
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links

    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        print('SKIP_NOBSDF', src_name, flush=True)
        bpy.data.materials.remove(m)
        return None

    # 1) 按贴图文件名定位节点（不依赖节点名）
    diff_node = norm_node = rough_node = None
    for n in nodes:
        if n.type != 'TEX_IMAGE' or n.image is None:
            continue
        nm = n.image.name
        if 'dirt_Diffuse' in nm or 'clay_plaster_Diffuse' in nm or 'granite_tile_Diffuse' in nm:
            diff_node = n
        elif 'dirt_nor_gl' in nm or 'granite_tile_nor_gl' in nm:
            norm_node = n
        elif 'dirt_Rough' in nm or 'granite_tile_Rough' in nm:
            rough_node = n

    if diff_node is None:
        # 纯色材质：按自身基色亮度转中性灰，保持原有明暗层次
        base = bsdf.inputs['Base Color']
        if base.is_linked:
            print('SKIP_LINKED_NOTEX', src_name, flush=True)
            bpy.data.materials.remove(m)
            return None
        c = base.default_value
        y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        v = min(max(y * GAIN + LIFT, 0.02), CEIL)
        base.default_value = (v, v, v, 1.0)
        m['g48_revision'] = 1
        m['g48_source'] = src_name
        m['g48_gain'] = GAIN
        m['g48_flat'] = True
        print('FLAT', src_name, 'luma %.4f -> %.4f' % (y, v), flush=True)
        return m

    # 2) 换图（投影/坐标连接完全保留）
    diff_node.image = bpy.data.images.load(GRANITE_D, check_existing=True)
    if norm_node is not None:
        norm_node.image = bpy.data.images.load(GRANITE_N, check_existing=True)
    if rough_node is not None:
        rough_node.image = bpy.data.images.load(GRANITE_R, check_existing=True)

    # 3) 原生 base 链接断开（可追溯，但不再参与输出）
    base = bsdf.inputs['Base Color']
    for lk in list(base.links):
        links.remove(lk)

    def math_node(op, a, b_const=None):
        n = nodes.new('ShaderNodeMath')
        n.operation = op
        n.label = 'G48_GRAY'
        links.new(a, n.inputs[0])
        if b_const is not None:
            n.inputs[1].default_value = b_const
        return n.outputs[0]

    sep = nodes.new('ShaderNodeSeparateColor')
    sep.mode = 'RGB'
    sep.label = 'G48_GRAY'
    links.new(diff_node.outputs['Color'], sep.inputs['Color'])

    r = math_node('MULTIPLY', sep.outputs['Red'], 0.2126)
    g = math_node('MULTIPLY', sep.outputs['Green'], 0.7152)
    b = math_node('MULTIPLY', sep.outputs['Blue'], 0.0722)
    add1 = nodes.new('ShaderNodeMath'); add1.operation = 'ADD'; add1.label = 'G48_GRAY'
    links.new(r, add1.inputs[0]); links.new(g, add1.inputs[1])
    add2 = nodes.new('ShaderNodeMath'); add2.operation = 'ADD'; add2.label = 'G48_GRAY'
    links.new(add1.outputs[0], add2.inputs[0]); links.new(b, add2.inputs[1])

    v = math_node('MULTIPLY', add2.outputs[0], GAIN)
    v = math_node('ADD', v, LIFT)
    v = math_node('MAXIMUM', v, 0.02)
    v = math_node('MINIMUM', v, CEIL)

    comb = nodes.new('ShaderNodeCombineColor')
    comb.mode = 'RGB'
    comb.label = 'G48_GRAY'
    for ch in ('Red', 'Green', 'Blue'):
        links.new(v, comb.inputs[ch])
    links.new(comb.outputs['Color'], base)

    m['g48_revision'] = 1
    m['g48_source'] = src_name
    m['g48_gain'] = GAIN
    return m


# ---------------- 白名单 ----------------
ROAD_MAP = {
    'GROUND_路网': 'G48_路面',
    'GROUND_地台': 'G48_地台',
    '地图底板_深陶土': 'G48_底板',
    'V4_巷道夯土磨耗_游戏重建': 'G48_巷_磨耗',
    'V4_浅排水线暗土_游戏重建': 'G48_巷_排水',
    'V4_巷边沉积土_游戏重建': 'G48_巷_沉积',
    'V4_局部补石_游戏重建': 'G48_巷_补石',
    'EX_铺地_巷土': 'G48_巷土',
}
COURT_MAP = {'MINJU_STD_地面_亮': 'G48_庭院地面'}

made = {}
for old, new in {**ROAD_MAP, **COURT_MAP}.items():
    r = make_gray(old, new)
    if r is not None:
        made[old] = r.name
print('MADE', made, flush=True)

# 只保留真正建成的映射，避免 KeyError
ROAD_MAP = {k: v for k, v in ROAD_MAP.items() if k in made}
COURT_MAP = {k: v for k, v in COURT_MAP.items() if k in made}
print('EFFECTIVE_ROAD_MAP', ROAD_MAP, flush=True)
print('EFFECTIVE_COURT_MAP', COURT_MAP, flush=True)

road_names = set(ROAD_MAP.values())
court_names = set(COURT_MAP.values())


def in_whitelist(name):
    if name == '全城主路网_11南北街与14东西街':
        return True
    if name == '全城地台_外郭城工作范围_9600x8500m':
        return True
    if name.startswith('V4_W') and name.endswith('坊巷浅沟车辙与补石_视觉层'):
        return True
    if name.startswith('W') and name.endswith('可步行主巷与支巷'):
        return True
    if name.startswith('S') and name.endswith('地块围墙与路径'):
        return True
    return False


changed = 0
changed_objs = 0
ai_hits = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not in_whitelist(o.name):
        continue
    if is_ai(o.name):
        ai_hits.append(o.name)
        continue
    is_court = o.name.endswith('地块围墙与路径')
    hit = False
    for slot in o.material_slots:
        mm = slot.material
        if mm is None:
            continue
        if is_court:
            if mm.name in COURT_MAP:
                slot.material = bpy.data.materials[COURT_MAP[mm.name]]
                changed += 1
                hit = True
        else:
            if mm.name in ROAD_MAP:
                slot.material = bpy.data.materials[ROAD_MAP[mm.name]]
                changed += 1
                hit = True
    if hit:
        changed_objs += 1

print('CHANGED_OBJS', changed_objs, 'SLOTS', changed, flush=True)
print('AI_BLOCKED', len(ai_hits), ai_hits[:5], flush=True)

# ---------------- 校验 ----------------
# 1) AI 对象不得使用任何 G48 材质
bad = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not is_ai(o.name):
        continue
    for s in o.material_slots:
        if s.material and s.material.name.startswith('G48_'):
            bad.append((o.name, s.material.name))
print('VERIFY_ai_using_g48', len(bad), bad[:5], flush=True)

# 2) 共享材质用户数应下降 40（40 个 S* 地面槽脱离）
ms = bpy.data.materials.get('MINJU_STD_地面_亮')
print('VERIFY_minju_ground_matusers', ms.users if ms else None, flush=True)

# 3) AI 材质投影未被改动（抽大雁塔材质核对）
for mn in ['Material.001', 'Material.008']:
    mm = bpy.data.materials.get(mn)
    if mm and mm.use_nodes:
        for n in mm.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                print('VERIFY_ai_proj', mn, n.image.name if n.image else None,
                      n.projection, flush=True)
                break

# 4) 场景设置保持
sc = bpy.context.scene
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
print('VERIFY_view', sc.view_settings.view_transform, sc.view_settings.look, flush=True)

json.dump({'made': made, 'changed_objects': changed_objs, 'changed_slots': changed,
           'gain': GAIN, 'lift': LIFT, 'ceil': CEIL},
          open('F:/WorkBuddy/2026-10-25-14-44-10/agent_room/v48_build.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
