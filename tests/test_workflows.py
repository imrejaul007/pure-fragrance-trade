import directory as app
from portal import *
import tempfile, unittest
from unittest.mock import patch
from http.cookies import SimpleCookie
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree

class Client:
    def __init__(self,test,sid=''):
        self.t=test
        self.cookies=dict(pft_csrf=token(),pft_session=sid)
    def call(self,path,expect=200,post=None,raw=None,sig=''):
        u=urlsplit(path)
        b=raw if raw else urlencode(dict({'nonce':token(),'csrf':self.cookies['pft_csrf']},**(post or {}))).encode()
        def start(status,headers):
            self.status=status
            self.headers=dict(headers)
            for k,val in headers:
                if k=='Set-Cookie':
                    for name,m in SimpleCookie(val).items():self.cookies[name]=m.value
        body=b''.join(app.application(dict(PATH_INFO=u.path,QUERY_STRING=u.query,HTTP_COOKIE='; '.join(k+'='+v for k,v in self.cookies.items()),REQUEST_METHOD='POST' if post or raw else 'GET',CONTENT_TYPE='application/x-www-form-urlencoded',CONTENT_LENGTH=str(len(b)),HTTP_STRIPE_SIGNATURE=sig,**{'wsgi.input':io.BytesIO(b)}),start))
        self.t.assertEqual(int(self.status[:3]),expect,(path,body.split(b'<main')[-1][:340]))
        return body
    def post(self,path,op,expect=200,**kw):return self.call(path,expect,dict(op=op,**kw))

