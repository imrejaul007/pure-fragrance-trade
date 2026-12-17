"""Consent-based traffic totals. Never store query text, raw referrers or IP addresses."""
from datetime import timedelta
import csv
import io
import re
from trade import check, event, today, destination

SOURCES=('google','bing','newsletter','partner','social')
GROUPS={'country':'Supplier market','family':'Scent family','utm_source':'Campaign source'}


def record_view(v):
    if v.method!='GET' or v.cookies.get('pft_metrics')!='yes' or v.path not in v.published:
        return
    route=v.path
    event(v.db,'view',route)
    agent=v.env.get('HTTP_USER_AGENT','')
    device='mobile' if re.search('mobile|android',agent,re.I) else 'desktop' if agent else 'unknown device'
    event(v.db,device,route)
    country=next((x for x in v.countries if destination(x)==destination(v.q.get('country',''))),'')
    family=next((x for x in v.families if x.casefold()==v.q.get('family','').casefold()),'')
    if route.startswith('/suppliers/'):
        country=v.shops[route.split('/')[-1]]['country']
    elif route.startswith('/suppliers-in/'):
        country=next((x for x in v.countries if x.lower().replace(' ','-')==route[14:]),'')
    if route in v.scents:
        family=v.scents[route]['family']
    elif route.startswith('/scents/'):
        family=next((x for x in v.families if x.lower().replace(' ','-')==route[8:]),'')
    source=v.q.get('utm_source','').casefold()
    for key,value in [('country',country),('family',family),('utm_source',source if source in SOURCES else '')]:
        if value:event(v.db,key+' · '+value,route)


def summary(v):
    days=v.q.get('days','30')
    check(days in ('1','7','30','90'),'Choose 1, 7, 30 or 90 days.')
    first=str(today()-timedelta(days=int(days)-1))
    rows=v.db.execute("""SELECT event,SUM(count) FROM events WHERE day BETWEEN ? AND ?
        GROUP BY event ORDER BY SUM(count) DESC,event""",(first,str(today())))
    totals=dict(rows)
    result=[]
    for key,group in GROUPS.items():
        prefix=key+' · '
        result.extend((group,k[len(prefix):],value) for k,value in totals.items() if k.startswith(prefix))
    result.extend(('Device',k,totals[k]) for k in ('mobile','desktop','unknown device') if k in totals)
    result.extend(('Activity',k,totals.get(k,0)) for k in ('view','search','empty search','quote start','quote','supplier click','download'))
    return days,first,result


def export(v):
    days,first,rows=summary(v)
    stream=io.StringIO()
    writer=csv.writer(stream)
    writer.writerow(['from_utc','through_utc','group','label','count'])
    for group,label,count in rows:
        writer.writerow([first,str(today()),group,"'"+label if label.lstrip().startswith(('=','+','-','@')) else label,count])
    v.headers.append(('Content-Disposition','attachment; filename="directory-traffic-'+days+'d.csv"'))
    return 'text/csv',stream.getvalue()


def panel(v):
    from portal import a, e, h, select, sub, table
    days,first,rows=summary(v)
    return (h('Consented traffic')+
            '<form class="filters">'+select('days','Reporting period',{'1':'Today','7':'7 days','30':'30 days','90':'90 days'},days)+
            '<button>Update report</button>'+a('/admin/traffic.csv?days='+days,'Download traffic CSV')+'</form>'+
            sub(first+' through '+str(today())+' UTC. Counts are events. Markets describe supplier locations or filters, never visitor locations. Untagged campaigns and unclassified pages are omitted from those groups.')+
            table('Group|Label|Count',([e(k),e(label),n] for k,label,n in rows))+
            h('Request and delivery outcomes')+
            sub('Requests and messages are grouped by creation date in UTC. A routed request has a supplier inbox record. Only a response from someone other than the buyer counts. A dash means there is no measurement.')+
            sub('Overdue cases and pack availability reflect the current snapshot. An overdue case has gone over 48 hours without a status change. Sent mail still needs a provider receipt.')+
            table('Measure|Detail|Value|Unit',([e(g),e(k),'—' if x is None else x,e(u)] for g,k,x,u in operating_metrics(v,first)))+
            a('/admin/operations.csv?days='+days,'Download operations CSV')+' · '+
            a('/admin/enquiries?queue=Overdue','Overdue enquiries')+' · '+
            a('/admin/claims?queue=Overdue','Overdue claims and disputes')+
            h('All-time activity'))


