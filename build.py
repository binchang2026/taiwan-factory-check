"""Taiwan Factory Check: read the official list of registered factories, write a static site to _site/"""
import csv, hashlib, html, io, json, os, re, shutil, sys, time, zipfile
from collections import Counter, defaultdict
sys.path.insert(0, 'src')
from places import CITY, DIST, G, NAME, PROD
INDEX = 'https://www.ida.gov.tw/opendata/02/SDD6569.csv'; SITE = 'https://binchang2026.github.io/taiwan-factory-check/'; OUT = '_site'; KEY = '3f9a61c7d2e84b05a7c61e09d4b8f215'
GIG = 'https://www.fiverr.com/binchang_ie/be-your-factory-sourcing-audit-and-quality-inspection-agent-in-taiwan'; AUTHOR = 'https://opsprooflab.github.io/author.html'
BIZ = 'https://findbiz.nat.gov.tw/fts/company/'; TRADE = 'https://fbfh.trade.gov.tw/fb/web/queryBasicf.do'; NS = 400; E = html.escape; N = lambda n: f'{n:,}'

def fetch(url):
    import requests
    for n in range(4):
        try:
            r = requests.get(url, timeout=(12, 120), headers={'User-Agent': 'Mozilla/5.0 (compatible; taiwan-factory-check/1.0; open data)'})
            if r.status_code == 200: return r.content
            err = r.status_code
        except Exception as e: err = e
        time.sleep(5 * (n + 1))
    raise SystemExit(f'cannot read {url}: {err}')
def text(b):
    for enc in ('utf-8-sig', 'cp950', 'big5hkscs'):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode('utf-8', 'replace')
def load():
    if len(sys.argv) > 1: return text(open(sys.argv[1], 'rb').read()), '2026-12-21'
    url = [r[-1] for r in csv.reader(io.StringIO(text(fetch(INDEX)))) if r and r[-1].startswith('http')][-1]
    z = zipfile.ZipFile(io.BytesIO(fetch(url))); i = max(z.infolist(), key=lambda i: i.file_size)
    return text(z.read(i)), '%04d-%02d-%02d' % i.date_time[:3]
def norm(s): return re.sub(r'(股份)?有限公司.*$', '', re.sub(r'\s+', '', s).replace('台', '臺'))
def shard(s): return (ord(s[0]) * 31 + ord(s[1])) % NS

def parse(t):
    rows = list(csv.reader(io.StringIO(t))); h = [x.strip() for x in rows[0]]; col = lambda k: next(i for i, x in enumerate(h) if k in x)
    n, k, a, tn, u, d, p = map(col, ('工廠名稱', '登記編號', '工廠地址', '市鎮鄉村里', '統一編號', '登記核准日期', '主要產品')); out = []; miss = Counter()
    for r in rows[1:]:
        if len(r) < len(h): continue
        at = (r[tn] or r[a]).strip().replace('台北', '臺北').replace('台中', '臺中').replace('台南', '臺南').replace('台東', '臺東')
        if at[:3] not in CITY: at = re.sub('^.*?(科學園區|加工出口區|科技產業園區)', '', r[a].strip())
        c = at[:3]
        if c not in CITY: miss[at[:6]] += 1; continue
        dz = next((x for x in (at[3:3 + q] for q in (3, 2, 4)) if c + x in DIST), '')
        if not dz: miss[at[:7]] += 1
        dd = r[d].strip(); y = f'{int(dd[:3]) + 1911}-{dd[3:5]}' if re.fullmatch(r'\d{7}', dd) else ''
        out.append({'n': re.sub(r'\s+', '', r[n]), 'u': r[u].strip(), 'c': c, 'd': DIST.get(c + dz, ''), 'y': y, 's': int(r[k].strip().upper().startswith('S')), 'p': [x for x in dict.fromkeys(re.findall(r'(?<!\d)(\d{3})(?=[^\d])', r[p])) if x in NAME]})
    return out, len(rows) - 1, miss

