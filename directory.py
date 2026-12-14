"""Seed the directory and expose a read-only WSGI app. No third-party Python imports."""
from pathlib import Path
from decimal import Decimal
from contextlib import closing
from urllib.parse import parse_qs
from html import escape, unescape
import hashlib, json, mimetypes, os, re, sqlite3, sys

ROOT = Path(__file__).resolve().parent
WEB = ROOT/'web'
DATA = ROOT/'data'
DB = Path(os.environ.get('PFT_DB', ROOT/'var'/'pure-fragrance-trade.sqlite3')).absolute()
FILES = {'/'+x.name:x for x in (WEB/'assets').iterdir() if x.is_file()}
FILES.update({'/data/'+x.name:x for x in DATA.glob('fragrance-oil-*')})
REPORT = ['pages','comparisons','suppliers','prices','links']


def load(name):
    return json.loads((DATA/(name+'.json')).read_text(encoding='utf8'))


def page_rows():
    shell = (WEB/'shell.html').read_text()
    cards = {x.stem:x.read_text() for x in (WEB/'components').glob('*.html')}
    assert len(cards) == 61
    for page in sorted((WEB/'pages').rglob('index.html')):
        route = '/'+page.parent.relative_to(WEB/'pages').as_posix().strip('.')
        body = re.sub(r'\[\[supplier:([a-z0-9-]+)\]\]',lambda m:cards[m[1]],page.read_text())
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>',body,re.S)[1]
        title = unescape(re.sub(r'<[^>]*>','',h1)).strip()
        html = shell.replace('[[title]]',escape(title)).replace('[[description]]',escape(title+' | Pure Fragrance Trade directory')).replace('[[route]]',route).replace('[[main]]',body)
        if '[[' in html:
            raise ValueError('Unresolved template in '+route)
        yield route,route.split('/')[1] or 'home',title,html
    data = json.dumps([load(k) for k in REPORT],ensure_ascii=False).replace('<',r'\u003c')
    yield '/audit.html','report','Website audit',(WEB/'audit.html').read_text().replace('[[datasets]]',data)


def money(value):
    return int(Decimal(value.strip('≈$').replace(',',''))*100)


def seed():
    DB.parent.mkdir(parents=True,exist_ok=True)
    docs = load('fragrance-oil-suppliers')['suppliers']
    slugs = {s['name']:s['slug'] for s in docs}
    oils = json.loads(FILES['/oils.json'].read_text())
    pages = list(page_rows())
    revision = hashlib.sha256(repr(pages).encode()).hexdigest()
    with closing(sqlite3.connect(DB, timeout=30)) as db:
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript((ROOT/'schema.sql').read_text())
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.executemany('INSERT OR REPLACE INTO suppliers VALUES (?,?,?,?,?,?)',[
                (s['slug'],s['name'],s['country'],s['status'],s['verified_at'] or None,json.dumps(s,ensure_ascii=False)) for s in docs])
            db.executemany('INSERT OR REPLACE INTO scents VALUES (?,?,?,?)',[
                (k,v[0],v[1].split(' ·')[0],v[3]) for k,v in oils.items()])
            db.executemany('INSERT OR REPLACE INTO prices VALUES (?,?,?,?,?,?,?,?,?,?)',[
                (x['path'],slugs[x['shop']],x['pack'],money(x['price']),money(x['per unit']),int('≈' in x['per unit']),x['check'],x['flashpoint'],x['IFRA Cat 12'],x['PF']) for x in load('prices')])
            db.execute('DELETE FROM internal_links')
            db.execute('DELETE FROM pages')
            db.executemany('INSERT INTO pages VALUES (?,?,?,?)',pages)
            db.executemany('INSERT INTO internal_links VALUES (?,?)',[(v['from'],v['to']) for v in load('links')])
            db.execute('INSERT OR IGNORE INTO imports (digest) VALUES (?)',(revision,))
            counts = {t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('pages','suppliers','prices','scents','internal_links')}
            if counts['pages'] != 166 or counts['scents']<30 or counts['prices']<499 or counts['suppliers']<65:
                raise ValueError(counts)
            if db.execute('PRAGMA foreign_key_check').fetchone() or db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise RuntimeError('Database integrity check failed')
            print(json.dumps(counts))
    DB.chmod(0o600)


def lookup(path,params):
    if path in FILES:
        f=FILES[path]
        return mimetypes.guess_type(str(f))[0] or 'application/octet-stream',f.read_bytes()
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        if path=='/healthz':
            result={'status':'ok','scents':db.execute('SELECT count(*) FROM scents').fetchone()[0],'prices':db.execute('SELECT count(*) FROM prices').fetchone()[0]}
        elif path=='/api/suppliers':
            result=[json.loads(x[0]) for x in db.execute("SELECT document FROM suppliers WHERE status='active' AND (?='' OR country=? COLLATE NOCASE) ORDER BY name COLLATE NOCASE",(params.get('country',''),)*2)]
        elif path=='/api/scents':
            result=[dict(x) for x in db.execute('SELECT * FROM scents ORDER BY name')]
        elif path=='/api/prices':
            result=[dict(x) for x in db.execute('SELECT p.*,s.name FROM prices p JOIN suppliers s ON p.supplier=s.slug WHERE (?=\'\' OR scent=?) ORDER BY scent,checked DESC,unit_cents,price_cents',(params.get('scent',''),'/oils/'+params.get('scent','').removeprefix('/oils/')))]
        else:
            record=db.execute('SELECT html FROM pages WHERE path=?',(path,)).fetchone()
            return ('text/html',record[0].encode()) if record else (None,b'Not found')
        return 'application/json',json.dumps(result,ensure_ascii=False).encode()


def application(environ,start_response):
    method=environ['REQUEST_METHOD']
    path=environ.get('PATH_INFO','/').rstrip('/') or '/'
    if method not in ('GET','HEAD'):
        start_response('405 Method Not Allowed',[('Allow','GET, HEAD')])
        return [b'']
    try:
        kind,body=lookup(path,dict((k,v[0]) for k,v in parse_qs(environ.get('QUERY_STRING',''),max_num_fields=20).items()))
        status='200 OK' if kind else '404 Not Found'
    except ValueError:
        status,kind,body='400 Bad Request','text/plain',b'Invalid query'
    except sqlite3.Error:
        status,kind,body='503 Service Unavailable','text/plain',b'Directory database unavailable'
    start_response(status,[('Content-Type',(kind or 'text/plain')+'; charset=utf-8'),('Content-Length',str(len(body))),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('X-Robots-Tag','noindex, nofollow'),('Content-Security-Policy',"default-src 'self'; img-src 'self' data: https://cdn.fragranceoils.com https://fragranceoils.com; font-src 'self' https://fonts.gstatic.com; style-src 'self' 'unsafe-inline'; script-src 'self'"+(" 'unsafe-inline'" if path=='/audit.html' else '')+"; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")])
    return [body if method=='GET' else b'']


if __name__=='__main__':
    if sys.argv[1:]==['seed']:
        seed()
    else:
        sys.exit('Run python3 directory.py seed, then serve directory:application via WSGI.')
