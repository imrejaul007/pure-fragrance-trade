"""Optional hosted subscriptions. A provider session is never a payment confirmation."""
from portal import *
from business import owner


def mode():
    secret=env('STRIPE_SECRET')
    if secret.startswith(('sk_test_','rk_test_')):return 'test'
    if secret.startswith(('sk_live_','rk_live_')):return 'live'
    return 'disabled'


def enabled():
    ready=env('STRIPE_PRICE') and env('STRIPE_WEBHOOK') and env('PLAN_DESCRIPTION').strip() and origin()
    return bool(ready and (mode()=='test' and not live() or
                           mode()=='live' and live() and env('CHARGES')=='approved'))


def plan(v):
    return one(v.db,'SELECT * FROM plan_views WHERE mode=? AND shop=?',mode(),v.shop)

def entitled(v):
    return bool(owner(v) and accepts_quotes(v.shops.get(v.shop)) and paid(v.db,v.shop))


def paid(db,shop):
    row=one(db,'SELECT * FROM plan_views WHERE mode=? AND shop=?',mode(),shop)
    return bool(enabled() and row and row['state']=='active'
        and row['paid_until']>now() and one(db,"SELECT 1 FROM payment_log WHERE mode=? AND subscription=? AND result='paid' AND price=? AND paid_until=? AND customer=?",
        mode(),row['subscription'],env('STRIPE_PRICE'),row['paid_until'],row['customer']))

def billing(v):
    if not enabled():return sub('Plans are disabled pending commercial and payment approval.')
    if not owner(v):return sub('Only the verified business owner can manage billing.')
    row=plan(v)
    out=sub(env('PLAN_DESCRIPTION'))+sub('Test mode' if mode()=='test' else 'Live billing')
    if not row:
        if one(v.db,'SELECT 1 FROM bills WHERE shop=?',v.shop):
            return out+sub('A previous plan needs staff reconciliation before another checkout.')
        return out+v.form('checkout',agree('Continue to hosted checkout to review charges.'),'Review plan')
    out+=tag(row['state'])+v.form('billing','','Manage plan, invoices and cancellation')
    if entitled(v):out+=a('/supplier/metrics.csv','Download aggregate activity CSV')
    else:out+=sub('The activity export requires a paid, unexpired subscription in good standing.')
    if row['state']=='cancelled':
        out+=v.form('checkout',agree('Review a new subscription at hosted checkout.'),'Review new plan')
    docs=allrows(v.db,"""SELECT p.invoice,p.currency,p.amount,p.receipt,b.created FROM payment_log p
        JOIN billing_events b ON b.id=p.event WHERE mode=? AND customer=? AND subscription=?
        AND result='paid' ORDER BY b.created DESC""",mode(),row['customer'],row['subscription'])
    return out+table('Invoice|Date|Currency|Paid in minor units|Receipt',(
        [e(d['invoice']),stamp(d['created']),e(d['currency']),d['amount'],a(d['receipt'],'Open invoice') if d['receipt'] else 'Use billing portal']
        for d in docs))

def activity(v):
    v.need(entitled(v))
    buf=io.StringIO()
    w=csv.writer(buf)
    w.writerow(['day','event','count'])
    for r in allrows(v.db,'SELECT day,event,count FROM events WHERE route=? ORDER BY day DESC,event','/suppliers/'+v.shop):
        w.writerow(list(r))
    v.headers.append(('Content-Disposition','attachment; filename="supplier-activity.csv"'))
    return 'text/csv',buf.getvalue()

