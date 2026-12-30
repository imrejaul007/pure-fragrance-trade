"""Prioritise evidence collection. Never ingest these worksheets into live listings."""
import csv
from datetime import date
import sys
from urllib.parse import urlsplit

FIELDS = ('dispatch', 'samples', 'min_order_qty', 'applications', 'ships')
HEADER = ('supplier', 'name', 'profile_date', 'routing', 'source_url', 'link_checked',
          'method', 'field', 'listed', 'finding', 'observed_on', 'evidence_url',
          'reviewer', 'notes')


def worksheet(shops):
    from trade import accepts_quotes
    def priority(slug):
        stamp = shops[slug].get('verified_at') or ''
        return bool(stamp), stamp, slug
    for slug in sorted(shops, key=priority):
        shop = shops[slug]
        source = shop.get('source_check') or {}
        for field in FIELDS:
            value = shop.get(field)
            if isinstance(value, list):
                value = ' | '.join(map(str, value))
            yield dict(zip(HEADER, (slug, shop['name'], shop.get('verified_at') or '',
                       'open' if accepts_quotes(shop) else 'hold', source.get('url',''),
                       source.get('link_reviewed',''), source.get('review_method',''),
                       field, value if value is not None else '', '', '', '', '', '')))


def check(original, edited, today):
    """Check against a private, untouched export so omitted records cannot pass."""
    expected = {}
    for row in original:
        key = row['supplier'], row['field']
        if (None in row or not (key[0] or '').strip() or key in expected
                or key[1] not in FIELDS or row.get('routing') not in ('open','hold')
                or any(row.get(k) is None for k in HEADER[:9])):
            raise ValueError('Invalid baseline')
        expected[key] = row
    if not expected or len(expected) != len({k[0] for k in expected}) * len(FIELDS):
        raise ValueError('Incomplete baseline')
    unresolved = 0
    for line, row in enumerate(edited, 2):
        before = expected.pop((row['supplier'],row['field']), None)
        if not before or None in row or any(before[k] != row[k] for k in HEADER[:9]):
            raise ValueError(f'Row {line}: unknown, duplicate or changed source')
        status = row['finding']
        if status not in ('confirmed','unknown','correction','hold'):
            raise ValueError(f'Row {line}: missing or invalid decision')
        if not all((row[k] or '').strip() for k in HEADER[10:]):
            raise ValueError(f'Row {line}: missing evidence or attribution')
        stamp = date.fromisoformat(row['observed_on'])
        raw = row['evidence_url']
        if any(c.isspace() or ord(c)<32 or c=='\\' for c in raw):
            raise ValueError(f'Row {line}: invalid evidence link')
        url = urlsplit(raw)
        if url.port == 0 or url.netloc.endswith(':'):
            raise ValueError(f'Row {line}: invalid evidence port')
        if stamp > today or stamp.isoformat() != row['observed_on'] or url.scheme != 'https' or not url.hostname or url.username is not None:
            raise ValueError(f'Row {line}: check evidence date and URL')
        if status == 'confirmed' and not row['listed'].strip():
            raise ValueError(f'Row {line}: a blank field cannot be confirmed')
        if status != 'confirmed' or row['routing'] == 'hold':
            unresolved += 1
    if expected:
        raise ValueError(f'Missing {len(expected)} field decisions')
    return unresolved


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('Usage: python supplier_review.py original.csv reviewed.csv')
    with open(sys.argv[1], newline='', encoding='utf-8-sig') as src, open(sys.argv[2], newline='', encoding='utf-8-sig') as dst:
        a, b = csv.DictReader(src), csv.DictReader(dst)
        if a.fieldnames != list(HEADER) or b.fieldnames != list(HEADER):
            sys.exit('Unexpected worksheet header')
        remaining = check(a,b,date.today())
        print(f'{remaining} unresolved field rows. No listing was changed.')
        sys.exit(2 if remaining else 0)
