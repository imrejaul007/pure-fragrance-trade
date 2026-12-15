"""Optional hosted subscriptions. A provider session is never a payment confirmation."""
from portal import *
from urllib.error import URLError
def enabled():
    return bool(env('STRIPE_SECRET') and env('STRIPE_PRICE') and env('STRIPE_WEBHOOK') and env('PLAN_DESCRIPTION') and origin().startswith('https://') and (env('STRIPE_SECRET').startswith('sk_test_') or live() and env('CHARGES')=='approved'))
def billing(v):
    if not enabled():return sub('Plans are disabled pending commercial and payment approval.')
    row=one(v.db,'SELECT * FROM bills WHERE shop=?',v.shop)
    return sub(env('PLAN_DESCRIPTION'))+ (tag(row['state'])+v.form('billing','','Manage plan, invoices and cancellation')if row else v.form('checkout',agree('Continue to hosted checkout to review charges.'),'Review plan'))
def checkout(v,op):
    v.need(v.shop and v.shop in v.shops);check(enabled(),'Billing is disabled.')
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
    if kind.startswith('customer.subscription.'):
        if not any(i['price']['id']==env('STRIPE_PRICE')for i in obj['items']['data']):return
        shop=obj['metadata']['shop'];state='cancelled'if kind.endswith('.deleted')else obj['status']
        db.execute('INSERT INTO bills VALUES(?,?,?,?,?) ON CONFLICT(shop) DO UPDATE SET customer=excluded.customer,subscription=excluded.subscription,state=excluded.state,updated=excluded.updated WHERE excluded.updated>=bills.updated',(shop,obj['customer'],obj['id'],state,data['created']))
    if kind in ('invoice.payment_failed','charge.refunded'):
        db.execute('UPDATE bills SET state=?,updated=? WHERE customer=? AND updated<=?',('past_due'if kind.startswith('invoice')else 'refund_review',data['created'],obj['customer'],data['created']))
