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
                            health['operations']>=6, 'Incomplete candidate database')
            if path == '/robots.txt':
                trade.check(body.strip().endswith(b'Disallow: /'), 'Staging must remain private')
        return counts
    finally:
        directory.DB = old


if __name__ == '__main__':
    print(json.dumps(prepare(None if sys.argv[1]=='-' else sys.argv[1], sys.argv[2])))
