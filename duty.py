"""Staff escalation counts, no customer details or automatic case decisions."""
from trade import now, today, mailbox, origin, configured, one, enqueue, digest

WINDOW=48*3600
FINAL=('closed','expired','rejected','approved')

def on_call(db):
    address=mailbox('ON_CALL')
    return address if address and one(db,"""SELECT 1 FROM users WHERE email=? AND active=1
        AND verified=1 AND role='admin'""",address) else ''

def check_queues(db,due):
    at=now()
    counts={}
    for name,condition in [('Claims',"kind IN ('claim','dispute')"),('Corrections',"kind='correction'"),
                           ('Enquiries',"kind NOT IN ('correction','claim','dispute')")]:
        counts[name]=one(db,f"""SELECT count(*) FROM tickets WHERE {condition}
            AND state NOT IN (?,?,?,?) AND changed<?""",*FINAL,at-WINDOW)[0]
    counts['Packs due']=due
    counts['Feed incidents']=one(db,"""SELECT count(*) FROM jobs WHERE job LIKE 'Feed %'
        AND (detail NOT LIKE '#%' OR detail LIKE '%overdue%' OR detail LIKE '%stale data%'
        OR detail LIKE '%rejected%' OR detail LIKE '%withdrawn%')""")[0]
    counts['Delivery incidents']=one(db,"""SELECT count(*) FROM outbox WHERE state IN ('failed','uncertain','bounced','complaint')
        AND created>=? AND event NOT LIKE 'duty-%'""",at-86400)[0]
    address=on_call(db)
    lines=[]
    for name,n in counts.items():
        if not n:continue
        lines.append(f'{name} · {n}')
        if not address or not configured():continue
        path={'Claims':'claims?queue=Overdue','Corrections':'enquiries?queue=Overdue',
              'Enquiries':'enquiries?queue=Overdue','Packs due':'sources','Feed incidents':'sources','Delivery incidents':'messages'}.get(name,'')
        key='duty-'+str(today())+'-'+name+'-'+digest(address)
        # Do not put ticket data or a single-use credential into email.
        if not one(db,'SELECT 1 FROM outbox WHERE event=?',key):
            enqueue(db,address,'Staff review required',lines[-1]+' at the latest check. Review the current queue before taking action.\n'+origin()+'/admin'+('/'+path if path else ''),key)
    detail=' · '.join(lines) or 'No incidents'
    status='No verified duty administrator' if not address else 'Mail offline' if not configured() else 'Check delivery in outbox'
    db.execute("INSERT OR REPLACE INTO jobs VALUES('Duty review',?,?)",(detail+' · '+status,at))
    return counts
