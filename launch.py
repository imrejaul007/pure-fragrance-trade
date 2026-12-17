"""Private launch review and opt-in public URL checks. No secrets or addresses in output."""
from html.parser import HTMLParser
import json
import os
from urllib.parse import urlsplit,urljoin,unquote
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
        'Historical packs without a replacement SKU':sum(not row['sku'] for row in v.prices),
        'Stale offers':sum(row['status']=='stale' for row in v.prices),
        'Messages held or failed':one(db,"SELECT COUNT(*) FROM outbox WHERE state IN ('held','failed')")[0],
        'Current offers':sum(row['current'] for row in v.prices),
        'Messages awaiting provider reconciliation':one(db,"SELECT COUNT(*) FROM outbox WHERE state IN ('sent','uncertain')")[0],
        'Feeds requiring attention':one(db,"SELECT COUNT(*) FROM jobs WHERE job LIKE 'Feed %' AND (detail LIKE '%overdue%' OR detail LIKE '%stale%' OR detail LIKE 'Invalid%' OR detail LIKE 'Missing%' OR detail LIKE 'Review listing%' OR detail LIKE '%rejected%' OR detail LIKE '%withdrawn%')")[0]
    }
    from duty import on_call
    tests={
        'Verified duty administrator':bool(on_call(db)),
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
        self.graph=[]
        self.schema=None
        self.description=[]
        self.titles=0
        self.capture=None
        self.text={'title':[],'h1':[]}
        self.links=set()
        self.ids=set()
        self.social={}

    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        if values.get('id'):self.ids.add(values['id'])
        if tag=='a' and values.get('href'):self.links.add(values['href'])
        if tag in self.text:self.capture=tag
        if tag=='meta' and values.get('property','').startswith('og:'):
            self.social.setdefault(values['property'],[]).append(values.get('content'))
        if tag=='h1':self.h1+=1
        if tag=='title':self.titles+=1
        if tag=='script' and values.get('type')=='application/ld+json':self.schema=[]
        if tag=='meta' and values.get('name')=='description':self.description.append(values.get('content','').strip())
        if tag=='link' and values.get('rel')=='canonical':self.urls.append(values.get('href'))
        if tag=='meta' and values.get('name')=='robots' and 'noindex' in values.get('content','').lower():
            self.noindex=True

    def handle_data(self,value):
        if self.capture:self.text[self.capture].append(value)
        if self.schema is not None:self.schema.append(value)

    def handle_endtag(self,tag):
        if tag==self.capture:self.capture=None
        if tag=='script' and self.schema is not None:
            node=json.loads(''.join(self.schema))
            self.schema=None
            check(isinstance(node,dict) and isinstance(node.get('@graph'),list),'Invalid structured data graph')
            self.graph.extend(node['@graph'])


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
    descriptions=set()
    titles=set()
    links={url:set() for url in urls}
    ids={}
    fragments=[]
    for path in samples:
        url=host+path
        check(url in urls,'Missing '+path)
        html,header=fetch(url)
        doc=Page()
        try:
            doc.feed(html)
            doc.close()
        except ValueError as error:
            raise ValueError('Invalid structured data at '+path) from error
        check(doc.titles==1 and len(doc.description)==1 and doc.description[0] and doc.description[0] not in descriptions,
              'Missing or duplicate metadata at '+path)
        descriptions.add(doc.description[0])
        title=' '.join(''.join(doc.text['title']).casefold().split())
        check(title and title not in titles,'Missing or duplicate title at '+path)
        titles.add(title)
        check(''.join(doc.text['h1']).strip(),'Empty main heading at '+path)
        check(doc.social.get('og:url')==[url] and doc.social.get('og:description')==doc.description,
              'Social metadata mismatch at '+path)
        ids[url]=doc.ids
        for href in doc.links:
            target,_,fragment=urljoin(url,href).partition('#')
            if target in links:
                links[url].add(target)
                if fragment:fragments.append((url,target,unquote(fragment)))
        matches=[x for x in doc.graph if isinstance(x,dict) and x.get('@id')==url+'#page']
        check(len(matches)==1 and matches[0].get('url')==url and matches[0].get('description')==doc.description[0],
              'Structured data does not match page at '+path)
        check(doc.urls==[url] and doc.h1==1 and not doc.noindex and 'noindex' not in header and 'application/ld+json' in html,'Check public HTML at '+path)
    for source,target,anchor in fragments:
        check(anchor in ids[target],'Missing fragment on '+target+' linked from '+source)
    reached={host+'/'}
    frontier=set(reached)
    depth=0
    while frontier:
        frontier={dest for page in frontier for dest in links[page]}-reached
        if frontier:depth+=1
        reached.update(frontier)
    missing=sorted(set(links)-reached)
    check(not missing,'Unreachable sitemap pages: '+', '.join(missing[:5]))
    excluded=('/suppliers?country=India','/pricing','/drafts','/ar','/shop','/recipes','/request-quote')
    for path in excluded:
        html,header=fetch(host+path)
        doc=Page()
        doc.feed(html)
        check(doc.noindex and 'noindex' in header,'Expected indexing exclusion at '+path)
    return {'sitemap_entries':len(urls),'verified_pages':samples,'noindex_samples':len(excluded),
            'internal_pairs':sum(map(len,links.values())),'maximum_depth':depth,'fragment_links':len(fragments)}

if __name__=='__main__':
    print(json.dumps(verify_public()))
