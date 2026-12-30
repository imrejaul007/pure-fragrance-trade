"""Read-only, event-level comparison against an independently prepared provider CSV."""
import argparse
import csv
import json
import re
import sqlite3
from pathlib import Path
from contextlib import closing

FIELDS=['mode','event','kind','created','customer','subscription','invoice','currency','amount']

def compare(db,stream,mode,start,end):
    if mode not in ('test','live') or not 0<=start<end:
        raise ValueError('Invalid mode or UTC interval')
    source=csv.DictReader(stream)
    if source.fieldnames!=FIELDS:
        raise ValueError('Expected '+','.join(FIELDS))
    expected={}
    for n,row in enumerate(source,2):
        if (None in row or None in row.values() or row['mode']!=mode or not row['customer'].strip()
            or not row['event'].strip() or not row['kind'].strip() or row['event'] in expected
            or not re.fullmatch('[0-9]+',row['created']) or not start<=int(row['created'])<end
            or not re.fullmatch('[0-9]+',row['amount'])):
            raise ValueError('Invalid or repeated event on row '+str(n))
        row['currency']=row['currency'].upper()
        expected[row['event']]=row
    query="""SELECT p.mode,p.event,b.event,b.created,p.customer,p.subscription,p.invoice,p.currency,p.amount
             FROM payment_log p JOIN billing_events b ON b.id=p.event
             WHERE p.mode=? AND b.created>=? AND b.created<?"""
    local={}
    for r in db.execute(query,(mode,start,end)):
        if r[1] in local:
            raise ValueError('Repeated local event in reconciliation window')
        local[r[1]]=dict(zip(FIELDS,('' if v is None else str(v) for v in r)))
    issues=[]
    for key in sorted(set(expected)|set(local)):
        if key not in local:fields=['missing locally']
        elif key not in expected:fields=['missing in export']
        else:
            fields=[k for k in FIELDS if expected[key][k]!=local[key][k]]
            if local[key]['kind']=='charge.refunded' and not local[key]['invoice'].strip():
                fields.append('unlinked refund')
        if fields:issues.append(dict(event=key,check=fields))
    return dict(mode=mode,start=start,end=end,provider=len(expected),recorded=len(local),
                matched=bool(expected) and not issues,issues=issues)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operations',type=Path)
    parser.add_argument('export',type=Path)
    parser.add_argument('mode',choices=('test','live'))
    parser.add_argument('start',type=int)
    parser.add_argument('end',type=int)
    args=parser.parse_args()
    uri=args.operations.resolve(strict=True).as_uri()+'?mode=ro'
    with closing(sqlite3.connect(uri,uri=True)) as db,args.export.open(encoding='utf-8-sig',newline='') as stream:
        result=compare(db,stream,args.mode,args.start,args.end)
    print(json.dumps(result))
    raise SystemExit(0 if result['matched'] else 1)
