import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree
import directory
import trade
from test_workflows import Client


class DiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)/'catalogue.db'
        cls.setting=patch.object(directory,'DB',cls.path)
        cls.setting.start()
        directory.seed()

    @classmethod
    def tearDownClass(cls):
        cls.setting.stop()
        cls.tmp.cleanup()

    def setUp(self):
        config=patch.dict(os.environ,PFT_PUBLIC='1',PFT_ORIGIN='https://example.org',
                          PFT_OPERATOR='Fixture',PFT_SUPPORT='test@example.org',PFT_GUIDES='')
        config.start()
        self.addCleanup(config.stop)
        self.client=Client(self)

    def test_archived_routes_get_original_distinct_metadata(self):
        from html import unescape
        from portal import load
        from editorial_review import QUESTIONS
        records=load('pages')
        self.assertEqual([sum(flag in row['review'] for row in records)
                          for flag in ('Duplicate title','Review title length','Review snippet length')],[2,70,6])
        self.assertEqual({r['path'] for r in records if r['robots']!='default'},set(QUESTIONS))
        titles=set()
        descriptions=set()
        with patch.dict(os.environ,PFT_REVIEWED_OILS=','.join(QUESTIONS),PFT_GUIDES='approved'):
            sitemap=self.client.call('/sitemap.xml')
            for row in records:
                path=row['path']
                raw=self.client.call(path).decode()
                title=unescape(re.search(r'<title>(.*?)</title>',raw)[1])
                desc=unescape(re.search(r'<meta name="description" content="([^"]*)"',raw)[1])
                for value,seen,limit in [(title,titles,60),(desc,descriptions,160)]:
                    self.assertTrue(value.strip(),path)
                    self.assertLessEqual(len(value),limit,path)
                    self.assertNotIn(value,seen,path)
                    seen.add(value)
                self.assertNotEqual(title,row['title'],path)
                if path in QUESTIONS:
                    self.assertNotIn(path.encode(),sitemap)
                    self.assertIn('noindex',self.client.headers['X-Robots-Tag'])
                    self.assertIn(QUESTIONS[path][0],unescape(raw))

    def test_scope(self):
        c=self.client
        self.assertIn(b'Allow: /',c.call('/robots.txt'))
        self.assertNotIn('X-Robots-Tag',c.headers)
        c.call('/oils/amber/?size=16',308)
        self.assertEqual(c.headers['Location'],'/oils/amber?size=16')
        for route in ('/oils/amber?size=16','/recipes','/pricing','/shop','/drafts','/ar','/guides/what-is-ifra'):
            self.assertIn(b'noindex',c.call(route))
            self.assertIn('noindex',c.headers['X-Robots-Tag'])
        with patch.dict(os.environ,PFT_PUBLIC='0'):
            self.assertIn(b'Disallow: /',c.call('/robots.txt'))
            self.assertIn(b'noindex',c.call('/'))
            self.assertEqual(len(ElementTree.fromstring(c.call('/sitemap.xml'))),0)

    def test_answer_and_feed_discovery(self):
        body=self.client.call('/faq').decode()
        graph=json.loads(re.search(r'application/ld\+json">(.*?)</script>',body)[1])['@graph']
        answers=next(item['mainEntity'] for item in graph if item['@type']=='FAQPage')
        self.assertTrue(answers)
        from html import unescape
        for answer in answers:
            self.assertIn(answer['name'],unescape(body))
            self.assertIn(answer['acceptedAnswer']['text'],unescape(body))
            self.assertIn('id="'+answer['@id'].split('#')[-1]+'"',body)
        for path,api in [('faq','faq'),('research','research'),('suppliers','suppliers'),('oils','scents')]:
            self.assertIn('href="https://example.org/api/'+api+'"',self.client.call('/'+path).decode())
        self.assertNotIn(b'FAQPage',self.client.call('/faq?q=pack'))

    def test_metadata(self):
        for path,kind in [('/data','Dataset'),('/suppliers','ItemList'),('/suppliers/aldrome','Organization')]:
            body=self.client.call(path).decode()
            graph=json.loads(re.search(r'application/ld\+json">(.*?)</script>',body)[1])['@graph']
            self.assertEqual(graph[-1]['@type'],kind)
            self.assertTrue(any(x['@type']=='BreadcrumbList' for x in graph))
            self.assertIn('og:description',body)
            self.assertNotIn('X-Robots-Tag',self.client.headers)
        self.assertIn(b'6 matches',self.client.call('/suppliers?country=india'))

    def test_suspension_updates_all_public_surfaces(self):
        c=self.client
        db=trade.connect(self.path)
        self.addCleanup(db.close)
        with db:
            ref=trade.revision(db,None,'profile','aldrome',{'status':'suspended'})
            trade.review(db,ref,2,'published','fixture')
        try:
            self.assertNotIn(b'/suppliers/aldrome',c.call('/sitemap.xml'))
            self.assertNotIn(b'aldrome',c.call('/api/suppliers'))
            self.assertNotIn(b'aldrome',c.call('/api/suppliers.csv'))
            c.call('/suppliers/aldrome',404)
        finally:
            with db:trade.review(db,ref,2,'withdrawn','fixture')
        self.assertIn(b'/suppliers/aldrome',c.call('/sitemap.xml'))

    def test_dated_guide(self):
        c=self.client
        guide='/guides/what-is-ifra'
        db=trade.connect(self.path)
        self.addCleanup(db.close)
        now=trade.today()
        with db:
            ref=trade.revision(db,None,'article',guide,dict(byline='Test Author',text='Checked example',
                evidence='https://example.org/reference',release=str(now),due=str(now+trade.timedelta(days=5))))
            trade.review(db,ref,2,'published','fixture')
        try:
            self.assertIn(guide.encode(),c.call('/sitemap.xml'))
            self.assertIn(b'dateModified',c.call(guide))
            with patch.object(trade,'today',return_value=now+trade.timedelta(days=7)),patch('portal.today',return_value=now+trade.timedelta(days=7)):
                self.assertNotIn(guide.encode(),c.call('/sitemap.xml'))
                self.assertNotIn(b'Checked example',c.call(guide))
        finally:
            with db:trade.review(db,ref,2,'withdrawn','fixture')

    def test_cache(self):
        def get(tag=None):
            result={}
            body=b''.join(directory.application(dict(REQUEST_METHOD='GET',PATH_INFO='/app.css',HTTP_IF_NONE_MATCH=tag),
                lambda status,headers:result.update(status=status,headers=dict(headers))))
            return result,body
        result,body=get()
        self.assertTrue(body)
        cached,body=get(result['headers']['ETag'])
        self.assertTrue(cached['status'].startswith('304'))
        self.assertFalse(body)

    def test_new_listing_enters_directory_without_static_page(self):
        c=self.client
        db=trade.connect(self.path)
        self.addCleanup(db.close)
        record=dict(slug='test-listing',status='active',name='Fixture Listing',city='Sample',
                    country='Denmark',verified_at='',website='https://example.org',
                    min_order_qty='',ships_to=[],scents=['Floral'],certifications=[],delist_reason='')
        with db:
            ref=trade.revision(db,None,'profile',record['slug'],record)
            trade.review(db,ref,2,'published','fixture')
        try:
            for path in ('/suppliers/test-listing','/suppliers-in/denmark'):
                self.assertIn(path.encode(),c.call('/sitemap.xml'))
                self.assertIn(b'Fixture Listing',c.call(path))
                self.assertNotIn('X-Robots-Tag',c.headers)
            self.assertIn(b'Fixture Listing',c.call('/api/suppliers.csv'))
        finally:
            with db:trade.review(db,ref,2,'withdrawn','fixture')
        self.assertNotIn(b'/suppliers/test-listing',c.call('/sitemap.xml'))

    def test_release_probe(self):
        from launch import verify_public
        def fetch(url):
            data=self.client.call(url).decode()
            return data,self.client.headers.get('X-Robots-Tag','')
        result=verify_public(fetch)
        self.assertIn('/data',result['verified_pages'])
        def bad(url):
            body,header=fetch(url)
            return body,'noindex' if url.endswith('/data') else header
        with self.assertRaisesRegex(ValueError,'Check public HTML'):verify_public(bad)
        with patch.dict(os.environ,PFT_PUBLIC='0'),self.assertRaisesRegex(ValueError,'crawler'):verify_public(fetch)

    def test_probe_rejects_malformed_or_wrong_page_graph(self):
        from launch import verify_public
        def fetch(url):
            html=self.client.call(url).decode()
            header=self.client.headers.get('X-Robots-Tag','')
            if url.endswith('/'):
                html=html.replace('application/ld+json">','application/ld+json">invalid ')
            return html,header
        with self.assertRaisesRegex(ValueError,'Invalid structured data at /'):
            verify_public(fetch)
