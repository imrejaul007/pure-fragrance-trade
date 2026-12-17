import csv
import io
import json
import os
from collections import Counter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import directory
import trade
from reconciliation import CANDIDATES, RESEARCH
from test_workflows import Client


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.dbfile=Path(cls.tmp.name)/'catalog.db'
        cls.settings=patch.object(directory,'DB',cls.dbfile)
        cls.settings.start()
        directory.seed()
        cls.db=trade.connect(cls.dbfile)
        with cls.db:
            for role in ('pricing','buyer'):
                uid=cls.db.execute('INSERT INTO users(email,password,verified,role,created) VALUES(?,?,1,?,0)',(role+'@example.org','disabled',role)).lastrowid
                cls.db.execute('INSERT INTO sessions VALUES(?,?,?)',(trade.digest(role),uid,trade.now()+3600))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.settings.stop()
        cls.tmp.cleanup()

    def test_evidence_scope(self):
        c=Client(self)
        profiles=json.loads(c.call('/api/suppliers'))
        rows={r['slug']:r for r in csv.DictReader(io.StringIO(c.call('/api/suppliers.csv').decode()))}
        for shop in profiles:
            source=shop['source_check']
            self.assertEqual(rows[shop['slug']]['source_url'],source['url'])
            self.assertEqual(trade.url(source['url']),source['url'])
            self.assertTrue(source['note'])
        self.assertEqual(sum(not s['verified_at'] for s in profiles),19)
        self.assertIn(b'What the source shows',c.call('/suppliers/candle-deli'))
        self.assertIn(b'Enquiries paused',c.call('/suppliers?proof=Enquiries+paused'))
        self.assertNotIn(b'value="bitter-creek"',c.call('/request-quote'))
        self.assertIn(b'unavailable for direct enquiries',c.call('/request-quote?shop=bitter-creek'))
        with patch.dict(os.environ,PFT_ORIGIN='https://example.org',PFT_SUPPORT='desk@example.org',PFT_OPERATOR='Test',PFT_PUBLIC='1'):
            self.assertNotIn(b'bitter-creek',c.call('/sitemap.xml'))
            self.assertIn(b'noindex',c.call('/suppliers/bitter-creek'))
        for op in ('preview-quote','ticket'):
            c.post('/request-quote',op,422,kind='quote',shop='bitter-creek',subject='test',email='fixture@example.org',
                   quantity='4',unit='g',application='soap',destination='USA',preference='Email',consent='yes')

    def test_supplier_worksheet(self):
        from datetime import date
        from supplier_review import check, FIELDS
        path='/admin/supplier-review.csv'
        Client(self).call(path,303)
        Client(self,'buyer').call(path,403)
        rows=list(csv.DictReader(io.StringIO(Client(self,'pricing').call(path).decode())))
        self.assertEqual(len(rows),61*len(FIELDS))
        self.assertEqual([bool(r['profile_date']) for r in rows],[False]*95+[True]*210)
        self.assertTrue(all(r['source_url'] and r['link_checked'] and not r['reviewer'] for r in rows))
        today=date(2026,12,18)
        answers=[dict(r,reviewer='Fixture',finding='unknown',notes='Missing confirmation',
                      observed_on='2026-12-18',evidence_url='https://example.org/') for r in rows]
        self.assertEqual(check(rows,reversed(answers),today),305)
        for invalid in (answers[:-1],answers+answers[:1],rows):
            with self.assertRaises(ValueError):check(rows,invalid,today)
        for change in (dict(field='other'),dict(listed='altered'),dict(observed_on='2026-12-19'),
                       dict(evidence_url='http://example.org'),dict(reviewer='  ')):
            with self.assertRaises(ValueError):check(rows,[dict(answers[0],**change)]+answers[1:],today)

    def test_source_queue(self):
        path='/admin/pack-review.csv'
        Client(self).call(path,303)
        Client(self,'buyer').call(path,403)
        client=Client(self,'pricing')
        client.call('/admin/sources?shop=flaming-candle')
        rows=list(csv.DictReader(io.StringIO(client.call(path).decode())))
        self.assertEqual(len(rows),len(directory.load('prices')))
        self.assertEqual(len(CANDIDATES),len(RESEARCH['rows']))
        self.assertEqual(set(CANDIDATES),{(r['supplier'],r['scent']) for r in rows})
        self.assertEqual(Counter(r['followup_result'] for r in rows),{
            'discontinued':5,'amount consistent':303,'amount changed':29,
            'unconfirmed pack':134,'ambiguous or promotional amount':28})
        self.assertEqual({r['followup_date'] for r in rows},{'2026-12-17'})
        self.assertTrue(all(r['supplier']=='candlescience' and r['scent']=='/oils/cinnamon'
                            for r in rows if r['followup_result']=='discontinued'))
        self.assertIn(b'Red Hot Cinnamon',client.call('/admin/sources?followup=discontinued'))
        client.call('/data/pack-checks.json',404)
        print('Candidate coverage:',len(CANDIDATES),dict(Counter(x['review'] for x in rows)))
        merchants={r['slug']:urlsplit(r['website']).hostname.removeprefix('www.') for r in directory.load('fragrance-oil-suppliers')['suppliers']}
        for r in rows:
            self.assertEqual(urlsplit(trade.url(r['candidate_url'])).hostname.removeprefix('www.'),merchants[r['supplier']])
            self.assertFalse(r['current_skus'])
        self.assertEqual(client.call('/api/prices?status=available'),b'[]')
        client.call('/data/merchant-research.json',404)

    def test_rejected_feed_does_not_reappear(self):
        folder=self.dbfile.parent/'inbox'
        folder.mkdir(exist_ok=True)
        path=folder/'aldrome.csv'
        path.write_text('sku,scent,pack,price_usd,checked,url,status\nROW1,/oils/rose,4 oz,9.99,2020-01-01,https://example.org/x,available')
        trade.tick(self.dbfile)
        ref=self.db.execute("SELECT id FROM revisions WHERE kind='import'").fetchone()[0]
        with self.db:trade.review(self.db,ref,1,'rejected','fixture')
        trade.tick(self.dbfile)
        self.assertEqual(self.db.execute("SELECT count(*) FROM revisions WHERE kind='import'").fetchone()[0],1)
        def job():return self.db.execute("SELECT detail FROM jobs WHERE job='Feed aldrome'").fetchone()[0]
        self.assertIn('rejected',job())
        self.assertIn('stale data',job())
        path.unlink()
        trade.tick(self.dbfile)
        self.assertIn('Missing feed',job())

    def test_duplicate_seed(self):
        read=directory.load
        def duplicate(k):
            rows=read(k)
            return rows+rows[:1] if k=='prices' else rows
        with patch.object(directory,'load',side_effect=duplicate), self.assertRaisesRegex(ValueError,'Duplicate historical'):
            directory.seed()