VER = hashlib.sha1(b''.join(open(f'src/{f}', 'rb').read() for f in ('style.css', 'app.js'))).hexdigest()[:8]; CI = {c: i for i, c in enumerate(CITY)}; CN = lambda c: CITY[c][0]
LONG = {'Hsinchu Co.': 'Hsinchu County', 'Chiayi Co.': 'Chiayi County', 'Hsinchu': 'Hsinchu City', 'Chiayi': 'Chiayi City', 'Matsu': 'Matsu (Lienchiang)'}; CL = lambda c: LONG.get(CN(c), CN(c))
STEPS = [('Tax ID', 'Ask for the 8-digit tax ID', 'Every registered company in Taiwan has one, called a Unified Business Number. Ask for it with the full Chinese company name. A supplier who won’t share it is a reason to stop.', 'Check a tax ID', './'),
 ('Company', 'Open the official company record', 'The Ministry of Economic Affairs shows status, capital, address and directors, with an English page. The status should read “approved”.', 'Official search', 'https://findbiz.nat.gov.tw/fts/query/QueryBar/queryInit.do?fhl=en'),
 ('Factory', 'Look for a registered factory', 'Type the tax ID on our home page. If no factory comes up, ask who makes your goods, then check that company’s tax ID as well.', 'Look it up', './'),
 ('Exporter', 'Compare the English name', 'The trade office lists exporters by tax ID or English name, with a range for their export value. The English name should match your invoice.', 'Trade office search', TRADE),
 ('Bank', 'Match the bank account name', 'The account should belong to the company on the record. If bank details change by email, confirm by phone on a number you already had.', '', ''),
 ('Video', 'Ask for a live video walk', 'From the front gate to the machine that makes your part, without a cut. Taiwan is UTC+8, so ask for a time on their working day.', '', ''),
 ('Visit', 'Send someone before the deposit', 'Paper can’t show capacity, quality checks or who really does the work. I visit factories across Taiwan and send photos and a report in English.', 'What a visit covers', 'taiwan-factory-visit.html')]
VISIT = [('Gate', 'Read the sign at the gate', 'The Chinese name and the address should match the tax ID record. A shared building, or another company’s sign, needs an explanation.', 'Photo of the sign and street number'),
 ('Office', 'Check the certificates', 'Note the ISO certificate number and ask the body that issued it. The scope should cover your product, and the address should be this site.', 'Certificate number, scope and expiry date'),
 ('Material', 'Follow one lot of raw material', 'Pick a coil, a sheet or a bag and find its label. The lot number should lead to a mill certificate and to the order that used it.', 'Label and certificate with the same lot number'),
 ('Machines', 'Time the machine that makes your part', 'Time ten pieces with a stopwatch, then multiply by the hours it runs. Compare that with the quantity you were promised.', 'Seconds per piece, machines running, machines idle'),
 ('Line', 'Look for work like yours', 'Parts close to yours should be on the floor today, not only in the showroom. Piles between two steps show where your order will wait.', 'Photos of parts in process, with their order cards'),
 ('Quality', 'Open the inspection records', 'Ask for the last finished batch: what was measured, how many failed, and where the failed parts went. Gauges should carry a calibration date.', 'One filled-in record and one gauge label'),
 ('Packing', 'See how the goods leave', 'Look at carton strength, rust protection, labels and pallets. Ask them to open one packed carton and count it.', 'A packed carton, opened and counted'),
 ('Next door', 'Ask what is done elsewhere', 'Plating, heat treatment and painting are often sent out. Get the name and tax ID of each outside shop, then look it up on our home page.', 'Name and tax ID of each outside shop')]
VICO = ['M6 42V18l10 7v-7l10 7v-7l10 7V6h6v36zM14 33h4M24 33h4M34 33h2', 'M17 33H7V7h34v26H31M14 15h20M14 21h11M24 25a5 5 0 100 10 5 5 0 000-10zM21 34v9l3-2 3 2v-9', 'M22 8a16 16 0 100 32h21M22 8a16 16 0 0116 16v0a16 16 0 01-5 12M22 17a7 7 0 100 14 7 7 0 000-14z', 'M5 9h38v28H5zM11 15h18v16H11zM35 16v3M35 24v3M10 37v5M38 37v5M20 15v6l-3 0 3 5 3-5-3 0', 'M5 31h38M12 35a3 3 0 100 6 3 3 0 000-6zM24 35a3 3 0 100 6 3 3 0 000-6zM36 35a3 3 0 100 6 3 3 0 000-6zM8 17h12v14H8zM28 17h12v14H28zM20 10h8M25 7l3 3-3 3', 'M4 13h40v8H4zM9 21v18l7-8V21M25 21v10l7 8V21M20 13v4M26 13v4M32 13v4M38 13v4', 'M24 5l17 9v20l-17 9-17-9V14zM7 14l17 9 17-9M24 23v20M15 9.5l17 9', 'M4 42V24h15v18zM29 42V20h15v22zM9 31h5M34 28h5M34 34h5M11 17C14 7 28 4 35 12M36 5v8h-8']

