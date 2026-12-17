"""Access-controlled workflows shared by buyer, business and staff views."""
from portal import *
import business, matching, editorial_desk, form_feedback
STAFF={'reviewer':{'suppliers','claims','catalogue','content','media','enquiries','history','visibility','reports'},'pricing':{'offers','sources','history','catalogue'}}
SECTIONS={'release':'visibility','profile':'suppliers','import':'offers','document':'media','media':'media','article':'content','taxonomy':'catalogue','sponsor':'sponsors'}
def staff(v,section):
    return v.admin or bool(v.user and v.user['verified'] and section in STAFF.get(v.user['role'],set()))
def shop_options(v,first='Choose a supplier'):
    return {'':first,**{k:s['name']for k,s in v.shops.items()}}
def forms(v,retry=None):
    values=retry or {}
    p=v.path;q=v.q
    passwordfield=inp('password','Password · 12 characters minimum','password','',True,'minlength="12" maxlength="256"')
    mailnote=sub('Email delivery is offline. Verification and recovery require a configured sender.') if not configured() else ''
    if p=='/review-match':return matching.panel(v)
    if p=='/sign-in':
        return v.form('login',v.address()+passwordfield,'Sign in',next=safe_path(q.get('next','/account'),v.titles))+a('/register','Create an account')+' · '+a('/recover','Reset password')
    if p=='/register':return sub('Registration creates a buyer account. Suppliers can apply to claim a listing after verifying their email.')+mailnote+v.form('register',v.address()+passwordfield+agree('Save my account details and send a verification link.'),'Create account')+a('/sign-in','Sign in')
    if p=='/recover':
        if q.get('code'):return v.form('reset',passwordfield,'Set new password',code=q['code'])
        return mailnote+v.form('recover',v.address(),'Request recovery link')
    if p=='/confirm':return v.form('confirm','','Confirm request',code=q.get('code',''),purpose=q.get('type',''))
    if p=='/unsubscribe':
        r=one(v.db,'SELECT item,kind FROM subscriptions WHERE unsubscribe=?',q.get('code',''))
        if not r:return sub('Open the complete unsubscribe link from your email to manage that topic.')
        return sub(r['kind']+' · '+v.titles.get(r['item'],r['item']))+v.form('unsubscribe',select('scope','Stop',['This topic','All notifications']),'Stop notifications',code=q['code'])
    if p=='/request-received':return sub('Use the reference on your receipt when contacting support. Signed-in buyers can check their requests in the account area.')+a('/account/quotes','Track requests')
    if p=='/listing-dispute':
        out=sub('Challenge a listing or ownership claim with a public source. Staff will review your case. Opening or closing a dispute does not transfer control of a business.')
        if not v.uid:return out+a('/sign-in?next=/listing-dispute','Sign in to continue')
        if not v.user['verified']:return out+a('/account','Verify your email first')
        return out+v.form('ticket',select('shop','Listing',shop_options(v),values.get('shop',q.get('shop')))+
            inp('subject','What is disputed?',v=values.get('subject',''))+inp('proof','Public evidence URL','url',values.get('proof',''))+
            area('body','Explain the issue and requested correction',values.get('body',''))+
            sub('Keep private documents, credentials and personal identifiers out of the evidence link and description.')+
            agree('Allow directory staff to review my request and contact me at my verified address.'),
            'Open dispute',kind='dispute')+a('/account','Track my requests')+a('/privacy','Privacy notice')
    kind={'/request-quote':'quote','/contact':'contact','/report-correction':'correction','/suppliers/claim':'claim'}.get(p)
    if not kind:return None
    controls=inp('email','Email','email',values.get('email',v.user['email'] if v.uid else ''))
    if kind=='quote':return quote_form(v,{'shop':q.get('shop',''),'subject':v.titles.get(q.get('item'),'')})
    if kind=='claim':
        controls+=a('/listing-dispute','Dispute an existing listing or ownership claim')
        controls+=select('shop','Listing',shop_options(v,'New business'),values.get('shop',q.get('shop')))+inp('subject','Business name',v=values.get('subject',''))+inp('proof','Public business evidence','url',values.get('proof',''))+sub('Sign in with a verified account for ownership review. Never paste credentials or identity documents.')
    else:controls+=inp('subject','Subject or page',v=values.get('subject',q.get('item','')))
    controls+=area('body','Details',values.get('body',''))+agree('Save and review my request.')
    return sub('Requests are saved in the directory. This does not confirm delivery to an outside recipient.')+v.form('ticket',controls,'Submit request',kind=kind)+a('/privacy','Privacy notice')


def quote_form(v,values):
    if v.ar:
        from bilingual import form
        return form(v,values)
    recipients={'':'Directory matching desk',**{k:s['name'] for k,s in v.shops.items() if accepts_quotes(s)}}
    if values.get('shop','') not in recipients:
        return sub('This supplier is unavailable for direct enquiries.')+a('/request-quote','Ask the directory for alternatives')
    prefs=json.loads(v.user['preferences']) if v.uid else {}
    controls=inp('email','Email','email',values.get('email',v.user['email'] if v.uid else ''))
    controls+=select('shop','Recipient',recipients,values.get('shop'))
    controls+=inp('subject','Oil or brief',v=values.get('subject',''))
    controls+=inp('application','Intended application',v=values.get('application',''))
    controls+=inp('quantity','Quantity','number',values.get('quantity',''),attrs='step="any" min=".001"')
    controls+=select('unit','Unit',['kg','g','ml','L','oz','fl oz','units'],values.get('unit',prefs.get('unit')))
    controls+=inp('destination','Destination',v=values.get('destination',prefs.get('destination','')))
    controls+=select('preference','Preferred contact',['Email','Account thread'] if v.uid else ['Email'],values.get('preference'))
    controls+=area('body','Details',values.get('body',''),False)
    controls+=agree('Save and review my request and share my contact and brief with the selected supplier.')
    return sub('Requests are saved in the directory. This does not confirm delivery to an outside recipient.')+v.form('preview-quote',controls,'Review request',kind='quote')+a('/privacy','Privacy notice')


