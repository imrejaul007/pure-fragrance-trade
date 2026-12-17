import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from html import unescape
import directory
from test_workflows import Client
import guide_evidence
import studies


class GuideEvidence(unittest.TestCase):
    def setUp(self):
        folder=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(folder)/'test.db'))
        self.enterContext(patch.dict(os.environ,PFT_ORIGIN='https://example.org',PFT_PUBLIC='1',
                                    PFT_OPERATOR='Test',PFT_SUPPORT='desk@example.org',PFT_GUIDES=''))
        directory.seed()
        self.client=Client(self)

    def test_sources_match_visible_content_and_schema(self):
        guides=json.loads(self.client.call('/api/guides'))
        self.assertEqual(len(guides),15)
        self.assertEqual(len({g['evidence']['question'] for g in guides}),15)
        self.assertEqual({g['path'][8:] for g in guides},set(guide_evidence.BRIEFS))
        self.assertNotIn(b'/guides/',self.client.call('/sitemap.xml'))
        with patch.dict(os.environ,PFT_GUIDES='approved'):
            for row in guides:
                self.assertFalse(row['search_eligible'])
                html=self.client.call(row['path']).decode()
                graph=json.loads(re.search(r'application/ld\+json">(.*?)</script>',html)[1])['@graph']
                article=next(x for x in graph if x['@type']=='Article')
                self.assertNotIn('author',article)
                note=row['evidence']
                self.assertEqual(article['citation'],[r['url'] for r in note['sources']])
                for link in article['citation']:
                    self.assertTrue(link.startswith('https://'))
                    self.assertIn('href="'+link+'"',unescape(html))
                for key in ['question','answer','scope','source_check']:
                    self.assertIn(note[key],unescape(html))
                for anchor in ('decision','example','questions','sources'):
                    self.assertEqual(html.count('id="'+anchor+'"'),1)

    def test_all_concentrates_keep_application_on_hold(self):
        records=json.loads(self.client.call('/api/recipes'))
        self.assertEqual(len(records),10)
        self.assertEqual(len({r['assessment']['question'] for r in records}),10)
        for row in records:
            audit=row['assessment']
            self.assertFalse(row['search_eligible'])
            self.assertFalse(audit['finished_use_approved'])
            self.assertIsNone(audit['test_results'])
            self.assertEqual(sum(audit['shares']),100)
            html=self.client.call(row['path']).decode()
            self.assertIn(audit['question'],unescape(html))
            self.assertEqual(html.count('data-share='),len(row['parts']))
        for parts in (['A 50%','B 49%'],['A 30g','B 70%']):
            with self.assertRaises(ValueError):studies.review('/recipes/rose-oud-perfume',parts)
