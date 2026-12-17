import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import directory
from trade import connect, digest, now, today, timedelta, one
from test_workflows import Client


class Completion(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(directory,'DB',Path(tmp.name)/'catalog.db'))
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='1',PFT_ORIGIN='https://example.org',
            PFT_OPERATOR='Release fixture',PFT_SUPPORT='team@example.org',PFT_SMTP_HOST='',
            PFT_GUIDES='',PFT_REVIEWED_OILS=''))
        directory.seed()
        self.db=connect(directory.DB)
        self.addCleanup(self.db.close)
        with self.db:
            for name,role,shop in [('admin','admin',''),('editor','reviewer',''),('buyer','buyer',''),
                                   ('other','buyer',''),('vendor','supplier','aldrome'),('second','supplier','aromantic')]:
                uid=self.db.execute("INSERT INTO users(email,password,role,shop,verified,created) VALUES(?,?,?,?,1,?)",
                    (name+'@example.org','disabled',role,shop,now())).lastrowid
                self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(name),uid,now()+7200))
                setattr(self,name,Client(self,name))
        self.guest=Client(self)

    def test_release_decisions(self):
        from editorial_review import QUESTIONS
        for path,(question,_) in QUESTIONS.items():
            self.assertIn(question.encode(),self.guest.call(path))
            self.assertIn('noindex',self.guest.headers['X-Robots-Tag'])
        path='/admin/visibility'
        audit=self.admin.call(path)
        self.assertIn(b'With SKU',audit)
        for question,_ in QUESTIONS.values():self.assertIn(question.encode(),audit)
        for item in ('/oils/banana','/privacy'):
            args=dict(item=item,text='Reviewed release example.',decision='release',
                      evidence='https://example.org/evidence',due=str(today()+timedelta(days=4)))
            self.buyer.post(path,'release-proposal',403,**args)
            self.editor.post(path,'release-proposal',**args)
            ref=one(self.db,'SELECT id FROM revisions WHERE subject=?',item)[0]
            data=dict(ref=ref,reason='Fixture',decision='published')
            self.editor.post(path,'review',422,**data)
            self.admin.post(path,'review',303,**data)
            self.assertIn(item.encode(),self.guest.call('/sitemap.xml'))
            self.assertIn(b'Reviewed release example.',self.guest.call(item))
            self.assertNotIn('X-Robots-Tag',self.guest.headers)
            if item in QUESTIONS:
                rendered=self.guest.call(item)
                self.assertEqual(rendered.count(b'href="https://example.org/evidence"'),1)
                self.assertIn(b'Next review ',rendered)
                self.assertIn(b'https://example.org/evidence',rendered.split(b'application/ld+json">')[1].split(b'</script>')[0])
            with patch('editorial_review.today',return_value=today()+timedelta(days=5)):
                self.assertNotIn(item.encode(),self.guest.call('/sitemap.xml'))
                self.assertNotIn(b'Reviewed release example.',self.guest.call(item))
            self.admin.post(path,'review',303,ref=ref,reason='Revert',decision='withdrawn')
            self.assertNotIn(b'Reviewed release example.',self.guest.call(item))

    def test_search_and_pages(self):
        for term in ('aldrome+india','white+tea','floral+india'):
            hits=json.loads(self.guest.call('/api/search?q='+term))
            self.assertTrue(hits)
            page=self.guest.call('/search?q='+term)
            for hit in hits:self.assertIn(hit['url'].encode(),page)
        self.guest.call('/api/prices?limit=5')
        self.assertIn('page=2',self.guest.headers['Link'])
        self.guest.call('/api/prices?page=0',422)
        self.guest.call('/api/prices?from=2026-01-01&to=2025-01-01',422)
        self.assertEqual(self.guest.call('/api/prices?to=2025-01-01'),b'[]')

    def quote(self,client,address):
        client.post('/request-quote','ticket',kind='quote',email=address,shop='',subject='Rose concentrate',
            application='Sample',quantity='10',unit='g',destination='India',preference='Email',body='By sample',consent='yes')
        return one(self.db,"SELECT id FROM tickets WHERE contact=?",address)[0]

    def test_desk_match(self):
        ref=self.quote(self.buyer,'buyer@example.org')
        queue='/admin/enquiries'
        path='/account/quotes/'+ref
        other='/supplier/leads/'+ref
        self.vendor.call(other,403)
        self.buyer.post(queue,'assign-case',403,owner='2',ref=ref)
        self.admin.post(queue,'assign-case',303,owner='2',ref=ref)
        self.assertIn(b'Rose concentrate',self.editor.call(queue+'?queue=Mine'))
        self.editor.post(queue,'propose-match',303,recipient='aldrome',ref=ref)
        prop=one(self.db,'SELECT id FROM match_proposals WHERE ticket=?',ref)[0]
        self.vendor.call(other,403)
        self.assertIn(b'Review the proposed supplier',self.buyer.call(path))
        args=dict(proposal=prop,ref=ref,choice='accept')
        self.other.post('/review-match','decide-match',422,consent='yes',**args)
        self.buyer.post(path,'decide-match',422,**args)
        self.buyer.post(path,'decide-match',consent='yes',**args)
        self.buyer.post(path,'decide-match',422,consent='yes',**args)
        self.assertIn(b'Rose concentrate',self.vendor.call(other))
        self.second.call(other,403)
        self.buyer.post(path,'close',303,ref=ref)
        self.admin.post(queue,'route',422,shop='aldrome',state='routed',reason='Late',ref=ref)

    def test_anonymous_match(self):
        from urllib.parse import urlsplit,parse_qs
        ref=self.quote(self.guest,'guest@example.org')
        q='/admin/enquiries'
        self.editor.post(q,'propose-match',422,recipient='aldrome',ref=ref)
        with patch.dict(os.environ,PFT_SMTP_HOST='test.invalid',PFT_SENDER='fixture@example.org'):
            self.editor.post(q,'propose-match',303,recipient='aldrome',ref=ref)
            msg=one(self.db,"SELECT body FROM outbox WHERE subject='Review a proposed supplier'")[0]
            link=msg.split()[-1]
            code=parse_qs(urlsplit(link).query)['code'][0]
            self.assertIn(b'Aldrome',self.guest.call(link))
            prop=one(self.db,'SELECT id FROM match_proposals WHERE ticket=?',ref)[0]
            self.guest.post('/review-match','decide-match',ref=ref,proposal=prop,code=code,choice='decline')
            self.assertNotIn(b'Accept and send',self.guest.call(link))
            self.vendor.call('/supplier/leads/'+ref,403)
            self.assertEqual(one(self.db,'SELECT shop FROM tickets WHERE id=?',ref)[0],'')

    def test_billing_order_and_scope(self):
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='0',PFT_STRIPE_SECRET='sk_test_demo',PFT_STRIPE_PRICE='price_a',
                                    PFT_STRIPE_WEBHOOK='demo',PFT_PLAN_DESCRIPTION='Fixture only'))
        with self.db:
            self.db.execute("INSERT INTO owners SELECT shop,id FROM users WHERE role='supplier'")
        def deliver(seq,kind,**obj):
            ts=str(now())
            payload=json.dumps(dict(id='evt_'+str(seq),type=kind,created=100+seq,livemode=False,
                                    data=dict(object=dict(customer='cus_one',**obj)))).encode()
            sig='t='+ts+',v1='+hmac.new(b'demo',ts.encode()+b'.'+payload,hashlib.sha256).hexdigest()
            self.guest.call('/billing/webhook',raw=payload,sig=sig)
        sub=dict(id='sub_one',metadata={'shop':'aldrome'},status='active',items={'data':[{'price':{'id':'price_a'}}]})
        invoice=dict(id='in_one',currency='usd',amount_paid=3400,invoice_pdf='https://invoice.stripe.com/fixture',
                     parent={'subscription_details':{'subscription':'sub_one'}},
                     lines={'data':[{'amount':3400,'price':{'id':'price_a'},'period':{'end':now()+3600}}]})
        export='/supplier/metrics.csv'
        deliver(2,'invoice.paid',**invoice)
        self.vendor.call(export,403)
        deliver(1,'customer.subscription.created',**sub)
        deliver(2,'invoice.paid',**invoice)
        self.assertEqual(one(self.db,'SELECT COUNT(*) FROM payment_log')[0],2)
        self.assertIn(b'day,event,count',self.vendor.call(export))
        self.assertIn(b'Open invoice',self.vendor.call('/supplier/billing'))
        with patch.dict(os.environ,PFT_PUBLIC='1'):
            self.vendor.call(export,403)
            self.assertNotIn(b'Open invoice',self.vendor.call('/supplier/billing'))
        self.second.call(export,403)
        self.assertNotIn(b'invoice.stripe.com',self.second.call('/supplier/billing'))
        deliver(4,'invoice.payment_failed',**dict(invoice,id='in_two'))
        self.vendor.call(export,403)
        deliver(3,'invoice.paid',**invoice)
        self.vendor.call(export,403)
        deliver(5,'invoice.paid',**dict(invoice,id='in_two'))
        self.vendor.call(export)
        deliver(6,'charge.refunded',invoice='in_two',amount_refunded=3400,currency='usd')
        self.vendor.call(export,403)
        self.assertIn(b'refund_review',self.admin.call('/admin/billing'))
        deliver(7,'customer.subscription.updated',**dict(sub,items={'data':[{'price':{'id':'price_b'}}]}))
        self.assertIn(b'downgraded',self.vendor.call('/supplier/billing'))
        deliver(8,'customer.subscription.deleted',**sub)
        deliver(9,'invoice.paid',**dict(invoice,id='in_three'))
        self.assertIn(b'cancelled',self.vendor.call('/supplier/billing'))
        self.vendor.call(export,403)

    def test_sponsorship_preserves_results(self):
        from trade import revision,review
        before=self.guest.call('/api/prices')
        with self.db:
            ref=revision(self.db,3,'sponsor','aldrome',dict(title='Test placement',start=str(today()),end=str(today())))
            review(self.db,ref,1,'published','Fixture')
        self.assertNotIn(b'Test placement',self.guest.call('/suppliers'))
        with patch.dict(os.environ,PFT_SPONSORS='approved'):
            self.assertIn(b'Test placement',self.guest.call('/suppliers'))
            self.assertEqual(self.guest.call('/api/prices'),before)
            self.assertFalse(one(self.db,"SELECT 1 FROM events WHERE event='sponsored view'"))
            self.guest.cookies['pft_metrics']='yes'
            self.guest.call('/suppliers')
            self.assertEqual(one(self.db,"SELECT count FROM events WHERE event='sponsored view'")[0],1)

    def test_market_pilot(self):
        from market import ARABIC,NAMES,COUNTRIES
        self.assertEqual(set(NAMES),{r['path'][6:] for r in json.loads(self.guest.call('/api/scents'))})
        self.assertTrue(set(json.loads(self.guest.call('/api/countries')))<=set(COUNTRIES))
        for en,ar in ARABIC.items():
            self.assertIn(('href="'+ar+'"').encode(),self.guest.call(en))
            body=self.guest.call(ar)
            self.assertIn(b'lang="ar" dir="rtl"',body)
            self.assertIn(('href="'+en+'"').encode(),body)
            self.assertIn('noindex',self.guest.headers['X-Robots-Tag'])
        self.assertIn(b'Aldrome',self.guest.call('/ar/suppliers?country=India'))
        self.assertNotIn(b'Aldrome',self.guest.call('/ar/suppliers?country=Germany'))
        self.assertIn(b'AED 525',self.guest.call('/suppliers-in/united-arab-emirates'))
        self.assertIn(b'PFB-113',self.guest.call('/ar/uae'))
        self.assertNotIn(b'PFB-113',self.guest.call('/api/prices'))
        body=self.guest.call('/ar/oils?oil=/oils/amber&unit=oz&size=16')
        self.assertIn('العنبر'.encode(),body)
        self.assertIn(b'31.47',body)
        self.assertIn(b'href="/oils?oil=%2Foils%2Famber&amp;unit=oz&amp;size=16"',body)

    def test_filter_consistency(self):
        import csv,io
        for query in ('?country=India&family=Floral','?proof=Undated','?proof=Enquiries+paused','?name=aldrome&moq=10'):
            raw=json.loads(self.guest.call('/api/suppliers'+query))
            rows=list(csv.DictReader(io.StringIO(self.guest.call('/api/suppliers.csv'+query).decode())))
            self.assertTrue(raw)
            self.assertEqual([r['slug'] for r in raw],[r['slug'] for r in rows])
            self.assertIn((str(len(rows))+' matches').encode(),self.guest.call('/suppliers'+query))
        self.guest.call('/api/suppliers?since=invalid',422)
        self.assertIn(b'role="alert"',self.guest.call('/suppliers?since=invalid',422))

    def test_delisting_is_final_for_old_revisions(self):
        import sqlite3
        from trade import revision,review
        from contextlib import closing
        with self.db:
            ref=revision(self.db,2,'profile','aldrome',dict(status='active',name='Old profile'))
            review(self.db,ref,1,'published','Fixture')
        self.assertIn(b'Old profile',self.guest.call('/suppliers/aldrome'))
        with closing(sqlite3.connect(directory.DB)) as db,db:
            db.execute("UPDATE suppliers SET status='delisted' WHERE slug='aldrome'")
        self.guest.call('/suppliers/aldrome',404)
        self.assertNotIn(b'aldrome',self.guest.call('/api/suppliers'))
        self.assertNotIn(b'aldrome',self.guest.call('/sitemap.xml'))

    def test_confirm_once(self):
        from portal import EDIT
        concept=next(k for k,x in EDIT.items() if isinstance(x,dict) and 'spec' in x)
        for _ in range(2):
            self.guest.post(concept,'subscribe',consent='yes',kind='waitlist',item=concept,email='buyer@example.org')
        self.assertEqual(one(self.db,'SELECT count(*) FROM subscriptions')[0],1)
        self.assertEqual(one(self.db,'SELECT count(*) FROM outbox')[0],1)
        self.assertIn(b'Product interest',self.admin.call('/admin/reports'))

    def test_reporting_does_not_collect_free_text_or_mix_periods(self):
        import csv,io
        path='/admin/traffic.csv?days=7'
        self.vendor.call(path,403)
        self.buyer.call(path,403)
        self.guest.call(path,303)
        self.editor.call('/admin/traffic.csv?days=365',422)
        self.guest.call('/suppliers-in/india?utm_source=google')
        self.assertFalse(one(self.db,"SELECT count FROM events WHERE event='view'"))
        self.guest.cookies['pft_metrics']='yes'
        self.guest.call('/suppliers-in/india?utm_source=google')
        self.guest.call('/scents/floral?utm_source=secret%40example.org')
        self.guest.call('/suppliers?country=unknowncity&name=PrivateBuyer')
        with self.db:
            self.db.execute("INSERT INTO events VALUES(?,?,?,?)",(str(today()-timedelta(days=7)),'mobile','/',18))
        records=list(csv.DictReader(io.StringIO(self.editor.call(path).decode())))
        groups={(r['group'],r['label']):int(r['count']) for r in records}
        self.assertEqual(groups['Supplier market','India'],1)
        self.assertEqual(groups['Scent family','Floral'],1)
        self.assertEqual(groups['Campaign source','google'],1)
        self.assertEqual(groups['Activity','view'],3)
        self.assertNotIn(('Device','mobile'),groups)
        self.assertIn(b'mobile,18',self.admin.call('/admin/traffic.csv?days=30'))
        self.assertIn(b'Download traffic CSV',self.admin.call('/admin/reports?days=7'))
        for raw in ('secret','PrivateBuyer','unknowncity'):
            self.assertNotIn(raw,str(records))
            self.assertFalse(one(self.db,"SELECT 1 FROM events WHERE route LIKE ? OR event LIKE ?",'%'+raw+'%','%'+raw+'%'))

    def test_public_answers_follow_editorial_decisions(self):
        import trade
        from catalogue import GUIDES
        guide='/guides/bulk-fragrance-oils'
        example,question,answer=GUIDES[guide]
        self.assertIn('drum',example)
        self.assertNotIn(question.encode(),self.guest.call('/faq'))
        self.assertIn(b'No current pack offers',self.guest.call('/research'))
        self.assertIn(b'61 listed suppliers across 14 countries',self.guest.call('/research'))
        self.assertIn(b'1 result',self.guest.call('/faq?q=16+fl+oz'))
        self.assertIn('noindex',self.guest.headers['X-Robots-Tag'])
        self.assertNotIn(b'<script>alert',self.guest.call('/faq?q=%3Cscript%3Ealert'))
        data=dict(text='Evaluate landed cost after packaging',byline='Test editor',
                  evidence='https://example.org/terms',release=str(today()),due=str(today()+timedelta(days=1)))
        with self.db:
            ref=trade.revision(self.db,1,'article',guide,data)
            trade.review(self.db,ref,2,'published','Test')
        def record():
            return next(r for r in json.loads(self.guest.call('/api/guides')) if r['path']==guide)
        self.assertEqual(record()['editorial_update'],data)
        self.assertEqual(record()['answer'],answer)
        self.assertIn(question.encode(),self.guest.call('/faq'))
        self.assertIn(guide.encode(),self.guest.call('/api/search?q=landed+cost+after+packaging'))
        with patch('portal.today',return_value=today()+timedelta(days=2)):
            self.assertNotIn(question.encode(),self.guest.call('/faq'))
            self.assertNotIn('editorial_update',record())
            self.assertNotIn(guide.encode(),self.guest.call('/sitemap.xml'))
            self.assertNotIn(data['text'].encode(),self.guest.call(guide))
        with self.db:trade.review(self.db,ref,2,'withdrawn','Fixture')
        self.assertEqual(record()['review_state'],'held')

    def test_missed_publication_window_does_not_notify(self):
        import trade
        guide='/guides/bulk-fragrance-oils'
        data=dict(text='Delayed article',byline='Fixture',evidence='https://example.org/ref',
                  release=str(today()+timedelta(days=1)),due=str(today()+timedelta(days=2)))
        with self.db:
            ref=trade.revision(self.db,1,'article',guide,data)
            trade.review(self.db,ref,2,'published','Test')
        with patch('trade.today',return_value=today()+timedelta(days=3)),patch('trade.announce') as notify:
            trade.tick(directory.DB)
            notify.assert_not_called()
        self.assertEqual(one(self.db,'SELECT state FROM revisions WHERE id=?',ref)[0],'withdrawn')

    def test_quote_edit_and_arabic_matching(self):
        from trade import ships_to
        from destinations import COUNTRIES
        for country,label in COUNTRIES.items():
            self.assertTrue(ships_to({'ships_to':[country]},label))
        self.assertFalse(ships_to({'ships_to':['Worldwide']},'الهند'))
        self.assertFalse(ships_to({'ships_to':['EU']},'فرنسا'))
        self.assertTrue(ships_to({'ships_to':['USA']},'الولايات المتحدة'))
        fields=dict(email='buyer@example.org',shop='aldrome',subject='Oil sample',body='First <test>',
                    application='Candles',quantity='2',unit='L',destination='India',preference='Email')
        for path in ('/request-quote','/ar/request-quote'):
            self.guest.post(path,'preview-quote',422,consent='yes',**dict(fields,quantity='0'))
            preview=self.guest.post(path,'preview-quote',consent='yes',**fields)
            self.assertIn(b'value="edit-quote"',preview)
            edited=self.guest.post(path,'edit-quote',**fields)
            self.assertIn(b'First &lt;test&gt;',edited)
            self.assertIn(b'value="buyer@example.org"',edited)
        self.assertEqual(one(self.db,'SELECT count(*) FROM tickets')[0],0)

    def test_dispute_review_is_independent_and_never_grants_ownership(self):
        args=dict(kind='dispute',shop='aldrome',email='wrong@example.org',subject='Disputed listing',
                  body='Private dispute detail',proof='https://example.org/notice',consent='yes')
        form='/listing-dispute'
        self.guest.post(form,'ticket',303,**args)
        self.buyer.post(form,'ticket',**args)
        self.buyer.post(form,'ticket',422,**args)
        row=one(self.db,"SELECT * FROM tickets WHERE kind='dispute'")
        self.assertEqual(row['contact'],'buyer@example.org')
        ref=row['id']
        path='/admin/claims'
        self.assertIn(b'Private dispute detail',self.editor.call(path))
        self.assertNotIn(b'Private dispute detail',self.vendor.call('/supplier/leads'))
        self.assertNotIn(b'Private dispute detail',self.admin.call('/admin/enquiries'))
        self.assertNotIn(form.encode(),self.guest.call('/sitemap.xml'))
        record=dict(shop='aldrome',ref=ref,reason='Check public source')
        self.editor.post(path,'route',403,state='review',**record)
        self.admin.post(path,'assign-case',303,owner=2,ref=ref)
        self.assertIn(b'Record dispute decision',self.editor.call(path))
        self.admin.post(path,'route',403,state='review',**record)
        self.editor.post(path,'route',422,state='closed',**record)
        self.editor.post(path,'route',303,state='review',**record)
        for state in ('approved','routed'):
            self.editor.post(path,'route',422,state=state,**record)
        self.editor.post(path,'route',303,state='closed',**record)
        self.assertIn(b'Disputed listing',self.buyer.call('/account'))
        self.assertFalse(one(self.db,"SELECT user FROM owners WHERE shop='aldrome'"))
        self.assertEqual(one(self.db,'SELECT state FROM tickets WHERE id=?',ref)[0],'closed')

    def test_listing_claim_duplicate_suspend_and_restore(self):
        path='/admin/suppliers'
        profile=dict(kind='profile',name='Example Blends',country='India',website='https://example.org',
                     evidence='https://example.org/catalogue',verified_at=str(today()),scents='Floral',shop='')
        item='/suppliers/example-blends'
        self.editor.post(path,'propose',**profile)
        ref=one(self.db,"SELECT id FROM revisions WHERE kind='profile'")[0]
        self.guest.call(item,404)
        self.admin.post(path,'review',303,ref=ref,decision='published',reason='Fixture listing')
        self.assertIn(b'Example Blends',self.guest.call(item))
        self.editor.post(path,'propose',422,**profile)
        claim=dict(kind='claim',shop='example-blends',subject='Claim',body='Request ownership',
                   proof='https://example.org/ownership',consent='yes')
        for buyer,address in ((self.buyer,'buyer@example.org'),(self.other,'other@example.org')):
            buyer.post('/suppliers/claim','ticket',email=address,**claim)
        self.assertFalse(one(self.db,"SELECT 1 FROM owners"))
        refs=[r[0] for r in self.db.execute("SELECT id FROM tickets WHERE kind='claim' ORDER BY rowid")]
        desk='/admin/claims'
        self.editor.post(desk,'route',422,ref=refs[0],state='approved',shop='aldrome',reason='Wrong business')
        self.editor.post(desk,'route',303,ref=refs[0],state='approved',shop='example-blends',reason='Fixture evidence')
        self.editor.post(desk,'route',422,ref=refs[1],state='approved',shop='example-blends',reason='Duplicate')
        self.editor.post(desk,'route',303,ref=refs[1],state='rejected',shop='example-blends',reason='Existing owner')
        self.assertEqual(one(self.db,"SELECT count(*) FROM owners WHERE shop='example-blends'")[0],1)
        self.assertEqual(one(self.db,"SELECT count(*) FROM outbox WHERE subject='Request status'")[0],2)
        self.assertTrue(one(self.db,"SELECT 1 FROM actions WHERE ref=? AND verb LIKE '%Existing owner'",refs[1]))
        self.editor.post(path,'propose',**dict(profile,shop='example-blends',status='suspended'))
        hold=one(self.db,"SELECT max(id) FROM revisions WHERE kind='profile'")[0]
        self.admin.post(path,'review',303,ref=hold,decision='published',reason='Check evidence')
        self.guest.call(item,404)
        self.editor.post(path,'propose',422,**profile)
        self.admin.post(path,'review',303,ref=hold,decision='withdrawn',reason='Resolved')
        self.assertIn(b'Example Blends',self.guest.call(item))