def quote_problem(v,f):
    shop=f.get('shop','')
    if shop and not accepts_quotes(v.shops.get(shop)):
        return 'shop','This supplier is unavailable for direct enquiries. Choose another recipient and review the request.'
    try:email(f.get('email',''))
    except ValueError:return 'email','Enter a valid email.'
    for key in ('subject','application','destination'):
        if not 0<len(f.get(key,''))<=240:return key,'Enter the '+key+' in 240 characters or fewer.'
    if f.get('unit') not in ('kg','g','ml','L','oz','fl oz','units'):return 'unit','Choose a supported quantity unit.'
    if f.get('preference') not in (('Email','Account thread') if v.uid else ('Email',)):
        return 'preference','Choose an available contact method.'
    qty=f.get('quantity','')
    if not (len(qty)<=15 and re.fullmatch(r'(?:[0-9]+(?:[.][0-9]+)?|[.][0-9]+)',qty) and Decimal(qty)>=Decimal('.001')):
        return 'quantity','Enter a quantity of at least 0.001 using digits and a decimal point.'
    if len(f.get('body',''))>12000:return 'body','Shorten the details to 12,000 characters.'
    if f.get('consent')!='yes':return 'consent','Confirm consent before continuing.'


def thread(v,r,supplier=False):
    v.need(bool(r and r['kind']=='quote' and (v.shop and r['shop']==v.shop and r['state'] in ('routed','answered','follow-up','closed') if supplier else r['user']==v.uid)))
    if supplier and r['state']=='closed':
        v.need(one(v.db,'SELECT 1 FROM routed_quotes WHERE ticket=? AND shop=?',r['id'],v.shop))
    v.title=r['subject']
    offer=business.offer_form(v,r) if supplier and r['state']!='closed' else ''
    if not supplier and not r['shop']:offer+=matching.panel(v,r['id'])
    return tag(r['state'])+sub('Recipient · '+v.shops.get(r['shop'],{}).get('name','Matching desk'))+sub(r['body'])+sub(r['contact'])+''.join('<article>'+tag('You'if x['author']==v.uid else 'Response')+sub(x['body'])+sub(stamp(x['created']))+'</article>'for x in allrows(v.db,'SELECT * FROM replies WHERE ticket=? ORDER BY id',r['id']))+(v.form('reply',area('body','Message'),'Send reply',ref=r['id'])+v.form('close','','Close enquiry','inline',ref=r['id']) if r['state'] not in ('closed','expired','rejected')else '')+offer
def tickets(v,mode):
    if mode=='leads':rows=allrows(v.db,"SELECT * FROM tickets WHERE kind='quote' AND shop=? AND (state IN ('routed','answered','follow-up') OR (state='closed' AND EXISTS (SELECT 1 FROM routed_quotes m WHERE m.ticket=tickets.id AND m.shop=tickets.shop))) ORDER BY changed DESC",v.shop)
    else:rows=allrows(v.db,'SELECT * FROM tickets WHERE user=? ORDER BY changed DESC',v.uid)
    filters,rows=business.filter_cases(v,rows)
    return filters+table('Reference|Request|Status|Updated',([e(r['id'][:10]),a(('/supplier/leads/' if mode=='leads' else '/account/quotes/')+r['id'],r['subject'])if r['kind']=='quote'else e(r['subject']),e(r['state']),stamp(r['changed'])]for r in rows if mode!='claims' or r['kind']=='claim'))
def workspace(v):
    p=v.path;db=v.db;v.need()
    if p.startswith('/account/quotes/') or p.startswith('/supplier/leads/'):
        return thread(v,one(db,'SELECT * FROM tickets WHERE id=?',p.split('/')[-1]),p.startswith('/supplier'))
    if p not in SCREENS:return None
    section=p.rsplit('/',1)[-1]
    if p.startswith('/account'):
        out=v.links('Buyer')+v.form('logout','','Sign out','inline')
        if section=='account':
            out+=h(v.user['email'])+a('/supplier','Supplier workspace')
            if v.admin or v.user['role']in STAFF:out+=' · '+a('/admin','Staff dashboard')
            if not v.user['verified']:out+=sub('Email verification is pending.')+v.form('verify','','Request a new link','inline')
            return out+business.invitations(v)+h('Your requests')+tickets(v,'buyer')
        if section=='saved':return out+grid('<div>'+card(r[0],v.titles.get(r[0].split('?')[0],r[0]),r[0])+v.save(r[0])+'</div>' for r in allrows(db,'SELECT item FROM saved WHERE user=?',v.uid))
        if section=='quotes':return out+tickets(v,'buyer')
        if section=='alerts':
            v.need(v.user['verified'])
            return out+table('Topic|Pack|Threshold|State|Action',([a(r['item'],r['kind']),e(r['pack']),cash(r['cents']) if r['cents']else '—',e(r['state']),v.form('manage',(inp('threshold','USD threshold','number',format(r['cents']/100,'.2f'),True,'step=".01" min=".01"') if r['kind']=='alert' else '')+select('state','Change',['paused','active','stopped'],r['state']),'Apply','inline',ref=r['id'])]for r in allrows(db,"SELECT * FROM subscriptions WHERE email=? AND state IN ('paused','active')",v.user['email'])))
        pref=json.loads(v.user['preferences'])
        return out+v.form('sessions','','Sign out other devices','inline')+v.form('settings',inp('destination','Delivery destination',v=pref.get('destination',''),req=False)+select('unit','Preferred unit',['kg','g','ml','L','oz','fl oz'],pref.get('unit'))+select('notify','Reply emails',['yes','no'],pref.get('notify')))+a('/account/export.json','Download my data')+v.form('delete',agree('Request staff review of account deletion.'),'Request deletion')
    if p.startswith('/supplier'):
        out=v.links('Supplier')
        if section=='claims':return out+action('/suppliers/claim','Start a claim')+tickets(v,'claims')
        if not v.shop:return out+sub('An approved claim and verified email are required to manage a business.')+action('/suppliers/claim','Claim a listing')
        v.need(v.shop in v.shops)
        s=v.shops[v.shop];out+=h(s['name'])
        if section=='supplier':
            return out+table('Update|State|Review note|Date',([e(r['kind']),e(r['state']),e(r['reason']or ''),stamp(r['created'])]for r in allrows(db,'SELECT * FROM revisions WHERE owner=? ORDER BY id DESC',v.uid)))+tickets(v,'leads')
        if section=='profile':return out+profile_form(v,s)
        if section=='leads':return out+tickets(v,'leads')
        if section=='catalogue':
            from catalogue import prices
            return out+action('/supplier/imports','Submit price file')+prices(v,[r for r in v.prices if r['supplier']==v.shop])
        if section=='imports':return out+import_form(v,v.shop)
        if section=='documents':
            out+=business.document_history(v)
            out+=sub('Submit a permanent public HTTPS link without query parameters. A reviewer must confirm the product code, scope and rights before publication. Never submit a private or signed link.')
            return out+v.form('propose',select('kind','Type',['document','media'])+inp('title','Document name or image description')+inp('sku','Matching SKU')+inp('revision','Revision')+inp('rights','Rights holder and permission')+inp('expiry','Expiry or review date','date')+inp('url','Public source link','url')+agree('I am authorised to share this URL.'),'Submit for review')
        if section=='team':
            return out+business.team(v)
        if section=='insights':return out+reports(v,v.shop)
        if section=='billing':
            from commerce import billing
            return out+billing(v)
        if section=='sponsorship':return out+sub('Placement requests are reviewed separately from ranking. No booking or charge is made.')+v.form('propose',inp('title','Campaign label')+inp('start','Start','date')+inp('end','End','date'),'Submit proposal',kind='sponsor')
    if p.startswith('/admin'):
        v.need(v.admin or v.user['role'] in STAFF and (section=='admin' or staff(v,section)))
        return '<div class="tabs">'+''.join(a(k,x[0])for k,x in SCREENS.items()if x[1]=='Admin'and (k=='/admin'or staff(v,k.split('/')[-1])))+'</div>'+admin(v,section)
