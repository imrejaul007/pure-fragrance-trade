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
            table('Group|Label|Count',([e(k),e(label),n] for k,label,n in rows))+h('All-time activity'))
