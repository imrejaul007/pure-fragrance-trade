"""Staff-only source reconciliation. Research suggestions never become price records."""
import csv
import io
import json
from trade import ROOT

RESEARCH=json.loads((ROOT/'data'/'merchant-research.json').read_text())
CANDIDATES={(r['supplier'],r['scent']):r for r in RESEARCH['rows']}

FOLLOWUP=json.loads((ROOT/'data'/'pack-checks.json').read_text())
CHECKS={(r['supplier'],r['scent'],r['url']):r for r in FOLLOWUP['rows']}

def compare_pack(merchant,oil,pack,cents,source):
    record=CHECKS.get((merchant,oil,source.get('url')))
    amount=''
    if not record:result='source changed'
    elif record['heading_check']=='discontinued':result='discontinued'
    elif record['heading_check']!='title consistent':result='check name'
    elif pack in record['flags']:result=record['flags'][pack]
    else:
        amount=record['pack_cents'].get(pack,'')
        result='unconfirmed pack' if amount=='' else 'amount consistent' if amount==cents else 'amount changed'
    return dict(followup_date=FOLLOWUP['checked'] if record else '',
                heading_check=record['heading_check'] if record else '',
                observed_code=record['sku_seen'] if record else '',followup_usd_cents=amount,
                followup_result=result)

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
                   current_skus=' / '.join(active.get((merchant,oil,pack),[])),
                   **compare_pack(merchant,oil,pack,cents,source))

def as_csv(rows):
    output=io.StringIO()
    writer=csv.writer(output)
    for i,row in enumerate(rows):
        if not i:writer.writerow(row)
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row.values()])
    return output.getvalue()


def weekly_reviews(cat,shops,prices):
    """Include every historical pack and every visible SKU, including expired offers."""
    from datetime import date,timedelta
    from trade import today,accepts_quotes
    as_of=today()
    tracked={(r['supplier'],r['scent'],r['pack']) for r in cat.execute('SELECT supplier,scent,pack FROM prices')}
    for row in prices:
        shop,oil,pack=row['supplier'],row['scent'],row['pack']
        source=CANDIDATES.get((shop,oil),{})
        if not accepts_quotes(shops.get(shop)):
            task='listing on hold'
        elif not row['sku']:
            task='identify variant'
        elif row['status']=='stale':
            task='refresh price'
        elif row['status']=='unavailable':
            task='recheck stock'
        else:
            task='confirm terms'
        due=date.fromisoformat(row['checked'])+timedelta(days=7)
        if task=='listing on hold':state='hold'
        elif not row['sku'] or due<=as_of:state='due'
        else:state='scheduled'
        yield dict(supplier=shop,scent=oil,pack=pack,sku=row['sku'],checked=row['checked'],
                   due_on=due.isoformat() if row['sku'] else '',state=state,task=task,
                   observation_url=row['url'] if row['sku'] else '',
                   revision=row['revision'] or '',has_historical_pack=(shop,oil,pack) in tracked,
                   candidate_url=source.get('url',''),
                   historical_followup=compare_pack(shop,oil,pack,row['price_cents'],source)['followup_result'] if not row['sku'] else '')