class Workflows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.previous=app.DB
        cls.env=patch.dict(os.environ,{'PFT_SMTP_HOST':'','PFT_PUBLIC':'','PFT_STRIPE_SECRET':''})
        cls.env.start()
        app.DB=Path(cls.temp.name)/'cat.db';app.seed();cls.db=connect(app.DB)
        for i,role,shop in [('admin','admin',''),('buyer','buyer',''),('other','buyer',''),('vendor','supplier','aldrome'),('second','supplier','aromantic'),('editor','reviewer','')]:
            id=cls.db.execute('INSERT INTO users(email,password,role,shop,verified,created)VALUES(?,?,?,?,1,?)',(i+'@example.org','disabled',role,shop,now())).lastrowid
            cls.db.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(i),id,now()+6000))
        cls.db.commit()
    @classmethod
    def tearDownClass(cls):
        cls.db.close();app.DB=cls.previous;cls.temp.cleanup();cls.env.stop()
    def test_screens(self):
        for path,(name,group)in SCREENS.items():
            if '{' in path:continue
            private=group in ('Admin','Buyer','Supplier')
            Client(self).call(path,303 if private else int(path[1:]) if group=='System'else 200)
            if private:Client(self,dict(Admin='admin',Buyer='buyer',Supplier='vendor')[group]).call(path)
        for p in ('/ar','/ar/oils','/ar/suppliers','/api/suppliers.csv','/search?q=rose','/oils?size=16','/suppliers?country=India','/account/export.json','/audit.html'):Client(self,'admin').call(p)
        Client(self,'buyer').call('/admin',403)
        Client(self,'editor').call('/admin/access',403)
        Client(self,'buyer').post('/account','access',403,ref=2)
    def test_auth(self):
        c=Client(self);address='person@example.org';pw=token()
        c.post('/register','register',email=address,password=pw,consent='yes')
        def link():
            body=one(self.db,'SELECT body FROM outbox WHERE recipient=? ORDER BY id DESC',address)[0]
            return parse(urlsplit(body.splitlines()[-1]).query)['code']
        code=link();c.post('/confirm','confirm',purpose='verify',code=code);c.post('/confirm','confirm',422,purpose='verify',code=code)
        c.post('/sign-in','login',303,email=address,password=pw)
        c.call('/account');c.post('/suppliers','save',303,item='/suppliers/aldrome')
        self.assertIn(b'aldrome',c.call('/account/export.json'))
        c.post('/recover','recover',email=address)
        c.post('/recover','reset',303,code=link(),password=token())
        c.call('/account',303)
        c.post('/contact','ticket',422,csrf='bad')
    def test_session_and_deletion_request_lifecycle(self):
        address='lifecycle@example.org'
        with self.db:
            uid=self.db.execute("INSERT INTO users(email,password,verified,created) VALUES(?,'disabled',1,?)",(address,now())).lastrowid
            for key in ('current-session','older-session','expired-session'):
                self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(key),uid,now()+(-1 if key=='expired-session' else 3600)))
            code=issue(self.db,'recover',uid,-1)
        c=Client(self,'current-session')
        Client(self,'expired-session').call('/account/export.json',303)
        self.assertIn(b'expired',Client(self).post('/recover','reset',422,code=code,password=token()))
        c.post('/account','sessions',303)
        Client(self,'older-session').call('/account',303)
        c.post('/account','delete',422)
        c.post('/account','delete',consent='yes')
        self.assertIn(b'already requested',c.post('/account','delete',consent='yes'))
        report=json.loads(c.call('/account/export.json'))
        self.assertEqual([r['kind'] for r in report['requests']],['deletion'])
        self.assertNotIn(address.encode(),Client(self,'other').call('/account/export.json'))
        c.post('/account','logout',303)
        Client(self,'current-session').call('/account/export.json',303)
        Client(self).call('/suppliers')

    def test_quote(self):
        c=Client(self,'buyer');d=Client(self,'vendor')
        data=dict(kind='quote',email='buyer@example.org',shop='aldrome',subject='Rose',application='soap',quantity='10',unit='g',destination='India',preference='Email',body='Test only',consent='yes',nonce=token())
        for i in range(2):c.post('/request-quote','ticket',**data)
        refs=allrows(self.db,'SELECT id FROM tickets WHERE nonce=?',data['nonce']);self.assertEqual(len(refs),1);ref=refs[0][0]
        acct='/account/quotes/'+ref;lead='/supplier/leads/'+ref
        c.call(acct);Client(self,'other').call(acct,403);d.call(lead,403)
        a=Client(self,'admin')
        a.post('/admin/enquiries','route',422,ref=ref,state='routed',shop='aromantic',reason='wrong target')
        a.post('/admin/enquiries','route',303,ref=ref,state='routed',shop='aldrome',reason='confirmed')
        Client(self,'second').call(lead,403);d.call(lead);d.post(lead,'reply',303,ref=ref,body='Test response')
        self.assertIn(b'Confirm the response',d.post(lead,'prepare',ref=ref,price='10',currency='USD',quantity='1 kg',valid=str(today()),freight='included'))
        self.assertIn(b'Test response',c.call(acct));c.post(acct,'close',303,ref=ref)
        d.post(lead,'reply',422,ref=ref,body='late response')
    def test_offers(self):
        c=Client(self,'vendor');m=Client(self,'admin')
        raw='sku,scent,pack,price_usd,checked,url,status\nA1,/oils/amber,16 oz,10.01,'+str(today())+',https://example.org/item,available'
        c.post('/supplier/imports','preview',422,csv=raw+'\ninvalid',shop='aldrome')
        c.post('/supplier/imports','preview',csv=raw,shop='aldrome')
        c.post('/supplier/imports','import',403,csv=raw,shop='aromantic')
        for i in range(2):c.post('/supplier/imports','import',csv=raw,shop='aldrome')
        rows=allrows(self.db,"SELECT id FROM revisions WHERE kind='import'");self.assertEqual(len(rows),1);rid=rows[0][0]
        c.post('/supplier/imports','review',403,ref=rid,decision='published',reason='no')
        m.post('/admin/offers','review',303,ref=rid,decision='published',reason='test')
        result=json.loads(c.call('/api/prices?supplier=aldrome'));self.assertEqual(result[0]['unit_cents'],63)
        self.assertIn(b'$10.01',c.call('/oils/amber'))
        for pack in ('16 oz','16 fl oz'):
            subscribe(self.db,'test@example.org','alert','/oils/amber',pack,1100)
        self.db.execute("UPDATE subscriptions SET state='active' WHERE kind='alert'");self.db.commit()
        tick(app.DB);tick(app.DB)
        self.assertEqual(one(self.db,"SELECT COUNT(*) FROM outbox WHERE event LIKE 'price-%'")[0],1)
        u=one(self.db,"SELECT unsubscribe FROM subscriptions WHERE pack='16 oz'")[0]
        c.post('/unsubscribe','unsubscribe',code=u)
        m.post('/admin/offers','review',303,ref=rid,decision='withdrawn',reason='test')
        self.assertEqual(json.loads(c.call('/api/prices?supplier=aldrome')),[])
    def test_public_sitemap(self):
        c=Client(self)
        with patch.dict(os.environ,dict(PFT_PUBLIC='1',PFT_ORIGIN='https://example.org',PFT_OPERATOR='Test',PFT_SUPPORT='support@example.org')):
            urls=ElementTree.fromstring(c.call('/sitemap.xml'))
            for row in urls:
                dest=row[0].text;self.assertNotIn('/account',dest)
                self.assertIn(('rel="canonical" href="'+dest+'"').encode(),c.call(urlsplit(dest).path))
    def test_webhook(self):
        c=Client(self);c.call('/billing/webhook',503,raw=b'{}')
        with patch.dict(os.environ,dict(PFT_ORIGIN='https://example.org',PFT_STRIPE_SECRET='sk_test_fake',PFT_STRIPE_WEBHOOK='fixture',PFT_STRIPE_PRICE='price_demo',PFT_PLAN_DESCRIPTION='Fixture')):
            ts=str(now());payload=json.dumps(dict(id='demo',type='customer.subscription.created',created=now(),livemode=False,data=dict(object=dict(id='sub1',customer='cust1',metadata=dict(shop='aldrome'),items=dict(data=[dict(price=dict(id='price_demo'))]),status='active')))).encode()
            sig='t='+ts+',v1='+hmac.new(b'fixture',ts.encode()+b'.'+payload,hashlib.sha256).hexdigest()
            c.call('/billing/webhook',422,raw=payload,sig=sig+'a')
            for i in range(2):c.call('/billing/webhook',raw=payload,sig=sig)
            self.assertEqual(one(self.db,'SELECT count(*) FROM billing_events')[0],1)
    def test_storage(self):
        def write(i):
            with closing(connect(app.DB))as db,db:log(db,None,'drill',str(i))
        with ThreadPoolExecutor(4)as pool:list(pool.map(write,range(12)))
        app.seed()
        with closing(sqlite3.connect(':memory:'))as copy:
            self.db.backup(copy)
            self.assertEqual(one(copy,"SELECT count(*) FROM actions WHERE verb='drill'")[0],12)
            self.assertEqual(one(copy,'pragma integrity_check')[0],'ok')
    def test_content(self):
        for k,x in EDIT.items():
            if k.startswith('/recipes/'):self.assertEqual(sum(float(s.split()[-1][:-1])for s in x['parts']),100)
        self.assertEqual(len(EDIT['calculator']),9)
        self.assertEqual(len(load('fragrance-oil-usage-rates')['rates']),15)
    def test_team(self):
        c=Client(self,'vendor');member=Client(self,'other')
        uid=one(self.db,"SELECT id FROM users WHERE shop='aldrome'")[0]
        self.db.execute('INSERT INTO owners VALUES(?,?)',('aldrome',uid));self.db.commit()
        addr='other@example.org'
        member.post('/account','invite',403,email=addr,consent='yes')
        c.post('/supplier/team','invite',303,email=addr,consent='yes')
        ref=one(self.db,'SELECT id FROM invitations WHERE email=?',addr)[0]
        Client(self,'buyer').post('/account','join',422,ref=ref,consent='yes')
        member.post('/account','join',303,ref=ref,consent='yes')
        member.call('/supplier/leads')
        member.post('/supplier/team','invite',403,email='test@example.org',consent='yes')
        c.post('/supplier/team','remove-member',303,ref=one(self.db,'SELECT id FROM users WHERE email=?',addr)[0])
        member.call('/supplier/leads',303)
    def test_schedule(self):
        c=Client(self,'editor');a=Client(self,'admin');guide='/guides/what-is-ifra'
        c.post('/admin/content','propose',kind='article',item=guide,text='Test editorial change',byline='Fixture',evidence='https://example.org/reference',release=str(today()+timedelta(days=1)),due=str(today()+timedelta(days=2)))
        ref=one(self.db,"SELECT id FROM revisions WHERE kind='article'")[0]
        c.post('/admin/content','review',422,ref=ref,decision='published',reason='Self')
        a.post('/admin/content','technical-review',303,ref=ref,consent='yes',note='Scope checked')
        a.post('/admin/content','review',303,ref=ref,decision='published',reason='test')
        self.assertNotIn(b'Test editorial change',c.call(guide))
        tomorrow=today()+timedelta(days=1)
        with patch('trade.today',return_value=tomorrow),patch('portal.today',return_value=tomorrow):
            tick(app.DB)
            self.assertIn(b'Test editorial change',c.call(guide))
        a.post('/admin/content','review',303,ref=ref,decision='withdrawn',reason='test')
        self.assertNotIn(b'Test editorial change',c.call(guide))
