import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

import directory
import trade
from test_workflows import Client


class Matching(unittest.TestCase):
    def setUp(self):
        root=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(root)/'test.db'))
        self.enterContext(patch.dict(os.environ,PFT_SMTP_HOST=''))
        directory.seed()
        self.db=trade.connect(directory.DB)
        self.addCleanup(self.db.close)
        with self.db:
            for name,role,shop in [('owner','supplier','aldrome'),('desk','admin',''),('buyer','buyer',''),('other','buyer','')]:
                uid=self.db.execute("INSERT INTO users(email,password,role,shop,verified,created) VALUES(?,?,?,?,1,0)",
                                    (name+'@example.org','unused',role,shop)).lastrowid
                self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(trade.digest(name),uid,trade.now()+600))
        self.staff=Client(self,'desk')
        self.buyer=Client(self,'buyer')
        self.seller=Client(self,'owner')

    def request(self,client,shop=''):
        client.post('/request-quote','ticket',kind='quote',email='buyer@example.org',shop=shop,
            subject='Orange',application='Soap',quantity='100',unit='g',destination='Dubai',
            preference='Email',body='Test',consent='yes')
        self.ref=trade.one(self.db,'SELECT id FROM tickets')[0]
        self.thread='/account/quotes/'+self.ref
        self.lead='/supplier/leads/'+self.ref
        self.args=dict(ref=self.ref,shop='aldrome')

    def suggest(self,expect=303):
        self.staff.post('/admin/enquiries','route',expect,state='suggest',reason='Buyer request',**self.args)

    def test_review_before_handoff(self):
        self.request(self.buyer)
        self.suggest()
        self.assertIn(b'Approve supplier',self.buyer.call(self.thread))
        self.seller.call(self.lead,403)
        Client(self,'other').post(self.thread,'accept-match',403,consent='yes',**self.args)
        self.buyer.post(self.thread,'accept-match',422,**self.args)
        self.buyer.post(self.thread,'decline-match',**self.args)
        self.seller.call(self.lead,403)
        self.suggest()
        self.buyer.post(self.thread,'accept-match',consent='yes',**self.args)
        self.seller.call(self.lead)
        self.buyer.post(self.thread,'accept-match',422,consent='yes',**self.args)
        self.assertEqual(trade.one(self.db,'SELECT count(*) FROM routed_quotes')[0],1)

    def test_guest_confirmation(self):
        guest=Client(self)
        self.request(guest)
        self.suggest(422)
        with patch.dict(os.environ,PFT_ORIGIN='https://test.example.org',PFT_SMTP_HOST='smtp.example.org',
                        PFT_SENDER='test@example.org'):
            self.suggest()
        body=trade.one(self.db,"SELECT body FROM outbox WHERE subject='Review a supplier suggestion'")[0]
        link=body.split()[-1]
        self.assertIn(b'Approve supplier',guest.call(link))
        code=parse_qs(urlsplit(link).query)['code'][0]
        guest.post('/confirm','accept-match',422,code='invalid',consent='yes',**self.args)
        guest.post('/confirm','accept-match',code=code,consent='yes',**self.args)
        guest.post('/confirm','accept-match',422,code=code,consent='yes',**self.args)
        self.seller.call(self.lead)

    def test_closing_before_routing_keeps_request_private(self):
        self.request(self.buyer,'aldrome')
        self.buyer.post(self.thread,'close',303,ref=self.ref)
        self.seller.call(self.lead,403)
        self.assertNotIn(b'Orange',self.seller.call('/supplier/leads'))