def reports(v,shop=''):
    route='/suppliers/'+shop
    where=' WHERE route=?'if shop else ''
    args=(route,)if shop else ()
    summary=business.stats(v,shop)
    if not shop:
        from reporting import panel
        summary=panel(v)+summary
        total,empty=one(v.db,"SELECT COALESCE(SUM(count),0),COALESCE(SUM(CASE WHEN event='empty search' THEN count ELSE 0 END),0) FROM events WHERE event IN ('search','empty search')")
        summary+=sub(f'{empty} of {total} consented searches returned no results ({empty*100/total:.1f}%).' if total else 'No consented searches yet.')
        summary+=h('Product interest')+sub('Only confirmed subscriptions count as active interest. No orders are created.')
        summary+=table('Concept|Confirmed|Pending confirmation',(
            [e(v.titles[path]),*one(v.db,"SELECT COUNT(CASE WHEN state='active' THEN 1 END), COUNT(CASE WHEN state='pending' THEN 1 END) FROM subscriptions WHERE kind='waitlist' AND item=?",path)]
            for path,item in EDIT.items() if isinstance(item,dict) and 'spec' in item))
        summary+=table('Offer status|Count',([k,sum(r['status']==k for r in v.prices)] for k in ('available','unavailable','historical','stale')))
    return summary+table('Day|Event|Page|Count',([e(x)for x in r]for r in allrows(v.db,'SELECT * FROM events'+where+' ORDER BY day DESC LIMIT 500',*args)))+table('Lead state|Count',([e(r[0]),r[1]]for r in allrows(v.db,"SELECT state,count(*) FROM tickets WHERE kind='quote' AND (?='' OR shop=?) GROUP BY state",shop,shop)))
def profile_form(v,s):
    return v.form('propose',''.join(inp(k,l,v=', '.join(s[k])if isinstance(s.get(k),list)else s.get(k,'')or '',req=k in ('name','country','website'))for k,l in [('name','Trading name'),('legal_name','Public legal name'),('aliases','Aliases, comma separated'),('country','Country'),('city','City'),('website','Website'),('min_order_qty','Order minimum'),('ships_to','Destinations, comma separated'),('scents','Families, comma separated'),('applications','Supported applications'),('dispatch','Dispatch point'),('samples','Sampling terms'),('affiliation','Ownership disclosure')])+inp('evidence','Source URL','url')+inp('verified_at','Evidence date','date')+ (select('status','Listing',['active','suspended'])if staff(v,'suppliers')else ''),'Send for review',kind='profile',shop=s['slug'])
def import_form(v,k):
    return a('/api/template.csv','Download a CSV template')+sub('Use scent paths such as /oils/amber and pack labels such as 16 oz. Use available or unavailable. One row per scent, SKU and pack.')+v.form('preview',area('csv','Price CSV','sku,scent,pack,price_usd,checked,url,status'),'Preview import',shop=k)
