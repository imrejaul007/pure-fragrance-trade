"""Fictional multi-market pilot. All mail stays offline."""
from contextlib import closing
import csv
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import directory
import trade
from test_workflows import Client


class PilotReport(unittest.TestCase):
    def setUp(self):
        folder=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(folder)/'catalogue.db'))
        self.enterContext(patch.dict(os.environ,PFT_SMTP_HOST='',PFT_PUBLIC=''))
        directory.seed()
        self.db=self.enterContext(closing(trade.connect(directory.DB)))
        self.now=trade.now()

    def account(self,name,role,shop=''):
        with self.db:
            uid=self.db.execute("""INSERT INTO users(email,password,role,shop,verified,created)
                   VALUES(?,'disabled',?,?,1,?)""",(name+'@example.org',role,shop,self.now)).lastrowid
            self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(trade.digest(name),uid,self.now+3600))
        return Client(self,name)

    def test_two_market_request_cohort(self):
        path='/admin/operations.csv?days=7'
        reviewer=self.account('review','reviewer')
        sellers={slug:self.account(slug,'supplier',slug) for slug in
                 ('aromantic','aussie-soap-supplies','aussie-candle-supplies')}
        buyers=[self.account('buyer'+str(i),'buyer') for i in range(5)]
        buyers[0].call(path,403)
        sellers['aromantic'].call(path,403)
        Client(self).call(path,303)
        reviewer.call('/admin/operations.csv?days=0',422)
        def metrics():
            data=reviewer.call(path).decode()
            self.assertNotIn('@',data)
            self.assertNotIn('Private',data)
            return {(r['group'],r['metric']):r['value'] for r in csv.DictReader(io.StringIO(data))}
        self.assertEqual(metrics()['Average time to first reply','From submission'],'')
        for i,buyer in enumerate(buyers):
            shop=list(sellers)[i%3]
            fields=dict(kind='quote',shop=shop,subject='Private sample '+str(i),email=f'buyer{i}@example.org',
                        destination='المملكة المتحدة' if shop=='aromantic' else 'Australia',application='Soap',
                        quantity='1',unit='kg',preference='Email',consent='yes',nonce='demo'+str(i))
            page='/ar/request-quote' if shop=='aromantic' else '/request-quote'
            for _ in range(2):buyer.post(page,'ticket',**fields)
            row=trade.one(self.db,'SELECT id,state FROM tickets WHERE nonce=?',fields['nonce'])
            self.assertEqual(row['state'],'routed')
            ref=row['id']
            lead='/supplier/leads/'+ref
            buyers[(i+1)%5].call('/account/quotes/'+ref,403)
            sellers[list(sellers)[(i+1)%3]].call(lead,403)
            if i<3:
                sellers[shop].post(lead,'reply',303,ref=ref,body='Supplier reply')
                buyer.post('/account/quotes/'+ref,'reply',303,ref=ref,body='Buyer follow-up')
                sellers[shop].post(lead,'reply',303,ref=ref,body='Second reply')
            with self.db:
                self.db.execute('UPDATE tickets SET created=?,changed=? WHERE id=?',(self.now-10800,self.now-10800,ref))
                self.db.execute('UPDATE routed_quotes SET routed=? WHERE ticket=?',(self.now-7200,ref))
                self.db.execute('UPDATE replies SET created=? WHERE ticket=? AND body=?',(self.now-3600,ref,'Supplier reply'))
        with self.db:
            self.db.execute("UPDATE tickets SET created=?,changed=? WHERE nonce='demo4'",(self.now-10*86400,)*2)
            self.db.execute("INSERT INTO events VALUES(?,?,?,?)",(str(trade.today()),'search','/search',3))
            self.db.execute("INSERT INTO events VALUES(?,?,?,?)",(str(trade.today()),'empty search','/search',1))
        summary=metrics()
        self.assertEqual(summary['Quote cohort','Requests received'],'4')
        self.assertEqual(summary['Quote cohort','Routed to a supplier'],'4')
        self.assertEqual(summary['Quote cohort','First supplier reply'],'3')
        self.assertEqual(summary['Quote cohort','Awaiting a first reply'],'1')
        self.assertEqual(float(summary['Average time to first reply','From submission']),2)
        self.assertEqual(float(summary['Average time to first reply','From routing']),1)
        self.assertEqual(float(summary['Consented search','No results']),25)
        self.assertEqual(summary['Overdue without active owner','quote'],'1')
        self.assertEqual(summary['Pack status now','historical'],'499')
        self.assertIn(b'Download operations CSV',reviewer.call('/admin/reports?days=7'))
        self.assertFalse(trade.one(self.db,"SELECT 1 FROM outbox WHERE state!='held'"))
