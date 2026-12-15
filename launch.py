"""Private launch review and opt-in public URL checks. No secrets or addresses in output."""
from html.parser import HTMLParser
import json
import os
from urllib.parse import urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree

from trade import env, origin, mailbox, configured, live, one, now, check, accepts_quotes

def readiness(v):
    db=v.db
    job=one(db,"SELECT checked FROM jobs WHERE job='price checks'")
    counts={
        'Eligible routes under current review settings':len(v.published),
        'Guides on editorial hold':sum(p.startswith('/guides/') and p not in v.published for p in v.titles),
        'Oils on editorial hold':sum(p not in v.published for p in v.scents),
        'Profiles with enquiries paused':sum(not accepts_quotes(s) for s in v.shops.values()),
        'Profiles without original check dates':sum(not s.get('verified_at') for s in v.shops.values()),
        'Current offers':sum(row['current'] for row in v.prices),
        'Messages awaiting provider reconciliation':one(db,"SELECT COUNT(*) FROM outbox WHERE state IN ('sent','uncertain')")[0],
        'Feeds requiring attention':one(db,"SELECT COUNT(*) FROM jobs WHERE job LIKE 'Feed %' AND (detail LIKE '%overdue%' OR detail LIKE '%stale%' OR detail LIKE 'Invalid%' OR detail LIKE 'Missing%' OR detail LIKE 'Review listing%' OR detail LIKE '%rejected%' OR detail LIKE '%withdrawn%')")[0]
    }
    tests={
        'Canonical HTTPS origin':bool(origin()),
        'Operator name':bool(env('OPERATOR').strip()),
        'Support mailbox format':bool(mailbox('SUPPORT')),
        'Sender and SMTP settings':configured(),
        'Verified active administrator':bool(one(db,"SELECT 1 FROM users WHERE verified AND active AND role='admin'")),
        'Independent editorial review capacity':one(db,"SELECT count(*) FROM users WHERE verified AND active AND role IN ('reviewer','admin')")[0]>=2,
        'Independent pricing review capacity':one(db,"SELECT count(*) FROM users WHERE verified AND active AND role IN ('pricing','admin')")[0]>=2,
        'Scheduled job within 15 minutes':bool(job and 0<=now()-job[0]<=900),
        'Public indexing enabled':live()
    }
    return tests,counts

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls=[]
        self.noindex=False
        self.h1=0

    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        if tag=='h1':self.h1+=1
        if tag=='link' and values.get('rel')=='canonical':self.urls.append(values.get('href'))
        if tag=='meta' and values.get('name')=='robots' and 'noindex' in values.get('content','').lower():
            self.noindex=True

def web_fetch(url):
    with urlopen(url,timeout=15) as response:
        check(response.status==200 and response.geturl()==url,'Unexpected response or redirect at '+url)
        return response.read().decode('utf-8'),response.headers.get('X-Robots-Tag','').lower()

def verify_public(fetch=web_fetch):
    host=origin()
    check(host,'Supply the approved PFT_ORIGIN as an HTTPS origin.')
    robots,_=fetch(host+'/robots.txt')
    lines={line.strip() for line in robots.splitlines()}
    check('Sitemap: '+host+'/sitemap.xml' in lines and 'Disallow: /' not in lines and 'Allow: /' in lines,'Check crawler rules')
    xml,header=fetch(host+'/sitemap.xml')
    check('noindex' not in header,'Sitemap marked noindex')
    urls=[node.text or '' for node in ElementTree.fromstring(xml).findall('{*}url/{*}loc')]
    check(len(urls)==len(set(urls)),'Duplicate sitemap entries')
    for url in urls:
        parts=urlsplit(url)
        check(url.startswith(host+'/') and parts.path.startswith('/') and '//' not in parts.path and not parts.query and not parts.fragment and parts.path!='/ar' and parts.path!='/supplier' and not parts.path.startswith(
            ('/account','/admin','/supplier/','/drafts','/pricing','/audit.html','/recipes','/shop','/ar/')),'Check sitemap origin or exclusions')
    samples=['/','/suppliers','/oils','/data','/fragrance-oil-calculator']
    for prefix in ('/suppliers/','/suppliers-in/','/oils/','/guides/'):
        match=next((url[len(host):] for url in urls if url.startswith(host+prefix)),None)
        if match:samples.append(match)
        elif prefix!='/guides/':raise ValueError('Missing route group '+prefix)
    # Inspect the complete advertised set, including pages beyond the first
    # entry of each template. A single stale URL blocks acceptance.
    samples=sorted(set(samples) | {url[len(host):] for url in urls})
    for path in samples:
        url=host+path
        check(url in urls,'Missing '+path)
        html,header=fetch(url)
        doc=Page()
        doc.feed(html)
        check(doc.urls==[url] and doc.h1==1 and not doc.noindex and 'noindex' not in header and 'application/ld+json' in html,'Check public HTML at '+path)
    excluded=('/suppliers?country=India','/pricing','/drafts','/ar','/shop','/recipes','/request-quote')
    for path in excluded:
        html,header=fetch(host+path)
        doc=Page()
        doc.feed(html)
        check(doc.noindex and 'noindex' in header,'Expected indexing exclusion at '+path)
    return {'sitemap_entries':len(urls),'verified_pages':samples,'noindex_samples':len(excluded)}

if __name__=='__main__':
    print(json.dumps(verify_public()))
