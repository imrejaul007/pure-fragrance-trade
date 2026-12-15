"""Buyer-controlled handoff of a request addressed to the matching desk."""
from portal import a, agree, check, digest, enqueue, h, log, now, one, origin, sub, take, issue


def eligible(v, key):
    from trade import accepts_quotes
    return accepts_quotes(v.shops.get(key)) and one(v.db,
        "SELECT id FROM users WHERE shop=? AND verified AND active AND role='supplier'", key)


def pending(v, ref):
    return one(v.db, """SELECT m.shop,t.id,t.user,t.contact,t.subject
        FROM matches m JOIN tickets t ON t.id=m.ticket
        WHERE m.ticket=? AND m.decision='pending' AND t.kind='quote'
        AND t.state='review' AND t.shop=''""", ref)


def propose(v, row, key):
    ref=row['id']
    check(row['kind']=='quote' and not row['shop'] and row['state'] in ('received','review'),
          'Choose an open, unassigned quote.')
    check(eligible(v,key),'Choose a supplier with an active recipient.')
    check(not pending(v,ref),'The buyer already has a proposal to review.')
    v.db.execute("INSERT OR REPLACE INTO matches VALUES(?,?,'pending',?,NULL,?)",
                 (ref,key,now(),v.uid))
    v.db.execute("UPDATE tickets SET state='review',changed=? WHERE id=?",(now(),ref))
    v.db.execute("DELETE FROM tokens WHERE purpose='match' AND ref=?",(ref,))
    if row['user']:
        link='/account/quotes/'+ref
    else:
        code=issue(v.db,'match',ref,48*3600)
        link='/confirm?type=match&code='+code
    queued=enqueue(v.db,row['contact'],'Review a supplier suggestion',
        'Reference '+ref+' · Review '+v.shops[key]['name']+' before sharing your request. '+
        'No details have been shared with the supplier. '+origin()+link)
    if not row['user']:
        from trade import configured
        check(configured() and queued,'Guest matching requires a working sender and recipient.')
    log(v.db,v.uid,'proposed supplier '+key,ref)


def review_form(v, ref, code=''):
    row=pending(v,ref)
    if not row:return ''
    key=row['shop']
    if not eligible(v,key):return sub('The proposed recipient is unavailable. Ask the directory for another match.')
    return (h('Review a proposed supplier')+a('/suppliers/'+key,v.shops[key]['name'])+
        sub('Reference '+ref+'. Nothing has been sent to this supplier.')+
        v.form('accept-match',agree('Share my original request and contact details with this supplier.'),
               'Approve supplier',ref=ref,code=code,shop=key)+
        v.form('decline-match','','Decline suggestion',ref=ref,code=code,shop=key))


def guest(v, code):
    token=one(v.db,"SELECT ref FROM tokens WHERE purpose='match' AND digest=? AND expires>?",
              digest(code),now())
    if token and pending(v,token[0]):return review_form(v,token[0],code)
    return sub('This suggestion has expired or was already decided. Contact the directory for help.')


def decide(v,f):
    from workspace import tell_team
    ref=f['ref']
    row=pending(v,ref)
    check(row and row['shop']==f['shop'],'The proposal has changed.')
    if row['user']:
        v.need(v.uid==row['user'])
    else:
        check(take(v.db,f['code'],'match')==ref)
    key=row['shop']
    accepted=f['op']=='accept-match'
    if accepted:
        check(f.get('consent')=='yes' and eligible(v,key),'Confirm a valid recipient.')
        v.db.execute("UPDATE tickets SET shop=?,state='routed',changed=? WHERE id=?",(key,now(),ref))
        v.db.execute("INSERT INTO routed_quotes VALUES(?,?,?)",(ref,key,now()))
        tell_team(v.db,key)
    else:
        v.db.execute("UPDATE tickets SET state='received',changed=? WHERE id=?",(now(),ref))
    decision='accepted' if accepted else 'declined'
    v.db.execute("UPDATE matches SET decision=?,decided=? WHERE ticket=?",(decision,now(),ref))
    log(v.db,v.uid,decision+' supplier '+key,ref)
    return sub('Your request is now in the supplier inbox.' if accepted else 'Suggestion declined. No details were sent.')
