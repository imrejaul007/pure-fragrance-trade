#!/usr/bin/env bash
# Use only trusted release directories. Nothing connects to live data or providers.
set -euo pipefail
umask 077
candidate=$(cd "$(dirname "$0")/.." && pwd -P)
previous=$(cd "${1:?Supply the previous release directory}" && pwd -P)
for tree in "$previous" "$candidate"; do
    [[ -r "$tree/operations.sql" && -r "$tree/directory.py" && -r "$tree/portal.py" ]] || {
        echo "The rollback rehearsal needs two releases with separate operations stores" >&2
        exit 1
    }
done
sandbox=$(mktemp -d)
trap 'rm -rf -- "$sandbox"' EXIT
mkdir "$sandbox/state"
exercise_release() {
    local release=$1 phase=$2
    (
        cd "$release"
        env -i PATH="$PATH" HOME="$sandbox" PYTHONDONTWRITEBYTECODE=1 PFT_DB="$sandbox/state/directory.sqlite3" python3 - "$phase" <<'PY'
from contextlib import closing
import io,json,os,sys
from pathlib import Path
from urllib.parse import urlencode
import directory,trade

phase=sys.argv[1]
root=Path(os.environ['HOME']).resolve()
assert directory.DB.resolve()==root/'state/directory.sqlite3'
assert trade.opsfile(directory.DB).resolve()==root/'state/operations.sqlite3'
assert not trade.configured() and not trade.live()
if phase in ('previous','upgrade'):directory.seed()
csrf=trade.token()
def request(path,form=None):
    raw=urlencode(form or {}).encode()
    responses=[]
    info=dict(REQUEST_METHOD='POST' if form else 'GET',PATH_INFO=path,
              HTTP_COOKIE='pft_csrf='+csrf,CONTENT_LENGTH=str(len(raw)),QUERY_STRING='',
              CONTENT_TYPE='application/x-www-form-urlencoded',REMOTE_ADDR='127.0.0.1')
    info['wsgi.input']=io.BytesIO(raw)
    body=b''.join(directory.application(info,lambda status,headers:responses.append(status)))
    assert responses==['200 OK'],(path,responses)
    return body

assert b'Disallow: /' in request('/robots.txt')
assert b'Pure Fragrance Trade' in request('/suppliers')
assert b'<h1>' in request('/oils/amber')
if phase in ('previous','upgrade'):
    form=dict(op='ticket',kind='quote',csrf=csrf,nonce=trade.token(),email='buyer@example.org',
              application='Fixture',subject=phase,quantity='2',unit='kg',destination='India',
              preference='Email',consent='yes',body='Disposable release check')
    for _ in range(2):request('/request-quote',form)
if phase in ('upgrade','forward'):
    assert json.loads(request('/healthz'))['operations']>=7
    trade.tick(directory.DB)
with closing(trade.connect(directory.DB)) as db:
    expected=['previous'] if phase=='previous' else ['previous','upgrade']
    assert [r[0] for r in db.execute('SELECT subject FROM tickets ORDER BY rowid')]==expected
    assert db.execute("SELECT COUNT(*) FROM outbox WHERE subject='Request received'").fetchone()[0]==len(expected)
    assert db.execute('SELECT COUNT(*) FROM outbox WHERE attempts>0').fetchone()[0]==0
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not db.execute('PRAGMA foreign_key_check').fetchone()
if phase=='forward':
    import recovery
    recovery.snapshot(directory.DB,root/'copy')
    report=recovery.rehearse(root/'copy')
    assert report['reference_price_checked'] and report['counts']['activity']['tickets']==2
print(phase,'OK, distinct enquiries and receipt records',len(expected))
PY
    )
}
exercise_release "$previous" previous
exercise_release "$candidate" upgrade
exercise_release "$previous" rollback
exercise_release "$candidate" forward
echo 'Rollback rehearsal passed on isolated data'