def main():
    raw, fdate = load(); rows, total, miss = parse(raw); live = len(sys.argv) == 1
    if live and total < 80000: raise SystemExit(f'row count looks wrong: {total}')
    print(total, 'rows', len(rows), 'placed; no district:', sum(miss.values()), miss.most_common(12))
    if live and sum(miss.values()) > total * .03: raise SystemExit('too many places without an English name')
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree('src/static', OUT); [shutil.copy(f'src/{f}', OUT) for f in ('style.css', 'app.js')]; os.makedirs(f'{OUT}/d'); os.makedirs(f'{OUT}/n')
    W = lambda f, s: open(f'{OUT}/{f}', 'w', encoding='utf-8').write(s); J = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    # tax ID -> factories
    by = defaultdict(list); [by[r['u']].append(r) for r in rows if re.fullmatch(r'\d{8}', r['u']) and r['u'] != '00000000']; S = defaultdict(dict); nm = defaultdict(set)
    for u, L in by.items():
        L.sort(key=lambda r: r['y'] or '9'); S[u[:3]][u] = [[r['n'], CI[r['c']], r['d'], r['p'][:4], r['y'][:4], r['s']] for r in L]
        for k in {norm(r['n']) for r in L}:
            if len(k) > 1: nm[shard(k)].add((k, u))
    for k, v in S.items(): W(f'd/{k}.json', J(v))
    for k, v in nm.items(): W(f'n/{k}.json', J(sorted(v)))
    top = max(r['y'] for r in rows); y1 = f'{int(top[:4]) - 1}{top[4:]}'; ctx = dict(total=total, ids=len(by), fdate=fdate, y1=y1, by=by); W('names.json', J({'c': [CL(c) for c in CITY], 'p': NAME}))
    pages = {}
    for k in PROD:
        R = [r for r in rows if k in r['p']]; cc = Counter(r['c'] for r in R); dc = Counter((r['c'], r['d']) for r in R if r['d']); assert sum(cc.values()) == len(R)
        pages[k] = dict(k=k, R=len(R), cc=cc, dc=dc, new=Counter(r['c'] for r in R if r['y'] > y1))
    order = list(PROD); urls = ['', 'how-to-check.html', 'taiwan-factory-visit.html']; W('index.html', home(ctx)); W('how-to-check.html', guide(ctx, pages)); W('taiwan-factory-visit.html', visit(ctx))
    for i, k in enumerate(order):
        if pages[k]['R'] < 5 and live: raise SystemExit(f'{k} too few')
        W(PROD[k][2] + '.html', page(ctx, pages[k], order[i - 1] if i else None, order[i + 1] if i + 1 < len(order) else None)); urls.append(PROD[k][2] + '.html')
    W('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{fdate}</lastmod></url>' for u in urls) + '</urlset>\n')
    W('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /taiwan-factory-check/d/\nDisallow: /taiwan-factory-check/n/\nSitemap: {SITE}sitemap.xml\n'); W(f'{KEY}.txt', KEY); W('.nojekyll', '')
    W('llms.txt', f'# Taiwan Factory Check\n\n> Type a Taiwan supplier\'s 8-digit tax ID and see if it has a registered factory. {N(total)} factories, official list of {fdate}.\n\n- [How to check a Taiwan supplier: 7 checks]({SITE}how-to-check.html)\n- [What a factory visit in Taiwan should cover: 8 stops]({SITE}taiwan-factory-visit.html)\n' + ''.join(f'- [{PROD[k][1]}: {N(pages[k]["R"])} registered factories, by city and district]({SITE}{PROD[k][2]}.html)\n' for k in order))
    json.dump({'file_date': fdate, 'factories': total, 'tax_ids': len(by), 'products': {PROD[k][2]: pages[k]['R'] for k in order}}, open('latest.json', 'w'), indent=1); shutil.copy('latest.json', OUT); print(len(urls), 'pages', len(S), 'id files', len(nm), 'name files', open('latest.json').read()[:200])

