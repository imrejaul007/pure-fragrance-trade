import json
import unittest
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
import directory as app
import portal

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets=set()
    def handle_starttag(self,tag,attrs):
        if tag in ('img','a','script','link'):
            for key,url in attrs:
                if key in ('href','src') and url.startswith('/'):
                    self.targets.add(urlparse(url).path)

class DirectoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.previous=app.DB
        app.DB=Path(cls.temp.name)/'db.sqlite3'
        app.seed()
        app.seed()
    @classmethod
    def tearDownClass(cls):
        app.DB=cls.previous
        cls.temp.cleanup()
    def request(self,url,status=200,method='GET'):
        p=urlparse(url)
        def check(s,h):
            self.assertEqual(int(s[:3]),status,url)
        return b''.join(app.application({'PATH_INFO':p.path,'REQUEST_METHOD':method,'QUERY_STRING':p.query},check))
    def test_database(self):
        with closing(sqlite3.connect(app.DB)) as db:
            self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')
            self.assertEqual(db.execute('select count(*) from imports').fetchone()[0],1)
            self.assertEqual(db.execute('select count(*) from internal_links').fetchone()[0],len(app.load('links')))
            self.assertEqual(db.execute('select count(*) from prices where approx=1').fetchone()[0],sum('≈' in row['per unit'] for row in app.load('prices')))
    def test_public_pages(self):
        urls=[i['path']for i in app.load('pages')]+['/drafts','/audit.html']
        self.assertEqual(len(set(urls)),166)
        for url in urls:
            if url=='/audit.html':
                self.request(url,303)
                continue
            text=self.request(url).decode()
            self.assertIn('<h1',text)
            self.assertNotIn('[[supplier:',text)
            self.assertNotIn('googletagmanager.com',text)
            links=Links()
            links.feed(text)
            self.assertEqual(links.targets-portal.PATHS-portal.ASSETS.keys()-{'/ar','/api','/api/suppliers','/api/suppliers.csv','/api/prices.csv'},set(),url)
    def test_form_coverage(self):
        count=0
        for row in app.load('pages'):
            op=row['forms']
            expected={'/rfq':'href="/request-quote?', '/contact':'value="ticket"', '/suppliers/claim':'value="ticket"', '/subscribe':'value="updates"', '/shop/waitlist':'value="waitlist"'}.get(op)
            if op.endswith('/alert'):expected='value="alert"'
            if expected:
                self.assertIn(expected.encode(),self.request(row['path']),row['path'])
                count+=1
        self.assertEqual(count,148)
    def test_endpoints(self):
        for url,total in [('/api/suppliers',61),('/api/suppliers?country=india',6),('/api/prices',499),('/api/prices?scent=lavender',22),('/api/scents',30),('/api/prices?scent=unknown',0)]:
            self.assertEqual(len(json.loads(self.request(url))),total)
        self.assertEqual(json.loads(self.request('/healthz'))['prices'],499)
        self.assertEqual(self.request('/oils/',308,'HEAD'),b'')
        self.request('/drafts',405,'POST')
        self.request('/../../directory.py',404)
        self.request('/var/pure-fragrance-trade.sqlite3',404)
    def test_landing(self):
        self.assertIn(b'Pure Fragrance Trade',self.request('/'))
        self.assertIn(b'400 oz pack',self.request('/oils'))
        self.request('/audit.html',303)

if __name__=='__main__':
    unittest.main()
