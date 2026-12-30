"""HTTP entry point and shared components for Pure Fragrance Trade."""
from trade import *
import traceback, mimetypes, discovery, editorial_review
from http.cookies import SimpleCookie
from http import HTTPStatus
from html import escape
from urllib.parse import parse_qs,quote
from contextlib import ExitStack

BRAND='Pure Fragrance Trade'
def load(k):return json.loads((ROOT/'data'/(k+'.json')).read_text())
EDIT=load('editorial')
SCREENS=load('screens')
CORE={'/faq':'Fragrance oil buying FAQ','/research':'Fragrance oil sourcing research','/':'Fragrance oil prices and suppliers','/suppliers':'Fragrance oil suppliers','/suppliers-in':'Suppliers by country','/scents':'Scent families','/guides':'Sourcing guides','/recipes':'Fragrance recipes','/fragrance-oil-calculator':'Fragrance calculator','/shop':'Perfume & gifts','/data':'Open data','/about':'About Pure Fragrance Trade','/terms':'Terms of use','/contact':'Contact the directory','/pricing':'Supplier plans','/suppliers/claim':'List or claim your business','/oils':'Compare oil prices','/drafts':'Device drafts','/audit.html':'Directory audit'}
PATHS={x['path'] for x in load('pages')}|set(CORE)|set(SCREENS)
PATHS.update(('/ar/request-quote','/ar/research','/ar/faq'))
PATHS.update({'/ar'+p for p in PATHS if p in ('/scents','/suppliers-in') or
              p.startswith(('/oils/','/scents/','/suppliers-in/','/suppliers/')) and
              p not in ('/suppliers/claim','/suppliers-in/united-arab-emirates')})
HOLD=set(editorial_review.QUESTIONS)
ASSETS={'/'+p.name:p for p in (ROOT/'web/assets').iterdir() if p.name in ('app.css','app.js','mark.png','studio.webp','studio-480.webp','studio-768.webp')}
ASSETS.update({'/data/'+p.name:p for p in (ROOT/'data').glob('fragrance-oil-*')})
def e(x):return escape(str(x),quote=True)
def a(url,label,cls=''):return f'<a class="{cls}" href="{e(url)}">{e(label)}</a>'
def action(url,label):return a(url,label,'button')
def slug(s):return s.lower().replace(' ','-')
def tag(t):return '<span class="tag">'+e(t)+'</span>'
def sub(t):return '<p class="muted">'+e(t)+'</p>'
def h(t):return '<h2>'+e(t)+'</h2>'
def grid(cards):return '<div class="grid">'+(''.join(cards) or '<p>No matches yet. Try fewer filters or request a quote.</p>')+'</div>'
def card(url,title,note='',kicker=''):
    return f'<a class="card" href="{e(url)}"><small>{e(kicker)}</small><strong>{e(title)}</strong><span>{e(note)}</span></a>'
def table(headers,rows):
    return '<div class="scroll" role="region" tabindex="0" aria-label="'+e(headers.replace('|',', '))+'"><table><thead><tr>'+''.join('<th scope="col">'+e(t)+'</th>' for t in headers.split('|'))+'</tr></thead><tbody>'+(''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in r)+'</tr>'for r in rows) or '<tr><td colspan="12">No records in this view.</td></tr>')+'</tbody></table></div>'
def inp(k,l,typ='text',v='',req=True,attrs=''):
    return f'<label>{e(l)}<input name="{k}" type="{typ}" value="{e(v)}" {"required" if req else ""} {attrs}></label>'
def area(k,l,v='',req=True):
    return f'<label>{e(l)}<textarea rows="4" name="{k}" maxlength="12000" {"required" if req else ""}>{e(v)}</textarea></label>'
def select(k,l,choices,v=''):
    pairs=choices.items() if isinstance(choices,dict) else [(j,j) for j in choices]
    return f'<label>{e(l)}<select name="{k}">'+''.join(f'<option value="{e(x)}" {"selected" if str(x)==str(v) else ""}>{e(t)}</option>' for x,t in pairs)+'</select></label>'
