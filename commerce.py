"""Optional hosted subscriptions. A provider session is never a payment confirmation."""
from portal import *
from urllib.error import URLError
def enabled():
    return bool(env('STRIPE_SECRET') and env('STRIPE_PRICE') and env('STRIPE_WEBHOOK') and env('PLAN_DESCRIPTION') and origin().startswith('https://') and (env('STRIPE_SECRET').startswith('sk_test_') or live() and env('CHARGES')=='approved'))
def entitlement(db, shop):
    """Require a current plan and a matching, unexpired paid period."""
    if not enabled():
        return False
    bill=one(db,'SELECT * FROM bills WHERE shop=?',shop)
    if not bill or bill['state']!='active':
        return False
    latest=one(db, """SELECT l.* FROM billing_ledger l
        JOIN billing_events b ON l.event_id=b.id
        WHERE l.customer=? AND l.subscription=? AND l.outcome IN ('paid','failed','void')
        ORDER BY b.created DESC, (l.outcome!='paid') DESC,l.event_id DESC LIMIT 1""",
        bill['customer'],bill['subscription'])
    if not latest or latest['outcome']!='paid' or latest['paid_until']<=now() or latest['price']!=env('STRIPE_PRICE'):
        return False
    refund=one(db, """SELECT 1 FROM billing_ledger WHERE customer=? AND outcome='refund'
        AND ((invoice<>'' AND invoice=?) OR (charge<>'' AND charge=?) OR (invoice='' AND ?=''))""",
        bill['customer'],latest['invoice'],latest['charge'],latest['charge'])
    return not refund


def ledger(v, customer=''):
    rows=allrows(v.db, """SELECT b.created,l.* FROM billing_ledger l JOIN billing_events b ON l.event_id=b.id
        WHERE (?='' OR l.customer=?) ORDER BY b.created DESC,l.event_id LIMIT 200""",customer,customer)
    return h('Invoice and refund history')+sub('Amounts use the payment provider’s minor currency units. Refunds show the cumulative amount on the charge. Review exceptions before approving any campaign.')+table(
        'Date|Event|Invoice|Subscription|Status|Currency|Minor units',
        ([stamp(r['created']),e(r['event_id']),e(r['invoice'] or 'Unmatched'),e(r['subscription'] or 'Unmatched'),
          e(r['outcome']),e(r['currency']),r['amount']] for r in rows))


def billing(v):
    from business import owner
    if not owner(v):return sub('Only the verified company owner can manage invoices or subscriptions.')
    if not enabled():return sub('Plans are disabled pending commercial and payment approval.')
    row=one(v.db,'SELECT * FROM bills WHERE shop=?',v.shop)
    out=sub(env('PLAN_DESCRIPTION'))
    if not row:return out+v.form('checkout',agree('Continue to hosted checkout to review charges.'),'Review plan')
    return (out+tag(row['state'])+sub('Eligible for campaign review.' if entitlement(v.db,v.shop) else
        'Paid placements are on hold. Check the latest invoice, plan and renewal status.')+
        v.form('billing','','Manage plan, download invoices or cancel')+ledger(v,row['customer']))