VC = "<script>(function(){try{var S='twcheck',q=location.search;if(/[?&]nt=1/.test(q))localStorage.setItem('vc-nt','1');if(localStorage.getItem('vc-nt'))return;var d=new Date().toLocaleDateString('sv-SE',{timeZone:'Asia/Taipei'}),k='vc-'+S+'-'+d;if(localStorage.getItem(k))return;localStorage.setItem(k,'1');fetch('https://script.google.com/macros/s/AKfycbwaaGDeiywcLvpfQLHhl3dVi9zabM7cCq-796dW2G9WqoSPL6oQMo26179zSe8xPeps/exec',{method:'POST',mode:'no-cors',keepalive:true,body:JSON.stringify({s:S})}).catch(function(){})}catch(e){}})()</script>"
ME = {'@type': 'Person', 'name': 'Bin Chang', 'jobTitle': 'Industrial engineer', 'url': AUTHOR, 'sameAs': [GIG]}
def head(title, desc, path, ld):
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{SITE}{path}">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}og.png"><meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#C9231A"><link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@500;700;900&family=Noto+Sans+TC:wght@500;900&display=swap"><link rel="stylesheet" href="style.css?v={VER}">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False).replace("</", "<\\/")}</script><script>document.documentElement.classList.add('js')</script></head>'''
def info(x): return f'''<dialog id="info"><h2>How it works</h2><dl><dt>Source</dt><dd>List of registered factories in operation, <a href="https://data.gov.tw/en" rel="noopener">Taiwan open data</a>, Industrial Development Administration, file of {x["fdate"]}, under the <a href="https://data.gov.tw/en/license" rel="noopener">Open Government Data License 1.0</a>. Refreshed weekly.</dd><dt>No factory</dt><dd>Can mean a trading company, a group whose factory uses another tax ID, or a workshop below the size that must register: 150 m² of floor or 75 kW of power, lower for chemicals.</dd><dt>Special</dt><dd>“Special registration” marks a factory that was already running before it registered.</dd><dt>Limits</dt><dd>A record proves a factory is registered. It doesn’t prove quality, capacity, or that this supplier makes your goods there.</dd><dt>Counts</dt><dd>A factory with several product types is counted under each one.</dd><dt>Privacy</dt><dd>Lookups run in your browser. What you type isn’t stored.</dd><dt>Who</dt><dd><a href="{AUTHOR}" rel="author noopener">Bin Chang</a>, an industrial engineer in Kaohsiung with 10+ years inside factories. He also made <a href="https://binchang2026.github.io/export-per-kilo/en/">Export per Kilo</a> and <a href="https://binchang2026.github.io/factory-abacus/en/">Factory Abacus</a>.</dd></dl><button type="button" class="x" data-close>OK</button></dialog>'''
def foot(x): return f'<p class="ft"><i>Official list, {x["fdate"]}</i><button type="button" data-info>How it works</button><a href="{AUTHOR}" rel="author noopener">Bin Chang</a><button type="button" class="tk" data-talk>Contact</button></p>'
def tail(x, extra=''): return f'<p class="toast" role="status"></p><script>window.TX={json.dumps({"n": x["total"], "biz": BIZ, "trade": TRADE, "gig": GIG, "ns": NS})}{extra}</script><script src="app.js?v={VER}"></script><script src="talk.js?v=f9d486c8" data-site="check"></script>{VC}</body></html>'
CHOP = lambda a, b, c='': f'<div class="chop {c}" aria-hidden="true"><b>{a}</b><span>{b}</span></div>'

