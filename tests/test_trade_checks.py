import io
import sqlite3
import unittest
from datetime import date
from billing_check import compare, FIELDS as EVENT_FIELDS
from supplier_review import check, FIELDS, HEADER


class TradeChecks(unittest.TestCase):
    def test_evidence(self):
        rows = [dict.fromkeys(HEADER, '') | dict(supplier='one', field=field,
                routing='open', listed='value') for field in FIELDS]
        decisions = [row | dict(finding='confirmed', observed_on='2026-01-01',
            evidence_url='https://example.org/source', reviewer='test', notes='checked')
            for row in rows]
        today = date(2026,1,2)
        self.assertEqual(check(rows, decisions, today), 0)
        for url in ['https://bad host/', 'https://example.org:70000/', 'https://example.org:/']:
            with self.assertRaises(ValueError):
                check(rows, [decisions[0] | dict(evidence_url=url), *decisions[1:]], today)
        with self.assertRaises(ValueError):
            check([row | dict(routing='') for row in rows], decisions, today)

    def test_refund(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE billing_events(id,event,created);
            CREATE TABLE payment_log(mode,event,customer,subscription,invoice,currency,amount);
            INSERT INTO billing_events VALUES('e','charge.refunded',1);
            INSERT INTO payment_log VALUES('test','e','customer',NULL,NULL,'USD',7);
        """)
        def run(invoice):
            data = ','.join(EVENT_FIELDS) + f'\ntest,e,charge.refunded,1,customer,,{invoice},usd,7\n'
            return compare(db, io.StringIO(data), 'test', 0, 2)
        self.assertEqual(run('')['issues'][0]['check'], ['unlinked refund'])
        db.execute("UPDATE payment_log SET invoice='i'")
        self.assertTrue(run('i')['matched'])
        db.execute('INSERT INTO payment_log SELECT * FROM payment_log')
        with self.assertRaises(ValueError):
            run('i')
