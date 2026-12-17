from contextlib import closing
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import directory
import trade
from test_workflows import Client


class Pilot(TestCase):
    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(folder)/'catalogue.db'))
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='',PFT_GUIDES='',PFT_REVIEWED_OILS=''))
        directory.seed()
        self.db=self.enterContext(closing(trade.connect(directory.DB)))
        for role in ('admin','reviewer','pricing'):
            uid=self.db.execute("INSERT INTO users(email,password,role,verified,created) VALUES(?,'disabled',?,1,0)",(role+'@example.org',role)).lastrowid
            self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(trade.digest(role),uid,trade.now()+3600))
        self.db.commit()
        self.client=Client(self)

    def test_recover_quote(self):
        fields=dict(email='client@example.org',shop='aldrome',subject='Rose & Oud',application='Soap',
                    quantity='.5',unit='kg',destination='India',preference='Email',body='<brief>',consent='yes',kind='quote')
        for path in ('/request-quote','/ar/request-quote'):
            self.assertIn(b'value="edit-quote"',self.client.post(path,'preview-quote',**fields))
            edited=self.client.post(path,'edit-quote',**fields)
            self.assertIn(b'Rose &amp; Oud',edited)
            self.assertIn(b'&lt;brief&gt;',edited)
            self.assertIn(b'value="aldrome" selected',edited)
            for op in ('preview-quote','ticket'):
                for bad in (dict(quantity='.0001'),dict(body='X'*12001),dict(preference='Account thread'),
                            dict(consent=''),dict(application=''),dict(unit='pack'),dict(email='missing')):
                    error=self.client.post(path,op,422,**(fields|bad))
                    self.assertIn(b'role="alert"',error)
                    self.assertIn(b'Rose &amp; Oud',error)
                    self.assertIn(b'value="preview-quote"',error)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM tickets').fetchone()[0],0)

    def test_duplicate_and_country_review(self):
        path='/admin/suppliers'
        admin=Client(self,'admin')
        reviewer=Client(self,'reviewer')
        fields=dict(shop='',kind='profile',name='Test House',legal_name='Limited Trading Example',aliases='Test Muse, Test Bay',
                    country='uk',website='https://test.example.org',evidence='https://test.example.org/about',
                    verified_at=str(trade.today()),ships_to='USA, United States, UAE',scents='Floral')
        for bad in (dict(aliases='Aldro-me'),dict(website='https://www.aldrome.com/path'),dict(country='US/NY')):
            admin.post(path,'propose',422,**(fields|bad))
        admin.post(path,'propose',**fields)
        other=fields|dict(name='Different Shop',aliases='',legal_name='')
        admin.post(path,'propose',422,**other)
        ref=self.db.execute("SELECT id FROM revisions WHERE kind='profile'").fetchone()[0]
        reviewer.post(path,'review',303,ref=ref,decision='published',reason='Test')
        self.assertIn(b'/suppliers/test-house',self.client.call('/search?q=Limited+Trading'))
        row,=json.loads(self.client.call('/api/suppliers?name=test+bay'))
        self.assertEqual(row['country'],'United Kingdom')
        self.assertEqual(row['ships_to'],['United States','United Arab Emirates'])
        self.assertIn(b'Limited Trading Example',self.client.call('/api/suppliers.csv?name=Limited+Trading'))
        self.assertIn(b'Test Bay',self.client.call('/suppliers/test-house'))
        admin.post(path,'propose',422,**(other|dict(website='https://other.example.org',name='Test.Bay')))
        with self.db:
            ref=trade.revision(self.db,1,'profile','second-house',row|dict(slug='second-house'))
        reviewer.post(path,'review',422,ref=ref,decision='published',reason='Test')
        self.client.call('/suppliers/second-house',404)

    def test_research_agrees_with_catalogue(self):
        client=self.client
        profiles=json.loads(client.call('/api/suppliers'))
        prices=json.loads(client.call('/api/prices'))
        countries=json.loads(client.call('/api/research'))
        self.assertEqual(len(countries),14)
        self.assertEqual(sum(row['listed'] for row in countries),len(profiles))
        self.assertEqual(sum(row['historical'] for row in countries),len(prices))
        self.assertEqual(sum(row['available'] for row in countries),0)
        for row in countries:
            self.assertEqual(row['named_destination'],sum(trade.ships_to(s,row['country']) for s in profiles))
            self.assertIn(b'Across the directory',client.call(row['path']))
            self.assertIn(b'/ar/research',client.call('/ar'+row['path']))
        self.assertEqual(json.loads(client.call('/api/research?country=uk'))[0]['country'],'United Kingdom')
        for path in ('/research','/faq','/ar/research','/ar/faq'):
            self.assertIn(b'noindex',client.call(path))
        client.call('/api/research?version=bad',409)

    def test_questions_obey_publication_decisions(self):
        import research,editorial_review
        client=self.client
        self.assertEqual({'/oils/'+k for k in research.BRIEFS}|set(editorial_review.QUESTIONS),
                         {row['path'] for row in json.loads(client.call('/api/scents'))})
        faq=json.loads(client.call('/api/faq'))
        self.assertEqual(len(faq),35)
        self.assertFalse(any(r['path'].startswith('/guides/') or r['path'] in editorial_review.QUESTIONS for r in faq))
        self.assertEqual(len(json.loads(client.call('/api/faq?lang=ar'))),6)
        client.call('/api/faq?lang=x',422)
        self.assertIn(b'soft suede',client.call('/faq?q=leather'))
        self.assertIn(b'soft suede',client.call('/oils/leather'))
        self.assertIn(b'No answers found',client.call('/faq?q=impossibleword'))
        with patch.dict(os.environ,PFT_GUIDES='approved'):
            self.assertEqual(len(json.loads(client.call('/api/faq'))),50)

    def test_source_schedule_and_withdrawal(self):
        import csv,io
        path='/admin/weekly-review.csv'
        c=Client(self,'pricing')
        self.client.call(path,303)
        Client(self,'reviewer').call(path,403)
        def queue():
            return list(csv.DictReader(io.StringIO(c.call(path).decode())))
        initial=queue()
        self.assertEqual(len(initial),499)
        self.assertTrue(all(r['task']=='identify variant' and not r['observation_url'] for r in initial))
        sample=initial[0]
        date=trade.today()
        offer=[sample['scent'],sample['supplier'],sample['pack'],500,date.isoformat(),'PFT1','https://example.org/pack','available']
        with self.db:
            ref=trade.revision(self.db,1,'import',sample['supplier'],[offer])
            trade.review(self.db,ref,3,'published','test only')
        trade.tick(directory.DB)
        self.assertEqual(self.db.execute("SELECT detail FROM jobs WHERE job='weekly pack review'").fetchone()[0],'498 due for review')
        row,=[r for r in queue() if r['sku']]
        self.assertEqual(row['state'],'scheduled')
        self.assertEqual(row['observation_url'],offer[-2])
        self.assertEqual(row['revision'],str(ref))
        with patch.object(trade,'today',return_value=date+trade.timedelta(days=7)):
            self.assertEqual(next(r for r in queue() if r['sku'])['state'],'due')
        with patch.object(trade,'today',return_value=date+trade.timedelta(days=8)):
            self.assertEqual(next(r for r in queue() if r['sku'])['task'],'refresh price')
        with self.db:trade.review(self.db,ref,3,'withdrawn','test only')
        self.assertEqual(queue(),initial)

    def test_local_questions_and_scent_briefs(self):
        import research,editorial_review
        self.assertEqual(set(json.loads(self.client.call('/api/countries'))),set(research.MARKET_QUESTIONS))
        for r in json.loads(self.client.call('/api/research')):
            for lang,prefix in enumerate(('','/ar')):
                self.assertIn(research.MARKET_QUESTIONS[r['country']][lang],self.client.call(prefix+r['path']).decode())
        pairs={'/oils/'+key:pair for key,pair in research.BRIEFS.items()}|editorial_review.QUESTIONS
        self.assertEqual(len(set(q for q,a in pairs.values())),30)
        for path,(question,answer) in pairs.items():
            page=self.client.call(path).decode()
            for item in (question,answer,'Set a price alert','Explore this family','No merchant SKU on file'):
                self.assertIn(item,page)
