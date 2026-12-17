import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import directory
from trade import connect, init, review, revision, validate_import, today
from test_workflows import Client
import json


class RecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.catalogue = Path(cls.temp.name) / 'test.db'
        cls.setting = patch.object(directory, 'DB', cls.catalogue)
        cls.setting.start()
        directory.seed()

    @classmethod
    def tearDownClass(cls):
        cls.setting.stop()
        cls.temp.cleanup()

    def test_query_contract(self):
        client = Client(self)
        self.assertEqual(client.call('/api/prices?scent=Amber'), client.call('/api/prices?scent=amber'))
        self.assertEqual(json.loads(client.call('/api/prices?scent=unknown')), [])
        self.assertEqual(client.headers['X-Filter-Result'], 'unknown-scent')
        self.assertIn('endpoints',json.loads(client.call('/api')))
        self.assertEqual(client.call('/api/suppliers?ships=UAE'), b'[]')
        self.assertTrue(json.loads(client.call('/api/suppliers?ships=India')))
        for item in json.loads(client.call('/api/prices?unit=fl+oz')):
            self.assertEqual(item['measurement'], 'volume')
            self.assertFalse(item['current'])
            self.assertFalse(item['ifra_candle'])

    def test_variant_replacement_and_history(self):
        client = Client(self)
        header = 'sku,scent,pack,price_usd,checked,url,status\n'
        def record(sku,price):
            return f'{sku},/oils/amber,16.0 oz,{price},{today()},https://example.org/{sku},available'
        def apply(db, rows):
            payload = validate_import(header+'\n'.join(rows),'aldrome',{'/oils/amber'})
            ref = revision(db,None,'import','aldrome',payload)
            review(db,ref,2,'published','fixture')
            return ref
        db=connect(self.catalogue)
        self.addCleanup(db.close)
        with db:
            db.execute("INSERT OR IGNORE INTO users(id,email,password,created) VALUES(2,'reviewer@example.org','unused',0)")
            first=apply(db,[record('T1',12),record('T2',14)])
            second=apply(db,[record('T1',15)])
        def prices(history=''):
            return json.loads(client.call('/api/prices'+history+'?supplier=aldrome&scent=Amber'))
        self.assertEqual({x['sku']:x['price_cents'] for x in prices()},{'T1':1500,'T2':1400})
        self.assertEqual(len(prices('/history')),3)
        self.assertEqual(sum(x['current'] for x in prices('/history')),2)
        self.assertIn(b'$15.00',client.call('/oils/amber'))
        with db:review(db,second,2,'withdrawn','fixture')
        self.assertEqual(len(prices('/history')),2)
        with db:review(db,first,2,'withdrawn','fixture')

    def test_upgrade_preserves_offers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'catalogue.db'
            db=connect(path,initialize=True)
            with db:
                db.execute("CREATE TABLE offers(revision INTEGER,scent TEXT,supplier TEXT,pack TEXT,cents INTEGER,date TEXT,sku TEXT,url TEXT,status TEXT,PRIMARY KEY(revision,scent,supplier,pack))")
                db.execute("INSERT INTO offers VALUES(NULL,'/oils/amber','aldrome','2 oz',100,'2026-01-01','A','https://example.org','available')")
            db.close()
            init(path)
            init(path)
            db=connect(path)
            self.addCleanup(db.close)
            self.assertEqual(db.execute('SELECT sku FROM offers').fetchone()[0],'A')

    def test_operator_queue_and_retries(self):
        client=Client(self)
        config=dict(PFT_ORIGIN='https://example.org',PFT_SUPPORT='desk@example.org',
                    PFT_SMTP_HOST='test.invalid',PFT_SENDER='noreply@example.org')
        with patch.dict('os.environ',config):
            for _ in range(2):
                client.post('/contact','ticket',kind='contact',email='buyer@example.org',
                            consent='yes',nonce='fixture-contact',subject='Price',body='Test question')
        db=connect(self.catalogue)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT count(*) FROM tickets WHERE nonce='fixture-contact'").fetchone()[0],1)
        self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE recipient='desk@example.org' AND state='queued'").fetchone()[0],1)

    def test_consent(self):
        client=Client(self)
        db=connect(self.catalogue)
        self.addCleanup(db.close)
        client.post('/events','event',route='/oils/amber',event='pack change')
        self.assertEqual(db.execute("SELECT count(*) FROM events WHERE event='pack change'").fetchone()[0],0)
        client.post('/cookies','metrics',303,choice='yes')
        client.post('/events','event',route='/oils/amber',event='pack change')
        self.assertEqual(db.execute("SELECT count FROM events WHERE event='pack change'").fetchone()[0],1)

    def test_delivered_cost_uses_stable_record(self):
        import re
        client=Client(self)
        path='/oils/amber?size=16&unit=oz'
        body=client.call(path).decode()
        key=re.search(r'name="choice"><option value="([a-f0-9]+)"',body)[1]
        result=client.call(path+'&choice='+key+'&shipping=1&tax=2')
        self.assertIn(b'Estimated delivered total $34.47',result)
        missing=client.call(path+'&choice=old&shipping=1&tax=2')
        self.assertNotIn(b'Estimated delivered total',missing)
        self.assertIn(b'record has changed',missing)
