"""Seed the directory and initialize the separate operations store. No third-party Python imports."""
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
    if not cards:raise ValueError("Legacy card archive is missing")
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
    import trade
    activity=trade.opsfile(DB)
    if DB.resolve()==activity.resolve() or (DB.exists() and activity.exists() and DB.samefile(activity)):
        raise ValueError('Keep operations and catalogue in separate files')
    DB.parent.mkdir(parents=True,exist_ok=True)
    docs = load('fragrance-oil-suppliers')['suppliers']
    slugs = {s['name']:s['slug'] for s in docs}
    oils = json.loads(FILES['/oils.json'].read_text())
    pages = list(page_rows())
    observations=load('prices')
    identities={(x['path'],x['shop'],x['pack'],x['check']) for x in observations}
    if len(identities)!=len(observations):
        raise ValueError('Duplicate historical observation')
    if len(set(slugs.values()))!=len(docs) or not all((pages,docs,oils,observations)) or len(slugs)!=len(docs):
        raise ValueError('Empty or ambiguous catalogue')
    from datetime import date
    for record in observations:
        if record['path'] not in oils or record['shop'] not in slugs:
            raise ValueError('Observation lacks a matching scent or supplier')
        if not re.fullmatch(r'[1-9][0-9]*(?:[.][0-9]+)? (?:fl oz|oz)',record['pack']):
            raise ValueError('Invalid historical pack')
        if date.fromisoformat(record['check'])>trade.today() or money(record['price'])<=0:
            raise ValueError('Invalid historical date or amount')
    revision=hashlib.sha256(json.dumps([pages,docs,oils,observations],sort_keys=True).encode()).hexdigest()
    with closing(sqlite3.connect(DB, timeout=30)) as db:
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript((ROOT/'schema.sql').read_text())
        with db:
            db.execute('BEGIN IMMEDIATE')
            # The packaged data is a full snapshot. Refuse an incomplete release
            # before touching the last good copy. Retire sellers using delisted.
            prior={r[0] for r in db.execute("SELECT slug FROM suppliers WHERE status='active'")}
            new={s['slug'] for s in docs}
            if prior-new:
                raise ValueError('Missing supplier records. Retain an explicit delisting.')
            if {r[0] for r in db.execute('SELECT path FROM scents')}-set(oils):
                raise ValueError('Missing scent records in catalogue update')
            if {r[0] for r in db.execute('SELECT DISTINCT scent FROM prices')}-{row['path'] for row in observations}:
                raise ValueError('Missing price coverage in catalogue update')
            # Missing sellers must not continue to appear after a full refresh.
            db.execute("UPDATE suppliers SET status='delisted'")
            db.executemany('INSERT OR REPLACE INTO suppliers VALUES (?,?,?,?,?,?)',[
                (s['slug'],s['name'],s['country'],s['status'],s['verified_at'] or None,json.dumps(s,ensure_ascii=False)) for s in docs])
            db.executemany('INSERT OR REPLACE INTO scents VALUES (?,?,?,?)',[
                (k,v[0],v[1].split(' ·')[0],v[3]) for k,v in oils.items()])
            db.executemany('INSERT OR REPLACE INTO prices VALUES (?,?,?,?,?,?,?,?,?,?)',[
                (x['path'],slugs[x['shop']],x['pack'],money(x['price']),money(x['per unit']),int('≈' in x['per unit']),x['check'],x['flashpoint'],x['IFRA Cat 12'],x['PF']) for x in observations])
            db.execute('DELETE FROM internal_links')
            db.execute('DELETE FROM pages')
            db.executemany('INSERT INTO pages VALUES (?,?,?,?)',pages)
            db.executemany('INSERT INTO internal_links VALUES (?,?)',[(v['from'],v['to']) for v in load('links')])
            db.execute('INSERT OR IGNORE INTO imports (digest) VALUES (?)',(revision,))
            counts = {t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('pages','suppliers','prices','scents','internal_links')}
            if (counts['pages']!=len(pages) or counts['scents']<len(oils) or
                counts['prices']<len(observations) or counts['suppliers']<len(docs) or
                not db.execute("SELECT 1 FROM suppliers WHERE status='active'").fetchone()):
                raise ValueError(counts)
            if db.execute('PRAGMA foreign_key_check').fetchone() or db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise RuntimeError('Database integrity check failed')
            print(json.dumps(counts))
    DB.chmod(0o600)
    trade.init(DB)


def application(environ,start_response):
    from portal import serve
    return serve(environ,start_response,DB)

if __name__=='__main__':
    if sys.argv[1:]==['seed']:seed()
    elif sys.argv[1:]==['tick']:
        import trade
        trade.tick(DB)
    else:sys.exit("Use seed or tick")
