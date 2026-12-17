"""Private operations store. Public catalogue imports never replace this database."""
import csv, hashlib, hmac, io, json, os, re, secrets, smtplib, sqlite3, ssl, time
from contextlib import closing
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from email.message import EmailMessage
from destinations import destination
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parent
SOURCE_CHECKS=json.loads((ROOT/'data'/'source-checks.json').read_text())

def accepts_quotes(shop):
    return bool(shop) and not shop.get('source_check',{}).get('hold')

def env(k,d=''):return os.getenv('PFT_'+k,d)
def now():return int(time.time())
def today():return datetime.now(timezone.utc).date()
def token():return secrets.token_urlsafe(28)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def origin():
    value=env('ORIGIN').strip().rstrip('/')
    if not re.fullmatch(r'https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?',value):
        return ''
    host=urlsplit(value)
    try:port=host.port
    except ValueError:return ''
    if port==0 or '.' not in host.hostname or any(not re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label) for label in host.hostname.split('.')):
        return ''
    return value.lower()
def mailbox(key):
    try:return email(env(key))
    except ValueError:return ''
def configured():
    port=env('SMTP_PORT','587')
    return bool(origin() and env('SMTP_HOST').strip() and mailbox('SENDER') and
                re.fullmatch('[0-9]{1,5}',port) and 0<int(port)<65536 and
                bool(env('SMTP_USER'))==bool(env('SMTP_PASSWORD')))
def live():return bool(origin() and env('PUBLIC')=='1' and env('OPERATOR').strip() and mailbox('SUPPORT'))
def opsfile(cat):return Path(env('OPERATIONS',str(Path(cat).parent/'operations.sqlite3')))
def connect(cat, *, initialize=False):
    mode='rwc' if initialize else 'rw'
    db=sqlite3.connect(opsfile(cat).absolute().as_uri()+'?mode='+mode,uri=True,timeout=10)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db
def init(cat):
    file=opsfile(cat)
    file.parent.mkdir(parents=True,exist_ok=True)
    with closing(connect(cat,initialize=True)) as db:
        db.executescript((ROOT/'operations.sql').read_text())
        # Existing approved batches used a four-column primary key. Preserve
        # their IDs and all workflow rows when introducing variant identity.
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not any(col['name']=='sku' and col['pk'] for col in db.execute('PRAGMA table_info(offers)')):
                db.execute('ALTER TABLE offers RENAME TO offers_v1')
                statement=(ROOT/'operations.sql').read_text().split('CREATE TABLE IF NOT EXISTS offers(',1)[1].split(';',1)[0]
                db.execute('CREATE TABLE offers('+statement)
                db.execute('INSERT INTO offers SELECT * FROM offers_v1')
                db.execute('DROP TABLE offers_v1')
            if db.execute('PRAGMA user_version').fetchone()[0]<7:
                db.execute('PRAGMA user_version=7')
    file.chmod(0o600)
def one(db,q,*args):return db.execute(q,args).fetchone()
def allrows(db,q,*args):return db.execute(q,args).fetchall()
def log(db,user,verb,ref):
    db.execute('INSERT INTO actions(actor,verb,ref,created) VALUES(?,?,?,?)',(user,verb,ref,now()))
def check(ok,msg='Check the supplied fields.'):
    if not ok:raise ValueError(msg)
