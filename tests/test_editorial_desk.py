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


class Desk(TestCase):
    path='/admin/content'
    guide='/guides/what-is-ifra'

    def setUp(self):
        folder=self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(folder)/'catalogue.db'))
        self.enterContext(patch.dict(os.environ,PFT_PUBLIC='',PFT_GUIDES=''))
        directory.seed()
        self.db=self.enterContext(closing(trade.connect(directory.DB)))
        for role in ('admin','reviewer','pricing','supplier'):
            uid=self.db.execute("INSERT INTO users(email,password,role,verified,created) VALUES(?,'disabled',?,1,0)",(role+'@example.org',role)).lastrowid
            self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(trade.digest(role),uid,trade.now()+3600))
        self.db.commit()
        self.author=Client(self,'reviewer')
        self.editor=Client(self,'admin')
        self.stranger=Client(self,'pricing')
        self.fields=dict(kind='article',item=self.guide,text='Revised buyer text',brief='Private evidence question',
                         byline='Fixture editor',evidence='https://example.org/source',release=str(trade.today()),
                         due=str(trade.today()+trade.timedelta(days=5)))
        self.approval=dict(ref=1,decision='published',reason='Reviewed')
        self.check=dict(ref=1,note='Private technical finding',consent='yes')

    def test_draft_versions_are_private(self):
        draft=dict(kind='article',item=self.guide,brief='Private note',text='Draft <example>',step='draft')
        body=self.author.post(self.path,'propose',**draft)
        self.assertIn(b'Draft &lt;example&gt;',body)
        self.assertIn(b'Private note',self.author.call(self.path+'?draft=1'))
        self.assertNotIn(b'Private note',self.editor.call(self.path))
        self.editor.call(self.path+'?draft=1',422)
        self.editor.post(self.path,'review',422,**self.approval)
        self.stranger.post(self.path,'propose',403,**draft)
        self.editor.post(self.path,'propose',422,prior=1,**draft)
        self.author.post(self.path,'propose',prior=1,**self.fields)
        self.author.post(self.path,'propose',422,prior=1,**draft)
        self.assertEqual([r[0] for r in self.db.execute('SELECT state FROM revisions ORDER BY id')],['superseded','pending'])
        self.assertNotIn(b'Revised buyer text',Client(self).call(self.guide))
        self.assertNotIn(b'Private note',self.editor.call(self.path))

    def test_technical_check_and_rollback(self):
        self.author.post(self.path,'propose',**self.fields)
        self.editor.post(self.path,'review',422,**self.approval)
        self.author.post(self.path,'technical-review',422,**self.check)
        self.stranger.post(self.path,'technical-review',403,**self.check)
        self.editor.post(self.path,'technical-review',303,**self.check)
        self.editor.post(self.path,'technical-review',422,**self.check)
        self.author.post(self.path,'review',422,**self.approval)
        self.editor.post(self.path,'review',303,**self.approval)
        for path in (self.guide,'/api/guides'):
            body=Client(self).call(path)
            self.assertIn(b'Revised buyer text',body)
            self.assertNotIn(b'Private technical finding',body)
            self.assertNotIn(b'Private evidence question',body)
        self.editor.post(self.path,'review',303,ref=1,decision='withdrawn',reason='Recheck')
        self.assertNotIn(b'Revised buyer text',Client(self).call(self.guide))

    def test_unapproved_changes_and_revocation(self):
        tomorrow=trade.today()+trade.timedelta(days=1)
        self.author.post(self.path,'propose',**(self.fields|dict(release=str(tomorrow))))
        self.editor.post(self.path,'technical-review',303,**self.check)
        initial=self.db.execute('SELECT payload FROM revisions WHERE id=1').fetchone()[0]
        with self.db:self.db.execute('UPDATE revisions SET payload=? WHERE id=1',(json.dumps(json.loads(initial)|dict(text='Replaced')),))
        self.editor.post(self.path,'review',422,**self.approval)
        with self.db:self.db.execute('UPDATE revisions SET payload=? WHERE id=1',(initial,))
        self.editor.post(self.path,'review',303,**self.approval)
        with self.db:self.db.execute("UPDATE users SET active=0 WHERE role='admin'")
        with patch('trade.today',return_value=tomorrow),patch('trade.announce') as notify:
            trade.tick(directory.DB)
            notify.assert_not_called()
        self.assertEqual(self.db.execute('SELECT state FROM revisions WHERE id=1').fetchone()[0],'withdrawn')
