"""Ownership, team membership, scoped inboxes and commercial responses."""
from portal import *
def owner(v):
    return bool(v.shop and v.shop in v.shops and one(v.db,'SELECT user FROM owners WHERE shop=? AND user=?',v.shop,v.uid))
def team(v):
    controls=owner(v)
    rows=allrows(v.db,"SELECT * FROM users WHERE active AND verified AND shop=?",v.shop)
    out=table('Member|Access',([e(r['email']),v.form('remove-member','','Revoke','inline',ref=r['id'])if controls and r['id']!=v.uid else e(r['role'])]for r in rows))
    if controls:
        out+=v.form('invite',inp('email','Member email','email')+agree('Give the recipient access to this company’s leads and catalogue after acceptance.'),'Invite member')
        out+=table('Pending|Expires|Action',([e(r['email']),stamp(r['expiry']),v.form('cancel-invite','','Revoke','inline',ref=r['id'])]for r in allrows(v.db,"SELECT * FROM invitations WHERE shop=? AND state='pending' AND expiry>?",v.shop,now())))
    return out+a('/listing-dispute?shop='+v.shop,'Request an ownership review')
def invitations(v):
    if not v.user['verified']or v.shop or v.user['role']!='buyer':return ''
    return ''.join(v.form('join',agree('Join '+v.shops[r['shop']]['name']+' as a supplier team member.'),'Join team',ref=r['id'])for r in allrows(v.db,"SELECT * FROM invitations WHERE email=? AND state='pending' AND expiry>?",v.user['email'],now()) if r['shop'] in v.shops)
def membership(v,f):
    op=f['op'];db=v.db;ref=f.get('ref','')
    if op=='join':
        v.need(v.user['verified'] and not v.shop and v.user['role']=='buyer')
        invite=one(db,"SELECT * FROM invitations WHERE id=? AND state='pending' AND email=? AND expiry>?",ref,v.user['email'],now())
        check(invite and invite['shop'] in v.shops and f.get('consent')=='yes')
        check(one(db,'SELECT 1 FROM owners o JOIN users u ON o.user=u.id WHERE o.shop=? AND u.id=? AND u.active AND u.shop=o.shop',invite['shop'],invite['inviter']))
        db.execute("UPDATE invitations SET state='accepted' WHERE id=?",(ref,))
        db.execute("UPDATE users SET role='supplier',shop=? WHERE id=?",(invite['shop'],v.uid))
        db.execute('DELETE FROM sessions WHERE user=? AND digest!=?',(v.uid,digest(v.sid)))
    else:
        v.need(owner(v))
        if op=='invite':
            recipient=email(f['email']);ref=token()
            check(f.get('consent')=='yes' and recipient!=v.user['email'])
            db.execute("UPDATE invitations SET state='revoked' WHERE email=? AND shop=? AND state='pending'",(recipient,v.shop))
            db.execute("INSERT INTO invitations VALUES(?,?,?,?,'pending',?)",(ref,v.shop,recipient,v.uid,now()+604800))
            enqueue(db,recipient,'Supplier team invitation','Sign in to your verified account to review the invitation within seven days. '+origin()+'/account')
        if op=='remove-member':
            check(int(ref)!=v.uid and db.execute("UPDATE users SET role='buyer',shop='' WHERE id=? AND shop=? AND role='supplier'",(ref,v.shop)).rowcount)
            db.execute('DELETE FROM sessions WHERE user=?',(ref,))
        if op=='cancel-invite':
            check(db.execute("UPDATE invitations SET state='revoked' WHERE id=? AND shop=? AND state='pending'",(ref,v.shop)).rowcount)
    log(db,v.uid,op,ref);v.redirect('/supplier/team?ok=1')
def offer_form(v,r):
    return h('Send a priced offer')+v.form('prepare',inp('price','Total price','number','',True,'min=".01" step=".01"')+select('currency','Currency',['USD','AED','EUR','GBP','INR'])+inp('quantity','Quantity and unit')+inp('valid','Valid through','date')+inp('freight','Freight and tax terms')+area('note','Supplier notes',req=False),'Review offer',ref=r['id'])
def prepare(v,f):
    from workspace import thread
    r=one(v.db,'SELECT * FROM tickets WHERE id=?',f['ref'])
    thread(v,r,True);check(r['state']!='closed'and r['user']!=v.uid)
    check(f['currency']in ('USD','AED','EUR','GBP','INR') and date.fromisoformat(f['valid'])>=today())
    check(f['quantity'] and f['freight'])
    message='Offer for '+r['subject']+' · '+f['quantity']+'\n'+f['currency']+' '+format(cents(f['price'])/100,'.2f')+' · Valid through '+f['valid']+'\nDelivery and tax terms · '+f['freight']+'\n'+f.get('note','')
    return h('Confirm the response')+sub(message)+v.form('reply','','Send offer',body=message,ref=r['id'])+a(v.path,'Cancel')
def filter_cases(v,rows):
    q=v.q;status=q.get('status','');term=q.get('contains','');since=q.get('since','')
    options=['','received','review','routed','answered','follow-up','approved','rejected','closed','expired']
    form='<form class="filters">'+select('status','Status',options,status)+inp('contains','Destination, quantity or subject','search',term,False)+inp('since','Received since','date',since,False)+'<button>Filter</button>'+a(v.path,'Clear')+'</form>'
    rows=[r for r in rows if (not status or r['state']==status)and term.casefold() in (r['subject']+' '+r['body']).casefold() and datetime.fromtimestamp(r['created'],timezone.utc).date().isoformat()>=since]
    return form,rows
