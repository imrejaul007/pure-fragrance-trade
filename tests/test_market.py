from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import directory
import market
import portal
from test_workflows import Client


class Market(unittest.TestCase):
    def setUp(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(tmp)/'market.db'))
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='1',PFT_ORIGIN='https://example.org',
                                     PFT_OPERATOR='Test',PFT_SUPPORT='test@example.org'))
        directory.seed()
        self.client=Client(self)

    def test_language_pairs(self):
        paths=[p for p in portal.PATHS if p.startswith('/ar/') and '{' not in p]+['/ar']
        self.assertEqual(len(paths),124)
        for p in paths:
            data=self.client.call(p).decode()
            self.assertIn('lang="ar" dir="rtl"',data,p)
            self.assertIn('noindex',self.client.headers['X-Robots-Tag'])
            self.assertIn('href="'+(market.ENGLISH.get(p,p[3:] or '/'))+'">EN</a>',data,p)
        self.assertNotIn('example.org/ar/',self.client.call('/sitemap.xml').decode())
        self.assertIn('href="/ar/oils/lavender">عربي</a>',self.client.call('/oils/lavender').decode())
        self.client.call('/ar/oils/unknown',404)

    def test_filters(self):
        from urllib.parse import urlencode
        data=self.client.call('/ar/oils?'+urlencode({'q':'الخزامى'})).decode()
        self.assertIn('/ar/oils/lavender',data)
        self.assertNotIn('/ar/oils/rose',data)
        data=self.client.call('/ar/suppliers?country=India')
        self.assertIn(b'Aldrome',data)
        self.assertNotIn(b'CandleScience',data)
        self.assertIn(b'0 UAE-based listings',self.client.call(market.UAE))
        self.assertNotIn(b'request-quote?shop=bitter-creek',self.client.call('/ar/suppliers/bitter-creek'))

    def test_quotation_with_consent_and_edit(self):
        from contextlib import closing
        import trade
        p='/ar/request-quote'
        client=self.client
        self.assertIn('الخزامى',client.call(p+'?item=/oils/lavender').decode())
        self.assertNotIn(b'name="email"',client.call(p+'?shop=bitter-creek'))
        fields=dict(shop='aldrome',subject='ورد',email='buyer@example.org',application='شموع',
                    destination='الهند',quantity='2',unit='kg',preference='Email',body='عينة',kind='quote')
        client.post(p,'preview-quote',422,**fields)
        client.post(p,'ticket',422,**fields)
        fields['consent']='yes'
        data=client.post(p,'preview-quote',**fields).decode()
        self.assertIn('Aldrome',data)
        self.assertIn('تعديل الطلب',data)
        self.assertIn('value="ورد"',client.post(p,'edit-quote',**fields).decode())
        with closing(trade.connect(directory.DB)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM tickets').fetchone()[0],0)
            fields['nonce']=trade.token()
            self.assertIn('رقم الطلب',client.post(p,'ticket',**fields).decode())
            self.assertIn('مسبقاً',client.post(p,'ticket',**fields).decode())
            self.assertEqual([tuple(x) for x in db.execute('SELECT shop,subject FROM tickets')],[('aldrome','ورد')])

    def test_filters_survive_language_change(self):
        body=self.client.call('/ar/oils/amber?unit=oz&size=16')
        self.assertIn(b'31.47',body)
        self.assertNotIn(b'400 oz',body)
        self.assertIn(b'/oils/amber?unit=oz&amp;size=16',body)
        self.assertIn(b'/ar/oils/amber?unit=oz&amp;size=16',self.client.call('/oils/amber?unit=oz&size=16'))
        self.assertIn(b'/suppliers?ships=UAE&amp;proof=Dated',self.client.call('/ar/suppliers?ships=UAE&proof=Dated'))

    def test_local_guidance_and_record_links(self):
        import arabic_buying
        import trade
        from html import escape
        self.assertEqual(set(market.NAMES),set(arabic_buying.OILS))
        self.assertEqual(len(set(arabic_buying.OILS.values())),30)
        self.assertEqual(set(market.FAMILIES),set(arabic_buying.FAMILIES))
        for key,brief in arabic_buying.OILS.items():
            body=self.client.call('/ar/oils/'+key).decode()
            self.assertIn(brief,body)
            self.assertIn('href="/ar/scents/',body)
            self.assertIn('عدد العروض الحالية 0',body)
        for family,brief in arabic_buying.FAMILIES.items():
            self.assertIn(brief,self.client.call('/ar/scents/'+family.lower()).decode())
        for key,source in trade.SOURCE_CHECKS.items():
            self.assertIn(escape(source['url']),self.client.call('/ar/suppliers/'+key).decode())

    def test_local_research_is_separate_from_quotes(self):
        for path in (market.UAE,'/ar/uae'):
            page=self.client.call(path).decode()
            for name,link,en,ar in market.RESEARCH:
                self.assertIn(link,page)
                self.assertIn(ar if path.startswith('/ar/') else en,page)
            self.assertIn('8605610001137',page)
            self.assertIn('noindex',self.client.headers['X-Robots-Tag'])
