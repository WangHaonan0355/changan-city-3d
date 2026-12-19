import bpy

SRC = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_48_gray.blend'
DST = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/tang_changan_free_explore_v10_49_daylight.blend'

bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene

# 1) 关掉夕照电影灯（暖色主光），保留冷色补光但压低
WARM_OFF = ['V6_大明宫_夕照主补光', 'V6_太极宫_暖色轮廓补光', 'V6_电影主光_低角暖阳']
COLD_SCALE = {'V6_大明宫_水面冷色轮廓': 0.25, 'V6_太极宫_冷色环境补光': 0.25}

for o in bpy.data.objects:
    if o.type != 'LIGHT':
        continue
    if o.name in WARM_OFF:
        o.hide_render = True
        print('OFF', o.name, flush=True)
    elif o.name in COLD_SCALE:
        o.data.energy = o.data.energy * COLD_SCALE[o.name]
        print('DIM', o.name, '->', round(o.data.energy, 1), flush=True)
    elif o.name == '长安暖日光':
        # 白天主日光：白、够亮、角度中等
        o.data.energy = 4.2
        o.data.color = (1.0, 1.0, 1.0)
        o.rotation_euler = (0.9, 0.0, 2.5)
        print('SUN', o.name, 'energy 4.2 white', flush=True)

# 2) 天空改成白天
if sc.world and sc.world.use_nodes:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value = (0.52, 0.64, 0.85, 1.0)
            n.inputs[1].default_value = 1.9
            print('WORLD daylight strength 1.9', flush=True)

# 3) 曝光微调（不改 AgX，保持与原版同一色彩管理）
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = 0.0

bpy.ops.wm.save_as_mainfile(filepath=DST, compress=False)
print('SAVED', DST, flush=True)
