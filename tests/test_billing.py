import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import commerce
import directory
import trade
from test_workflows import Client


class Billing(unittest.TestCase):
    def setUp(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(tmp)/'test.db'))
        self.enterContext(patch.dict(os.environ,PFT_ORIGIN='https://directory.example.org',
            PFT_STRIPE_SECRET='sk_test_fixture',PFT_STRIPE_WEBHOOK='fake',PFT_STRIPE_PRICE='plan1',
            PFT_PLAN_DESCRIPTION='Test Plan',PFT_SPONSORS='approved',PFT_PUBLIC='0'))
        directory.seed()
        self.client=Client(self)
        self.db=trade.connect(directory.DB)
        self.addCleanup(self.db.close)
        self.sub=dict(id='sub1',customer='cust1',metadata={'shop':'aldrome'},
            items={'data':[{'price':{'id':'plan1'}}]},status='active')
        self.invoice=dict(id='inv1',customer='cust1',charge='ch1',currency='usd',
            parent={'subscription_details':{'subscription':'sub1'}},amount_paid=2000,
            lines={'data':[{'pricing':{'price_details':{'price':'plan1'}},'amount':2000,
                            'period':{'end':trade.now()+10000}}]})

    def send(self,n,kind,obj):
        payload=json.dumps(dict(id='evt'+str(n),type=kind,created=n,livemode=False,data=dict(object=obj))).encode()
        ts=str(trade.now())
        sig='t='+ts+',v1='+hmac.new(b'fake',ts.encode()+b'.'+payload,hashlib.sha256).hexdigest()
        self.client.call('/billing/webhook',raw=payload,sig=sig)

    def allowed(self):
        return commerce.paid(self.db,'aldrome')

    def test_renewal_failure_downgrade_and_cancellation(self):
        self.send(1,'customer.subscription.created',self.sub)
        self.assertFalse(self.allowed())
        self.send(2,'invoice.paid',self.invoice)
        self.assertTrue(self.allowed())
        self.send(4,'invoice.payment_failed',dict(self.invoice,id='inv2',amount_due=2000))
        self.send(3,'invoice.paid',self.invoice)
        self.assertFalse(self.allowed())
        self.send(5,'invoice.paid',dict(self.invoice,id='inv2'))
        self.assertTrue(self.allowed())
        self.send(6,'customer.subscription.updated',dict(self.sub,items={'data':[]}))
        self.assertFalse(self.allowed())
        self.send(7,'customer.subscription.deleted',self.sub)
        self.send(8,'customer.subscription.updated',self.sub)
        self.assertFalse(self.allowed())

    def test_out_of_order_refund_and_replay(self):
        self.send(2,'invoice.paid',self.invoice)
        self.assertFalse(self.allowed())
        self.send(1,'customer.subscription.created',self.sub)
        self.assertTrue(self.allowed())
        with patch('commerce.now',return_value=trade.now()+20000):
            self.assertFalse(self.allowed())
        for _ in range(2):
            self.send(3,'charge.refunded',dict(id='ch1',customer='cust1',amount_refunded=2000,currency='usd'))
        self.assertFalse(self.allowed())
        self.assertEqual(trade.one(self.db,"SELECT count(*) FROM payment_log WHERE invoice<>'' OR result='refund_review'")[0],2)

    def test_export_reconciliation(self):
        import billing_check,io
        self.send(2,'invoice.paid',self.invoice)
        self.send(3,'charge.refunded',dict(id='ch1',customer='cust1',amount_refunded=500,currency='usd'))
        header=','.join(billing_check.FIELDS)+'\n'
        invoice='test,evt2,invoice.paid,2,cust1,sub1,inv1,usd,2000\n'
        refund='test,evt3,charge.refunded,3,cust1,,,usd,500\n'
        def check(rows,end=4):
            return billing_check.compare(self.db,io.StringIO(header+rows),'test',1,end)
        before=self.db.total_changes
        self.assertTrue(check(invoice,3)['matched'])
        self.assertFalse(check('',2)['matched'])
        self.assertEqual(check(invoice+refund)['issues'][0]['check'],['unlinked refund'])
        self.assertEqual(check(invoice.replace('2000','1'),3)['issues'][0]['check'],['amount'])
        self.assertEqual(len(check(invoice.replace('evt2','evt7'),3)['issues']),2)
        for invalid in (invoice+invoice,invoice.replace('test','live'),invoice.replace('2000','0.2')):
            with self.assertRaises(ValueError):check(invalid)
        self.assertEqual(before,self.db.total_changes)

    def test_campaign_stays_out_of_results_and_ranking(self):
        key='/api/prices?scent=amber'
        before=self.client.call(key)
        with self.db:
            rid=trade.revision(self.db,None,'sponsor','aldrome',
                 dict(paid=True,title='Fixture sponsorship',start=str(trade.today()),end=str(trade.today())))
            trade.review(self.db,rid,2,'published','checked')
        self.assertNotIn(b'Fixture sponsorship',self.client.call('/suppliers'))
        self.send(1,'customer.subscription.created',self.sub)
        self.send(2,'invoice.paid',self.invoice)
        self.assertIn(b'Fixture sponsorship',self.client.call('/suppliers'))
        self.assertNotIn(b'Fixture sponsorship',self.client.call('/suppliers?country=Spain'))
        self.assertEqual(before,self.client.call(key))

    def test_team_member_cannot_start_checkout(self):
        with self.db:
            self.db.execute("INSERT INTO users VALUES(1,'test@example.org','disabled','supplier','aldrome',1,'{}',1,0)")
            self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(trade.digest('member'),1,trade.now()+600))
        client=Client(self,'member')
        client.post('/supplier/billing','checkout',403,consent='yes')
        with self.db:self.db.execute("INSERT INTO owners VALUES('aldrome',1)")
        client.post('/supplier/billing','checkout',422)

    def test_billing_environment_and_checkout_recovery(self):
        import io
        with self.db:
            self.db.execute("INSERT INTO users VALUES(1,'owner@example.org','disabled','supplier','aldrome',1,'{}',1,0)")
            self.db.execute("INSERT INTO owners VALUES('aldrome',1)")
            self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(trade.digest('owner'),1,trade.now()+600))
        owner=Client(self,'owner')
        with patch.dict(os.environ,PFT_PUBLIC='1',PFT_OPERATOR='Test',PFT_SUPPORT='desk@example.org',PFT_CHARGES='approved'):
            for key in ('invalid','sk_test_fixture','rk_test_fixture'):
                with patch.dict(os.environ,PFT_STRIPE_SECRET=key):
                    self.assertFalse(commerce.enabled())
            with patch.dict(os.environ,PFT_STRIPE_SECRET='sk_live_fixture',PFT_CHARGES=''):
                self.assertFalse(commerce.enabled())
        with patch.dict(os.environ,PFT_STRIPE_SECRET='rk_test_fixture'):
            self.assertTrue(commerce.enabled())
            self.assertEqual(commerce.mode(),'test')
        path='/supplier/billing'
        with patch('commerce.urlopen',side_effect=TimeoutError):
            owner.post(path,'checkout',503,consent='yes')
        for body in (b'{}',b'not json',b'{"url":"https://billing.stripe.com/wrong-flow"}'):
            with patch('commerce.urlopen',return_value=io.BytesIO(body)):
                owner.post(path,'checkout',503,consent='yes')
        with patch('commerce.urlopen',return_value=io.BytesIO(b'{"url":"https://checkout.stripe.com/session"}')):
            owner.post(path,'checkout',303,consent='yes')
            self.assertEqual(owner.headers['Location'],'https://checkout.stripe.com/session')
        self.assertFalse(self.allowed())
