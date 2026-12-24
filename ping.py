"""通知 Bing、Yandex 等搜尋引擎：網站有更新（IndexNow）"""
import glob, re, requests, time
t = open('_site/sitemap.xml', encoding='utf-8').read(); urls = re.findall('<loc>(.*?)</loc>', t); base = urls[0]; key = next(k for k in (re.sub(r'.*/|\.txt$', '', f) for f in glob.glob('_site/*.txt')) if re.fullmatch('[0-9a-f]{32}', k)); time.sleep(20)
r = requests.post('https://api.indexnow.org/indexnow', json={'host': base.split('/')[2], 'key': key, 'keyLocation': f'{base}{key}.txt', 'urlList': urls}, timeout=30); print(r.status_code, r.text[:200], len(urls))
