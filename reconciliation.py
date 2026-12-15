"""Staff-only source reconciliation. Research suggestions never become price records."""
import csv
import io
import json
from trade import ROOT

RESEARCH=json.loads((ROOT/'data'/'merchant-research.json').read_text())
CANDIDATES={(r['supplier'],r['scent']):r for r in RESEARCH['rows']}

def exceptions(cat,shops,prices):
    active={}
    for row in prices:
        if row['current'] and row['sku']:
            key=row['supplier'],row['scent'],row['pack']
            active.setdefault(key,[]).append(row['sku'])
    for row in cat.execute('SELECT supplier,scent,pack,checked,price_cents FROM prices ORDER BY supplier,scent,pack,checked'):
        merchant,oil,pack,checked,cents=row
        source=CANDIDATES.get((merchant,oil),{})
        seen=source.get('observed_price_cents',{}).get(pack)
        if merchant not in shops:state='listing inactive'
        elif not source:state='find source'
        elif seen is None:state='check pack and unit'
        elif seen!=cents:state='different amount'
        else:state='same amount · confirm SKU'
        yield dict(supplier=merchant,scent=oil,pack=pack,history_date=checked,history_usd_cents=cents,
                   candidate=source.get('candidate',''),product_code=source.get('product_code',''),
                   candidate_url=source.get('url',''),research_date=RESEARCH['researched'] if source else '',
                   candidate_usd_cents=seen if seen is not None else '',review=state,
                   current_skus=' / '.join(active.get((merchant,oil,pack),[])))

def as_csv(rows):
    output=io.StringIO()
    writer=csv.writer(output)
    for i,row in enumerate(rows):
        if not i:writer.writerow(row)
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row.values()])
    return output.getvalue()
