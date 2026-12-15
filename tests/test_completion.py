import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import directory
from trade import connect, digest, now, today, timedelta, one
from test_workflows import Client


class Completion(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(directory,'DB',Path(tmp.name)/'catalog.db'))
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='1',PFT_ORIGIN='https://example.org',
            PFT_OPERATOR='Release fixture',PFT_SUPPORT='team@example.org',PFT_SMTP_HOST='',
            PFT_GUIDES='',PFT_REVIEWED_OILS=''))
        directory.seed()
        self.db=connect(directory.DB)
        self.addCleanup(self.db.close)
        with self.db:
            for name,role,shop in [('admin','admin',''),('editor','reviewer',''),('buyer','buyer',''),
                                   ('other','buyer',''),('vendor','supplier','aldrome'),('second','supplier','aromantic')]:
                uid=self.db.execute("INSERT INTO users(email,password,role,shop,verified,created) VALUES(?,?,?,?,1,?)",
                    (name+'@example.org','disabled',role,shop,now())).lastrowid
                self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(name),uid,now()+7200))
                setattr(self,name,Client(self,name))
        self.guest=Client(self)

    def test_release_decisions(self):
        from editorial_review import QUESTIONS
        for path,(question,_) in QUESTIONS.items():
            self.assertIn(question.encode(),self.guest.call(path))
            self.assertIn('noindex',self.guest.headers['X-Robots-Tag'])
        path='/admin/visibility'
        for item in ('/oils/banana','/privacy'):
            args=dict(item=item,text='Reviewed release example.',decision='release',
                      evidence='https://example.org/evidence',due=str(today()+timedelta(days=4)))
            self.buyer.post(path,'release-proposal',403,**args)
            self.editor.post(path,'release-proposal',**args)
            ref=one(self.db,'SELECT id FROM revisions WHERE subject=?',item)[0]
            data=dict(ref=ref,reason='Fixture',decision='published')
            self.editor.post(path,'review',422,**data)
            self.admin.post(path,'review',303,**data)
            self.assertIn(item.encode(),self.guest.call('/sitemap.xml'))
            self.assertIn(b'Reviewed release example.',self.guest.call(item))
            self.assertNotIn('X-Robots-Tag',self.guest.headers)
            with patch('editorial_review.today',return_value=today()+timedelta(days=5)):
                self.assertNotIn(item.encode(),self.guest.call('/sitemap.xml'))
                self.assertNotIn(b'Reviewed release example.',self.guest.call(item))
            self.admin.post(path,'review',303,ref=ref,reason='Revert',decision='withdrawn')
            self.assertNotIn(b'Reviewed release example.',self.guest.call(item))

    def test_search_and_pages(self):
        for term in ('aldrome+india','white+tea','floral+india'):
            hits=json.loads(self.guest.call('/api/search?q='+term))
            self.assertTrue(hits)
            page=self.guest.call('/search?q='+term)
            for hit in hits:self.assertIn(hit['url'].encode(),page)
        self.guest.call('/api/prices?limit=5')
        self.assertIn('page=2',self.guest.headers['Link'])
        self.guest.call('/api/prices?page=0',422)
        self.guest.call('/api/prices?from=2026-01-01&to=2025-01-01',422)
        self.assertEqual(self.guest.call('/api/prices?to=2025-01-01'),b'[]')
