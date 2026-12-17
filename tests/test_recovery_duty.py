"""Public form recovery and staff escalation rehearsals on isolated data."""
from contextlib import closing
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import directory
import trade
from test_workflows import Client


class RecoveryAndDuty(unittest.TestCase):
    def setUp(self):
        folder=self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(directory,'DB',Path(folder)/'catalogue.db'))
        self.enterContext(patch.dict(os.environ,PFT_SMTP_HOST='',PFT_PUBLIC=''))
        directory.seed()
        self.db=self.enterContext(closing(trade.connect(directory.DB)))
        self.now=trade.now()

    def account(self,name,role,shop=''):
        with self.db:
            uid=self.db.execute("""INSERT INTO users(email,password,role,shop,verified,created)
                   VALUES(?,'disabled',?,?,1,?)""",(name+'@example.org',role,shop,self.now)).lastrowid
            self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(trade.digest(name),uid,self.now+3600))
        return Client(self,name)

    def test_validation_preserves_safe_fields(self):
        buyer=self.account('buyer','buyer')
        for path,kind in (('/contact','contact'),('/suppliers/claim','claim'),
                          ('/report-correction','correction'),('/listing-dispute','dispute')):
            f=dict(kind=kind,subject='Tea & <Rose>',body='</textarea><script>oops</script>',
                   shop='aldrome',proof='http://example.org/a',email='bad',consent='yes',password='never-reflect')
            raw=buyer.post(path,'ticket',422,**f)
            self.assertIn(b'Tea &amp; &lt;Rose&gt;',raw)
            self.assertIn(b'&lt;/textarea&gt;',raw)
            self.assertNotIn(b'<script>oops',raw)
            self.assertNotIn(b'never-reflect',raw)
            self.assertIn(b'aria-invalid="true"',raw)
            self.assertEqual(raw.count(b'id="invalid-field"'),1)
            self.assertNotIn(b'value="yes" checked',raw)
            self.assertIn('noindex',buyer.headers['X-Robots-Tag'])
        self.assertEqual(self.db.execute('SELECT count(*) FROM tickets').fetchone()[0],0)

    def test_suspended_recipient_requires_new_preview(self):
        c=Client(self)
        for path in ('/request-quote','/ar/request-quote'):
            raw=c.post(path,'ticket',422,kind='quote',shop='bitter-creek',email='buyer@example.org',
                       subject='Lavender',application='Wash',quantity='1',unit='kg',destination='India',
                       preference='Email',body='Sample & test',consent='yes')
            self.assertIn(b'Sample &amp; test',raw)
            self.assertIn(b'name="shop" id="invalid-field"',raw)
            self.assertIn(b'value="preview-quote"',raw)
            self.assertNotIn(b'value="bitter-creek" selected',raw)
        self.assertFalse(self.db.execute('SELECT 1 FROM tickets').fetchone())

    def test_correction_and_duty_rotation(self):
        import duty
        admin=self.account('duty','admin')
        editor=self.account('review','reviewer')
        c=Client(self)
        form=dict(kind='correction',subject='Private complaint',body='Incorrect dispatch town',
                  email='buyer@example.org',nonce='retry',consent='yes')
        c.post('/report-correction','ticket',422,**(form|dict(consent='')))
        for _ in range(2):c.post('/report-correction','ticket',**form)
        (ref,),=self.db.execute('SELECT id FROM tickets').fetchall()
        with self.db:self.db.execute('UPDATE tickets SET changed=?',(self.now-172801,))
        queue='/admin/enquiries'
        self.assertIn(b'Review due',admin.call(queue+'?queue=Overdue'))
        admin.post(queue,'assign-case',303,owner='2',ref=ref)
        self.assertIn(b'Private complaint',editor.call(queue+'?queue=Mine'))
        with patch.dict(os.environ,PFT_ON_CALL='review@example.org',PFT_ORIGIN='https://example.org'),patch('trade.configured',return_value=True),patch('duty.configured',return_value=True):
            self.assertFalse(duty.on_call(self.db))
            os.environ['PFT_ON_CALL']='duty@example.org'
            with self.db:
                for _ in range(2):self.assertEqual(duty.check_queues(self.db,0)['Corrections'],1)
            alert,=self.db.execute("SELECT * FROM outbox WHERE event LIKE 'duty-%'").fetchall()
            self.assertEqual(alert['recipient'],'duty@example.org')
            self.assertNotIn('Private',alert['body'])
            self.assertNotIn(form['email'],alert['body'])
            editor.post(queue,'route',303,state='closed',shop='',reason='Dispatch record corrected',ref=ref)
            self.assertNotIn(b'Private complaint',editor.call(queue+'?queue=Overdue'))
            with self.db:
                self.assertEqual(duty.check_queues(self.db,0)['Corrections'],0)
                self.db.execute("UPDATE users SET active=0 WHERE role='admin'")
                self.db.execute("UPDATE outbox SET state='held' WHERE event NOT LIKE 'duty-%'")
            with patch('trade.smtplib.SMTP') as relay:
                trade.flush(self.db)
                relay.assert_not_called()
            self.assertEqual(self.db.execute('SELECT state FROM outbox WHERE id=?',(alert['id'],)).fetchone()[0],'expired')

    def test_feed_outage_visible_without_mail(self):
        self.account('admin','admin')
        with patch.dict(os.environ,PFT_EXPECTED_FEEDS='aldrome',PFT_ON_CALL=''):
            trade.tick(directory.DB)
        self.assertIn(b'Missing feed',Client(self,'admin').call('/admin/sources'))
        row=self.db.execute("SELECT detail FROM jobs WHERE job='Duty review'").fetchone()[0]
        self.assertIn('Feed incidents',row)
        self.assertIn('Packs due',row)
        self.assertFalse(self.db.execute("SELECT 1 FROM outbox WHERE event LIKE 'duty-%'").fetchone())