def checkout(v,op,consent=False):
    from business import owner
    v.need(owner(v))
    check(enabled(),'Billing is disabled.')
    if op=='checkout':check(consent,'Confirm the plan before continuing.')
    row=one(v.db,'SELECT * FROM bills WHERE shop=?',v.shop)
    base=origin()+'/supplier/billing'
    if op=='checkout':
        check(not row);path='checkout/sessions';payload={'mode':'subscription','line_items[0][price]':env('STRIPE_PRICE'),'line_items[0][quantity]':1,'client_reference_id':v.shop,'success_url':base,'cancel_url':base,'subscription_data[metadata][shop]':v.shop}
    else:
        check(row);path='billing_portal/sessions';payload={'customer':row['customer'],'return_url':base}
    headers={'Authorization':'Bearer '+env('STRIPE_SECRET')}
    if op=='checkout':headers['Idempotency-Key']=digest(v.shop+env('STRIPE_PRICE')+str(now()//3600))
    try:
        with urlopen(Request('https://api.stripe.com/v1/'+path,urlencode(payload).encode(),headers),timeout=7)as r:dest=json.load(r)['url']
    except URLError:raise Status(503,'Payment service unavailable.')
    check(urlsplit(dest).hostname in ('checkout.stripe.com','billing.stripe.com'));v.redirect(url(dest))
def webhook(v,raw):
    if not enabled():raise Status(503,'Billing is disabled.')
    parts=parse_qs(v.env.get('HTTP_STRIPE_SIGNATURE','').replace(',','&'));ts=parts['t'][0]
    sig=hmac.new(env('STRIPE_WEBHOOK').encode(),ts.encode()+b'.'+raw,hashlib.sha256).hexdigest()
    check(abs(now()-int(ts))<=300 and any(hmac.compare_digest(sig,s)for s in parts['v1']))
    data=json.loads(raw);obj=data['data']['object'];kind=data['type'];db=v.db
    check(data['livemode']==(not env('STRIPE_SECRET').startswith('sk_test_')))
    db.execute('BEGIN IMMEDIATE')
    if not db.execute('INSERT OR IGNORE INTO billing_events VALUES(?,?,?)',(data['id'],kind,data['created'])).rowcount:return
    if kind in ('customer.subscription.created','customer.subscription.updated','customer.subscription.deleted',
                'customer.subscription.paused','customer.subscription.resumed'):
        subscription_event(db,kind,obj,int(data['created']))
    elif kind in ('invoice.paid','invoice.payment_failed','invoice.voided','charge.refunded'):
        invoice_event(db,kind,obj,data['id'])


def subscription_event(db,kind,obj,created):
    existing=one(db,'SELECT * FROM bills WHERE subscription=? AND customer=?',obj['id'],obj['customer'])
    shop=existing['shop'] if existing else obj.get('metadata',{}).get('shop','')
    if not shop:return
    priced=any(item['price']['id']==env('STRIPE_PRICE') for item in obj['items']['data'])
    if not priced and not existing:return
    state=('cancelled' if kind.endswith('.deleted') else obj['status'] if priced else 'downgraded')
    prior=one(db,'SELECT * FROM bills WHERE shop=?',shop)
    if prior:
        # A later event for an unrelated subscription cannot replace the
        # owner's existing customer binding. Re-subscription requires review.
        if not existing or created<prior['updated'] or prior['state']=='cancelled':return
        if created==prior['updated'] and state=='active' and prior['state']!='active':return
    db.execute("""INSERT INTO bills VALUES(?,?,?,?,?) ON CONFLICT(shop) DO UPDATE
        SET state=excluded.state,updated=excluded.updated""",
        (shop,obj['customer'],obj['id'],state,created))


def identifier(value):
    if isinstance(value,dict):value=value.get('id')
    return value if isinstance(value,str) else ''


def invoice_event(db,kind,obj,event_id):
    outcome={'invoice.paid':'paid','invoice.payment_failed':'failed',
             'invoice.voided':'void','charge.refunded':'refund'}[kind]
    customer=identifier(obj.get('customer'))
    parent=(obj.get('parent') or {}).get('subscription_details') or {}
    subscription=identifier(obj.get('subscription') or parent.get('subscription'))
    invoice=identifier(obj.get('invoice')) if outcome=='refund' else obj['id']
    charge=obj['id'] if outcome=='refund' else identifier(obj.get('charge'))
    amount=int(obj.get({'refund':'amount_refunded','paid':'amount_paid'}.get(outcome,'amount_due')) or 0)
    currency=str(obj.get('currency') or '').upper()
    expiry=0
    price=''
    if outcome=='paid':
        for line in (obj.get('lines') or {}).get('data',[]):
            details=(line.get('pricing') or {}).get('price_details') or {}
            plan=identifier(line.get('price') or details.get('price'))
            if plan==env('STRIPE_PRICE') and int(line.get('amount',0))>0 and amount>0:
                expiry=max(expiry,int(line['period']['end']))
                price=plan
    db.execute('INSERT INTO billing_ledger VALUES(?,?,?,?,?,?,?,?,?,?)',
               (event_id,customer,subscription,invoice,charge,currency,amount,outcome,expiry,price))
