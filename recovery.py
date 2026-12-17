"""Offline recovery rehearsal. This module never writes into the active database."""
from contextlib import closing
import hashlib
from contextlib import ExitStack
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import time
import shutil

from trade import opsfile, check

TABLES={'catalogue':('suppliers','prices','scents','pages','internal_links'),
        'activity':('users','tickets','replies','subscriptions','revisions','offers','outbox')}

def inspect(path,role):
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        check(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Integrity check failed')
        check(not db.execute('PRAGMA foreign_key_check').fetchone(),'Broken references')
        counts={name:db.execute('SELECT count(*) FROM '+name).fetchone()[0] for name in TABLES[role]}
        if role=='catalogue':
            check(all(counts.values()),'Empty catalogue')
            check(db.execute("SELECT 1 FROM suppliers WHERE status='active'").fetchone(),'No active suppliers')
            check(db.execute("SELECT 1 FROM prices WHERE price_cents>0").fetchone(),'No price observations')
    with path.open('rb') as stream:
        checksum=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'sha256':checksum,'counts':counts}

def price_sample(path):
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        return list(db.execute("""SELECT supplier,scent,pack,checked,price_cents FROM prices
            WHERE price_cents>0 ORDER BY supplier,scent,pack,checked,price_cents LIMIT 1""").fetchone())


def snapshot(catalogue,target):
    target=Path(target)
    sources={'catalogue':catalogue,'activity':opsfile(catalogue)}
    check(len({p.name for p in sources.values()})==2 and all(p.is_file() for p in sources.values()),'A distinct database pair is required')
    target.mkdir(mode=0o700,parents=True,exist_ok=True)
    check(not target.is_symlink() and not any(target.iterdir()),'Choose an empty backup directory')
    target.chmod(0o700)
    manifest={'started':int(time.time()),'files':{}}
    # Pin both read views before copying either file. Independent online
    # backups could otherwise straddle a catalogue switch and a new quote.
    with ExitStack() as readers:
        views={}
        for role,path in sources.items():
            db=readers.enter_context(closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)))
            db.execute('BEGIN')
            db.execute('SELECT count(*) FROM sqlite_master').fetchone()
            views[role]=db
        for role,db in views.items():
            dest=target/sources[role].name
            with closing(sqlite3.connect(dest)) as saved:
                db.backup(saved)
            dest.chmod(0o600)
    for role,path in sources.items():
        dest=target/path.name
        manifest['files'][role]=dict(name=dest.name,**inspect(dest,role))
    manifest['sample']=price_sample(target/catalogue.name)
    manifest['completed']=int(time.time())
    pending=target/'manifest.tmp'
    pending.write_text(json.dumps(manifest,indent=2))
    pending.chmod(0o600)
    pending.replace(target/'manifest.json')
    return manifest

def rehearse(target):
    started=time.monotonic()
    target=Path(target)
    manifest=json.loads((target/'manifest.json').read_text())
    check(set(manifest['files'])==set(TABLES),'Incomplete snapshot')
    counts={}
    with TemporaryDirectory() as tmp:
        for role,entry in manifest['files'].items():
            name=entry['name']
            check(name and name==Path(name).name and not (target/name).is_symlink(),'Invalid database path')
            dest=Path(tmp)/role
            shutil.copyfile(target/name,dest)
            dest.chmod(0o600)
            check(not dest.stat().st_mode & 0o077,'Restored database permissions are too broad')
            restored=inspect(dest,role)
            check(restored=={k:entry[k] for k in ('sha256','counts')},'Snapshot changed since backup')
            if role=='catalogue':
                sample=price_sample(dest)
                check(sample==manifest.get('sample',price_sample(target/name)),'Reference price mismatch')
            counts[role]=restored['counts']
    return {'reference_price_checked':True,'copy_and_check_ms':round((time.monotonic()-started)*1000),'snapshot_started':manifest['started'],'counts':counts}

