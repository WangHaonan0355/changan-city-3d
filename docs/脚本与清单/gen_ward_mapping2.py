# -*- coding: utf-8 -*-
"""真实坊名 -> 项目网格 映射（等比 Y 变换版）"""
import csv, json
from collections import Counter

OUT = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = OUT + 'free_explore_108_wards.csv'

EAST = {
    1: ['兴道', '开化', '安仁', '光福', '靖善', '兰陵', '开明', '保宁', '安义'],
    2: ['务本', '崇义', '长兴', '永乐', '靖安', '安善', '大业', '昌乐', '安德'],
    3: ['翊善', '光宅', '永昌', '来庭', '永兴', '广化', '崇仁', '平康', '宣阳',
        '亲仁', '永宁', '永崇', '昭国', '晋昌', '通善', '通济'],
    4: ['长乐', '大宁', '安兴', '胜业', '东市', '安邑', '宣平', '昇平',
        '修行', '修正', '青龙', '曲江池'],
    5: ['禁苑', '兴宁', '永嘉', '兴庆', '道政', '常乐', '靖恭', '新昌', '昇道', '修德'],
}
WEST = {
    1: ['立政', '敦化', '丰乐', '安业', '崇业', '永达', '道德', '光行', '延祚'],
    2: ['太平', '道义', '兴化', '崇德', '怀真', '宣义', '安丰', '昌明', '安乐'],
    3: ['修德', '辅兴', '颁政', '布政', '延寿', '光德', '延康', '崇贤', '延福',
        '永安', '敦义', '大通', '大安'],
    4: ['安定', '休祥', '金城', '醴泉', '西市', '怀远', '长寿', '嘉会', '永安',
        '通轨', '昭行'],
    5: ['修真', '普宁', '义宁', '居德', '群贤', '怀德', '崇化', '丰邑', '待贤',
        '永和', '常安', '和平', '永阳'],
}

proj = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
YS = sorted({float(r['Y_center_m']) for r in proj})
Y_MIN, Y_MAX = min(YS), max(YS)
Y_SPAN = Y_MAX - Y_MIN

COL_W = {6: 1, 5: 1, 4: 2, 3: 3, 2: 4, 1: 5}
COL_E = {7: 1, 8: 1, 9: 2, 10: 3, 11: 4, 12: 5}

def rank_for(y, n):
    """把项目 Y 等比换算成该纵列的"从北第几坊"（1..n）"""
    frac = (Y_MAX - y) / Y_SPAN          # 0=最北 1=最南
    r = int(round(frac * (n - 1))) + 1
    return max(1, min(n, r))

def kind(nm):
    if nm in ('东市', '西市'): return '市'
    if nm == '禁苑': return '禁苑'
    if nm in ('曲江池',): return '池'
    if nm in ('兴庆',): return '宫'
    return '坊'

def full(nm):
    return nm if kind(nm) != '坊' else nm + '坊'

rows = []
for r in proj:
    c = int(r['Column']); y = float(r['Y_center_m'])
    half = 'west' if c <= 6 else 'east'
    cidx = COL_W[c] if half == 'west' else COL_E[c]
    table = WEST if half == 'west' else EAST
    names = table[cidx]
    rk = rank_for(y, len(names))
    nm = names[rk - 1]
    dup = (half == 'west' and c in (5, 6)) or (half == 'east' and c in (7, 8))
    if dup:
        conf = '中（两个项目列共用真实同一街）'
    elif rk in (1, len(names)):
        conf = '中（位于该街端部，等比误差最大）'
    else:
        conf = '高'
    rows.append({
        'WardID': r['WardID'], '项目Column': c, '项目Row': int(r['Row']),
        'X_center_m': r['X_center_m'], 'Y_center_m': r['Y_center_m'],
        '映射坊名': full(nm), '类型': kind(nm),
        '纵列': ('街西第%d街' % cidx) if half == 'west' else ('街东第%d街' % cidx),
        '该街从北第几坊': rk, '该街总坊数': len(names),
        '置信度': conf,
    })

with open(OUT + '坊名映射_项目网格.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

# 真实坊里哪些没落到项目网格
used = {(r['纵列'], r['该街从北第几坊']) for r in rows}
missing = []
for half, table in (('街东', EAST), ('街西', WEST)):
    for c, names in table.items():
        for i, nm in enumerate(names, 1):
            key = ('%s第%d街' % (half, c), i)
            if key not in used:
                # 项目列与真实街的对应
                cc = [k for k, v in (COL_E if half == '街东' else COL_W).items() if v == c]
                missing.append({'县城': '万年县' if half == '街东' else '长安县',
                                '纵列': '%s第%d街' % (half, c), '从北第几坊': i,
                                '坊名': full(nm), '类型': kind(nm),
                                '对应项目Column': ','.join(str(x) for x in sorted(cc))})
with open(OUT + '未映射_真实坊.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['县城', '纵列', '从北第几坊', '坊名', '类型', '对应项目Column'])
    w.writeheader(); w.writerows(missing)

print('MAPPED', len(rows), flush=True)
print('CONF', dict(Counter(r['置信度'] for r in rows)), flush=True)
print('REAL_TOTAL', sum(len(v) for v in EAST.values()) + sum(len(v) for v in WEST.values()), flush=True)
print('UNMAPPED', len(missing), flush=True)

# 寺院锚点
T = [('大兴善寺', 'east', 1, 5), ('大慈恩寺/大雁塔', 'east', 3, 14),
     ('荐福寺/小雁塔', 'east', 1, 2), ('青龙寺', 'east', 5, 8), ('西明寺', 'west', 3, 7)]
print('=== 寺院锚点 ===', flush=True)
for tname, half, cidx, rank in T:
    hits = [r for r in rows if r['纵列'] == (('街东第%d街' if half == 'east' else '街西第%d街') % cidx)
            and r['该街从北第几坊'] == rank]
    if hits:
        r = hits[0]
        print('ANCHOR %-14s -> WardID %-3s x=%-8s y=%-9s %s 第%d坊  置信度 %s'
              % (tname, r['WardID'], r['X_center_m'], r['Y_center_m'], r['纵列'], rank, r['置信度']), flush=True)
    else:
        print('ANCHOR %-14s -> 项目网格无对应槽位（%s第%d街 第%d坊）' % (tname, '街东' if half == 'east' else '街西', cidx, rank), flush=True)
print('DONE', flush=True)