def checkout(v,op,consent=False):
    v.need(owner(v) and accepts_quotes(v.shops.get(v.shop)));check(enabled(),'Billing is disabled.')
    row=plan(v)
    base=origin()+'/supplier/billing'
    if op=='checkout':
        check(consent,'Confirm the plan before continuing.')
        check((not row and not one(v.db,'SELECT 1 FROM bills WHERE shop=?',v.shop)) or (row and row['state']=='cancelled'))
        path='checkout/sessions';payload={'mode':'subscription','line_items[0][price]':env('STRIPE_PRICE'),'line_items[0][quantity]':1,'client_reference_id':v.shop,'success_url':base,'cancel_url':base,'subscription_data[metadata][shop]':v.shop}
        if row:payload['customer']=row['customer']
    else:
        check(row);path='billing_portal/sessions';payload={'customer':row['customer'],'return_url':base}
    headers={'Authorization':'Bearer '+env('STRIPE_SECRET')}
    if op=='checkout':headers['Idempotency-Key']=digest(v.shop+env('STRIPE_PRICE')+str(now()//3600))
    try:
        with urlopen(Request('https://api.stripe.com/v1/'+path,urlencode(payload).encode(),headers),timeout=7)as r:dest=json.load(r)['url']
        expected='checkout.stripe.com' if op=='checkout' else 'billing.stripe.com'
        if not isinstance(dest,str) or urlsplit(dest).netloc!=expected:
            raise ValueError('Unexpected provider destination')
        url(dest)
    except (OSError,ValueError,KeyError,TypeError):
        raise Status(503,'Payment service unavailable. Check your plan status before retrying.')
    v.redirect(dest)
def webhook(v,raw):
    if not (env('STRIPE_WEBHOOK') and mode()!='disabled' and env('STRIPE_PRICE')):raise Status(503,'Billing is disabled.')
    parts=parse_qs(v.env.get('HTTP_STRIPE_SIGNATURE','').replace(',','&'));ts=parts['t'][0]
    sig=hmac.new(env('STRIPE_WEBHOOK').encode(),ts.encode()+b'.'+raw,hashlib.sha256).hexdigest()
    check(abs(now()-int(ts))<=300 and any(hmac.compare_digest(sig,s)for s in parts['v1']))
    data=json.loads(raw);obj=data['data']['object'];kind=data['type'];db=v.db
    check(data['livemode'] is (mode()=='live'))
    db.execute('BEGIN IMMEDIATE')
    if not db.execute('INSERT OR IGNORE INTO billing_events VALUES(?,?,?)',(data['id'],kind,data['created'])).rowcount:return
    record(db,data,obj,kind)


def identifier(value):
    return value.get('id','') if isinstance(value,dict) else value or ''

def record(db,data,obj,kind):
    customer=identifier(obj.get('customer'))
    if not customer:return
    shop=invoice=subscription=receipt=price=''
    amount=until=0
    currency=(obj.get('currency') or '').upper()
    if kind in ('customer.subscription.created','customer.subscription.updated','customer.subscription.deleted','customer.subscription.paused','customer.subscription.resumed'):
        subscription=obj['id']
        shop=(obj.get('metadata') or {}).get('shop','')
        items=obj.get('items',{}).get('data',[])
        price=env('STRIPE_PRICE') if any(identifier(i.get('price'))==env('STRIPE_PRICE') for i in items) else ''
        state='cancelled' if kind.endswith('.deleted') else 'downgraded' if not price else obj.get('status','unknown')
        if state=='canceled':state='cancelled'
        if state=='active' and obj.get('pause_collection'):state='paused'
    elif kind in ('invoice.paid','invoice.payment_failed','invoice.voided','invoice.marked_uncollectible'):
        details=(obj.get('parent') or {}).get('subscription_details') or {}
        subscription=identifier(obj.get('subscription')) or identifier(details.get('subscription'))
        if not subscription:return
        invoice=obj['id']
        lines=(obj.get('lines') or {}).get('data',[])
        for line in lines:
            pricing=(line.get('pricing') or {}).get('price_details') or {}
            product=identifier(line.get('price')) or identifier(pricing.get('price'))
            if product==env('STRIPE_PRICE') and line.get('amount',0)>0:
                price=product
                until=max(until,int((line.get('period') or {}).get('end',0)))
        amount=int(obj.get('amount_paid') or 0)
        state='paid' if kind=='invoice.paid' else 'past_due'
        if state=='paid' and not (amount>0 and until and price):state='invoice_review'
        for link in (obj.get('invoice_pdf'),obj.get('hosted_invoice_url')):
            if link and urlsplit(link).hostname in ('invoice.stripe.com','pay.stripe.com') and urlsplit(link).scheme=='https':
                receipt=url(link)
                break
    elif kind=='charge.refunded':
        invoice=identifier(obj.get('invoice'))
        amount=int(obj.get('amount_refunded') or 0)
        state='refund_review'
    else:return
    db.execute('INSERT INTO payment_log VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (data['id'],mode(),shop,customer,subscription,invoice,price,state,currency,amount,until,receipt))
    reconcile(db,customer)

def reconcile(db,customer):
    # Replay facts in event time order. A late invoice cannot revive a cancelled subscription.
    facts=allrows(db,"""SELECT p.*,b.event AS kind,b.created FROM payment_log p JOIN billing_events b ON b.id=p.event
        WHERE mode=? AND customer=? ORDER BY b.created,p.event""",mode(),customer)
    subs=[r for r in facts if r['kind'].startswith('customer.subscription.')]
    named={r['merchant'] for r in subs if r['merchant'] and r['price']==env('STRIPE_PRICE')}
    if not named:return
    if len(named)!=1:
        db.execute("UPDATE plan_views SET state='identity_review',paid_until=0 WHERE mode=? AND customer=?",(mode(),customer))
        return
    shop=named.pop()
    prev=one(db,'SELECT * FROM plan_views WHERE mode=? AND shop=?',mode(),shop)
    if prev and prev['customer']!=customer:
        db.execute("UPDATE plan_views SET state='identity_review',paid_until=0 WHERE mode=? AND shop=?",(mode(),shop))
        return
    known={r['subscription'] for r in subs if r['merchant']==shop and r['price']==env('STRIPE_PRICE')}
    closed={r['subscription'] for r in subs if r['result']=='cancelled'}
    open_ids=known-closed
    candidates=open_ids or known
    last=max((r for r in subs if r['subscription'] in candidates),key=lambda r:(r['created'],r['result']!='active',r['event']))
    sid=last['subscription']
    state='cancelled' if sid in closed else last['result']
    until=0
    invoices=[r for r in facts if r['subscription']==sid and r['invoice']]
    if len(open_ids)>1:state='duplicate_review'
    if state=='active':
        payment=max(invoices,key=lambda r:(r['created'],r['result']!='paid',r['event']),default=None)
        if not payment:state='awaiting_invoice'
        elif payment['result']=='paid' and payment['price']==env('STRIPE_PRICE'):until=payment['paid_until']
        else:state=payment['result']
        if any(r['result']=='refund_review' and (not r['invoice'] or payment and r['invoice']==payment['invoice']) for r in facts):
            state='refund_review'
            until=0
    db.execute("""INSERT INTO plan_views VALUES(?,?,?,?,?,?,?) ON CONFLICT(mode,shop)
        DO UPDATE SET subscription=excluded.subscription,state=excluded.state,
        updated=excluded.updated,paid_until=excluded.paid_until""",
        (mode(),shop,customer,sid,state,facts[-1]['created'],until))

def ledger(v):
    return (h('Plan reconciliation')+table('Mode|Business|Subscription|State|Paid through',(
        [e(r['mode']),e(r['shop']),e(r['subscription']),e(r['state']),stamp(r['paid_until']) if r['paid_until'] else '—']
        for r in v.db.execute('SELECT * FROM plan_views ORDER BY updated DESC')))+
        table('Mode|Event|Customer|Invoice|Result|Currency|Minor units',(
        [e(r[k]) for k in ('mode','event','customer','invoice','result','currency','amount')]
        for r in v.db.execute('SELECT * FROM payment_log ORDER BY rowid DESC LIMIT 250')))+
        h('Previous subscriptions')+table('Business|Account|State',([e(x) for x in r] for r in v.db.execute('SELECT shop,customer,state FROM bills'))))
