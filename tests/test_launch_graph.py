"""Inject isolated launch mistakes into real rendered directory pages."""
from functools import lru_cache
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import directory
from launch import verify_public
from test_workflows import Client

class LaunchGraph(unittest.TestCase):
    def test_detects_template_and_navigation_regressions(self):
        root=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(root)/'cat.db'))
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='1',PFT_OPERATOR='Example',
            PFT_ORIGIN='https://example.org',PFT_SUPPORT='support@example.org',PFT_GUIDES='approved'))
        directory.seed()
        client=Client(self)
        @lru_cache(None)
        def fetch(url):
            body=client.call(url).decode()
            return body,client.headers.get('X-Robots-Tag','')
        report=verify_public(fetch)
        self.assertGreater(report['internal_pairs'],report['sitemap_entries'])
        self.assertGreater(report['fragment_links'],0)
        self.assertGreater(report['maximum_depth'],0)
        for error,change in [
            ('duplicate title',lambda page:re.sub('<title>.*?</title>','<title>Shared</title>',page)),
            ('Empty main heading',lambda page:re.sub('<h1>.*?</h1>','<h1> </h1>',page)),
            ('Social metadata',lambda page:page.replace('property="og:url"','property="og:wrong"')),
            ('Missing fragment',lambda page:page+'<a href="/data#missing-heading">Source</a>'),
            ('Unreachable sitemap',lambda page:page.replace('href="/suppliers/aldrome"','href="/suppliers"'))
        ]:
            def broken(url):
                body,header=fetch(url)
                return (change(body) if '<html' in body else body),header
            with self.subTest(error=error),self.assertRaisesRegex(ValueError,error):
                verify_public(broken)
