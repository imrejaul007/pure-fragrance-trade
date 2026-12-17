"""Exercise only the QA socket. Inspect both stores through read-only connections."""
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode
import json
import secrets
import socket
import sqlite3
import sys


class Local(HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(12)
        self.sock.connect(str(stage / 'web.sock'))


def request(path, form=None):
    with closing(Local('localhost')) as conn:
        if form:
            conn.request('POST', path, urlencode(form), {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Cookie': 'pft_csrf=' + form['csrf']})
        else:
            conn.request('GET', path)
        response = conn.getresponse()
        body = response.read()
        if response.status != 200:
            raise RuntimeError(f'{path} responded {response.status}')
        return body


def matches(folder):
    uri = (folder / 'operations.sqlite3').as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        return db.execute('SELECT count(*) FROM tickets WHERE nonce=?', (nonce,)).fetchone()[0]


stage, prod = map(Path, sys.argv[1:])
for name in ('directory.sqlite3', 'operations.sqlite3'):
    a, b = stage / name, prod / name
    if a.samefile(b) or a.stat().st_uid == b.stat().st_uid or (a.stat().st_mode | b.stat().st_mode) & 0o077:
        raise RuntimeError('Check database identity, owner and permissions')
if json.loads(request('/healthz'))['status'] != 'ok' or b'Disallow: /\n' not in request('/robots.txt'):
    raise RuntimeError('Check staging health and visibility')
nonce = secrets.token_urlsafe(28)
if matches(prod) or matches(stage):
    raise RuntimeError('Unexpected existing reference')
form = dict(op='ticket', csrf=secrets.token_urlsafe(28), nonce=nonce, kind='quote',
            email='qa@example.org', shop='aldrome', subject='Rose', application='soap',
            quantity='10', unit='g', destination='India', preference='Email',
            body='Isolated QA only', consent='yes')
for _ in range(2):
    request('/request-quote', form)
if (matches(stage), matches(prod)) != (1, 0):
    raise RuntimeError('Check staging isolation or duplicate protection')
print('Two submissions, one staging ticket, zero matching production tickets')
