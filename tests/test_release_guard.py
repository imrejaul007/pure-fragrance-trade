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
        self.assertTrue(result['reference_price_checked'])
        import json
        manifest=backup/'manifest.json'
        doc=json.loads(manifest.read_text())
        doc['sample'][-1]+=1
        manifest.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError,'Reference price mismatch'):recovery.rehearse(backup)
        del doc['sample']
        manifest.write_text(json.dumps(doc))
        self.assertTrue(recovery.rehearse(backup)['reference_price_checked'])

    def test_price_export_is_pinned_and_matches_json(self):
        import csv
        import io
        import json
        from test_workflows import Client
        c=Client(self)
        query='?scent=Lavender&unit=fl+oz&limit=3'
        rows=json.loads(c.call('/api/prices'+query))
        self.assertEqual(len(rows),3)
        version=c.headers['X-Result-Version']
        export=c.call('/api/prices.csv'+query+'&version='+version)
        self.assertEqual(version,c.headers['X-Result-Version'])
        for record,source in zip(csv.DictReader(io.StringIO(export.decode())),rows,strict=True):
            for key in record:self.assertEqual(record[key],str(source[key]))
        c.call('/api/prices.csv'+query+'&version=changed',409)

    def test_rehearsal_isolated_and_no_provider_settings(self):
        import rehearsal
        import shutil
        with closing(trade.connect(self.cat)) as db, db:
            trade.enqueue(db,'buyer@example.org','Receipt','Review')
        cat = self.root/'directory.sqlite3'
        shutil.copyfile(self.cat,cat)
        stage = self.root/'stage'
        stage.mkdir()
        with patch.dict(os.environ,{},clear=True):
            with patch.dict(os.environ,PFT_PUBLIC='1'), self.assertRaisesRegex(ValueError,'without application'):
                rehearsal.prepare(self.root,stage)
            result = rehearsal.prepare(self.root,stage)
            self.assertEqual(result['outbox'],1)
            self.assertEqual(directory.DB,self.cat)
            with closing(trade.connect(stage/cat.name)) as db, db:
                db.execute('DELETE FROM outbox')
            with closing(trade.connect(cat)) as live:
                self.assertEqual(live.execute('SELECT count(*) FROM outbox').fetchone()[0],1)
            with self.assertRaisesRegex(ValueError,'empty staging'):
                rehearsal.prepare(self.root,stage)

    def test_rehearsal_rejects_incomplete_installation(self):
        import rehearsal
        stage = self.root/'candidate'
        stage.mkdir()
        with patch.dict(os.environ,{},clear=True), self.assertRaisesRegex(ValueError,'both database'):
            rehearsal.prepare(self.root,stage)

    def test_outage_never_creates_an_empty_store(self):
        from test_workflows import Client
        missing = self.root / 'lost-activity.sqlite3'
        with patch.dict(os.environ,PFT_OPERATIONS=str(missing)), patch('portal.traceback.print_exc'):
            Client(self).call('/healthz',503)
            with self.assertRaises(sqlite3.OperationalError):
                trade.tick(self.cat)
            self.assertFalse(missing.exists())
        missing.write_bytes(b'damaged database contents')
        with patch.dict(os.environ,PFT_OPERATIONS=str(missing)), patch('portal.traceback.print_exc'):
            c = Client(self)
            c.call('/api/prices',503)
            self.assertEqual(c.headers['Retry-After'],'60')
            self.assertEqual(missing.read_bytes(),b'damaged database contents')

    def test_supplier_exports_are_pinned_and_paginated(self):
        import csv, io, json
        from test_workflows import Client
        c=Client(self)
        body=json.loads(c.call('/api/suppliers?country=India&limit=2&page=2'))
        version=c.headers['X-Result-Version']
        self.assertEqual(c.headers['X-Total-Count'],'6')
        self.assertIn('version='+version,c.headers['Link'])
        data=c.call('/api/suppliers.csv?country=India&limit=2&page=2&version='+version)
        self.assertEqual([r['slug'] for r in csv.DictReader(io.StringIO(data.decode()))],[r['slug'] for r in body])
        self.assertEqual(c.headers['X-Result-Version'],version)
        self.assertEqual(c.headers['X-Total-Count'],'6')
        c.call('/api/suppliers.csv?limit=0',422)
        self.assertIn(b'Restart',c.call('/api/suppliers?version='+version,409))

    def test_both_licensed_snapshots_match_their_manifest(self):
        import json, hashlib
        from test_workflows import Client
        c=Client(self)
        sources=json.loads(c.call('/api'))['licensed_snapshots']
        self.assertEqual([x['records'] for x in sources],[65,15])
        html=c.call('/data')
        for source in sources:
            for fmt,asset in source['files'].items():
                content=c.call(asset['path'])
                self.assertEqual(hashlib.sha256(content).hexdigest(),asset['sha256'])
                self.assertIn(asset['sha256'].encode(),html)

    def test_legacy_upgrade_is_exclusive_and_does_not_reseed_the_live_catalogue(self):
        import rehearsal,shutil
        state=self.root/'legacy'
        state.mkdir()
        installed=self.root/'previous'
        installed.mkdir()
        (installed/'directory.py').touch()
        original=state/'directory.sqlite3'
        shutil.copyfile(self.cat,original)
        baseline=original.read_bytes()
        with patch.dict(os.environ,{},clear=True):
            (installed/'operations.sql').touch()
            with self.assertRaisesRegex(ValueError,'later release'):
                rehearsal.bootstrap_legacy(state,installed)
            (installed/'operations.sql').unlink()
            self.assertFalse((state/'operations.sqlite3').exists())
            first=rehearsal.bootstrap_legacy(state,installed)
            self.assertEqual(first['counts']['prices'],499)
            self.assertEqual(baseline,original.read_bytes())
            with closing(trade.connect(original)) as db,db:
                trade.enqueue(db,'sample@example.org','Receipt','Saved message')
            with self.assertRaisesRegex(ValueError,'only the old catalogue'):
                rehearsal.bootstrap_legacy(state,installed)
            with closing(trade.connect(original)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM outbox').fetchone()[0],1)

    def test_public_price_csv_requires_distribution_approval(self):
        from test_workflows import Client
        c=Client(self)
        with patch.dict(os.environ,PFT_PUBLIC='1',PFT_ORIGIN='https://example.org',
                        PFT_OPERATOR='Fixture',PFT_SUPPORT='desk@example.org',PFT_PRICE_EXPORTS=''):
            self.assertIn(b'distribution permission',c.call('/api/prices.csv',403))
            self.assertNotIn(b'/api/prices.csv?',c.call('/oils/amber'))
            c.call('/api/suppliers.csv')
            with patch.dict(os.environ,PFT_PRICE_EXPORTS='approved'):
                self.assertIn(b'price_cents',c.call('/api/prices.csv'))
                self.assertIn(b'/api/prices.csv?',c.call('/oils/amber'))
