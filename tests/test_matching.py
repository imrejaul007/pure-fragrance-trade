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

    def test_closing_before_routing_keeps_request_private(self):
        self.request(self.buyer,'aldrome')
        self.buyer.post(self.thread,'close',303,ref=self.ref)
        self.seller.call(self.lead,403)
        self.assertNotIn(b'Orange',self.seller.call('/supplier/leads'))

    def test_routed_thread_remains_visible_after_close(self):
        self.request(self.buyer,'aldrome')
        self.staff.post('/admin/enquiries','route',303,reason='Confirmed',state='routed',**self.args)
        self.buyer.post(self.thread,'close',303,ref=self.ref)
        self.assertIn(b'Orange',self.seller.call(self.lead))
        self.assertIn(b'Orange',self.seller.call('/supplier/leads'))
