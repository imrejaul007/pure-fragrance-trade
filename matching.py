"""A desk recommendation cannot deliver an enquiry without the buyer's decision."""
from portal import *

from duty import FINAL, WINDOW

def team(v,key):
    return accepts_quotes(v.shops.get(key)) and one(v.db,
        "SELECT 1 FROM users WHERE active AND verified AND role='supplier' AND shop=?",key)

def available(v):
    keys={r[0] for r in v.db.execute("SELECT DISTINCT shop FROM users WHERE active AND verified AND role='supplier'")}
    return {k:s['name'] for k,s in v.shops.items() if k in keys and accepts_quotes(s)}

def propose(v,f):
    from workspace import staff
    v.need(staff(v,'enquiries'))
    db=v.db
    key=f.get('recipient','')
    r=one(db,"SELECT * FROM tickets WHERE id=? AND kind='quote' AND shop='' AND state IN ('received','review')",f['ref'])
    check(r and team(v,key),'Select an unassigned request and an available team.')
    rid=r['id']
    db.execute("UPDATE match_proposals SET state='replaced' WHERE ticket=? AND state='pending'",(rid,))
    ref=token()
    db.execute("INSERT INTO match_proposals VALUES(?,?,?,?,?,?)",(ref,rid,key,v.uid,now()+86400,'pending'))
    db.execute("UPDATE tickets SET state='review',changed=? WHERE id=?",(now(),rid))
    code=issue(db,'match',ref,86400)
    sent=enqueue(db,r['contact'],'Review a proposed supplier',
        'A supplier has been suggested for request '+rid+'. No contact information has been shared. Review within 24 hours. '+origin()+'/review-match?code='+code)
    if not configured() or not sent:
        check(one(db,"SELECT 1 FROM users WHERE id=? AND verified AND active AND email=?",r['user'],r['contact']),
              'A guest match needs working email delivery. No proposal saved.')
    log(db,v.uid,'supplier proposed '+key,rid)
    v.redirect('/admin/enquiries?ok=1')

def find(v,code='',ticket=''):
    if code:
        row=one(v.db,"SELECT ref FROM tokens WHERE digest=? AND purpose='match' AND expires>?",digest(code),now())
        if not row:return None
        clause="m.id=?"
        args=[row[0]]
    elif ticket and v.uid and v.user['verified']:
        clause="t.id=? AND t.user=? AND t.contact=?"
        args=[ticket,v.uid,v.user['email']]
    else:return None
    return one(v.db,"""SELECT m.*,t.subject FROM match_proposals m JOIN tickets t ON t.id=m.ticket
        WHERE m.state='pending' AND m.expires>? AND t.kind='quote' AND t.shop='' AND t.state='review' AND """+clause,now(),*args)

def panel(v,ticket=''):
    code='' if ticket else v.q.get('code','')
    proposal=find(v,code,ticket)
    if not proposal or not team(v,proposal['shop']):
        return '' if ticket else sub('This proposal is unavailable or expired. Request another match through support.')+a('/contact','Contact support')
    key=proposal['shop']
    fields=dict(code=code,proposal=proposal['id'],ref=proposal['ticket'])
    return h('Review the proposed supplier')+sub(proposal['subject'])+a('/suppliers/'+key,v.shops[key]['name'])+sub(
        'The selected team will receive your email address and original request only if you accept. Confirm their offer and destination coverage directly.')+v.form(
        'decide-match',agree('Share my request and email with this supplier.'),'Accept and send',choice='accept',**fields)+v.form(
        'decide-match','','Decline this match',choice='decline',**fields)

def decide(v,f):
    from workspace import tell_team
    db=v.db
    row=find(v,f.get('code',''),f.get('ref',''))
    check(row and row['id']==f.get('proposal') and f.get('choice') in ('accept','decline'),'This proposal is no longer available.')
    rid=row['ticket']
    key=row['shop']
    accept=f['choice']=='accept'
    if accept:check(f.get('consent')=='yes' and team(v,key),'Confirm consent for an active supplier.')
    db.execute("DELETE FROM tokens WHERE purpose='match' AND ref=?",(row['id'],))
    db.execute("UPDATE match_proposals SET state=? WHERE id=?",('accepted' if accept else 'declined',row['id']))
    db.execute("UPDATE tickets SET state=?,shop=?,changed=? WHERE id=?",('routed' if accept else 'received',key if accept else '',now(),rid))
    log(db,None if f.get('code') else v.uid,'buyer '+f['choice']+' '+key,rid)
    if accept:
        db.execute("INSERT INTO routed_quotes VALUES(?,?,?)",(rid,key,now()))
        tell_team(db,key)
    return sub('Request routed to the supplier inbox.' if accept else 'Declined. Your request remains with the matching desk.')+a('/contact','Contact support')

