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
        result['definitions']={field:DEFINITIONS[field] for field in result['fields']}
        result['version']=result['files']['json']['sha256']
        results.append(result)
    return results

DEFINITIONS = {
    'slug':'Stable directory identifier for the supplier.',
    'name':'Trading name in the source record.',
    'status':'Listing state at the time of the snapshot.',
    'website':'Supplier link provided by the source.',
    'country':'Listed country. Confirm the dispatch location separately.',
    'city':'Recorded city for the business.',
    'min_order_qty':'Minimum in the supplier’s own units or wording.',
    'ships_to':'Named delivery destinations or a general coverage statement.',
    'certifications':'Reported documentation or claims. Check them for the chosen product.',
    'scents':'Scent families associated with the supplier.',
    'verified_at':'Date in the original record. Blank means the date was unavailable.',
    'delist_reason':'Recorded reason for removal, where supplied.',
    'application':'Proposed end product or application.',
    'min_percent':'Lower end of the reported starting range.',
    'max_percent':'Upper end of the reported starting range. A separate product check is required.',
    'ifra_category':'Category label supplied with the reference row.',
    'basis':'Weight used as the denominator of the percentage.',
    'notes':'Additional context from the source.'
}
