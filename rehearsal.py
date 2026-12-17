"""Validate a candidate release using an isolated copy, with no external calls."""
from contextlib import closing
from pathlib import Path
import json
import os
import sqlite3
import sys

import directory
import recovery
import trade


def prepare(source, dest):
    """Run as the service user on a disposable destination, never on live data."""
    dest = Path(dest)
    trade.check(dest.is_dir() and not dest.is_symlink() and not any(dest.iterdir()),
                'Rehearsal requires an empty staging directory')
    trade.check(not any(key.startswith('PFT_') for key in os.environ),
                'Run the rehearsal without application settings')
    cat = dest / 'directory.sqlite3'
    previous = {}
    if source:
        source = Path(source)
        for role, filename in [('catalogue', cat.name), ('activity', 'operations.sqlite3')]:
            original = source / filename
            trade.check(original.is_file() and not original.is_symlink(),
                        'An existing installation needs both database files')
            with closing(sqlite3.connect(original.resolve().as_uri()+'?mode=ro', uri=True)) as db:
                with closing(sqlite3.connect(dest/filename)) as copy:
                    db.backup(copy)
            (dest/filename).chmod(0o600)
        previous = recovery.inspect(dest/'operations.sqlite3','activity')['counts']
    old = directory.DB
    try:
        directory.DB = cat
        directory.seed()
        counts = recovery.inspect(dest/'operations.sqlite3','activity')['counts']
        trade.check(counts == previous or not source, 'Activity counts changed during migration')
        for path in ('/healthz', '/', '/suppliers', '/oils/lavender', '/ar', '/robots.txt'):
            status = []
            body = b''.join(directory.application(
                {'PATH_INFO':path, 'REQUEST_METHOD':'GET'},
                lambda code, headers:status.append(code)))
            trade.check(status == ['200 OK'] and body, 'Preflight failed for '+path)
            if path == '/healthz':
                health = json.loads(body)
                trade.check(health['prices']>=499 and health['scents']>=30 and
                            health['operations']>=7, 'Incomplete candidate database')
            if path == '/robots.txt':
                trade.check(body.strip().endswith(b'Disallow: /'), 'Staging must remain private')
        return counts
    finally:
        directory.DB = old


def bootstrap_legacy(state, installed):
    """Add a new empty operations file only to a known catalogue-only release."""
    import tempfile
    state, installed = Path(state), Path(installed)
    cat = state/'directory.sqlite3'
    activity = state/'operations.sqlite3'
    trade.check(not any(k.startswith('PFT_') for k in os.environ), 'Clear application settings first')
    trade.check(cat.is_file() and not cat.is_symlink() and not activity.exists() and not activity.is_symlink(),
                'Expected only the old catalogue')
    trade.check((installed/'directory.py').is_file() and
                not any((installed/name).exists() for name in ('trade.py','operations.sql','portal.py')),
                'A later release must recover its own operations file')
    trade.check(not any(state.glob('operations.sqlite3*')), 'An earlier activity store may need recovery')
    with closing(sqlite3.connect(cat.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        tables={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        trade.check(tables==set(recovery.TABLES['catalogue'])|{'imports'},'Unrecognized legacy schema')
    before=recovery.inspect(cat,'catalogue')
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        root=Path(tmp)
        candidate=root/cat.name
        with closing(sqlite3.connect(cat.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            with closing(sqlite3.connect(candidate)) as copy:
                db.backup(copy)
        trade.init(candidate)
        # Migrate and render only disposable copies before linking the empty file.
        stage=root/'check'
        stage.mkdir()
        counts=prepare(root,stage)
        trade.check(not any(counts.values()),'Expected an empty operations store')
        trade.check(before==recovery.inspect(cat,'catalogue'),'Source changed during rehearsal')
        os.link(root/activity.name,activity)
    return before


if __name__ == '__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--bootstrap-legacy':
        print(json.dumps(bootstrap_legacy(sys.argv[2],sys.argv[3])))
    elif len(sys.argv)==3:
        print(json.dumps(prepare(None if sys.argv[1]=='-' else sys.argv[1], sys.argv[2])))
    else:
        sys.exit('Expected a source and empty destination or --bootstrap-legacy STATE RELEASE')
