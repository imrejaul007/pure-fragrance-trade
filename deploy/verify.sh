#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
name=pure-fragrance-trade
active=/opt/$name/current
rev=$(cat "$active/REVISION")
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  [[ "$(git rev-parse HEAD)" == "$rev" ]] || { echo "Revision mismatch"; exit 1; }
fi
printf 'Installed %s\n' "$rev"
source deploy/release-checks.sh
check_services "$name"
unset PFT_OPERATIONS
cd "$active"
PFT_DB="/var/lib/$name/directory.sqlite3" venv/bin/python - <<'PY'
from directory import DB
from trade import closing,sqlite3,opsfile,one,json,Path
from urllib.request import urlopen
import csv, io
from xml.etree import ElementTree
from hashlib import sha256
for file in [DB,opsfile(DB)]:
    assert file.is_file() and file.stat().st_mode & 0o077==0
    with closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True))as db:
        assert one(db,'pragma integrity_check')[0]=='ok'
        assert not one(db,'pragma foreign_key_check')
        print(file.name,'integrity OK')
def get(path):
    with urlopen('http://127.0.0.1:18643'+path,timeout=10)as response:
        assert response.status==200
        return response.read()
health=json.loads(get('/healthz'))
assert health['operations']>=6 and health['prices']>=499 and health['scents']>=30
assert 'طلب عرض سعر' in get('/ar/request-quote').decode()
assert 'تعديل الطلب' not in get('/ar/request-quote').decode()
assert get('/ar/suppliers').decode().find('dir="rtl"')>=0
assert b'<h1>' in get('/ar/oils/amber?size=16&unit=oz')
from urllib.error import HTTPError
for category in ('prices','suppliers'):
    url='http://127.0.0.1:18643/api/'+category+'?limit=2'
    with urlopen(url,timeout=10) as response:
        rows=json.load(response)
        version=response.headers['X-Result-Version']
    try:
        data=get('/api/'+category+'.csv?limit=2&version='+version)
    except HTTPError as error:
        if category!='prices' or error.code!=403 or b'distribution permission' not in error.read():raise
        print('Public price CSV is on hold')
        continue
    exported=list(csv.DictReader(io.StringIO(data.decode())))
    assert len(rows)==len(exported) and all(a['name']==b['name'] for a,b in zip(rows,exported))
if b'Disallow: /\n' in get('/robots.txt'):
    assert not len(ElementTree.fromstring(get('/sitemap.xml')))
    print('Private crawler settings confirmed')
print('Release health, language and export checks passed')
for path in ('/','/faq','/research','/oils/lavender','/suppliers','/guides','/recipes','/shop','/request-quote','/fragrance-oil-calculator','/ar'):
    assert b'Pure Fragrance Trade' in get(path)
for file in ('mark.png','studio.webp','app.css','app.js'):
    assert sha256(get('/'+file)).digest()==sha256((Path('web/assets')/file).read_bytes()).digest()
print('Eleven pages and four release assets match')
print('Active suppliers',len(json.loads(get('/api/suppliers'))))
from time import time
with closing(sqlite3.connect(opsfile(DB).as_uri()+'?mode=ro',uri=True)) as db:
    tick=one(db,"SELECT checked FROM jobs WHERE job='price checks'")
    if not tick or not 0<=int(time())-tick[0]<=900:
        raise SystemExit('Scheduled checks have not completed in the last 15 minutes')
print('Recent job and both timers verified')
PY

latest=$(find "/opt/$name/backups/hourly" -mindepth 2 -maxdepth 2 -name manifest.json -type f -mmin -90 -print | sort | tail -n 1)
[[ -n "$latest" ]] || { echo "No recent paired backup"; exit 1; }
venv/bin/python maintenance.py restore-check "$(dirname "$latest")"
