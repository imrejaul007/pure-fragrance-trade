"""Attribution and immutable identifiers for the two original licensed datasets."""
import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'data'


def manifest():
    results = []
    for key, collection in (('suppliers','suppliers'),('usage-rates','rates')):
        name = 'fragrance-oil-'+key
        path = ROOT/(name+'.json')
        raw = path.read_bytes()
        source = json.loads(raw)
        rows = source[collection]
        data = (ROOT/(name+'.csv')).read_bytes()
        reader = csv.DictReader(line for line in io.StringIO(data.decode('utf-8-sig')) if not line.startswith('#'))
        flattened = [{k:'; '.join(v) if isinstance(v,list) else str(v if v is not None else '')
                      for k,v in row.items()} for row in rows]
        if not rows or list(reader) != flattened:
            raise ValueError('Mismatched CSV and JSON for '+key)
        result = {k:source[k] for k in ('title','source','license','license_url','cite_as')}
        result.update(records=len(rows),fields=list(rows[0]),collection=collection,
                      notes=source.get('important') or source['methodology'])
        result['files'] = {ext:dict(path='/data/'+name+'.'+ext,sha256=hashlib.sha256(content).hexdigest(),
                                   bytes=len(content)) for ext,content in [('json',raw),('csv',data)]}
        results.append(result)
    return results
