# -*- coding: utf-8 -*-
"""生成唐长安坊名总表 + 项目网格映射表"""
import csv, os, json

OUT = 'F:/新建文件夹/长安全城项目_完整交接材料包_2026-10-16/changan_fullscale/'
SRC = OUT + 'free_explore_108_wards.csv'

# ============ 一、真实坊名（《长安志》系统，从北而南） ============
# 结构：(纵列序号, 所属县, [从北第1坊 ... 从北第n坊])
EAST = [
    (1, [('兴道', ''), ('开化', '荐福寺(小雁塔)在开化坊'), ('安仁', '大荐福寺塔院在此坊'),
         ('光福', ''), ('靖善', '大兴善寺尽占一坊'), ('兰陵', ''), ('开明', ''),
         ('保宁', ''), ('安义', '')]),
    (2, [('务本', '本名玉楼坊'), ('崇义', ''), ('长兴', ''), ('永乐', '一作平乐坊'),
         ('靖安', '一作静安坊'), ('安善', ''), ('大业', '本名宏业坊'),
         ('昌乐', ''), ('安德', '')]),
    (3, [('翊善', '与光宅同排，东西各半'), ('光宅', '与翊善同排'), ('永昌', '与来庭同排'),
         ('来庭', '与永昌同排'), ('永兴', '魏征宅'), ('广化', '长安志误记，实为安兴'),
         ('崇仁', '一作昌化坊，长孙无忌宅'), ('平康', ''), ('宣阳', ''),
         ('亲仁', '郭子仪、柳宗元宅'), ('永宁', ''), ('永崇', '白居易华阳观'),
         ('昭国', ''), ('晋昌', '大慈恩寺(大雁塔)在晋昌坊北半'), ('通善', ''),
         ('通济', '')]),
    (4, [('长乐', '注意与东五街常乐坊区别'), ('大宁', ''), ('安兴', ''), ('胜业', ''),
         ('东市', '市，占两坊之地'), ('安邑', ''), ('宣平', '白居易宅'), ('昇平', ''),
         ('修行', ''), ('修正', '一作修改坊'), ('青龙', ''), ('曲江池', '池，占两坊之地')]),
    (5, [('禁苑', '第一坊入禁苑，非坊'), ('兴宁', ''), ('永嘉', ''), ('兴庆', '开元后改建兴庆宫'),
         ('道政', '一作道正坊'), ('常乐', '白居易东亭'), ('靖恭', ''), ('新昌', '青龙寺在此坊南门之东'),
         ('昇道', ''), ('修德', '')]),
]
WEST = [
    (1, [('立政', '一作光禄坊'), ('敦化', ''), ('丰乐', ''), ('安业', ''),
         ('崇业', '玄都观在此坊'), ('永达', ''), ('道德', ''), ('光行', ''),
         ('延祚', '')]),
    (2, [('太平', '太平公主宅'), ('道义', '一作通义坊'), ('兴化', ''), ('崇德', ''),
         ('怀真', '一作怀贞坊'), ('宣义', ''),
         ('安丰', '一作丰安坊'), ('昌明', ''), ('安乐', '')]),
    (3, [('修德', ''), ('辅兴', ''), ('颁政', '一作颁正坊'), ('布政', '本名隆政坊，尉迟敬德宅'),
         ('延寿', ''), ('光德', '政府机构集中'), ('延康', '西明寺占此坊四分之一'),
         ('崇贤', ''), ('延福', ''), ('永安', '一处又作永平，版本歧异'),
         ('敦义', ''), ('大通', ''), ('大安', '')]),
    (4, [('安定', ''), ('休祥', ''), ('金城', ''), ('醴泉', ''), ('西市', '市，占两坊之地'),
         ('怀远', ''), ('长寿', ''), ('嘉会', ''), ('永安', '与西三街永安重名，版本歧异'),
         ('通轨', ''), ('昭行', '')]),
    (5, [('修真', ''), ('普宁', ''), ('义宁', ''), ('居德', ''),
         ('群贤', ''), ('怀德', '程咬金宅'), ('崇化', '一作崇化/丰邑'),
         ('丰邑', ''), ('待贤', ''), ('永和', ''), ('常安', ''),
         ('和平', ''), ('永阳', '')]),
]

# ============ 二、写出真实坊名总表 ============
real_rows = []
for col, items in EAST:
    for i, (nm, note) in enumerate(items, 1):
        real_rows.append({'县城': '万年县(街东)', '纵列': col, '纵列名': '朱雀街东第%d街' % col,
                          '排(从北)': i, '坊名': nm + ('坊' if nm not in ('东市', '西市', '曲池' ,'曲江池', '禁苑') else ''),
                          '类型': '市' if '市' in nm else ('禁苑' if nm == '禁苑' else ('池' if '池' in nm else '坊')),
                          '备注': note})
for col, items in WEST:
    for i, (nm, note) in enumerate(items, 1):
        real_rows.append({'县城': '长安县(街西)', '纵列': col, '纵列名': '朱雀街西第%d街' % col,
                          '排(从北)': i, '坊名': nm + ('坊' if nm not in ('东市', '西市', '曲池', '曲江池', '禁苑') else ''),
                          '类型': '市' if '市' in nm else ('禁苑' if nm == '禁苑' else ('池' if '池' in nm else '坊')),
                          '备注': note})

