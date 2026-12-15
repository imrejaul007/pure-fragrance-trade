import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import directory
import maintenance
import recovery
import trade


class Operations(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.file=self.root/'directory.sqlite3'
        self.enterContext(patch.dict(os.environ,PFT_ORIGIN='https://example.org',PFT_SENDER='test@example.org',
                                     PFT_SMTP_HOST='mail.example.org',PFT_SMTP_PORT='587',PFT_SMTP_USER='',PFT_SMTP_PASSWORD=''))
        self.enterContext(patch.object(directory,'DB',self.file))
        self.enterContext(patch.object(maintenance,'DB',self.file))
        directory.seed()
        self.db=trade.connect(self.file)
        self.addCleanup(self.db.close)
        self.sender=self.enterContext(patch('trade.smtplib.SMTP')).return_value.__enter__.return_value
        self.sender.send_message.return_value={}
        self.to='buyer@example.org'

    def queue(self):
        with self.db:return trade.enqueue(self.db,self.to,'Sample request','Example')

    def state(self):
        return self.db.execute('SELECT state FROM outbox ORDER BY id DESC LIMIT 1').fetchone()[0]

    def test_delivery_and_suppression(self):
        self.queue()
        trade.flush(self.db)
        self.assertEqual(self.state(),'sent')
        self.sender.starttls.assert_called_once()
        mid=self.sender.send_message.call_args.args[0]['Message-ID']
        path=self.root/'receipts.csv'
        path.write_text('message_id,outcome\n'+mid+',delivered\n')
        maintenance.feedback(path)
        maintenance.feedback(path)
        self.assertEqual(self.state(),'delivered')
        self.queue()
        path.write_text('message_id,outcome\n'+mid+',complaint\n')
        maintenance.feedback(path)
        self.assertEqual(self.state(),'suppressed')
        self.assertFalse(self.queue())
        trade.flush(self.db)
        self.sender.send_message.assert_called_once()

    def test_expired_confirmation(self):
        with self.db:
            trade.confirmation(self.db,self.to,'verify',1)
            self.db.execute('UPDATE outbox SET created=created-3601')
        trade.flush(self.db)
        self.assertEqual(self.state(),'expired')
        self.sender.send_message.assert_not_called()

    def test_retry_and_uncertain(self):
        self.queue()
        self.sender.send_message.side_effect=[trade.smtplib.SMTPDataError(451,b'retry'),TimeoutError()]
        trade.flush(self.db)
        self.assertEqual(self.state(),'queued')
        with self.db:self.db.execute('UPDATE outbox SET next_attempt=0')
        trade.flush(self.db)
        self.assertEqual(self.state(),'uncertain')
        trade.flush(self.db)
        self.assertEqual(self.sender.send_message.call_count,2)
        first,second=self.sender.send_message.call_args_list
        mid=first.args[0]['Message-ID']
        self.assertEqual(mid,second.args[0]['Message-ID'])
        with self.db:trade.receipt(self.db,mid,'bounced')
        self.assertEqual(self.state(),'bounced')
        self.assertFalse(self.queue())

    def test_private_defaults(self):
        with patch.dict(os.environ,PFT_PUBLIC='1',PFT_OPERATOR='Test',PFT_SUPPORT='invalid'):
            self.assertFalse(trade.live())
        with patch.dict(os.environ,PFT_SMTP_PORT='bad'):
            self.assertFalse(trade.configured())
            self.queue()
            self.assertEqual(self.state(),'held')
        for host in ('https://domain..test','https://example.org:65536','https://-invalid.test','https://example.org/path'):
            with patch.dict(os.environ,PFT_ORIGIN=host):self.assertEqual(trade.origin(),'')

    def test_restore_and_tamper_detection(self):
        target=self.root/'backup'
        self.queue()
        maintenance.backup(target)
        self.queue()
        report=recovery.rehearse(target)
        self.assertEqual(report['counts']['activity']['outbox'],1)
        self.assertEqual(self.db.execute('select count(*) from outbox').fetchone()[0],2)
        with (target/'operations.sqlite3').open('ab') as f:f.write(b'changed')
        with self.assertRaisesRegex(ValueError,'Snapshot changed'):recovery.rehearse(target)
        with self.assertRaises(ValueError):maintenance.backup(target)

    def test_incomplete_backup_rejected(self):
        with patch.dict(os.environ,PFT_OPERATIONS=str(self.root/'missing.sqlite3')):
            with self.assertRaises(ValueError):maintenance.backup(self.root/'incomplete')

    def test_offsite_rehearsal_isolated(self):
        import offsite
        import shutil
        import json
        target=self.root/'paired'
        maintenance.backup(target)
        with patch.dict(os.environ,PFT_OFFSITE=''):
            with self.assertRaises(ValueError):offsite.replicate(target)
        calls=[]
        def simulate(*args):
            calls.append(args)
            if args[0]=='backup':
                return json.dumps(dict(message_type='summary',snapshot_id='a'*64))
            shutil.copytree(target,Path(args[-1])/'opt'/'restored')
            return ''
        with patch.object(offsite,'run',side_effect=simulate):
            ref=offsite.replicate(target)
            restored=offsite.restore_check(ref['snapshot'])
            self.assertEqual(restored['counts']['catalogue']['prices'],499)
            self.assertNotEqual(calls[-1][-1],str(target))
            self.assertFalse(Path(calls[-1][-1]).exists())
            (target/'other-file').write_text('unrelated')
            with self.assertRaises(ValueError):offsite.replicate(target)