def assign(v,f):
    from workspace import staff
    db=v.db
    case=one(db,'SELECT * FROM tickets WHERE id=?',f['ref'])
    check(case and case['state'] not in FINAL)
    v.need(staff(v,'claims' if case['kind'] in ('claim','dispute') else 'enquiries'))
    uid=int(f['owner'])
    check(case['kind']!='dispute' or uid!=case['user'],'Assign the dispute to an independent reviewer.')
    check(one(db,"SELECT 1 FROM users WHERE active AND verified AND role IN ('admin','reviewer') AND id=?",uid))
    db.execute('INSERT OR REPLACE INTO case_owners VALUES(?,?,?)',(case['id'],uid,now()))
    log(db,v.uid,'assigned to '+str(uid),case['id'])
    v.redirect('/admin/'+('claims' if case['kind'] in ('claim','dispute') else 'enquiries')+'?ok=1')

def queue(v,claims):
    from workspace import shop_options
    people={r[0]:r[1] for r in v.db.execute("SELECT id,email FROM users WHERE active AND verified AND role IN ('reviewer','admin')")}
    options=available(v)
    mode=v.q.get('queue','')
    out='<form class="filters">'+select('queue','Queue',['','Open','Overdue','Mine','Unassigned'],mode)+'<button>Filter</button></form>'
    count=0
    for r in v.db.execute("""SELECT t.*,c.owner FROM tickets t LEFT JOIN case_owners c ON t.id=c.ticket
            WHERE (t.kind IN ('claim','dispute'))=? ORDER BY t.changed""",(int(claims),)):
        active=r['state'] not in FINAL
        overdue=active and r['changed']<now()-WINDOW
        if mode and not active:continue
        if mode=='Overdue' and not overdue or mode=='Mine' and r['owner']!=v.uid or mode=='Unassigned' and r['owner'] in people:continue
        count+=1
        ref=r['id']
        out+='<article>'+tag(r['kind']+' · '+r['state'])+h(r['subject'])+sub(r['contact']+' / '+r['shop'])+sub(r['body'])+sub(
            stamp(r['changed'])+(' · overdue' if overdue else '')+' · '+people.get(r['owner'],'Unassigned'))
        if active:
            deadline=datetime.fromtimestamp(r['changed']+WINDOW,timezone.utc).strftime('%d %b %Y %H:%M UTC')
            out+=sub('Review due '+deadline+' · '+('Escalate to the duty administrator.' if overdue else 'Review within 48 hours of the latest change.'))
            out+=v.form('assign-case',select('owner','Assign to',people,r['owner'] or v.uid),'Assign','inline',ref=ref)
            if r['kind']=='dispute':
                if r['owner']==v.uid and r['user']!=v.uid:
                    choices=['review'] if r['state']=='received' else ['closed','rejected']
                    out+=v.form('route',hid('shop',r['shop'])+select('state','Dispute decision',choices)+
                                area('reason','Internal decision note'),'Record dispute decision',ref=ref)
                else:out+=sub('Only the assigned independent reviewer can decide this dispute.')
                out+='</article>'
                continue
            if not claims and r['kind']=='quote' and not r['shop']:
                suggestion=one(v.db,"SELECT shop,state,expires FROM match_proposals WHERE ticket=? ORDER BY rowid DESC",ref)
                if suggestion:
                    status='expired' if suggestion['state']=='pending' and suggestion['expires']<=now() else suggestion['state']
                    out+=sub('Last proposal · '+suggestion['shop']+' · '+status)
                out+=v.form('propose-match',select('recipient','Suggested team',options),'Request buyer approval',ref=ref) if options else sub('No verified supplier teams are available.')
            states=['approved','rejected'] if claims else ['review','rejected','expired','closed']
            if r['kind']=='quote' and r['shop']:states+=['routed','follow-up']
            recipient=select('shop','Business',shop_options(v,'Unassigned'),r['shop']) if claims else hid('shop',r['shop'])
            out+=v.form('route',recipient+select('state','Decision',states)+area('reason','Internal decision note'),'Record decision',ref=ref)
        out+='</article>'
    return out if count else out+sub('No matching requests.')
