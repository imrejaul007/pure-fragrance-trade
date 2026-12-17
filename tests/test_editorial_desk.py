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

    def test_supplier_documents_follow_sku_and_expiry(self):
        with self.db:self.db.execute("UPDATE users SET shop='aldrome' WHERE role='supplier'")
        vendor=Client(self,'supplier')
        path='/supplier/documents'
        args=dict(kind='document',url='https://example.org/public/dossier.pdf',title='Product dossier',revision='R-1',
                  sku='SAMPLE',expiry=str(trade.today()),rights='Private note on rights',consent='yes')
        for url in ['https://127.0.0.1/private','https://example.org/?signed=secret','https://internal.local/file']:
            vendor.post(path,'propose',422,**(args|dict(url=url)))
        vendor.post(path,'propose',**args)
        self.assertIn(b'Product dossier',vendor.call(path))
        self.assertNotIn(b'Product dossier',self.client_page())
        self.author.post('/admin/media','review',422,inspected='yes',**self.approval)
        with self.db:
            offer=['/oils/amber','aldrome','1 oz',1000,str(trade.today()),'SAMPLE','https://example.org/pack','available']
            ref=trade.revision(self.db,4,'import','aldrome',[offer])
            trade.review(self.db,ref,3,'published','Test')
        self.author.post('/admin/media','review',422,**self.approval)
        self.author.post('/admin/media','review',303,inspected='yes',**self.approval)
        self.assertIn(b'Product dossier',self.client_page())
        self.assertNotIn(b'Private note on rights',self.client_page())
        self.assertIn(b'Visible',vendor.call(path))
        with patch('business.today',return_value=trade.today()+trade.timedelta(days=1)):
            self.assertNotIn(b'Product dossier',self.client_page())
        with self.db:trade.review(self.db,ref,3,'withdrawn','Test')
        self.assertNotIn(b'Product dossier',self.client_page())
        self.assertIn(b'Hidden',vendor.call(path))
        with self.db:self.db.execute("UPDATE users SET shop='aromantic' WHERE role='supplier'")
        self.assertNotIn(b'Product dossier',vendor.call(path))

    def client_page(self):
        return Client(self).call('/suppliers/aldrome')