with open(OUT + '唐长安_坊名总表.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['县城', '纵列', '纵列名', '排(从北)', '坊名', '类型', '备注'])
    w.writeheader()
    w.writerows(real_rows)
print('REAL_TABLE', len(real_rows), '条', flush=True)

# ============ 三、项目网格 -> 真实坊名 映射 ============
proj = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))

# 列映射：项目每半城 6 列 -> 真实 5 纵列（按比例，最内两列共用真实第1街）
COL_MAP_WEST = {6: 1, 5: 1, 4: 2, 3: 3, 2: 4, 1: 5}   # 项目列 -> 街西纵列
COL_MAP_EAST = {7: 1, 8: 1, 9: 2, 10: 3, 11: 4, 12: 5}  # 项目列 -> 街东纵列
# 行映射：项目 1..10 行（皇城以南）-> 真实从北 9 排（自南向北对应）
def row_map(p):
    """p=1 是最南，p=10 最靠皇城；真实排号 1 最北。返回 (排号, 置信度)"""
    if p > 10:
        return None, '低'   # 皇城/宫城层，真实布局在此不适用
    real = 10 - p            # p=10 -> 0, p=1 -> 9
    real = max(1, min(9, real))
    return real, ('高' if p not in (5, 6) else '中')

def lookup(half, col_idx, rank):
    table = EAST if half == 'east' else WEST
    for c, items in table:
        if c == col_idx:
            if 1 <= rank <= len(items):
                return items[rank - 1]
            return None
    return None

mapped = []
for r in proj:
    c = int(r['Column']); rw = int(r['Row'])
    half = 'west' if c <= 6 else 'east'
    col_idx = COL_MAP_WEST[c] if half == 'west' else COL_MAP_EAST[c]
    rank, conf = row_map(rw)
    name, note, rtype = '', '', ''
    if rank is not None:
        got = lookup(half, col_idx, rank)
        if got:
            name, note = got
            rtype = '市' if '市' in name else ('池' if '池' in name else
                    ('宫' if '宫' in name else ('禁苑' if name == '禁苑' else '坊')))
            name = name if name in ('东市', '西市', '禁苑') else name + '坊'
        else:
            name = '（该列排数不足）'
            conf = '低'
    else:
        name = '（北城/宫城层，不适用）'
    # 列重复降级
    dup = (half == 'west' and c in (5, 6)) or (half == 'east' and c in (7, 8))
    if dup and conf == '高':
        conf = '中'
    mapped.append({
        'WardID': r['WardID'], '项目Column': c, '项目Row': rw,
        'X_center_m': r['X_center_m'], 'Y_center_m': r['Y_center_m'],
        '项目Region': r['Region'], '项目LocalType': r['LocalType'],
        '映射坊名': name, '映射纵列': ('街西第%d街' % col_idx) if half == 'west' else ('街东第%d街' % col_idx),
        '映射排(从北)': rank if rank is not None else '',
        '类型': rtype, '置信度': conf, '坊内史料': note,
    })

with open(OUT + '坊名映射_项目网格.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(mapped[0].keys()))
    w.writeheader()
    w.writerows(mapped)
print('MAPPING', len(mapped), '条', flush=True)

from collections import Counter
conf_cnt = Counter(m['置信度'] for m in mapped)
print('CONF', dict(conf_cnt), flush=True)

# ============ 四、按新映射定位 5 座寺院 ============
TEMPLES = [
    ('大兴善寺', 'east', 1, 5), ('大慈恩寺(大雁塔)', 'east', 3, 14),
    ('荐福寺(小雁塔)', 'east', 1, 2), ('青龙寺', 'east', 5, 8), ('西明寺', 'west', 3, 7),
]
print('--- 寺院在项目网格中的落位 ---', flush=True)
anchors = []
for tname, half, cidx, rank in TEMPLES:
    cands = []
    for m in mapped:
        h = 'west' if int(m['项目Column']) <= 6 else 'east'
        ci = COL_MAP_WEST[int(m['项目Column'])] if h == 'west' else COL_MAP_EAST[int(m['项目Column'])]
        if h == half and ci == cidx and m['映射排(从北)'] == rank:
            cands.append(m)
    if cands:
        m = cands[0]
        print('ANCHOR %s -> WardID %s (x=%s, y=%s) %s %s排 置信度%s'
              % (tname, m['WardID'], m['X_center_m'], m['Y_center_m'],
                 m['映射纵列'], rank, m['置信度']), flush=True)
        anchors.append({'temple': tname, 'ward_id': m['WardID'], 'x': float(m['X_center_m']),
                        'y': float(m['Y_center_m']), 'col': m['映射纵列'], 'rank': rank,
                        'confidence': m['置信度']})
    else:
        print('ANCHOR %s -> 无匹配槽位（真实纵列%d 第%d排 在项目网格中无对应）' % (tname, cidx, rank), flush=True)
        anchors.append({'temple': tname, 'ward_id': None, 'col': '第%d街' % cidx, 'rank': rank,
                        'confidence': '无'})

json.dump(anchors, open('F:/WorkBuddy/2026-10-25-14-44-10/agent_room/ward_anchors.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('DONE', flush=True)
