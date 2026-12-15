import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing

import directory
import recovery
import trade


class ReleaseGuard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cat = self.root / 'catalogue.db'
        self.enterContext(patch.object(directory, 'DB', self.cat))
        directory.seed()

    def test_missing_supplier_cannot_empty_catalogue(self):
        load = directory.load
        def damaged(key):
            data = load(key)
            if key == 'fragrance-oil-suppliers':
                data['suppliers'] = [r for r in data['suppliers'] if r['slug'] != 'aldrome']
            return data
        with patch.object(directory, 'load', damaged), self.assertRaisesRegex(ValueError, 'Missing supplier'):
            directory.seed()
        with closing(sqlite3.connect(self.cat)) as db:
            self.assertEqual(db.execute("SELECT status FROM suppliers WHERE slug='aldrome'").fetchone()[0], 'active')
            self.assertEqual(db.execute('SELECT count(*) FROM imports').fetchone()[0], 1)

    def test_shared_database_rejected(self):
        with patch.dict(os.environ, PFT_OPERATIONS=str(self.cat)), self.assertRaisesRegex(ValueError, 'separate'):
            directory.seed()

    def test_backup_after_repricing(self):
        with closing(sqlite3.connect(self.cat)) as db, db:
            db.execute("UPDATE prices SET price_cents=price_cents+1 WHERE scent='/oils/lavender'")
        backup = self.root / 'pair'
        recovery.snapshot(self.cat, backup)
        result = recovery.rehearse(backup)
        self.assertGreater(result['counts']['catalogue']['prices'], 0)
        self.assertTrue(trade.opsfile(self.cat).is_file())

    def test_unavailable_database_returns_retryable_response(self):
        from test_workflows import Client
        c=Client(self)
        with patch.object(directory,'DB',self.root/'offline.sqlite3'):
            self.assertIn(b'unavailable',c.call('/healthz',503))
            self.assertEqual(c.headers['Retry-After'],'60')
            self.assertIn(b'Please try again',c.call('/',503))

    def test_search_and_public_coverage(self):
        import json
        from test_workflows import Client
        c=Client(self)
        self.assertIn(b'No pack prices',c.call('/scents/aquatic'))
        self.assertIn(b'Single supplier',c.call('/oils/banana'))
        self.assertIn(b'Aldrome',c.call('/search?q=India+aldrome'))
        results=json.loads(c.call('/api/search?q=India+aldrome'))
        self.assertEqual([row['url'] for row in results],['/suppliers/aldrome'])

    def test_every_site_entry_is_checked(self):
        from launch import verify_public
        from test_workflows import Client
        c=Client(self)
        with patch.dict(os.environ,PFT_PUBLIC='1',PFT_ORIGIN='https://demo.example.org',
                        PFT_OPERATOR='Fixture',PFT_SUPPORT='team@example.org'):
            def fetch(url):
                path=url.removeprefix('https://demo.example.org')
                raw=c.call(path).decode()
                return raw, 'noindex' if path=='/suppliers/veda-oils' or path=='/scents/woody' else c.headers.get('X-Robots-Tag','')
            with self.assertRaisesRegex(ValueError,'Check public HTML'):
                verify_public(fetch)
