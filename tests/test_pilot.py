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
