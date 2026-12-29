"""README 第一屏的數字，建站時跟著新資料自己換（2026-12-29 加，三個資料站同一份；改一份要三份一起改）。
為什麼：GitHub 上搜得到的是倉庫這一頁。數字寫死，過一個月就舊了。
只改 <!-- auto --> 和 <!-- /auto --> 中間那一段；資料不齊、數字怪就不動。壞掉不影響網站上線。"""
import json, os

M = 'January February March April May June July August September October November December'.split()
U = 'https://binchang2026.github.io/'
day = lambda s: f'{int(s[8:])} {M[int(s[5:7]) - 1]} {s[:4]}'

def J(out, f): return json.load(open(f'{out}/api/v1/{f}', encoding='utf-8'))

def radar(out):
    d = J(out, 'latest.json'); y, m = d['month'].split('-'); L = [x for x in d['factories'] if x['kind'] == 'new']; n = d['new']; s = U + 'new-factory-radar/'
    assert n == len(L) >= 50; c = {}
    for x in L: c.setdefault(x['city_zh'], [0, x['city']])[0] += 1
    top = sorted(c.items(), key=lambda k: -k[1][0])[:6]; slug = {'嘉義市': 'chiayi-city', '嘉義縣': 'chiayi-county', '新竹市': 'hsinchu-city', '新竹縣': 'hsinchu-county'}; ym = f'{y} 年 {int(m)} 月'; f = d['updated']
    page = lambda z, e: slug.get(z) or e.lower().replace(' county', '').replace(' city', '').strip().replace(' ', '-')
    for z, (_, e) in top: assert os.path.exists(f'{out}/{page(z, e)}.html'), page(z, e)
    pick = []
    for x in L:   # 舉三家：前三多的縣市以外也行，縣市不重複，產品三樣以內
        if len(pick) < 3 and x['district_zh'] and 0 < len(x['products_zh']) <= 2 and x['city_zh'] not in [p['city_zh'] for p in pick]: pick.append(x)
    t = lambda z: z.replace('臺', '台')
    return (f'## 上個月哪裡最多\n| 縣市 | {ym}新登記幾家 |\n|---|---|\n' + ''.join(f'| [{t(z)}]({s}{page(z, e)}.html) | {k} |\n' for z, (k, e) in top) + f'| 其他縣市 | {n - sum(v[0] for _, v in top)} |\n\n'
        '每一家看得到這些（舉三家）：\n\n| 登記日 | 工廠 | 在哪 | 做什麼 |\n|---|---|---|---|\n' + ''.join(f'| {x["date"]} | {x["name"]} | {t(x["city_zh"])}{x["district_zh"]} | {"、".join(x["products_zh"])} |\n' for x in pick) +
        f'\n全部 {n} 家：[打開雷達]({s})。要每個月收到某縣市、某行業的名單：**[留話給 Bin]({s}#ask-gh)**。\n\n'
        f'## 可以直接引用的數字（Numbers you can quote）\n來源：經濟部登記工廠名錄，{f[:4]} 年 {int(f[5:7])} 月 {int(f[8:])} 日的檔。\n- {ym}，全台灣新登記 **{n}** 家工廠；另外有 **{d["special"]}** 家是舊工廠補登記（特定工廠）。\n'
        f'- In {M[int(m) - 1]} {y}, **{n}** new factories were registered in Taiwan. Another **{d["special"]}** were older factories that registered late.\n')

def kilo(out):
    d = J(out, 'prices.json'); y, m = d['updated_to'].split('-'); P = {p['page'].split('/')[-1][:-5]: {c['from']: c['eur_per_kg'] for c in p['countries']} for p in d['products']}; N = {p['page'].split('/')[-1][:-5]: p['product'] for p in d['products']}; s = U + 'export-per-kilo/en/'; w = f'{M[int(m) - 1]} {y}'
    X = 'fasteners wrenches hand-tools cutting-tools valves-taps bearings pumps auto-parts plastic-articles motors'.split()
    T = ''
    for k in X: a, b = P[k]['TW'], P[k]['CN']; assert .3 < a < 500 and .3 < b < 500; T += f'| [{N[k]}]({s}{k}.html) | {a:.2f} | {b:.2f} |\n'
    c = J(out, 'cbam-default-values.json'); r = [z for i in c['items'] if i['origin'] == 'TW' and i['cn_code'].replace(' ', '').startswith('731815') for z in i['years'] if z['year'] == max(2026, int(y))][0]['eur_per_tonne']; q = P[X[0]]; assert 20 < r < 2000
    return (f'## Numbers you can quote\nEurostat trade data up to {w}, median of the last 12 months. Please name the source.\n- Screws, nuts and bolts (HS 7318) entering the EU: **€{q["TW"]:.2f} a kilo from Taiwan**, **€{q["CN"]:.2f} a kilo from China**. All sizes and grades are mixed together.\n'
        f'- EU carbon cost for bolts from Taiwan in {max(2026, int(y))}, when the factory gives no figures of its own: about **€{r:.0f} a tonne**.\n\n| Entering the EU, euros per kilo | From Taiwan | From China |\n|---|---|---|\n{T}\n'
        f'Median of the last 12 months, up to {w}. A higher price per kilo can mean a better product, a smaller part or a different mix. It is not a quote. [All {len(P)} products]({s}).\n')

def check(out):
    d = J(out, 'products.json'); f = d['updated']; P = {p['page'].split('/')[-1][:-5]: p for p in d['products'] if p.get('page')}; n = json.load(open('latest.json', encoding='utf-8'))['factories']; assert n > 80000; T = ''
    for k in ('screws-metal-goods', 'tools-molds', 'general-machinery', 'machine-tools', 'plastic-products', 'car-parts', 'bicycle-parts', 'circuit-boards'): p = P[k]; c = p['cities'][0]; T += f'| [{p["name"]}]({p["page"]}) | {p["factories"]:,} | {c["city"]} ({c["factories"]:,}) |\n'
    g = P['screws-metal-goods']; c = g['cities'][0]; t = J(out, 'tax/220.json')['companies']['22099131']['factories']
    return (f'## Numbers you can quote\nFrom the official register, file of {day(f)}. Please name the source.\n- Taiwan has **{n:,}** registered factories in operation.\n- **{g["factories"]:,}** of them are registered for the group "screws and metal goods". The group also covers bolts, nuts, springs, wire goods and hardware, so it is not the number of screw factories. {c["city"]} has the most, **{c["factories"]:,}**.\n'
        f'- One company can have many factories: tax ID 22099131 (TSMC) has {len(t)}.\n\n| What they are registered to make | Factories | Most of them in |\n|---|---|---|\n{T}\nA factory can be registered for several products, so these add up to more than the total.\n')

def make(out, kind):
    s = open('README.md', encoding='utf-8').read(); a, b = '<!-- auto -->\n', '<!-- /auto -->'
    if s.count(a) != 1 or s.count(b) != 1: return 'no marks, left alone'
    i, j = s.index(a) + len(a), s.index(b); new = s[:i] + {'radar': radar, 'kilo': kilo, 'check': check}[kind](out) + s[j:]
    if new == s: return 'same'
    open('README.md', 'w', encoding='utf-8').write(new); return 'updated'
