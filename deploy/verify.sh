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
systemctl is-active "$name" "$name-backup.timer" "$name-jobs.timer"
for unit in "$name-backup.service" "$name-jobs.service"; do
  [[ $(systemctl show "$unit" --property=Result --value) == success ]]
done
cd "$active"
PFT_DB="/var/lib/$name/directory.sqlite3" venv/bin/python - <<'PY'
from directory import DB
from trade import closing,sqlite3,opsfile,one,json,Path
from urllib.request import urlopen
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
assert json.loads(get('/healthz'))['operations']>=4
for path in ('/','/oils/lavender','/suppliers','/guides','/recipes','/shop','/request-quote','/fragrance-oil-calculator','/ar'):
    assert b'Pure Fragrance Trade' in get(path)
for file in ('mark.png','studio.webp','app.css','app.js'):
    assert sha256(get('/'+file)).digest()==sha256((Path('web/assets')/file).read_bytes()).digest()
print('Nine pages and four release assets match')
print('Active suppliers',len(json.loads(get('/api/suppliers'))))
print('Job and backup timers active')
PY

latest=$(find "/opt/$name/backups/hourly" -mindepth 2 -maxdepth 2 -name manifest.json -type f -mmin -90 -print | sort | tail -n 1)
[[ -n "$latest" ]] || { echo "No recent paired backup"; exit 1; }
venv/bin/python maintenance.py restore-check "$(dirname "$latest")"