def home(x):
    ex = '22099131' if '22099131' in x['by'] else next(iter(x['by'])); L = x['by'][ex]; r = L[0]; co = re.match('.*?有限公司|.*', r['n'])[0]
    title = 'Taiwan supplier check: factory or trading company? Search by tax ID'; desc = f'Type a Taiwan supplier’s 8-digit tax ID and see if it has a registered factory, where it is and what it makes. {N(x["total"])} factories from the official list. Free, no login.'
    faq = [('How do I check if a Taiwan supplier is a real factory?', f'Ask for its 8-digit tax ID (Unified Business Number) and look it up in the official list of registered factories. This page searches {N(x["total"])} factories and shows the district, products and year of registration.'), ('What does it mean if no factory is found?', 'It may be a trading company, a group whose factory uses another tax ID, or a workshop below the size that must register (150 square metres of floor or 75 kW of power, lower for chemicals).'), ('Can someone visit the factory for me?', 'Yes. Bin Chang, an industrial engineer in Kaohsiung, visits factories across Taiwan and reports in English with photos.')]
    ld = [{'@type': 'WebApplication', 'name': 'Taiwan Factory Check', 'url': SITE, 'description': desc, 'applicationCategory': 'BusinessApplication', 'operatingSystem': 'Any', 'inLanguage': 'en', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'creator': ME}, {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]
    rows = ''.join(f'<li><b>{E(q["d"] + ", " if q["d"] else "")}{CL(q["c"])}</b><span>{E("; ".join(NAME[p] for p in q["p"][:2]))}</span><i>{q["y"][:4]}</i></li>' for q in L[:3]); more = len(L) - 3
    return head(title, desc, '', ld) + f'''<body class="home" data-ex="{ex}"><header class="hd"><p class="bn">Taiwan Factory Check</p><h1>Factory or trading company?</h1><p class="ld">Type a Taiwan supplier’s tax ID. We look for it among <b>{N(x["total"])}</b> registered factories.</p></header>
<form class="fm" id="fm"><label for="q">8-digit tax ID</label><div><input id="q" name="q" inputmode="text" autocomplete="off" spellcheck="false" maxlength="40" placeholder="{ex}" aria-describedby="hint"><button type="submit">Check</button></div><p id="hint">It’s on the invoice or name card, as 統一編號. A Chinese company name works too.</p></form>
<main class="dk" id="dk" aria-live="polite"><dl><div><dt>Example tax ID</dt><dd class="id">{ex}</dd></div><div><dt>Name on record</dt><dd class="nm" lang="zh-Hant">{E(co)}</dd></div><div class="ct"><dt>Registered factories</dt><dd class="no">{len(L)}</dd></div></dl><ul class="fs">{rows}{f'<li class="mo">and {more} more</li>' if more > 0 else ''}</ul>{CHOP('Factory', 'on record')}<p class="nt"><a href="{BIZ}{ex}?fhl=en" rel="noopener">Official company record</a></p></main>
<aside class="gg"><p><b>A record can’t show you the line.</b> I go to the factory and send photos and a report in English. <a class="in" href="taiwan-factory-visit.html">What I check</a></p><a href="{GIG}" rel="noopener">Ask me to visit</a></aside>
<nav class="nx"><a class="go" href="how-to-check.html"><span>7 checks before you pay a deposit</span><span>→</span></a><a class="g2" href="bicycle-parts.html">Where Taiwan makes it</a></nav><footer>{foot(x)}</footer>{info(x)}{tail(x)}'''

def outline(cur):
    o = ''
    for i, (g, c) in enumerate(G):
        ks = [k for k in PROD if PROD[k][3] == i]; o += f'<div class="g{" cur" if cur in ks else ""}" style="--c:{c};--n:{len(ks)}"><p><b>{g}</b></p><div>' + ''.join(f'<a href="{PROD[k][2]}.html"{" aria-current=page" if k == cur else ""} title="{E(PROD[k][1])}">{PROD[k][0]}</a>' for k in ks) + '</div></div>'
    return f'<nav class="z2" aria-label="Products">{o}<div class="g gt{" cur" if cur in ("guide", "visit") else ""}" style="--c:#14100E;--n:1"><p><b>Checks</b></p><div><a href="how-to-check.html"{" aria-current=page" if cur == "guide" else ""}>7 checks</a><a href="taiwan-factory-visit.html"{" aria-current=page" if cur == "visit" else ""}>A visit</a></div></div></nav>'
def shell(x, title, desc, path, ld, body): return head(title, desc, path, ld) + body + info(x)
def crumbs(n, path): return {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Taiwan Factory Check', 'item': SITE}, {'@type': 'ListItem', 'position': 2, 'name': n, 'item': SITE + path}]}
def z6(x, pv, nx): return f'<footer class="z6"><a data-b="PV" href="{pv}">Previous</a><span data-b="CP"></span><a data-b="NX" href="{nx}">Next</a>{foot(x)}</footer>'
TABS = lambda a, b, c: f'<div class="tabs" role="tablist"><button type="button" data-t="3">{a}</button><button type="button" data-t="4" class="on">{b}</button><button type="button" data-t="5">{c}</button></div>'

def page(x, a, pv, nx):
    k = a['k']; full = PROD[k][1]; n = a['R']; cc = a['cc']; city = cc.most_common(1)[0][0]; path = PROD[k][2] + '.html'; D = {}
    for c in CITY: D[c] = [CL(c), cc.get(c, 0), round(100 * cc.get(c, 0) / n) if n else 0, a['new'].get(c, 0), [[d, q] for (cx, d), q in a['dc'].most_common() if cx == c][:5]]
    t8 = a['dc'].most_common(8); m = t8[0][1] if t8 else 1; mx = max(cc.values()); top = D[city]; d1 = t8[0][0] if t8 else (city, '')
    title = f'{full} in Taiwan: {N(n)} registered factories and where they are'; low = full[0].lower() + full[1:]; vb = 'do' if k == '254' else 'make'
    desc = f'{N(n)} factories in Taiwan are registered for {low}. {top[2]}% are in {top[0]}. The biggest cluster is {d1[1]}, {CL(d1[0])}. See every city and district, then check a supplier by tax ID.'
    ld = [crumbs(full, path), {'@type': 'Dataset', 'name': title, 'description': desc, 'url': SITE + path, 'license': 'https://data.gov.tw/en/license', 'isAccessibleForFree': True, 'dateModified': x['fdate'], 'creator': ME, 'spatialCoverage': 'Taiwan', 'variableMeasured': 'Registered factories in operation'}, {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': f'Where are the factories in Taiwan that {vb} {low}?', 'acceptedAnswer': {'@type': 'Answer', 'text': f'{top[2]}% of the {N(n)} registered factories are in {top[0]}. The largest districts are ' + ', '.join(f'{d}, {CL(c)} ({q})' for (c, d), q in t8[:4]) + '.'}}]}]
    bars = ''.join(f'<li><button type="button" data-c="{CI[c]}"><span>{E(d)}, {CN(c)}</span><b>{N(q)}</b><i style="width:{max(3, round(100 * q / m))}%"></i></button></li>' for (c, d), q in t8)
    tiles = ''.join(f'<button type="button" data-c="{CI[c]}" style="grid-area:{r + 1}/{q + 1};--o:{round(100 * (cc.get(c, 0) / mx) ** .5) if cc.get(c, 0) else 0}%"{" class=on" if c == city else ""}{" data-w" if cc.get(c, 0) / mx > .2 else ""}><span>{nm}</span><b>{N(cc.get(c, 0))}</b></button>' for c, (nm, q, r) in CITY.items())
    P = lambda k, d: (PROD[k][2] if k else ('how-to-check' if d else 'taiwan-factory-visit')) + '.html'
    return shell(x, title, desc, path, ld, f'''<body class="lst" data-v="4"><header class="z1"><a class="bk" href="./">← Home</a><h1><b>{N(n)}</b> <span class="lg">factories in Taiwan {vb}</span><span class="sh">factories,</span> {E(low)}</h1></header>{outline(k)}{TABS('Districts', 'Map', 'City')}
<section class="z3"><h2>Biggest districts</h2><ol class="fl">{bars}</ol></section><section class="z4" id="box"><div class="bar"><h2>Registered factories by city</h2><span data-b="FS"></span></div><div class="mp">{tiles}</div></section>
<section class="z5"><div id="cd"><h2>{top[0]}</h2><p class="bg"><b>{N(top[1])}</b> <span>{top[2]}% of Taiwan</span></p><p class="nw">{N(top[3])} registered in the last 12 months</p><ol class="ds">{"".join(f"<li><span>{E(d)}</span><b>{N(q)}</b></li>" for d, q in top[4])}</ol></div><div class="cta"><p>Found a supplier here?</p><a class="go" href="./"><span>Check its tax ID</span><span>→</span></a><a class="g3" href="{GIG}" rel="noopener">Ask me to visit the factory</a></div></section>{z6(x, P(pv, 0), P(nx, 1))}''') + tail(x, f';window.PD={json.dumps({"t": full, "n": n, "d": list(D.values())}, ensure_ascii=False)}')

def guide(x, pages):
    title = 'How to check a Taiwan supplier: 7 checks before you pay a deposit'; desc = 'Tax ID, company record, factory registration, exporter name, bank account, live video and a visit. Seven checks with the official links in English.'; path = 'how-to-check.html'; f = list(PROD)
    ld = [crumbs('7 checks', path), {'@type': 'HowTo', 'name': title, 'description': desc, 'step': [{'@type': 'HowToStep', 'position': i + 1, 'name': s[1], 'text': s[2], 'url': f'{SITE}{path}#c{i + 1}'} for i, s in enumerate(STEPS)]}]
    li = ''.join(f'<li><button type="button" data-s="{i}"{" class=on" if not i else ""}><span>{s[1]}</span></button></li>' for i, s in enumerate(STEPS)); dk = ''.join(f'<button type="button" data-s="{i}"{" class=on" if not i else ""}><span>{s[0]}</span><i></i></button>' for i, s in enumerate(STEPS)); s = STEPS[0]
    return shell(x, title, desc, path, ld, f'''<body class="lst gd" data-v="4"><header class="z1"><a class="bk" href="./">← Home</a><h1><b>7</b> checks before you pay a Taiwan supplier</h1></header>{outline('guide')}{TABS('List', 'Docket', 'How')}
<section class="z3"><h2>In this order</h2><ol class="fl">{li}</ol></section><section class="z4" id="box"><div class="bar"><h2>Your supplier docket: <span id="pg">0 of 7</span></h2><span data-b="FS"></span></div><div class="dc">{dk}</div></section>
<section class="z5"><div id="cd"><h2>{s[1]}</h2><p class="tx">{s[2]}</p></div><div class="cta"><a class="go" href="{s[4]}"><span>{s[3]}</span><span>→</span></a><button type="button" class="ok" id="ok">Stamp it as done</button></div></section>{z6(x, PROD[f[-1]][2] + '.html', 'taiwan-factory-visit.html')}''') + tail(x, f';window.ST={json.dumps(STEPS, ensure_ascii=False)}')

def visit(x):
    title = 'Taiwan factory visit checklist: 8 stops before you pay a deposit'; desc = 'What to look at when you visit a factory in Taiwan, from the gate to the plating shop next door, and the proof to ask for at each stop. Pick your stops and send the list.'; path = 'taiwan-factory-visit.html'; f = list(PROD)
    ld = [crumbs('Factory visit', path), {'@type': 'HowTo', 'name': title, 'description': desc, 'step': [{'@type': 'HowToStep', 'position': i + 1, 'name': s[1], 'text': f'{s[2]} Proof: {s[3]}.', 'url': f'{SITE}{path}#v{i + 1}'} for i, s in enumerate(VISIT)]}, {'@type': 'Service', 'name': 'Factory visit in Taiwan', 'serviceType': 'Factory visit with photos and a report in English', 'areaServed': 'Taiwan', 'provider': ME, 'url': SITE + path}]
    svg = lambda d, c='': f'<svg class="{c}" viewBox="0 0 48 48" aria-hidden="true"><path d="{d}"/></svg>'; s = VISIT[0]
    li = ''.join(f'<li><button type="button" data-v8="{i}"{" class=on" if not i else ""}><span>{q[1]}</span></button></li>' for i, q in enumerate(VISIT))
    rm = ''.join(f'<button type="button" class="rm r{i}{" on" if not i else ""}" data-v8="{i}"><b>{q[0]}</b>{svg(VICO[i])}</button>' for i, q in enumerate(VISIT))
    return shell(x, title, desc, path, ld, f'''<body class="lst gd vs" data-v="4"><header class="z1"><a class="bk" href="./">← Home</a><h1><b>8</b> stops on a factory visit in Taiwan</h1></header>{outline('visit')}{TABS('List', 'Plan', 'Look for')}
<section class="z3"><h2>The walk</h2><ol class="fl">{li}</ol></section><section class="z4" id="box"><div class="bar"><h2>Pick the stops you want checked</h2><span data-b="FS"></span></div><div class="pl">{rm}<button type="button" class="rm sd" data-send><b id="sn">Send all 8</b><span>Bin walks it for you</span></button><i class="hat" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M4 34h40v5H4zM8 32a16 16 0 0132 0zM19 12h10v13H19z"/></svg></i></div></section>
<section class="z5"><div id="cd"><h2>{s[1]}</h2><p class="tx">{s[2]}</p><p class="pf"><b>Proof</b> {s[3]}</p></div><div class="cta"><button type="button" class="go" id="add">Add to my list</button><button type="button" class="ok" data-send>Send the list to Bin</button></div></section>{z6(x, 'how-to-check.html', PROD[f[0]][2] + '.html')}''') + tail(x, f';window.VS={json.dumps(VISIT, ensure_ascii=False)}')

if __name__ == '__main__': main()