def admin(v,s):
    db=v.db;q=v.q
    if s=='admin':
        out=table('Queue|Count|Over 48 hours',([e(r[0]),r[1],r[2]]for r in allrows(db,"SELECT kind,count(*),sum(changed<?) FROM tickets WHERE state NOT IN ('closed','approved','rejected','expired') GROUP BY kind",now()-172800)))
        from duty import on_call
        out+=sub('Duty administrator · '+(on_call(db) or 'No verified administrator configured'))
        out+=a('/admin/enquiries?queue=Overdue','Overdue enquiries and corrections')+' · '+a('/admin/claims?queue=Overdue','Overdue claims and disputes')+' · '+a('/admin/sources','Pack and feed checks')
        out+=table('Operations|Records',[
            ['Unreviewed changes',one(db,"SELECT count(*) FROM revisions WHERE state='pending'")[0]],
            ['Awaiting a first response',one(db,"SELECT count(*) FROM tickets WHERE kind='quote' AND state IN ('routed','received','review')")[0]],
            ['Delivery needs review',one(db,"SELECT count(*) FROM outbox WHERE state IN ('failed','uncertain','bounced','complaint')")[0]],
            ['Stale or historical prices',sum(r['status']in ('historical','stale') for r in v.prices)],
            ['Undated suppliers',sum(not s['verified_at'] for s in v.shops.values())]])
        return out+table('Job|Details|Checked',([e(r[0]),e(r[1]),stamp(r[2])]for r in db.execute('SELECT * FROM jobs')))+(a('/audit.html','Read baseline audit') if v.admin else '')
    if s=='access':
        return table('Account|Verified|Role|Company|Access',([e(r['email']),r['verified'],e(r['role']),e(r['shop']),v.form('access',select('role','Role',['buyer','supplier','reviewer','pricing','admin'],r['role'])+select('shop','Business',shop_options(v,'None'),r['shop'])+select('active','Access',{'1':'Enabled','0':'Suspended'},r['active']),'Update','inline',ref=r['id'])]for r in db.execute('SELECT * FROM users')))
    if s in ('enquiries','claims'):return matching.queue(v,s=='claims')
    if s=='reports':return reports(v)
    if s=='history':
        return '<form class="filters">'+''.join(inp(x,x.title(),'date' if x=='since'else 'text',q.get(x,''),False)for x in ('actor','reference','since'))+'<button>Filter</button></form>'+table('Actor|Action|Reference|Date',([e(r[1]),e(r[2]),e(r[3]),stamp(r[4])] for r in allrows(db,"SELECT * FROM actions WHERE (?='' OR actor=?) AND instr(ref,?) AND date(created,'unixepoch')>=? ORDER BY id DESC LIMIT 500",q.get('actor',''),q.get('actor',''),q.get('reference',''),q.get('since',''))))
    if s=='visibility':
        from launch import readiness
        tests,counts=readiness(v)
        out=h('Launch checks')+sub('Configuration checks do not establish delivery or indexing. Verify the public domain, field performance, restored backup and provider receipts independently.')
        out+=table('Control|Status',([e(k),'Yes' if ok else 'No'] for k,ok in tests.items()))
        out+=table('Coverage and exceptions|Count',([e(k),n] for k,n in counts.items()))
        out+=editorial_review.controls(v)+table('Route|Eligibility',([a(k,k) if '{' not in k else e(k), 'Eligible' if k in v.published else 'Held']for k in sorted(v.titles)))
    if s=='sources':
        from reconciliation import exceptions,RESEARCH,weekly_reviews
        from collections import Counter
        records=list(exceptions(v.cat,v.shops,v.prices))
        counts=Counter(row['review'] for row in records)
        queue=list(weekly_reviews(v.cat,v.shops,v.prices))
        out=h('Weekly pack review')+sub('Check each exact product code seven days after observation. Historical packs need a product code first. Source candidates remain separate from approved observations.')
        out+=table('Feed|Latest check|Result',([e(r[0][5:]),stamp(r[2]),e(r[1])] for r in db.execute("SELECT * FROM jobs WHERE job LIKE 'Feed %' ORDER BY job")))
        out+=table('Supplier|Due|Scheduled|On hold|Next scheduled check',(
            [a('/admin/offers?shop='+k,v.shops[k]['name']),sum(x['state']=='due' for x in items),
             sum(x['state']=='scheduled' for x in items),sum(x['state']=='hold' for x in items),
             min((x['due_on'] for x in items if x['state']=='scheduled'),default='—')]
            for k in sorted({x['supplier'] for x in queue})
            for items in [[x for x in queue if x['supplier']==k]]))
        out+=action('/admin/weekly-review.csv','Download weekly review with source links')
        out+=h('Historical pack review')+sub(RESEARCH['scope'])
        out+=table('Check|Packs',([e(key),n] for key,n in sorted(counts.items())))
        out+=action('/admin/supplier-review.csv','Download supplier verification worksheet')
        out+=action('/admin/pack-review.csv','Download complete exception list')
        out+='<form class="filters">'+select('shop','Supplier',{'':'All',**{k:v.shops.get(k,{}).get('name',k) for k in sorted({r['supplier'] for r in records})}},q.get('shop'))+select('check','Check',['']+sorted(counts),q.get('check'))+'<button>Filter</button></form>'
        out+=h('Merchant recheck')+sub('The second check compares displayed packs with historical totals. Confirm currency, exact variant and rights before publishing. A matching title or amount does not establish stock.')
        followups=Counter(r['followup_result'] for r in records)
        out+=table('Latest result|Packs',([a('/admin/sources?'+urlencode({'followup':label}),label),n] for label,n in sorted(followups.items())))
        out+=a('/admin/sources','Show all pack checks')
        showing=[r for r in records if (not q.get('followup') or r['followup_result']==q['followup']) and (not q.get('shop') or r['supplier']==q['shop']) and (not q.get('check') or r['review']==q['check'])]
        out+=sub(str(len(showing))+' rows · amounts in USD before freight or tax. A current SKU in the same pack is a separate observation.')
        out+=table('Supplier|Oil|Pack|History|Candidate page|First amount|Initial check|Current SKUs|Follow-up|Recheck amount|Observed code',(
            [a('/admin/offers?shop='+r['supplier'],r['supplier']),a(r['scent'],r['scent'][6:]),e(r['pack']),cash(r['history_usd_cents']),
             a(r['candidate_url'],r['candidate']) if r['candidate_url'] else 'Unknown',
             cash(r['candidate_usd_cents']) if r['candidate_usd_cents'] else '—',e(r['review']),e(r['current_skus'] or '—'),e(r['followup_date']+' · '+r['followup_result']),cash(r['followup_usd_cents']) if r['followup_usd_cents']!='' else '—',e(r['observed_code'] or '—')]
            for r in showing))
        return out+h('Listing evidence')+table('Supplier|Original check|Source observation|Link review',(
            [a('/suppliers/'+k,z['name']),e(z['verified_at'] or 'Unknown'),a(doc['url'],doc['scope']+' · '+doc['date']) if doc else 'Needs research',e(doc.get('link_reviewed','')+' · '+doc.get('review_method','')) if doc else '—']
            for k,z in v.shops.items() for doc in [z.get('source_check')]))
    if s=='messages':
        out=sub('Sent means the mail server accepted the message. Delivery requires a separate receipt. Check uncertain submissions with the provider before any resend.')
        out+=table('ID|Message|Attempts|Status|Message ID|Action',(
            [r['id'],e(r['subject']),r['attempts'],e(r['state']),e(r['message_id'] or '—'),
             v.form('retry','','Retry','inline',ref=r['id']) if r['state']=='failed' else '—']
            for r in db.execute('SELECT o.*,i.message_id FROM outbox o LEFT JOIN mail_ids i ON i.outbox_id=o.id ORDER BY o.id DESC LIMIT 250')))
        return out+table('List|Topic|State|Count',([e(x)for x in r]for r in db.execute('SELECT kind,item,state,count(*) FROM subscriptions GROUP BY kind,item,state')))
    if s=='billing':
        from commerce import ledger
        return ledger(v)
    if s!='visibility':out=''
    if s in ('suppliers','offers'):
        k=q.get('shop','')
        out='<form class="filters">'+select('shop','Supplier',shop_options(v),k)+'<button>Open</button></form>'
        if k in v.shops:out+=profile_form(v,v.shops[k]) if s=='suppliers'else import_form(v,k)
        if s=='suppliers' and not k:out+=h('Add a business')+profile_form(v,{'slug':''})
    if s=='content':out+=editorial_desk.compose(v)
    if s=='catalogue':
        out+=v.form('propose',select('item','Page',{k:v.titles[k] for k in v.scents})+area('text','Revised description')+inp('evidence','Source','url')+inp('due','Next review','date'),'Submit revision',kind='taxonomy')
    for r in db.execute("SELECT * FROM revisions ORDER BY id DESC"):
        if SECTIONS.get(r['kind'])!=s:continue
        if r['state'] in ('draft','superseded') and r['owner']!=v.uid:continue
        out+='<article>'+tag(r['state'])+h(str(r['id'])+' · '+r['subject'])+sub('Submitted by #'+str(r['owner'])+' · '+stamp(r['created']))+'<pre>'+e(json.dumps(json.loads(r['payload']),indent=2,ensure_ascii=False))+'</pre>'+sub(r['reason']or '')
        if r['kind']=='article':out+=editorial_desk.details(v,r)
        if r['kind']=='import':out+=business.anomalies(v,json.loads(r['payload']))
        inspection=''
        if r['kind'] in ('document','media') and r['state']=='pending':
            inspection='<label class="check"><input type="checkbox" name="inspected" value="yes">I confirmed public access, scope, revision, matching product code and publication rights.</label>'
        if r['state']in ('published','pending','scheduled'):out+=v.form('review',inspection+select('decision','Decision',['withdrawn']if r['state']in ('published','scheduled')else ['rejected','published'])+area('reason','Reason'),'Record decision',ref=r['id'])
        out+='</article>'
    return out or sub('No submissions yet.')
