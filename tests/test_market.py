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
        self.assertEqual(len(paths),121)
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