def operating_metrics(v,first):
    """UTC request cohort, with delivery status measured at report time."""
    from datetime import datetime,timezone
    from trade import now
    start=int(datetime.fromisoformat(first).replace(tzinfo=timezone.utc).timestamp())
    end=now()
    results=[]
    def add(group,label,n,unit='count'):
        results.append((group,label,n,unit))

    row=v.db.execute("""WITH cohort AS (
        SELECT t.id,t.created,t.user,t.state,m.routed FROM tickets t
        LEFT JOIN routed_quotes m ON m.ticket=t.id
        WHERE t.kind='quote' AND t.created BETWEEN ? AND ?
    ), replies_by_case AS (
        SELECT c.id,c.created,c.routed,c.state,min(r.created) AS first_reply
        FROM cohort c LEFT JOIN replies r ON c.id=r.ticket AND c.routed IS NOT NULL
            AND r.created BETWEEN c.routed AND ? AND (c.user IS NULL OR r.author!=c.user)
        GROUP BY c.id
    ) SELECT count(*),count(routed),count(first_reply),
             avg(first_reply-created),avg(first_reply-routed),
             count(CASE WHEN routed IS NOT NULL AND first_reply IS NULL
                        AND state NOT IN ('closed','rejected','expired') THEN 1 END)
      FROM replies_by_case""",(start,end,end)).fetchone()
    for label,value in zip(('Requests received','Routed to a supplier','First supplier reply'),row[:3]):
        add('Quote cohort',label,value)
    add('Quote cohort','Awaiting a first reply',row[5])
    for label,seconds in [('From submission',row[3]),('From routing',row[4])]:
        add('Average time to first reply',label,round(seconds/3600,2) if seconds is not None else None,'hours')
    counts=dict(v.db.execute("""SELECT event,sum(count) FROM events WHERE day BETWEEN ? AND ?
                    AND event IN ('search','empty search') GROUP BY event""",(first,str(today()))))
    total=sum(counts.values())
    add('Consented search','No results',round(100*counts.get('empty search',0)/total,2) if total else None,'%')
    for state,n in v.db.execute("""SELECT state,count(*) FROM outbox WHERE created BETWEEN ? AND ?
                                   GROUP BY state ORDER BY state""",(start,end)):
        add('Messages created in period',state,n)
    for kind,n,unassigned in v.db.execute("""SELECT t.kind,count(*),sum(u.id IS NULL) FROM tickets t
            LEFT JOIN case_owners c ON t.id=c.ticket
            LEFT JOIN users u ON u.id=c.owner AND u.active=1 AND u.verified=1 AND u.role IN ('admin','reviewer')
            WHERE t.state NOT IN ('approved','rejected','expired','closed') AND t.changed<?
            GROUP BY t.kind ORDER BY t.kind""",(end-172800,)):
        add('Overdue now',kind,n)
        add('Overdue without active owner',kind,unassigned)
    for state in ('available','historical','stale','unavailable'):
        add('Pack status now',state,sum(r['status']==state for r in v.prices))
    return results


def operations_csv(v):
    days,first,_=summary(v)
    rows=operating_metrics(v,first)
    stream=io.StringIO()
    writer=csv.writer(stream)
    writer.writerow(['from_utc','through_utc','group','metric','value','unit'])
    for row in rows:writer.writerow([first,str(today()),*row])
    v.headers.append(('Content-Disposition','attachment; filename="directory-operations-'+days+'d.csv"'))
    return 'text/csv',stream.getvalue()