def stats(v,shop):
    sql="""SELECT t.created,min(r.created) FROM tickets t JOIN replies r ON t.id=r.ticket
    WHERE t.kind='quote' AND (t.user IS NULL OR t.user<>r.author) AND (?='' OR t.shop=?) GROUP BY t.id"""
    intervals=[(x[1]-x[0])/3600 for x in allrows(v.db,sql,shop,shop)]
    return sub(f'{len(intervals)} quoted requests · average first response {sum(intervals)/len(intervals):.1f} hours' if intervals else 'There are no recorded response times yet.')
def anomalies(v,payload):
    flags=[]
    for scent,shop,pack,price,checked,sku,link,state in payload:
        same_pack=[x for x in v.prices if (x['scent'],x['supplier'],x['pack'])==(scent,shop,pack)]
        previous=next((x for x in same_pack if x['sku']==sku),None)
        reason=[]
        if not previous:reason.append('new SKU' if same_pack else 'new pack or unit')
        else:
            if abs(price-previous['price_cents'])*4>=previous['price_cents']:reason.append('price change of 25% or more')
            if previous['checked']>checked:reason.append('older than published row')
        if state!='available':reason.append('stock unavailable')
        if checked<str(today()-timedelta(days=7)):reason.append('stale date')
        if reason:flags.append([e(sku),e(pack),e(', '.join(reason))])
    return table('SKU|Pack|Review flags',flags)if flags else sub('No price or unit change flags.')


def country_name(value,known):
    """Collapse aliases to one location and reject unsafe path components."""
    country=destination(value)
    check(country and len(country)<=80 and all(c.isalpha() or c in " -'’" for c in country)
          and country[0].isalpha() and country[-1].isalpha(),'Enter a country name.')
    canonical=next((name for name in known if destination(name)==country),country.title())
    check(not any(slug(name)==slug(canonical) and name!=canonical for name in known),
          'Use the existing country spelling.')
    return canonical


def identity(profile):
    import unicodedata
    names=[profile.get('name'),profile.get('legal_name'),*re.split('[,;]',profile.get('aliases') or '')]
    keys={('name',''.join(c for c in unicodedata.normalize('NFKC',name).casefold() if c.isalnum()))
          for name in names if name}
    keys.discard(('name',''))
    website=urlsplit(profile.get('website') or '')
    if website.hostname:
        host=website.hostname.rstrip('.').removeprefix('www.').encode('idna').decode('ascii')
        keys.add(('site',host))
    return keys


def check_profile(v,key,profile,approval=False):
    """Recheck identity under the same write transaction as the review decision."""
    if profile.get('status')=='suspended':return
    claimed=identity(profile)
    check(any(k=='name' for k,_ in claimed),'Enter the business name.')
    # Preserve previous names and domains of removed businesses for dispute review.
    records=[(r['slug'],json.loads(r['document'])) for r in v.cat.execute('SELECT slug,document FROM suppliers')]
    states="('published')" if approval else "('published','pending')"
    for r in v.db.execute("SELECT subject,payload,state FROM revisions WHERE kind='profile' AND state IN "+states):
        prior=json.loads(r['payload'])
        if key==r['subject'] and profile.get('slug'):
            check(r['state']=='pending' and prior==profile,'This listing identifier is reserved. Review the earlier record.')
        records.append((r['subject'],prior))
    for other,record in records:
        if other!=key and claimed.intersection(identity(record)):
            raise ValueError('Possible duplicate business name, alias or website. Review existing listings and open claims before adding a business.')


def public_document_url(value):
    """Only stable public links are suitable for the catalogue."""
    from ipaddress import ip_address
    parsed=urlsplit(url(value))
    host=parsed.hostname.rstrip('.')
    check('.' in host and not host.endswith(('.local','.internal','.localhost')) and
          not parsed.query and not parsed.fragment and parsed.username is None and
          parsed.port in (None,443) and chr(92) not in value and not any(ord(c)<32 for c in value),
          'Use a permanent public HTTPS link without credentials, query parameters or fragments.')
    try:address=ip_address(host)
    except ValueError:address=None
    check(address is None and not host.replace('.','').isdigit(),'Use a public domain for the document.')
    return value


def evidence_for(v,key):
    codes={row['sku'] for row in v.prices if row['supplier']==key and row['sku']}
    if not accepts_quotes(v.shops.get(key)):return
    for (kind,subject),doc in v.changes.items():
        if kind not in ('document','media') or doc.get('shop')!=key:continue
        if doc.get('expiry','')<str(today()) or doc.get('sku') not in codes:continue
        try:public_document_url(doc.get('url',''))
        except ValueError:continue
        yield doc


def document_review(v,payload):
    shop=payload.get('shop')
    check(accepts_quotes(v.shops.get(shop)),'Check the supplier status before publication.')
    check(payload.get('expiry','')>=str(today()),'This document is overdue for review.')
    public_document_url(payload.get('url',''))
    check(payload.get('sku') and any(row['supplier']==shop and row['sku']==payload['sku'] for row in v.prices),
          'Publish a matching product code for this supplier before approving this link.')


def document_history(v):
    rows=v.db.execute("""SELECT id,kind,payload,state,created,reason FROM revisions
                          WHERE kind IN ('document','media') AND subject LIKE ? ORDER BY id DESC""",(v.shop+'/%',))
    entries=[]
    visible=list(evidence_for(v,v.shop))
    for row in rows:
        doc=json.loads(row['payload'])
        if doc.get('shop')!=v.shop:continue
        status=row['state']
        if status=='published':
            status='Visible' if doc in visible else 'Hidden · check expiry, product code or newer version'
        entries.append([row['id'],e(doc['sku']),e(doc['title']),e(doc['revision']),e(doc['expiry']),e(status),e(row['reason'] or '—')])
    return h('Document history')+table('ID|Product code|Title|Revision|Review by|Status|Decision',entries)