def submit(v,f):
    db=v.db;op=f['op'];p=v.path;uid=v.uid
    def val(k,n=240):
        x=f.get(k,'');check(0<len(x)<=n,'Check '+k+' and try again.');return x
    def saved():v.redirect(safe_path(p,v.titles)+'?ok=1' if p in v.titles else '/account?ok=1')
    def metric(kind,route):
        if v.cookies.get('pft_metrics')=='yes':event(db,kind,route)
    if op=='assign-case':return matching.assign(v,f)
    if op=='propose-match':return matching.propose(v,f)
    if op=='decide-match':return matching.decide(v,f)
    if op=='metrics':
        check(f['choice'] in ('yes','no'));v.cookie('pft_metrics',f['choice'],31536000);saved()
    if op=='event':
        if f.get('route')in v.titles and f.get('event')in ('supplier click','filters','compare','quote start','download','pack change','invalid form'):metric(f['event'],f['route'])
        return ''
    if op in ('login','register','recover'):
        address=email(f['email']);u=one(db,'SELECT * FROM users WHERE email=? AND active=1',address)
        if op=='login':
            hashed=password(f['password'],u['password'].split(':')[0] if u else None)
            check(u and hmac.compare_digest(hashed,u['password']),'Check your email and password.')
            sid=token();db.execute('DELETE FROM sessions WHERE digest=?',(digest(v.sid),))
            db.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(sid),u['id'],now()+604800));v.cookie('pft_session',sid,604800);v.cookie('pft_csrf',token(),604800);v.redirect(safe_path(f.get('next','/account'),v.titles))
        if op=='register':
            check(f.get('consent')=='yes')
            hashed=password(f['password'])
            if not u:
                ref=db.execute('INSERT INTO users(email,password,created) VALUES(?,?,?)',(address,hashed,now())).lastrowid
                confirmation(db,address,'verify',ref)
        elif u:confirmation(db,address,'recover',u['id'])
        return sub('If eligible, check your email for a link.'if configured()else 'Email delivery is offline. Verification and recovery are pending.')+a('/sign-in','Sign in')
    if op=='reset':
        ref=take(db,val('code'),'recover')
        db.execute('UPDATE users SET password=? WHERE id=?',(password(f['password']),ref));db.execute('DELETE FROM sessions WHERE user=?',(ref,));db.execute("DELETE FROM tokens WHERE purpose='recover' AND ref=?",(ref,));v.redirect('/sign-in')
    if op=='confirm':
        purpose=val('purpose');check(purpose in ('verify','subscribe'))
        ref=take(db,val('code'),purpose)
        if purpose=='verify':db.execute('UPDATE users SET verified=1 WHERE id=?',(ref,))
        else:
            check(db.execute("UPDATE subscriptions SET state='active' WHERE id=? AND state='pending'",(ref,)).rowcount)
            r=one(db,'SELECT * FROM subscriptions WHERE id=?',ref);metric(r['kind']+' confirmed',r['item'])
        return sub('Confirmed. Your request is active.')+a('/account','My account')
    if op=='unsubscribe':
        r=one(db,'SELECT id FROM subscriptions WHERE unsubscribe=?',val('code'));check(r)
        if f.get('scope')=='All notifications':
            for other in allrows(db,'SELECT id FROM subscriptions WHERE email=(SELECT email FROM subscriptions WHERE id=?)',r[0]):stop(db,other[0])
        else:stop(db,r[0])
        return sub('Notifications stopped.')
    if op=='subscribe':
        check(f.get('consent')=='yes');kind=val('kind');item=val('item')
        check((kind=='updates' and (item=='/data'or item in EDIT and item.startswith('/guides/')))or(kind=='waitlist'and 'spec'in EDIT.get(item,{}))or(kind=='alert'and item in v.scents and any(r['scent']==item and r['pack']==f['pack']for r in v.prices)))
        subscribe(db,email(f['email']),kind,item,f['pack'] if kind=='alert'else '',cents(val('price'))if kind=='alert'else 0)
        return sub('If eligible, confirm the request by email.'if configured()else 'Request saved. Email confirmation is pending while delivery is offline.')
    if op=='edit-quote' and p in ('/request-quote','/ar/request-quote'):
        v.title='تعديل الطلب' if v.ar else 'Edit your request'
        if f.get('shop') and not accepts_quotes(v.shops.get(f['shop'])):
            return form_feedback.render(v,quote_form(v,dict(f,shop='')),'shop','This supplier is no longer available. Review the recipient before continuing.')
        return quote_form(v,f)
    if op=='preview-quote' or (op=='ticket' and f.get('kind')=='quote'):
        issue=quote_problem(v,f)
        if issue:
            check(p in ('/request-quote','/ar/request-quote'),issue[1])
            values=dict(f,shop='') if issue[0]=='shop' else f
            return form_feedback.render(v,quote_form(v,values),*issue)
    if op=='ticket' and p in form_feedback.ROUTES and f.get('kind')==form_feedback.ROUTES[p]:
        if f['kind']=='dispute':v.need(bool(v.user and v.user['verified']))
        issue=form_feedback.problem(v,f)
        if issue:return form_feedback.render(v,forms(v,f),*issue)
    if op=='preview-quote':
        k=f.get('shop','')
        fields=('email','subject','application','quantity','unit','destination','preference','body')
        if p=='/ar/request-quote':
            from bilingual import preview
            return preview(v,k,{key:f.get(key,'') for key in fields})
        details=table('Field|Your request',[[e(x.title()),e(f.get(x,''))]for x in fields])
        return h('Confirm recipient')+sub(v.shops[k]['name'] if k else 'Directory matching desk')+details+v.form('ticket',agree('Send this exact request to the selected recipient.'),'Submit request',kind='quote',shop=k,**{key:f.get(key,'')for key in fields})+v.form('edit-quote','','Edit request','inline',shop=k,**{key:f.get(key,'')for key in fields})
    if op in ('ticket','delete'):
        if op=='delete':
            v.need()
            check(f.get('consent')=='yes','Confirm the request for staff review.')
            pending=one(db,"SELECT id FROM tickets WHERE user=? AND kind='deletion' AND state IN ('received','review') ORDER BY created DESC LIMIT 1",uid)
            if pending:
                return h('Deletion review already requested')+sub('Keep reference '+pending[0]+'. Your account is still active during review.')+a('/account','Check request status')
            f.update(email=v.user['email'],kind='deletion',subject='Delete account',body='Deletion requested')
        check(f.get('consent')=='yes')
        kind=val('kind');check(kind in ('claim','quote','contact','correction','dispute')or op=='delete')
        if kind=='dispute':
            v.need(bool(v.user and v.user['verified']))
            check(p=='/listing-dispute' and f.get('shop') in v.shops,'Choose a listed business.')
            f['email']=v.user['email']
            if one(db,'''SELECT 1 FROM tickets WHERE kind='dispute' AND user=? AND shop=?
                    AND state IN ('received','review') AND nonce<>?''',uid,f['shop'],val('nonce')):
                return form_feedback.render(v,forms(v,f),'shop','You already have an open dispute for this listing. Check your account for its status.')
        address=email(val('email'));shop=f.get('shop','');check(not shop or shop in v.shops)
        subject=val('subject');body=f.get('body','');nonce=val('nonce')
        if kind=='quote':
            body=' · '.join(val(k)for k in ['application','quantity','unit','destination','preference'])+'\n'+body
        else:
            val('body',12000)
            if kind in ('claim','dispute'):body+='\n'+url(val('proof'))
        rid=token();state='received'
        if kind=='quote'and shop and one(db,"SELECT id FROM users WHERE shop=? AND verified AND active",shop):
            if ships_to(v.shops[shop],f['destination']):state='routed'
        if not one(db,'SELECT id FROM tickets WHERE nonce=?',nonce):
            db.execute('INSERT INTO tickets VALUES(?,?,?,?,?,?,?,?,?,?,?)',(rid,kind,uid,address,shop,subject,body,state,now(),now(),nonce))
            log(db,uid,kind,rid);metric(kind,'/suppliers/'+shop if shop else p)
            queued=enqueue(db,address,'Request received','Your Pure Fragrance Trade reference is '+rid+'. This is a receipt only.')
            if state=='routed':
                db.execute("INSERT INTO routed_quotes VALUES(?,?,?)",(rid,shop,now()))
                tell_team(db,shop)
            elif configured() and mailbox('SUPPORT'):
                enqueue(db,env('SUPPORT'),'Directory review required',
                        'Review the new '+kind+' request in the staff queue. '+origin()+('/admin/claims' if kind in ('claim','dispute') else '/admin/enquiries'),
                        'staff-'+rid)
        else:return sub('سُجّل هذا الطلب مسبقاً.' if v.ar else 'This request was already received. No duplicate was created.')
        if v.ar and kind=='quote':
            from bilingual import receipt
            return receipt(v,rid,state,queued)
        if kind=='deletion':
            v.title='Deletion review requested'
            return h('Reference '+rid)+sub('Your account remains active until staff complete the review. Keep this reference when contacting support.')+a('/account','Check request status')
        v.title='Request received'
        return h('Reference '+rid)+sub('Directory status · '+state+'. '+('An email receipt is queued.'if configured() and queued else 'Keep your reference for follow-up.'))+a('/request-received','How to follow up')
    v.need()
    if op in ('invite','remove-member','cancel-invite','join'):return business.membership(v,f)
    if op=='prepare':return business.prepare(v,f)
    if op=='sessions':
        db.execute('DELETE FROM sessions WHERE user=? AND digest!=?',(uid,digest(v.sid)));saved()
    if op=='logout':
        db.execute('DELETE FROM sessions WHERE digest=?',(digest(v.sid),));v.cookie('pft_session','',0);v.redirect('/')
    if op=='verify':
        check(not v.user['verified']);confirmation(db,v.user['email'],'verify',uid);saved()
    if op=='save':
        item=val('item',1500);check(safe_path(item,v.titles)==item and item.split('?')[0] not in ('/confirm','/recover','/unsubscribe','/review-match'))
        if not db.execute('DELETE FROM saved WHERE user=? AND item=?',(uid,item)).rowcount:db.execute('INSERT INTO saved VALUES(?,?)',(uid,item))
        v.redirect(item if p!='/account/saved' else p)
    if op=='settings':
        db.execute('UPDATE users SET preferences=? WHERE id=?',(json.dumps({k:f.get(k,'')[:150]for k in ('destination','unit','notify')}),uid));saved()
    if op=='manage':
        v.need(v.user['verified']);state=val('state');check(state in ('active','paused','stopped'))
        check(db.execute("UPDATE subscriptions SET state=? WHERE id=? AND email=? AND state IN ('active','paused')",(state,f['ref'],v.user['email'])).rowcount)
        if 'threshold' in f:db.execute("UPDATE subscriptions SET cents=?,last_event='' WHERE id=? AND kind='alert' AND cents!=?",(cents(f['threshold']),f['ref'],cents(f['threshold'])))
        if state!='active':stop(db,f['ref'],state)
        saved()
    if op in ('reply','close','route'):
        r=one(db,'SELECT * FROM tickets WHERE id=?',val('ref'));check(r)
        shop=r['shop'];rid=r['id']
        if op=='route':
            v.need(staff(v,'claims'if r['kind'] in ('claim','dispute') else 'enquiries'))
            state=val('state');dest=f.get('shop','');reason=val('reason',2000)
            check(not dest or dest in v.shops or (r['kind']=='dispute' and dest==shop))
            check(r['state'] not in matching.FINAL,'This request is already resolved.')
            if r['kind']=='dispute':
                assignee=one(db,'SELECT owner FROM case_owners WHERE ticket=?',rid)
                v.need(bool(assignee and assignee[0]==uid and r['user']!=uid))
                check(dest==shop and (r['state'],state) in {
                    ('received','review'),('review','closed'),('review','rejected')},
                    'Review the dispute before resolving it. Access changes require separate approval.')
            elif r['kind']=='claim':
                check(state in ('approved','rejected')and r['state']=='received')
                if state=='approved':
                    check(not shop or dest==shop,'An existing listing claim cannot be transferred to a different business.')
                    check(not one(db,'SELECT user FROM owners WHERE shop=?',dest),'This company already has an owner. Open a dispute for reassignment.')
                    check(dest and r['user']!=uid and db.execute("UPDATE users SET shop=?,role='supplier' WHERE id=? AND verified AND active AND role='buyer' AND email=?",(dest,r['user'],r['contact'])).rowcount,'The applicant needs a verified matching buyer account.')
                    db.execute('INSERT INTO owners VALUES(?,?)',(dest,r['user']))
            else:
                check(state in ('review','routed','follow-up','rejected','expired','closed'))
                if state in ('routed','follow-up'):
                    check(r['kind']=='quote' and dest and dest==shop and accepts_quotes(v.shops.get(dest)) and one(db,'SELECT id FROM users WHERE active AND verified AND shop=?',dest),'Route only to the confirmed recipient with an approved account. Obtain a new request before changing recipients.')
                    db.execute("INSERT OR IGNORE INTO routed_quotes VALUES(?,?,?)",(rid,dest,now()))
                    tell_team(db,dest)
                else:check(dest==shop,'A recipient change requires new consent.')
            if state in matching.FINAL:
                db.execute("UPDATE match_proposals SET state='cancelled' WHERE ticket=? AND state='pending'",(rid,))
            shop=dest;log(db,uid,'decision · '+reason,rid)
            next_step={
                'review':'Staff are reviewing the request. Keep the reference for follow-up.',
                'approved':'Sign in to your supplier workspace to check the listing.',
                'rejected':'Contact the directory with this reference and any new supporting evidence.',
                'expired':'Submit a new request if you still need help.',
                'closed':'Contact the directory with this reference if the issue remains.',
                'follow-up':'The supplier has been asked to follow up.',
                'routed':'The supplier can now view the enquiry. Keep this reference for follow-up.'
            }
            enqueue(db,r['contact'],'Request status','Reference '+rid+' · '+state+'\n'+next_step[state])
        else:
            thread(v,r,r['user']!=uid);check(r['state'] not in ('closed','rejected','expired'))
            state='closed'
            if op=='close':
                db.execute("UPDATE match_proposals SET state='cancelled' WHERE ticket=? AND state='pending'",(rid,))
            if op=='reply':
                db.execute('INSERT INTO replies(ticket,author,body,created) VALUES(?,?,?,?)',(rid,uid,val('body',12000),now()))
                state='answered' if uid!=r['user']else 'follow-up'
                if uid==r['user']:
                    check(r['state']in ('routed','answered','follow-up'),'Wait for routing before following up.');tell_team(db,shop)
                else:
                    u=one(db,'SELECT preferences FROM users WHERE id=?',r['user'])
                    if not u or json.loads(u[0]).get('notify')!='no':enqueue(db,r['contact'],'Supplier response',val('body',12000)+'\nReference '+rid)
                metric('reply','/suppliers/'+shop)
        if state in matching.FINAL:
            db.execute("UPDATE match_proposals SET state='cancelled' WHERE ticket=? AND state='pending'",(rid,))
        db.execute('UPDATE tickets SET state=?,shop=?,changed=? WHERE id=?',(state,shop,now(),rid));log(db,uid,state,rid);v.redirect(p)
    if op=='access':
        v.need(v.admin);ref=int(val('ref'));role=val('role');shop=f.get('shop','')
        check(ref!=uid and role in ('buyer','supplier','pricing','reviewer','admin')and (shop in v.shops if role=='supplier'else not shop) and f['active']in ('0','1'))
        check(db.execute("UPDATE users SET role=?,shop=?,active=? WHERE id=? AND (verified OR ?='buyer')",(role,shop,f['active'],ref,role)).rowcount)
        db.execute('DELETE FROM owners WHERE user=? AND (shop!=? OR ?=0)',(ref,shop,int(f['active'])))
        db.execute('DELETE FROM sessions WHERE user=?',(ref,));log(db,uid,'access '+role+' '+shop,str(ref));saved()
    if op=='retry':
        v.need(v.admin);check(configured());check(db.execute("UPDATE outbox SET state='queued',next_attempt=? WHERE id=? AND state='failed'",(now(),val('ref'))).rowcount);saved()
    if op=='technical-review':
        v.need(staff(v,'content'))
        editorial_desk.technical(v,f)
        saved()
    if op=='release-proposal':
        v.need(staff(v,'visibility'))
        return sub('Review reference #'+str(editorial_review.propose(v,f)))+a('/admin/visibility','Review decisions')
    if op=='review':
        r=one(db,'SELECT * FROM revisions WHERE id=?',val('ref'));check(r);v.need(staff(v,SECTIONS[r['kind']]))
        if f.get('decision')=='published':
            payload=json.loads(r['payload'])
            if r['kind']=='article':
                check(editorial_desk.signed(db,r),'An independent technical check of this exact revision is required.')
            if r['kind']=='profile':
                business.check_profile(v,r['subject'],payload,approval=True)
                if r['subject'] not in v.shops:
                    check(not one(db,"SELECT 1 FROM revisions WHERE kind='profile' AND subject=? AND state='published'",r['subject'])
                          and not one(db,"SELECT 1 FROM users WHERE shop=?",r['subject'])
                          and payload.get('slug')==r['subject'] and not one(v.cat,'SELECT slug FROM suppliers WHERE slug=?',r['subject']),
                          'The business is inactive. Review the suspension before applying edits.')
                elif payload.get('slug'):
                    raise ValueError('A listing with this identifier is already active.')
            if r['kind'] in ('document','media'):
                business.document_review(v,payload)
                check(f.get('inspected')=='yes','Confirm review of the public file, revision, scope and rights.')
            if r['kind']=='import':check(accepts_quotes(v.shops.get(r['subject'])),'The supplier is on hold.')
            if r['kind'] in ('release','article','taxonomy'):
                check(payload.get('due','')>=str(today()),'This review has expired.')
        review(db,r['id'],uid,val('decision'),val('reason',2000));saved()
    if op in ('propose','preview','import'):
        kind='import' if op!='propose'else val('kind');check(kind in SECTIONS and kind!='release')
        k=f.get('shop',v.shop);staffed=staff(v,SECTIONS[kind])
        v.need(staffed or kind in ('profile','import','media','document','sponsor')and k and k==v.shop and k in v.shops)
        if kind=='import':
            check(k in v.shops);raw=val('csv',140000)
            try:payload=validate_import(raw,k,v.scents)
            except ValueError as error:
                if op!='preview':raise
                v.code=422
                lines=raw.splitlines();valid=[]
                for i,line in enumerate(lines[1:501],2):
                    try:valid.extend(validate_import(lines[0]+'\n'+line,k,v.scents))
                    except ValueError:pass
                return sub('Batch blocked. '+str(error))+sub(str(len(valid))+' individually valid rows. Resolve all issues including duplicates before submission.')+table('Oil|Supplier|Pack|Cents|Date|SKU|Source|State',([e(x)for x in row]for row in valid))+v.form('preview',area('csv','Correct CSV',raw),'Preview again',shop=k)
            if op=='preview':
                return business.anomalies(v,payload)+table('Oil|Supplier|Pack|Cents|Date|SKU|Source|State',([e(x)for x in row]for row in payload))+v.form('import','','Submit batch for review',shop=k,csv=raw)
        elif kind=='profile':
            payload={field:' '.join(f.get(field,'').split()) for field in ('legal_name','aliases','min_order_qty','city','applications','dispatch','samples','affiliation')}
            check(all(len(x)<=300 for x in payload.values()),'Use up to 300 characters in each profile field.')
            payload.update(name=' '.join(val('name').split()),country=business.country_name(val('country'),v.countries),website=url(val('website')),evidence=url(val('evidence')),verified_at=iso(val('verified_at')))
            for field in ('ships_to','scents'):payload[field]=list(dict.fromkeys(x.strip()for x in f.get(field,'').split(',')if x.strip()))
            payload['ships_to']=list(dict.fromkeys(destination(x).title() for x in payload['ships_to']))
            check(set(payload['scents'])<=set(v.families),'Use existing scent family names.')
            if not k:
                k=re.sub('[^a-z0-9]+','-',payload['name'].lower()).strip('-');check(k and k!='claim'and k not in v.shops and not one(v.cat,'SELECT slug FROM suppliers WHERE slug=?',k))
                check(not one(db,"SELECT 1 FROM revisions WHERE kind='profile' AND subject=? AND state='published'",k)
                      and not one(db,"SELECT 1 FROM users WHERE shop=?",k),
                      'This listing has a prior record. Review the original business before reinstatement.')
                payload.update(slug=k,certifications=[],delist_reason='')
            else:check(k in v.shops)
            payload['status']=f.get('status','active') if staffed else 'active';check(payload['status']in ('active','suspended'))
            business.check_profile(v,k,payload)
        elif kind=='article':
            return editorial_desk.save(v,f)
        elif kind=='taxonomy':
            k=val('item');check(k in v.scents)
            payload=dict(text=val('text',12000),evidence=url(val('evidence')),due=str(date.fromisoformat(val('due'))))
            check(payload['due']>str(today()),'Set a future review date.')
        elif kind=='sponsor':
            check(k in v.shops);payload=dict(paid=True,title=val('title'),start=str(date.fromisoformat(val('start'))),end=str(date.fromisoformat(val('end'))));check(payload['end']>=payload['start'])
        else:
            check(accepts_quotes(v.shops.get(k)) and f.get('consent')=='yes')
            expiry=date.fromisoformat(val('expiry'))
            check(expiry>=today(),'Choose a current or future review date.')
            payload=dict(shop=k,title=val('title'),url=business.public_document_url(val('url')),sku=val('sku'),
                         revision=val('revision'),rights=val('rights'),expiry=expiry.isoformat())
            k+='/'+digest(payload['url'])[:12]
        rid=revision(db,uid,kind,k,payload)
        return sub('Review reference #'+str(rid))+a(p,'Return to workspace')
    if op in ('checkout','billing'):
        from commerce import checkout
        return checkout(v,op,f.get('consent')=='yes')
    raise Status(400,'Unsupported operation.')
def tell_team(db,shop):
    for u in allrows(db,'SELECT email FROM users WHERE shop=? AND verified AND active',shop):enqueue(db,u[0],'Supplier inbox update','Review your enquiry at '+origin()+'/supplier/leads')
def stop(db,ref,state='stopped'):
    db.execute('UPDATE subscriptions SET state=? WHERE id=?',(state,ref))
    db.execute("DELETE FROM tokens WHERE purpose='subscribe' AND ref=?",(ref,))
    db.execute("UPDATE outbox SET state='cancelled',body='' WHERE instr(event,?)>0 AND state IN ('held','queued','failed')",(ref,))
