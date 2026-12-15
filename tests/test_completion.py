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
