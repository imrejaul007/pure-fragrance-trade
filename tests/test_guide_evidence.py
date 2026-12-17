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
        for field in ('title','text'):
            self.assertEqual(len({r['evidence']['case'][field] for r in guides}),15)
        paragraphs=[t for g in guides for tag,t in g['body'] if tag=='p']
        self.assertEqual(len(set(paragraphs)),len(paragraphs))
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
                for value in note['case'].values():self.assertIn(value,unescape(html))
                for anchor in ('decision','example','case','questions','sources'):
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

    def test_minimum_scope_and_translated_evidence(self):
        from supplier_terms import minimum,matches
        import io,csv
        self.assertEqual(minimum('1 kg'),minimum('1000g'))
        self.assertEqual(minimum('0.1 L'),minimum('100 ml'))
        self.assertNotEqual(minimum('10ml'),minimum('10g'))
        self.assertFalse(matches({'min_order_qty':'110ml'},'10ml'))
        for raw in ('','0g','1 oz','No minimum order value','10ml sample, 100ml standard','5–25 kg'):
            self.assertIsNone(minimum(raw)['minimum_quantity'])
        shops=json.loads(self.client.call('/api/suppliers'))
        rows={s['slug']:s for s in csv.DictReader(io.StringIO(self.client.call('/api/suppliers.csv').decode()))}
        self.assertEqual(len(shops),61)
        for shop in shops:
            record=rows[shop['slug']]
            for field in ('min_order_qty','minimum_type','minimum_unit','minimum_quantity','buyer_summary','buyer_summary_ar'):
                self.assertEqual(record[field],shop[field] or '')
            for prefix in ('','/ar'):
                html=unescape(self.client.call(prefix+'/suppliers/'+shop['slug']).decode())
                summary=shop['buyer_summary_ar' if prefix else 'buyer_summary']
                self.assertIn(summary,html)
                self.assertIn(shop['name'],summary)
                self.assertIn(shop['source_check']['url'],html)
                self.assertIn(shop['min_order_qty'],html)
        kg=json.loads(self.client.call('/api/suppliers?moq=1000+g'))
        self.assertTrue(kg)
        self.assertTrue(all(x['min_order_qty']=='1 kg' for x in kg))

    def test_summary_tracks_reviewed_pack_and_withdrawal(self):
        from contextlib import closing
        import trade
        def summaries():
            rows=json.loads(self.client.call('/api/suppliers'))
            self.assertEqual(len({r['buyer_summary'] for r in rows}),61)
            self.assertEqual(len({r['buyer_summary_ar'] for r in rows}),61)
            return {r['slug']:r for r in rows}
        initial=summaries()
        self.assertIn('paused',initial['bitter-creek']['buyer_summary'])
        self.assertNotIn('available pack listing',initial['aldrome']['buyer_summary'])
        version=self.client.headers['X-Result-Version']
        with closing(trade.connect(directory.DB)) as db:
            with db:
                db.execute("INSERT INTO users(id,email,password,verified,role,created) VALUES(2,'test@example.org','unused',1,'admin',0)")
                data=trade.validate_import('sku,scent,pack,price_usd,checked,url,status\n'+
                    f'A1,/oils/amber,16 oz,15,{trade.today()},https://example.org/item,available','aldrome',{'/oils/amber'})
                ref=trade.revision(db,None,'import','aldrome',data)
                trade.review(db,ref,2,'published','sample')
            self.client.call('/api/suppliers.csv?version='+version,409)
            row=summaries()['aldrome']
            self.assertIn('1 available pack listing.',row['buyer_summary'])
            self.assertNotEqual(row['buyer_summary_ar'],initial['aldrome']['buyer_summary_ar'])
            with db:trade.review(db,ref,2,'withdrawn','revert')
            self.assertEqual(summaries()['aldrome'],initial['aldrome'])