def hid(k,v):return f'<input type="hidden" name="{k}" value="{e(v)}">'
def agree(s):return '<label class="check"><input type="checkbox" required name="consent" value="yes">'+e(s)+'</label>'
def stamp(n):return datetime.fromtimestamp(n,timezone.utc).strftime('%d %b %Y') if n else 'Undated'
def parse(q):return {k:v[-1].strip() for k,v in parse_qs(q,max_num_fields=60).items()}
def cash(n):return f'${n/100:,.2f}'
def safe_path(v,titles=None):
    return v if (urlsplit(v).path in PATHS or urlsplit(v).path in (titles or {})) and v.startswith('/') and not v.startswith('//') and not re.search(r'[\\\r\n]',v) else '/'
def indexable(path):
    return path in PATHS and discovery.allowed(path,SCREENS,HOLD)


def sitemap(routes):
    records=''.join('<url><loc>'+e(origin()+u)+'</loc></url>' for u in sorted(routes))
    return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+records+'</urlset>'


def profile_name(s):return s['name']+' · '+s['country']
class Redirect(Exception):pass
class Status(Exception):pass
class RequestView:
    def __init__(self,info,db,cat):
        self.env=info;self.db=db;self.cat=cat;self.path=info.get('PATH_INFO','/').rstrip('/')or'/'
        self.q=parse(info.get('QUERY_STRING',''));self.method=info['REQUEST_METHOD'];self.headers=[];self.code=200
        cookies=SimpleCookie(info.get('HTTP_COOKIE',''))
        self.cookies={k:c.value for k,c in cookies.items()}
        self.sid=self.cookies.get('pft_session','')
        self.user=one(db,'SELECT u.* FROM users u JOIN sessions s ON u.id=s.user WHERE s.digest=? AND s.expires>? AND active=1',digest(self.sid),now())
        self.uid=self.user['id']if self.user else None
        self.admin=bool(self.user and self.user['role']=='admin')
        self.shop=self.user['shop'] if self.user and self.user['verified'] else ''
        self.csrf=self.cookies.get('pft_csrf')or token()
        if 'pft_csrf'not in self.cookies:self.cookie('pft_csrf',self.csrf)
        self.title=CORE.get(self.path,SCREENS.get(self.path,['Pure Fragrance Trade'])[0])
        self.desc='';self.ar=self.path=='/ar' or self.path.startswith('/ar/');self.schema='WebPage'
    def cookie(self,key,v,age=86400):
        self.headers.append(('Set-Cookie',f'{key}={v}; Path=/; Max-Age={age}; HttpOnly; SameSite=Lax'+('; Secure' if origin().startswith('https://') else '')))
    def redirect(self,path):
        self.headers.append(('Location',path));raise Redirect()
    def form(self,op,controls='',button='Save',cls='panel',**extra):
        return '<form method="post" action="'+e(self.path)+'" class="'+cls+'">'+hid('op',op)+hid('csrf',self.csrf)+hid('nonce',token())+''.join(hid(k,v)for k,v in extra.items())+controls+'<button>'+e(button)+'</button></form>'
    def need(self,yes=True):
        if not self.uid:self.redirect('/sign-in?next='+quote(self.path))
        if not yes:raise Status(403,'This workspace requires a different role.')
    def address(self):return inp('email','Email','email',self.user['email']if self.user else '')
    def save(self,item):
        return self.form('save','','Remove from saved' if self.uid and one(self.db,'SELECT item FROM saved WHERE user=? AND item=?',self.uid,item)else 'Save to shortlist','inline',item=item) if self.uid else a('/sign-in?next='+quote(self.path),'Sign in to save','button outline')
    def newsletter(self,kind,item):
        label='Join the interest list' if kind=='waitlist' else 'Subscribe to data updates'
        return h(label)+self.form('subscribe',self.address()+agree('I want email about this topic and can unsubscribe at any time.')+sub('Confirm by email before activation.' if configured()else 'Email delivery is offline. Requests stay pending.'),label,kind=kind,item=item)
    def catalog(self):
        self.shops,self.prices,self.changes=current(self.db,self.cat)
        self.scents={x['path']:dict(x)for x in self.cat.execute('SELECT * FROM scents ORDER BY name')}
        for k,x in self.scents.items():
            revision=self.changes.get(('taxonomy',k),{})
            if revision.get('due','')>=str(today()):x['description']=revision['text']
        self.countries=sorted(set(i['country']for i in self.shops.values()))
        self.families=sorted({x for i in self.shops.values() for x in i['scents']} | {i['family'] for i in self.scents.values()})
        self.titles={**CORE,**{k:v[0]for k,v in SCREENS.items()},**{k:v['title']for k,v in EDIT.items()if k!='calculator'},
            **{'/suppliers/'+k:v['name']for k,v in self.shops.items()},**{k:v['name']+' fragrance oil'for k,v in self.scents.items()},
            **{'/scents/'+slug(x):x+' fragrance oils'for x in self.families},**{'/suppliers-in/'+slug(x):'Suppliers in '+x for x in self.countries}}
        from market import routes
        self.translations=routes(self)
        self.title=self.titles.get(self.path,self.title)
        self.published={k for k in self.titles if discovery.allowed(k,SCREENS,HOLD)}
        for slug_key,shop in self.shops.items():
            if not accepts_quotes(shop):self.published.discard('/suppliers/'+slug_key)
        self.articles={}
        for (kind,k),item in self.changes.items():
            if kind=='release' and k in editorial_review.TARGETS:
                if editorial_review.active(item):self.published.add(k)
                else:self.published.discard(k)
            if kind=='article' and k in EDIT:
                valid=(item.get('byline') and item.get('evidence') and item.get('release')
                       and item['release']<=str(today())<=item.get('due',''))
                if valid:self.articles[k]=item
                if k.startswith('/guides/'):
                    if valid:self.published.add(k)
                    else:self.published.discard(k)
        self.listing={
            '/scents':['/scents/'+slug(x) for x in self.families],
            '/suppliers-in':['/suppliers-in/'+slug(x) for x in self.countries],
            '/oils':list(self.scents)
        }.get(self.path,[])
    def matches(self,query):
        words=query.casefold().split()
        for path,title in self.titles.items():
            if path not in self.published and path not in self.scents and path not in EDIT:continue
            terms=[title,path.replace('-',' '),path]
            if path=='/faq':
                from research import QUESTIONS
                terms.extend(q+' '+answer for _,q,answer,_ in QUESTIONS)
            if path.startswith('/guides/'):
                from catalogue import GUIDES
                from guide_evidence import evidence
                brief=evidence(path)
                terms.extend([EDIT[path]['summary'],*GUIDES[path],brief['question'],brief['answer']])
                if path in self.articles:terms.append(self.articles[path]['text'])
            if path in self.scents:terms.append(self.scents[path]['family'])
            if path.startswith('/suppliers/'):
                shop=self.shops.get(path.split('/')[-1])
                if not accepts_quotes(shop):continue
                terms.extend([shop.get('legal_name') or '',shop.get('aliases') or '',shop['country'],shop['city'] or '',*shop['scents']])
            haystack=' '.join(terms).casefold()
            if all(word in haystack for word in words):yield path
    def links(self,group):
        return '<div class="tabs">'+''.join(a(k,v[0],'active' if k==self.path else '') for k,v in SCREENS.items() if v[1]==group and '{' not in k)+'</div>'
    def layout(self,body):
        from market import switch,LABELS
        path=self.path;home=path=='/';ar=self.ar
        logo='<a class="brand" href="/"><img src="/mark.png" width="45" height="45" alt=""><span>Pure Fragrance <i>Trade</i></span></a>'
        nav={'/oils':'Compare prices','/suppliers':'Suppliers','/scents':'Scents','/guides':'Guides','/recipes':'Recipes','/fragrance-oil-calculator':'Calculator'}
        links=''.join(a(k,l,'active' if path==k or path.startswith(k+'/') else '') for k,l in nav.items())
        top='<header><div class="wrap top">'+logo+'<nav id="nav">'+links+a('/suppliers-in','Countries','mobile')+a('/shop','Perfume & gifts','mobile')+'</nav><div class="tools">'+switch(self)+'<button id="theme" aria-label="Switch light and dark theme">◐</button>'+a('/account' if self.user else '/sign-in','Account' if self.user else 'Sign in','button outline')+'<button id="menu" aria-controls="nav" aria-expanded="false" aria-label="Toggle menu">☰</button></div></div></header>'
        top=top.replace('</nav>',a('/request-quote','Request a quote','quote')+'</nav>')
        foot={'Explore':['/oils','/compare','/suppliers','/suppliers-in','/scents','/search'],'Resources':['/research','/faq','/guides','/recipes','/shop','/fragrance-oil-calculator','/data','/data/changelog','/help'],'Directory':['/about','/contact','/request-quote','/pricing','/suppliers/claim','/report-correction','/drafts'],'Standards':['/methodology','/verification','/editorial-policy','/disclosures','/privacy','/cookies','/terms','/accessibility']}
        bottom='<footer><div class="wrap"><div class="foot">'+''.join('<div><strong>'+k+'</strong>'+''.join(a(x,self.titles.get(x,CORE.get(x,x)))for x in items)+'</div>' for k,items in foot.items())+'</div><div class="credits">'+logo+'<span>Supplier and usage data adapted from '+a('https://fragranceoils.com/data','FragranceOils.com')+' · '+a('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')+'</span></div></div></footer>'
        desc=discovery.description(self)
        meta=discovery.metadata(self,BRAND)
        crumbs=''
        if not home:
            parent='/'+path.split('/')[1];extra=' / '+a(parent,self.titles[parent])if parent!=path and parent in self.titles else ''
            crumbs='<div class="crumb">'+a('/','Home')+extra+' / '+e(self.title)+'</div><h1>'+e(self.title)+'</h1>'
        if self.q.get('ok')=='1':crumbs+='<p class="notice" role="status">Changes saved.</p>'
        head=f'<!doctype html><html lang="{"ar" if ar else "en"}"><head><meta charset="utf-8"><meta name="csrf" content="{e(self.csrf)}"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(discovery.document_title(self.title,BRAND))}</title><meta property="og:title" content="{e(self.title)}"><meta name="description" content="{e(desc)}">{meta}<link rel="icon" href="/mark.png"><link rel="stylesheet" href="/app.css"><script defer src="/app.js"></script></head>'
        metrics='yes' if self.cookies.get('pft_metrics')=='yes' else 'no'
        if ar:
            head=head.replace('<html lang="ar">','<html lang="ar" dir="rtl">')
            logo=logo.replace('href="/"','href="/ar" dir="ltr"')
            top='<header><div class="wrap top">'+logo+'<nav id="nav">'+''.join(a(k,l) for k,l in LABELS.items())+'</nav><div class="tools">'+switch(self)+'<button id="theme" aria-label="تغيير مظهر الموقع">◐</button><button id="menu" aria-controls="nav" aria-expanded="false" aria-label="القائمة">☰</button></div></div></header>'
            top=top.replace('</nav>',a('/ar/request-quote','طلب عرض سعر','quote')+'</nav>')
            crumbs=('<div class="crumb">'+a('/ar','الرئيسية')+'</div>' if path!='/ar' else '')+'<h1>'+e(self.title)+'</h1>'
            if path=='/ar':crumbs=''
            bottom='<footer><div class="wrap"><div class="tabs">'+''.join(a(k,l) for k,l in LABELS.items())+'</div>'+a('/privacy','الخصوصية بالإنجليزية')+' · '+a('/contact','تواصل معنا بالإنجليزية')+sub('بيانات المورّدين مقتبسة بتصرّف من المصدر التالي')+a('https://fragranceoils.com/data','FragranceOils.com')+' · '+a('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')+'</div></footer>'
            return head+'<body data-metrics="'+metrics+'"><a class="skip" href="#main">انتقل إلى المحتوى</a>'+top+'<main class="wrap" id="main" dir="rtl">'+crumbs+body+'</main>'+bottom+'</body></html>'
        return head+'<body data-metrics="'+metrics+'"><a class="skip" href="#main">Skip to content</a>'+top+'<main class="wrap" id="main"'+(' dir="rtl"' if ar else '')+'>'+crumbs+body+'</main>'+bottom+'</body></html>'
    def read(self):
        from catalogue import public_page
        from workspace import workspace
        p=self.path
        if p=='/audit.html':
            self.need(self.admin)
            return 'text/html',one(self.cat,'SELECT html FROM pages WHERE path=?',p)[0]
        if p.startswith(('/account','/admin','/supplier/')) or p=='/supplier':
            body=workspace(self)
        else:body=public_page(self)
        if body is None:raise Status(404,'The page was not found. Search the directory or return home.')
        if p in self.articles:
            update=self.articles[p]
            self.desc=update.get('description') or self.desc
            from editorial_desk import notice
            body=notice(update)+body
        decision=self.changes.get(('release',p),{})
        if editorial_review.active(decision):
            body+=sub('Review recorded '+decision['recorded']+' · Next review '+decision['due'])+a(decision['evidence'],'Review source')
        if p=='/suppliers' and not self.q and env('SPONSORS')=='approved':
            from commerce import paid,mode
            for (t,k),x in self.changes.items():
                if (t=='sponsor' and accepts_quotes(self.shops.get(k)) and x['start']<=str(today())<=x['end']
                        and (not x.get('paid') or (paid(self.db,k) and (not live() or mode()=='live')))):
                    body=card('/suppliers/'+k,x['title'],self.shops[k]['name'],'Sponsored')+body
                    if self.method=='GET' and self.cookies.get('pft_metrics')=='yes':
                        event(self.db,'sponsored view','/suppliers/'+k)
        return 'text/html',self.layout(body)
    def handle(self):
        p=self.path;method=self.method;q=self.q
        if method not in ('GET','HEAD','POST'):raise Status(405,'Unsupported method.')
        if method=='POST':
            if p not in PATHS and not p.startswith(('/account/quotes/','/supplier/leads/','/suppliers/','/suppliers-in/','/scents/','/oils/')) and p not in ('/events','/billing/webhook','/ar/oils'):
                raise Status(404,'Unknown form endpoint.')
            if p=='/drafts':raise Status(405,'Device drafts stay in your browser.')
            ln=int(self.env.get('CONTENT_LENGTH')or 0)
            check(0<ln<=150000,'Invalid request length.')
            raw=self.env['wsgi.input'].read(ln)
            if p=='/billing/webhook':
                from commerce import webhook
                webhook(self,raw);return 'application/json','{"ok":true}'
            check(self.env.get('CONTENT_TYPE','').split(';')[0]=='application/x-www-form-urlencoded')
            f=parse(raw.decode())
            check(hmac.compare_digest(f.get('csrf','').encode(),self.csrf.encode()),'Reload the page and submit again.')
            throttle(self.db,self.env.get('REMOTE_ADDR','local')+f.get('op',''),10 if f.get('op') in ('login','register','recover')else 90)
            self.db.execute('BEGIN IMMEDIATE')
            self.catalog()
            if p not in self.titles and p.startswith(('/suppliers/','/suppliers-in/','/scents/','/oils/')):
                raise Status(404,'Unknown record.')
            from workspace import submit
            response=submit(self,f)
            if p=='/events':return 'text/plain',''
            return 'text/html',self.layout(response)
        if p=='/robots.txt':return 'text/plain',('User-agent: *\nAllow: /\nDisallow: /account\nDisallow: /admin\nDisallow: /supplier/\nDisallow: /drafts\nDisallow: /audit.html\nSitemap: '+origin()+'/sitemap.xml\n') if live()else 'User-agent: *\nDisallow: /\n'
        if p=='/sitemap.xml':
            if live():self.catalog()
            return 'application/xml',sitemap(self.published if live() else set())
        if p=='/healthz':return 'application/json',json.dumps(dict(status='ok',scents=one(self.cat,'SELECT count(*) FROM scents')[0],prices=one(self.cat,'SELECT count(*) FROM prices')[0],operations=one(self.db,'PRAGMA user_version')[0]))
        self.catalog()
        if p=='/admin/operations.csv':
            from workspace import staff
            from reporting import operations_csv
            self.need(staff(self,'reports'))
            return operations_csv(self)
        if p=='/admin/traffic.csv':
            from workspace import staff
            from reporting import export
            self.need(staff(self,'reports'))
            return export(self)
        if p=='/admin/weekly-review.csv':
            from workspace import staff
            from reconciliation import as_csv,weekly_reviews
            self.need(staff(self,'sources'))
            self.headers.append(('Content-Disposition','attachment; filename="weekly-review.csv"'))
            return 'text/csv',as_csv(weekly_reviews(self.cat,self.shops,self.prices))
        if p=='/admin/supplier-review.csv':
            from workspace import staff
            from reconciliation import as_csv
            from supplier_review import worksheet
            self.need(staff(self,'sources'))
            self.headers.append(('Content-Disposition','attachment; filename="supplier-review.csv"'))
            return 'text/csv',as_csv(worksheet(self.shops))
        if p=='/admin/pack-review.csv':
            from workspace import staff
            from reconciliation import as_csv,exceptions
            self.need(staff(self,'sources'))
            self.headers.append(('Content-Disposition','attachment; filename="pack-review.csv"'))
            return 'text/csv',as_csv(exceptions(self.cat,self.shops,self.prices))
        if p=='/supplier/metrics.csv':
            from commerce import activity
            return activity(self)
        if p=='/account/export.json':
            self.need()
            out=dict(email=self.user['email'],preferences=json.loads(self.user['preferences']))
            for name,sql in [('saved','SELECT item FROM saved WHERE user=?'),('requests','SELECT id,kind,subject,body,created,state FROM tickets WHERE user=?'),('replies','SELECT body,created FROM replies WHERE author=?')]:out[name]=[dict(x)for x in allrows(self.db,sql,self.uid)]
            if self.user['verified']:out['subscriptions']=[dict(x)for x in allrows(self.db,'SELECT kind,item,pack,cents,state FROM subscriptions WHERE email=?',self.user['email'])]
            self.headers.append(('Content-Disposition','attachment; filename="my-directory.json"'))
            return 'application/json',json.dumps(out)
        if p=='/api/template.csv':
            self.headers.append(('Content-Disposition','attachment; filename="offers.csv"'))
            return 'text/csv','sku,scent,pack,price_usd,checked,url,status\n'
        if p=='/api' or p.startswith('/api/'):
            if p=='/api/research':
                from research import coverage
                out=[coverage(self,c) for c in self.countries if not q.get('country') or destination(q['country'])==destination(c)]
            elif p=='/api/faq':
                from research import questions
                check(q.get('lang','en') in ('en','ar'))
                out=questions(self,q.get('q',''),q.get('lang')=='ar')
            elif p in ('/api/suppliers','/api/suppliers.csv'):
                out=[row for _,row in filtered_shops(self.shops,q)]
            elif p in ('/api/prices','/api/prices/history','/api/prices.csv'):
                if p=='/api/prices.csv' and live() and env('PRICE_EXPORTS')!='approved':
                    raise Status(403,'Public pack CSV requires distribution permission.')
                scent=q.get('scent','').casefold().removeprefix('/oils/')
                supplier=q.get('supplier','').casefold()
                if scent and '/oils/'+scent not in self.scents:
                    self.headers.append(('X-Filter-Result','unknown-scent'))
                if supplier and supplier not in self.shops:
                    self.headers.append(('X-Filter-Result','unknown-supplier'))
                history=p.endswith('/history')
                source=observations(self.db,self.cat,self.shops)[::-1] if history else self.prices
                for bound in ('from','to'):
                    if q.get(bound):q[bound]=date.fromisoformat(q[bound]).isoformat()
                check(q.get('from','')<=q.get('to','9999-12-31'))
                check(q.get('unit','') in ('','oz','fl oz'))
                check(q.get('status','') in ('','available','historical','stale','unavailable'))
                out=[x for x in source if (not scent or x['scent']=='/oils/'+scent)
                     and q.get('from','')<=x['checked']<=q.get('to','9999-12-31') and (not supplier or supplier==x['supplier'])
                     and all(not q.get(key) or q[key]==x[key] for key in ('unit','sku','pack','status'))]
                if history:
                    latest={(x['scent'],x['supplier'],x['sku'],x['pack'],x['revision'],x['checked']) for x in self.prices if x['current']}
                    for x in out:
                        x['current']=(x['scent'],x['supplier'],x['sku'],x['pack'],x['revision'],x['checked']) in latest
                    if q.get('status')=='available':
                        out=[x for x in out if x['current']]
            elif p=='/api':
                from datasets import manifest
                return 'application/json',json.dumps({
                    'name':BRAND,'version':1,'licensed_snapshots':manifest(),
                    'snapshot_format':'Skip leading # attribution lines in CSV. Empty means unknown. Lists are separated by semicolons.',
                    'result_version':'Use X-Result-Version as version on later supplier and price pages. Restart from page 1 after HTTP 409.',
                    'pagination':'page starts at 1. limit 1–500. See X-Total-Count.',
                    'endpoints':{'/api/research':'Coverage by country. named_destination counts all listings that specify the destination.',
                    '/api/faq':'Buyer questions with related paths. Filter by q and lang (en or ar).',
                    '/api/suppliers':'buyer_summary and buyer_summary_ar are generated from listing and pack evidence. Explicit single minimums are normalized as decimal strings in g or ml. Other wording stays in min_order_qty. country = listed location. ships = named destination. Filter JSON and CSV using name, family, use, moq, proof and since. source_check covers the linked observation only. hold pauses enquiries.',
                    '/api/prices':'Latest per merchant, scent, SKU and pack. Use status=available for current offers only.',
                    '/api/prices.csv':'Public bulk CSV requires distribution approval. Uses the filters and pagination of /api/prices.',
                    '/api/prices/history':'Published observations, newest first. Superseded rows are never current.',
                    '/api/scents':'Name, path, family and description','/api/suppliers.csv':'Active supplier export',
                    '/api/search':'q = text','/api/countries':'Supplier locations','/api/families':'Scent families',
                    '/api/guides':'Buying guides','/api/recipes':'Concentrate studies'},
                    'filters':['scent','supplier','pack','unit','sku','from','to','status'],
                    'example':'/api/prices?scent=amber&unit=fl%20oz',
                    'empty':'An unknown scent or supplier sets X-Filter-Result on an empty array.',
                    'units':'USD cents per pack and per stated unit, rounded half up. Compare mass and volume separately.',
                    'actions':'Read-only data. Use the directory forms for enquiries. A saved request is not a supplier response.'})
            elif p=='/api/scents':out=list(self.scents.values())
            elif p=='/api/countries':out=self.countries
            elif p=='/api/families':out=self.families
            elif p in ('/api/recipes','/api/guides'):
                out=[]
                for key,item in EDIT.items():
                    if not key.startswith(p[4:]+'/'):continue
                    data=dict(path=key,**item)
                    if key.startswith('/recipes/'):
                        from studies import review
                        data['assessment']=review(key,item['parts'])
                    if key in self.articles:
                        data['editorial_update']=self.articles[key]
                    if key.startswith('/guides/'):
                        from catalogue import GUIDES
                        example,question,answer=GUIDES[key]
                        from guide_evidence import evidence
                        data.update(example=example,question=question,answer=answer,evidence=evidence(key),
                                    review_state='reviewed' if key in self.articles else
                                    'approved' if key in self.published else 'held')
                    data['search_eligible']=live() and key in self.published
                    out.append(data)
            elif p=='/api/search':out=[{'url':k,'label':self.titles[k]} for k in self.matches(q.get('q',''))]
            else:raise Status(404,'Unknown data source.')
            size=int(q.get('limit',500))
            page=int(q.get('page',1))
            check(1<=size<=500 and 1<=page<=1000000,'Page or limit outside allowed range.')
            start=(page-1)*size
            self.headers.append(('X-Total-Count',str(len(out))))
            next_query=dict(q,page=page+1,limit=size)
            if p in ('/api/faq','/api/research','/api/suppliers','/api/suppliers.csv','/api/prices','/api/prices/history','/api/prices.csv'):
                version=digest(json.dumps(out,sort_keys=True,separators=(',',':')))
                self.headers.append(('X-Result-Version',version))
                if q.get('version') and q['version']!=version:
                    raise Status(409,'Result set changed. Restart at page 1.')
                next_query['version']=version
            if start+size<len(out):
                self.headers.append(('Link','<'+p+'?'+urlencode(next_query)+'>; rel="next"'))
            if p=='/api/suppliers.csv':
                buf=io.StringIO();w=csv.writer(buf);fields=list(load('fragrance-oil-suppliers')['suppliers'][0])
                fields+=['buyer_summary','buyer_summary_ar','minimum_type','minimum_quantity','minimum_unit','legal_name','aliases','applications','samples','dispatch','affiliation','evidence']
                details=['date','scope','url','note','hold','link_reviewed','review_method']
                w.writerow(fields+['source_'+key for key in details])
                for r in out[start:start+size]:
                    vals=['; '.join(r[k]) if isinstance(r.get(k),list) else str(r.get(k) or '') for k in fields]
                    vals.extend(str(r.get("source_check",{}).get(k,"")) for k in details)
                    w.writerow(["'"+x if x.lstrip().startswith(('=','+','-','@'))else x for x in vals])
                return 'text/csv',buf.getvalue()
            if p=='/api/prices.csv':
                fields='scent supplier name sku pack quantity unit measurement currency price_cents unit_cents checked status current revision source_url'.split()
                buf=io.StringIO()
                writer=csv.writer(buf)
                writer.writerow(fields)
                for record in out[start:start+size]:
                    values=[str(record[k]) for k in fields]
                    writer.writerow(["'"+x if x.lstrip().startswith(('=','+','-','@')) else x for x in values])
                self.headers.append(('Content-Disposition','attachment; filename="pack-prices.csv"'))
                return 'text/csv',buf.getvalue()
            return 'application/json',json.dumps(out[start:start+size])
        from reporting import record_view
        result=self.read()
        record_view(self)
        return result

