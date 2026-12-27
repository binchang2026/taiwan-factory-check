"""全部頁面的 Atom 檔 pages.xml：給搜尋引擎找內頁用，不是給讀者訂閱的（那是 feed.xml）。
Google 文件（build-sitemap，2026-12-07 版）：Atom 可以當網站地圖提交，也可以用 WebSub 通知有更新。入口站的 ping.py 每天通知一次。"""
import html, os, re
HUB = 'https://pubsubhubbub.appspot.com/'


def make(out, site, name):
    E = lambda s: html.escape(html.unescape(s), quote=True); L = []
    for u, d in re.findall(r'<loc>(.*?)</loc><lastmod>(.*?)</lastmod>', open(f'{out}/sitemap.xml', encoding='utf-8').read()):
        p = u[len(site):]; f = f'{out}/{p}' + ('index.html' if not p or p.endswith('/') else '')
        if not os.path.exists(f): continue
        h = open(f, encoding='utf-8').read(); t = re.search(r'<title>(.*?)</title>', h, re.S); m = re.search(r'<meta name="description" content="(.*?)">', h, re.S)
        if t: L.append((d, u, E(t[1]), E(m[1]) if m else ''))
    if not L: return 0
    e = ''.join(f'<entry><id>{E(u)}</id><title>{t}</title><link href="{E(u)}"/><updated>{d}T00:00:00Z</updated><summary>{s}</summary></entry>\n' for d, u, t, s in L)
    open(f'{out}/pages.xml', 'w', encoding='utf-8').write(f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>{E(name)}</title><id>{site}pages.xml</id><link href="{site}"/><link rel="self" href="{site}pages.xml"/><link rel="hub" href="{HUB}"/><updated>{max(L)[0]}T00:00:00Z</updated><author><name>Bin Chang</name></author>\n{e}</feed>\n')
    return len(L)
