"""Exercise the candidate and prior code on a private disposable database pair."""
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import recovery
import rehearsal
from trade import check

PROBE = """
from contextlib import closing
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import directory,trade

assert Path(directory.__file__).resolve().parent==Path.cwd()
assert directory.DB==Path(sys.argv[1])
if sys.argv[2]=='seed':
    directory.seed()
    with closing(trade.connect(directory.DB)) as db,db:
        for _ in range(2):
            trade.enqueue(db,'fixture@example.org','Rollback check','Synthetic receipt','rollback-fixture')
with closing(trade.connect(directory.DB)) as db:
    rows=db.execute('SELECT event,state FROM outbox').fetchall()
    assert [tuple(row) for row in rows]==[('rollback-fixture','held')]
    assert not trade.configured()
for path in ('/healthz','/','/oils/lavender','/robots.txt','/api/suppliers'):
    status=[]
    response=b''.join(directory.application(dict(REQUEST_METHOD='GET',PATH_INFO=path),
                                            lambda code,headers:status.append(code)))
    assert status==['200 OK'] and response,path
    if path=='/healthz':assert json.loads(response)['prices']>=499
    if path=='/robots.txt':assert b'Disallow: /' in response
    if path=='/api/suppliers':assert len(json.loads(response))>=61
"""


def probe(release,cat,mode):
    subprocess.run([sys.executable,'-I','-B','-c',PROBE,str(cat),mode],
                   cwd=release,env={'PATH':os.defpath,'HOME':str(cat.parent),'PFT_DB':str(cat)},
                   stdin=subprocess.DEVNULL,check=True,timeout=120)


def drill(release):
    release=Path(release).resolve(strict=True)
    check((release/'operations.sql').is_file() and (release/'directory.py').is_file(),
          'Choose a trusted release with separate catalogue and operations stores.')
    check(not any(k.startswith('PFT_') for k in os.environ),'Run without application settings.')
    with tempfile.TemporaryDirectory() as root:
        root=Path(root)
        state,backup,stage,restored=(root/name for name in ('before','pair','candidate','restored'))
        for folder in (state,stage,restored):folder.mkdir(mode=0o700)
        probe(release,state/'directory.sqlite3','seed')
        manifest=recovery.snapshot(state/'directory.sqlite3',backup)
        check(rehearsal.prepare(state,stage)['outbox']==1,'Candidate lost the receipt')
        # Validate the candidate reads and preserves the old activity record too.
        probe(Path(__file__).resolve().parent,stage/'directory.sqlite3','read')
        # Simulate abandoning the candidate before it received any external requests.
        recovery.rehearse(backup)
        for kind,entry in manifest['files'].items():
            dest=restored/entry['name']
            shutil.copyfile(backup/entry['name'],dest)
            dest.chmod(0o600)
            check(recovery.inspect(dest,kind)['sha256']==entry['sha256'],'Restored content changed')
        probe(release,restored/'directory.sqlite3','read')
        check(recovery.price_sample(restored/'directory.sqlite3')==manifest['sample'],'Price changed')
        return dict(restored=True,held_receipts=1,requests_per_probe=5,previous_code=release!=Path(__file__).resolve().parent)


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Pass a trusted prior release directory')
    print(json.dumps(drill(sys.argv[1])))