def serve(info,start,catfile):
    p=info.get('PATH_INFO','/')
    if info['REQUEST_METHOD'] in ('GET','HEAD') and p!='/' and p.endswith('/') and not p.startswith('//'):
        target=quote(p.rstrip('/'),safe='/')
        query=info.get('QUERY_STRING','')
        if query:target+='?'+quote(query,safe='=&%+;,/:?')
        start('308 Permanent Redirect',[('Location',target),('Content-Length','0'),('Cache-Control','private, no-store')])
        return [b'']
    if p in ASSETS and info['REQUEST_METHOD']in ('GET','HEAD'):
        f=ASSETS[p];data=f.read_bytes()
        etag='"'+hashlib.sha256(data).hexdigest()+'"'
        headers=[('ETag',etag),('Cache-Control','public, max-age=0, must-revalidate')]
        if info.get('HTTP_IF_NONE_MATCH')==etag:
            start('304 Not Modified',headers)
            return [b'']
        start('200 OK',headers+[('Content-Type',mimetypes.guess_type(p)[0] or 'application/octet-stream'),('Content-Length',str(len(data)))])
        return [data if info['REQUEST_METHOD']=='GET'else b'']
    status=500;kind='text/plain';result='Service unavailable';headers=[];v=None
    try:
        with closing(connect(catfile))as db,closing(sqlite3.connect(Path(catfile).absolute().as_uri()+'?mode=ro',uri=True))as cat:
            cat.row_factory=sqlite3.Row
            v=RequestView(info,db,cat);v.titles=CORE
            try:
                kind,result=v.handle();db.commit();status=v.code
            except Redirect:
                db.commit();status=303;result=''
            except (Status,ValueError,KeyError,sqlite3.IntegrityError) as err:
                db.rollback()
                if isinstance(err,Status):status,message=err.args
                else:
                    status=422;message=str(err) if type(err)==ValueError and len(str(err))<450 and 'invalid literal' not in str(err) else 'Check the supplied fields or existing records.'
                if p=='/api' or p.startswith('/api/'):
                    kind='application/json';result=json.dumps({'error':message if status in (403,409) else 'Missing endpoint or invalid query','status':status})
                    headers=v.headers
                v.title={404:'Page not found',403:'Access restricted',503:'Temporarily unavailable'}.get(status,'Please review your request')
                if p!='/api' and not p.startswith('/api/'):
                    if v.ar:
                        v.title='تعذّر إكمال الطلب' if status!=404 else 'الصفحة غير موجودة'
                        message='تحقّق من الحقول والكمية والبريد الإلكتروني ثم أعد المحاولة.' if status==422 else v.title
                    v.code=status;kind='text/html';result=v.layout('<div role="alert">'+sub(message)+'</div><button id="back">'+('العودة إلى النموذج' if v.ar else 'Back to form')+'</button> '+action(safe_path(p) if p in PATHS else '/search','إعادة المحاولة' if v.ar else 'Return and try again'))
            headers=v.headers
    except sqlite3.DatabaseError:
        traceback.print_exc()
        status=503
        kind='text/html'
        result='<!doctype html><html lang="en"><title>Pure Fragrance Trade · Temporarily unavailable</title><main><h1>Directory temporarily unavailable</h1><p>Please try again in a minute. If you sent an enquiry, check for a receipt before resubmitting.</p></main></html>'
        if p.startswith('/api') or p=='/healthz':
            kind='application/json'
            result='{"status":"unavailable"}'
        headers=[('Retry-After','60')]
    except Exception:
        traceback.print_exc()
    raw=result.encode();headers.extend([('Content-Type',kind+'; charset=utf-8'),('Content-Length',str(len(raw))),('Cache-Control','private, no-store'),('Referrer-Policy','no-referrer'),('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self' https://checkout.stripe.com https://billing.stripe.com; script-src 'self'"+(" 'unsafe-inline'; style-src 'self' 'unsafe-inline'" if p=='/audit.html'else ''))])
    if not (status==200 and v and (discovery.indexed(v) or (live() and p in ('/robots.txt','/sitemap.xml')))):headers.append(('X-Robots-Tag','noindex, nofollow'))
    start(str(status)+' '+HTTPStatus(status).phrase,headers)
    return [raw if info['REQUEST_METHOD']!='HEAD' else b'']