def email(s):
    s=s.strip().lower()
    check(len(s)<255 and re.fullmatch(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+",s),'Enter a valid email.')
    return s
def password(value,salt=None):
    check(12<=len(value)<=256,'Use between 12 and 256 characters.')
    salt=salt or secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(value.encode(),salt=salt.encode(),n=32768,r=8,p=2,maxmem=67108864).hex()
def throttle(db,key,cap=30):
    w=now()//600
    db.execute('INSERT INTO limits VALUES(?,?,1) ON CONFLICT DO UPDATE SET count=count+1',(digest(key),w))
    hit=one(db,'SELECT count FROM limits WHERE key=? AND window=?',digest(key),w)[0]
    db.commit()
    check(hit<=cap,'Please wait before trying again.')
def issue(db,purpose,ref,ttl=3600):
    t=token()
    db.execute('INSERT INTO tokens VALUES(?,?,?,?)',(digest(t),purpose,str(ref),now()+ttl))
    return t
def take(db,t,purpose):
    r=one(db,'SELECT ref FROM tokens WHERE digest=? AND purpose=? AND expires>?',digest(t),purpose,now())
    check(r,'This link has expired or was already used.')
    check(db.execute('DELETE FROM tokens WHERE digest=?',(digest(t),)).rowcount==1)
    return r[0]
def enqueue(db,recipient,subject,body,event=None):
    if one(db,'SELECT 1 FROM suppressed WHERE address_hash=?',digest(email(recipient))):return False
    return db.execute('INSERT OR IGNORE INTO outbox(recipient,subject,body,event,state,next_attempt,created) VALUES(?,?,?,?,?,?,?)',
        (email(recipient),subject,body,event or token(),'queued' if configured() else 'held',now(),now())).rowcount==1
def confirmation(db,address,purpose,ref):
    path='/recover' if purpose=='recover' else '/confirm'
    t=issue(db,purpose,ref)
    enqueue(db,address,'Confirm your Pure Fragrance Trade request',
        'Use this link within one hour to confirm your request. If you did not request it, ignore this email.\n'+origin()+path+'?type='+purpose+'&code='+t)
def notify(db,row,title,body,event):
    enqueue(db,row['email'],title,body+'\nStop these notifications at '+origin()+'/unsubscribe?code='+row['unsubscribe'],event)
def subscribe(db,address,kind,item,pack='',cents=0):
    ref=token()
    db.execute("""INSERT INTO subscriptions(id,email,kind,item,pack,cents,state,created,unsubscribe)
     VALUES(?,?,?,?,?,?,'pending',?,?) ON CONFLICT(email,kind,item,pack) DO NOTHING""",(ref,address,kind,item,pack,cents,now(),token()))
    old=one(db,'SELECT * FROM subscriptions WHERE email=? AND kind=? AND item=? AND pack=?',address,kind,item,pack)
    if old['state']=='pending' and old['cents']==cents and old['created']>now()-300 and one(db,
        "SELECT 1 FROM tokens WHERE ref=? AND purpose='subscribe' AND expires>?",old['id'],now()):return
    if old['state'] not in ('active','paused'):
        db.execute("UPDATE subscriptions SET state='pending',last_event='', cents=?,created=? WHERE id=?",(cents,now(),old['id']))
        db.execute('DELETE FROM tokens WHERE purpose=? AND ref=?',('subscribe',old['id']))
        confirmation(db,address,'subscribe',old['id'])
def cents(v):
    check(re.fullmatch(r'[0-9]{1,8}(?:\.[0-9]{1,2})?',v) and Decimal(v)>0,'Enter a positive USD price with at most two decimals.')
    return int(Decimal(v)*100)
def iso(v):
    check(date.fromisoformat(v)<=today(),'A check date cannot be in the future.')
    return date.fromisoformat(v).isoformat()
def url(v):
    check(urlsplit(v).scheme=='https' and urlsplit(v).hostname and not urlsplit(v).username and not re.search(r'\s',v),'Use a full HTTPS source link.')
    return v
def unit(total,pack):
    q=Decimal(pack.split()[0])
    return int((Decimal(total)/q).quantize(Decimal(1),rounding=ROUND_HALF_UP))
def validate_import(raw,shop,scents):
    expected='sku,scent,pack,price_usd,checked,url,status'
    rows=csv.DictReader(io.StringIO(raw.strip()))
    check(rows.fieldnames==expected.split(','),'Use exactly these CSV headers — '+expected)
    out=[];keys=set();errors=[]
    for n,r in enumerate(rows,2):
        check(n<=501,'Import at most 500 rows at a time.')
        try:
            check(None not in r and all(r.values()),'Incomplete row')
            check(r['scent'] in scents,'Unknown scent path')
            check(re.fullmatch(r'[\w .-]{1,80}',r['sku']),'Invalid SKU')
            check(re.fullmatch(r'[1-9][0-9]{0,5}(?:\.\d{1,3})? (fl oz|oz)',r['pack']),'Pack must include oz or fl oz')
            check(r['status'] in ('available','unavailable'),'Invalid stock status')
            r['sku']=r['sku'].strip()
            check(r['sku'],'Empty SKU')
            amount,measure=r['pack'].split(' ',1)
            r['pack']=format(Decimal(amount).normalize(),'f')+' '+measure
            key=(r['scent'],r['pack'],r['sku'])
            check(key not in keys,'Duplicate SKU and pack')
            keys.add(key)
            out.append([r['scent'],shop,r['pack'],cents(r['price_usd']),iso(r['checked']),r['sku'],url(r['url']),r['status']])
        except ValueError as exc:errors.append(f'Row {n} — {exc}')
    check(not errors,' / '.join(errors[:12]));check(out,'Add at least one row.')
    return out
def revision(db,user,kind,subject,payload):
    raw=json.dumps(payload,ensure_ascii=False)
    prior=one(db,"SELECT id FROM revisions WHERE kind=? AND subject=? AND payload=? AND state IN ('pending','published','scheduled')",kind,subject,raw)
    if prior:return prior[0]
    if user is None and kind=='import':
        # A scheduled inbox rescan cannot undo a reviewer decision.
        old=one(db,"SELECT id FROM revisions WHERE kind='import' AND subject=? AND payload=? ORDER BY id DESC",subject,raw)
        if old:return old[0]
    rid=db.execute("INSERT INTO revisions(kind,subject,payload,state,owner,created) VALUES(?,?,?,'pending',?,?)",(kind,subject,raw,user,now())).lastrowid
    log(db,user,'proposed',str(rid))
    return rid
def review(db,rid,actor,decision,reason):
    r=one(db,'SELECT * FROM revisions WHERE id=?',rid)
    check(r and decision in ('published','rejected','withdrawn') and (r['state']=='pending' and decision!='withdrawn' or r['state'] in ('published','scheduled') and decision=='withdrawn'),'Review state changed.')
    if decision=='published':
        check(r['owner']!=actor,'A different reviewer must approve this change.')
        if r['kind']=='article':
            if one(db,'SELECT 1 FROM editorial_work WHERE revision=?',rid):
                from editorial_desk import signed
                check(signed(db,r),'A technical check is missing or expired.')
            release=json.loads(r['payload']).get('release','')
            if release>str(today()):
                db.execute('INSERT INTO publication VALUES(?,?)',(rid,release))
                decision='scheduled'
        if r['kind']=='import':
            db.executemany('INSERT INTO offers VALUES(?,?,?,?,?,?,?,?,?)',[(rid,*x) for x in json.loads(r['payload'])])
    db.execute('UPDATE revisions SET state=?,reviewer=?,reason=?,published=? WHERE id=?',(decision,actor,reason,now(),rid))
    log(db,actor,decision,str(rid))
    if decision=='published':announce(db,r,rid)
def announce(db,r,rid):
        topic=r['subject'] if r['kind']=='article' else '/data' if r['kind']in ('profile','taxonomy')else ''
        if topic:
            for s in allrows(db,"SELECT * FROM subscriptions WHERE kind='updates' AND state='active' AND item=?",topic):
                notify(db,s,'Directory update','A reviewed update is available at '+origin()+topic,'update-'+s['id']+'-'+str(rid))
def current(db,cat):
    shops={r['slug']:json.loads(r['document']) for r in cat.execute("SELECT * FROM suppliers WHERE status='active'")}
    inactive={r['slug'] for r in cat.execute("SELECT slug FROM suppliers WHERE status!='active'")}
    changes={}
    for r in db.execute("SELECT * FROM revisions WHERE state='published' ORDER BY published,id"):
        if r['kind']=='profile':
            key=r['subject']
            payload=json.loads(r['payload'])
            # An old partial edit must not revive a delisted supplier or an undone creation.
            if key in inactive or (key not in shops and payload.get('slug')!=key):continue
            if key in shops and shops[key].get('status')=='suspended' and payload.get('status')=='active':continue
            shops.setdefault(key,{}).update(payload)
        else:changes[r['kind'],r['subject']]=json.loads(r['payload'])
    shops={k:v for k,v in shops.items() if v.get('status')=='active'}
    from supplier_terms import minimum
    for slug,shop in shops.items():
        shop.update(minimum(shop.get('min_order_qty')))
        if slug in SOURCE_CHECKS:
            shop['source_check']=SOURCE_CHECKS[slug]
    records=observations(db,cat,shops)
    by_variant={}
    for row in records:
        key=row['scent'],row['supplier'],row['pack'],row['sku']
        by_variant[key]=row
    # Legacy rows without an SKU cannot identify a current merchant variant.
    # Keep them in the history endpoint once a reviewed replacement exists.
    matched={k[:3] for k in by_variant if k[3]}
    prices=[v for k,v in by_variant.items() if k[3] or k[:3] not in matched]
    prices.sort(key=lambda x: (x['status']!='available',x['status']=='unavailable',
                x['unit_cents'],x['price_cents'],x['name'],x['sku']))
    from supplier_terms import sourcing_summary
    grouped={}
    for record in prices:grouped.setdefault(record['supplier'],[]).append(record)
    for key,shop in shops.items():
        packs=grouped.get(key,[])
        shop['buyer_summary']=sourcing_summary(shop,packs)
        shop['buyer_summary_ar']=sourcing_summary(shop,packs,True)
    return shops,prices,changes


def observations(db,cat,shops):
    """Only visible suppliers and published revisions may reach public consumers."""
    records=[]
    for row in cat.execute('SELECT * FROM prices'):
        x=dict(row)
        x.update(sku='',status='historical',url='',revision=0)
        records.append(x)
    cutoff=str(today()-timedelta(days=7))
    for row in db.execute("SELECT o.* FROM offers o JOIN revisions r ON r.id=o.revision WHERE r.state='published'"):
        status=row['status']
        if status=='available' and row['date']<cutoff:
            status='stale'
        records.append(dict(scent=row['scent'],supplier=row['supplier'],pack=row['pack'],
            price_cents=row['cents'],checked=row['date'],flashpoint='',ifra_candle='',
            phthalate_free='',sku=row['sku'],url=row['url'],status=status,revision=row['revision']))
    visible=[]
    for x in records:
        if x['supplier'] not in shops:continue
        if not accepts_quotes(shops[x['supplier']]) and x['status']=='available':
            x['status']='stale'
        qty,measure=x['pack'].split(' ',1)
        x.update(name=shops[x['supplier']]['name'],currency='USD',quantity=float(qty),
            unit=measure,measurement='volume' if measure=='fl oz' else 'mass',
            unit_cents=unit(x['price_cents'],x['pack']),approx=False,
            source_url=x['url'] or 'https://fragranceoils.com'+x['scent'],
            availability=x['status'] if x['status'] in ('available','unavailable') else 'unknown',
            current=x['status']=='available')
        if not x['revision']:
            # No SKU-level documentation is attached to the imported observations.
            x.update(flashpoint='',ifra_candle='',phthalate_free='')
        visible.append(x)
    return sorted(visible,key=lambda x:(x['checked'],x['revision'],x['supplier'],x['scent'],x['pack'],x['sku']))


def ships_to(shop,query):
    return not query or destination(query) in {destination(x) for x in shop['ships_to']}


def alerts(db,prices):
    for s in db.execute("SELECT * FROM subscriptions WHERE state='active' AND kind='alert'").fetchall():
        group=[p for p in prices if p['scent']==s['item'] and p['pack']==s['pack'] and p['status']=='available']
        if not group:
            if s['last_event']:db.execute("UPDATE subscriptions SET last_event='' WHERE id=?",(s['id'],))
            continue
        low=min(group,key=lambda x:x['price_cents']);below=low['price_cents']<=s['cents']
        flag='below' if below else 'above'
        if below and s['last_event']!='below':
            notify(db,s,'Your price threshold was met',f"{low['name']} · {low['pack']} · USD {low['price_cents']/100:.2f}\n"+origin()+s['item'],f"price-{s['id']}-{low['revision']}")
        db.execute('UPDATE subscriptions SET last_event=? WHERE id=?',(flag,s['id']))
def event(db,kind,route):
    db.execute("INSERT INTO events VALUES(?,?,?,1) ON CONFLICT DO UPDATE SET count=count+1",(str(today()),kind,route))
def mail_id(m):
    return '<pft-'+digest(m['event'])+'@'+email(env('SENDER')).split('@')[1]+'>'

def receipt(db,message_id,outcome):
    """Reconcile an authenticated provider export, never an unauthenticated web request."""
    check(outcome in ('delivered','bounced','complaint'),'Unknown receipt type.')
    m=one(db,'SELECT o.* FROM outbox o JOIN mail_ids i ON i.outbox_id=o.id WHERE i.message_id=?',message_id)
    check(m and m['state'] in ('sent','uncertain','delivered','bounced','complaint'),'No matching submission.')
    if m['state']==outcome:return
    check(m['state'] not in ('bounced','complaint'),'A permanent rejection cannot be reversed by a receipt.')
    db.execute("UPDATE outbox SET state=?,body='' WHERE id=?",(outcome,m['id']))
    log(db,None,'mail '+outcome,str(m['id']))
    if outcome in ('bounced','complaint'):
        db.execute("INSERT OR REPLACE INTO suppressed VALUES(?,?,?)",(digest(m['recipient']),outcome,now()))
        db.execute("UPDATE outbox SET state='suppressed',body='' WHERE recipient=? AND state IN ('held','queued','failed')",(m['recipient'],))
        db.execute("UPDATE subscriptions SET state='stopped' WHERE email=?",(m['recipient'],))

def expire_mail(db):
    db.execute("""UPDATE outbox SET state='expired',body='' WHERE state IN ('queued','failed','held')
        AND created<=? AND (state='held' OR subject='Confirm your Pure Fragrance Trade request')""",(now()-3600,))
    db.execute("UPDATE outbox SET state='uncertain' WHERE state='sending' AND next_attempt<?",(now()-7200,))

def flush(db):
    with db:expire_mail(db)
    if not configured():return
    for _ in range(25):
        with db:
            db.execute('BEGIN IMMEDIATE')
            m=one(db,"SELECT * FROM outbox WHERE state='queued' AND next_attempt<=? ORDER BY id LIMIT 1",now())
            if not m:return
            if (m['event'] or '').startswith('duty-'):
                from duty import on_call
                if m['recipient']!=on_call(db) or not m['event'].startswith('duty-'+str(today())+'-'):
                    db.execute("UPDATE outbox SET state='expired',body='' WHERE id=?",(m['id'],))
                    continue
            if one(db,'SELECT 1 FROM suppressed WHERE address_hash=?',digest(m['recipient'])):
                db.execute("UPDATE outbox SET state='suppressed',body='' WHERE id=?",(m['id'],))
                continue
            db.execute("UPDATE outbox SET state='sending',next_attempt=? WHERE id=?",(now(),m['id']))
            db.execute('INSERT OR IGNORE INTO mail_ids VALUES(?,?)',(m['id'],mail_id(m)))
            mid=one(db,'SELECT message_id FROM mail_ids WHERE outbox_id=?',m['id'])[0]
        status='failed'
        handing_off=False
        try:
            msg=EmailMessage()
            msg['From']=email(env('SENDER'))
            msg['To']=m['recipient']
            msg['Message-ID']=mid
            msg['Subject']=m['subject']
            msg.set_content(m['body'])
            with smtplib.SMTP(env('SMTP_HOST'),int(env('SMTP_PORT','587')),timeout=15) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                if env('SMTP_USER'):smtp.login(env('SMTP_USER'),env('SMTP_PASSWORD'))
                handing_off=True
                refused=smtp.send_message(msg)
                status='failed' if refused else 'sent'
        except smtplib.SMTPRecipientsRefused as exc:
            codes=[v[0] for v in exc.recipients.values()]
            if codes and all(400<=code<500 for code in codes) and m['attempts']<3:status='queued'
        except smtplib.SMTPResponseException as exc:
            if status!='sent' and 400<=exc.smtp_code<500 and m['attempts']<3:status='queued'
        except (OSError,smtplib.SMTPException):
            if status!='sent':
                status='uncertain' if handing_off else 'failed' if m['attempts']>=3 else 'queued'
        except (ValueError,UnicodeError):
            status='failed'
        with db:
            db.execute("""UPDATE outbox SET state=?, attempts=attempts+1,next_attempt=?,
                       body=CASE WHEN ?='sent' THEN '' ELSE body END WHERE id=?""",
                       (status,now()+300*(2**min(m['attempts'],3)),status,m['id']))

def tick(catfile):
    with closing(connect(catfile)) as db,closing(sqlite3.connect(Path(catfile).absolute().as_uri()+'?mode=ro',uri=True)) as cat:
        cat.row_factory=sqlite3.Row
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('DELETE FROM tokens WHERE expires<=?',(now(),))
            db.execute("UPDATE match_proposals SET state='expired' WHERE state='pending' AND expires<=?",(now(),))
            db.execute("UPDATE outbox SET state='expired',body='' WHERE subject='Review a proposed supplier' AND state IN ('queued','failed','held') AND created<=?",(now()-86400,))
            db.execute('DELETE FROM sessions WHERE expires<=?',(now(),))
            db.execute('DELETE FROM limits WHERE window<?',(now()//600-2,))
            for row in allrows(db,"SELECT * FROM publication JOIN revisions ON id=revision WHERE release_on<=? AND state='scheduled' ORDER BY release_on,id",str(today())):
                article=json.loads(row['payload'])
                if article['release']>str(today()):continue
                from editorial_desk import signed
                invalid=one(db,'SELECT 1 FROM editorial_work WHERE revision=?',row['id']) and (
                    not signed(db,row) or not one(db,"SELECT 1 FROM users WHERE active AND verified AND role IN ('reviewer','admin') AND id=?",row['reviewer']))
                if invalid or article['due']<str(today()) or one(db,'''SELECT 1 FROM revisions WHERE kind='article'
                        AND subject=? AND state='published' AND id>?''',row['subject'],row['id']):
                    db.execute("UPDATE revisions SET state='withdrawn',reason=? WHERE id=?",
                               ('Review access changed before release' if invalid else 'Scheduled review expired or was superseded before release',row['id']))
                    log(db,row['reviewer'],'skipped scheduled publication',str(row['id']))
                    continue
                db.execute("UPDATE revisions SET state='published',published=? WHERE id=?",(now(),row['id']))
                log(db,row['reviewer'],'scheduled publication',str(row['id']))
                announce(db,row,row['id'])
            shops,prices,_=current(db,cat)
            alerts(db,prices)
            from reconciliation import weekly_reviews
            due=sum(row['state']=='due' for row in weekly_reviews(cat,shops,prices))
            db.execute("INSERT OR REPLACE INTO jobs VALUES('weekly pack review',?,?)",(f'{due} due for review',now()))
            seen=set()
            incoming=Path(catfile).parent/'inbox'
            if incoming.is_dir():
                for file in incoming.glob('*.csv'):
                    shop=file.stem
                    if file.is_symlink() or not re.fullmatch('[a-z0-9-]+',shop) or not accepts_quotes(shops.get(shop)):continue
                    seen.add(shop)
                    try:
                        check(file.stat().st_size<140000)
                        payload=validate_import(file.read_text(),shop,{r[0]for r in cat.execute('SELECT path FROM scents')})
                        ref=revision(db,None,'import',shop,payload)
                        status=one(db,'SELECT state FROM revisions WHERE id=?',ref)[0]
                        oldest=min(row[4] for row in payload)
                        detail=f'#{ref} · {status} · oldest observation {oldest}'
                        if oldest<str(today()-timedelta(days=7)):detail+=' · stale data'
                        if file.stat().st_mtime<now()-86400:detail+=' · overdue'
                    except (OSError,ValueError,csv.Error):detail='Invalid feed · current offers retained'
                    db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?)",('Feed '+shop,detail,now()))
            expected={r[0][5:] for r in db.execute("SELECT job FROM jobs WHERE job LIKE 'Feed %'")}
            expected.update(filter(None, (x.strip() for x in env('EXPECTED_FEEDS').split(','))))
            for shop in expected-seen:
                detail='Missing feed · previous observations retained' if accepts_quotes(shops.get(shop)) else 'Review listing or feed configuration'
                db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?)",('Feed '+shop,detail,now()))
            db.execute("INSERT OR REPLACE INTO jobs VALUES('price checks',?,?)",(str(sum(x['status']=='available'for x in prices))+' current offers',now()))
            from duty import check_queues
            check_queues(db,due)
        flush(db)

def filtered_shops(shops,filters):
    filters={k:v.strip() for k,v in filters.items() if v}
    from supplier_terms import matches
    cutoff=filters.get('since','')
    if cutoff:cutoff=date.fromisoformat(cutoff).isoformat()
    proof=filters.get('proof','')
    check(proof in ('','Dated','Undated','Documents','Shipping listed','Source linked','Enquiries paused'),'Choose a valid record filter.')
    for key,s in sorted(shops.items(),key=lambda pair:pair[1]['name'].casefold()):
        if filters.get('country') and destination(s['country'])!=destination(filters['country']):continue
        if filters.get('family') and filters['family'].casefold() not in [f.casefold() for f in s['scents']]:continue
        if not ships_to(s,filters.get('ships','')):continue
        if filters.get('moq') and not matches(s,filters['moq']):continue
        text={'name':s['name']+' '+(s.get('legal_name') or '')+' '+(s.get('aliases') or ''),'use':s.get('applications')}
        if any(filters.get(field,'').casefold() not in (value or '').casefold() for field,value in text.items()):continue
        if (s.get('verified_at') or '')<cutoff:continue
        if proof and not {'Source linked':s.get('source_check'),'Enquiries paused':not accepts_quotes(s),
                           'Dated':s.get('verified_at'),'Undated':not s.get('verified_at'),
                           'Documents':s['certifications'],'Shipping listed':s['ships_to']}[proof]:continue
        yield key,s
