"""Publishing decisions and truthful search metadata for the active snapshot."""
import json
from html import escape
from trade import env, origin, live

HELD={'/drafts','/audit.html','/suppliers/claim','/shop','/pricing','/recipes'}
SUMMARIES={
    '/suppliers':'Filter fragrance oil suppliers by listed country, scent family, minimum order, documentation and reported shipping destinations.',
    '/suppliers-in':'Explore businesses by listed location. Check delivery destinations separately before requesting a quote.',
    '/scents':'Explore scent families, profile descriptions and related packs, then shortlist businesses that list each family.',
    '/oils':'Compare USD totals by exact pack, with separate weight and volume prices, source dates and availability.',
    '/guides':'Find worked examples for comparing quotes, checking fragrance documents and recording sample results.',
    '/data':'Download the attributed supplier and usage datasets or inspect the current directory and its revision history.',
    '/fragrance-oil-calculator':'Calculate oil, base and finished batch weights. Choose the percentage basis and supply density for volume estimates.',
    '/about':'Learn how Pure Fragrance Trade sources supplier records and separates historical comparisons from current offers.',
    '/contact':'Send a question to the directory team and keep the reference to follow up on your enquiry.',
    '/terms':'Review the conditions for researching suppliers, submitting information and using directory data.',
    '/methodology':'Understand exact-pack comparisons, dated USD prices, exclusions, unit costs and the treatment of unavailable offers.',
    '/verification':'Learn what the supplier source date establishes and when to request a new document or correction.',
    '/editorial-policy':'Review how corrections and updates to sourcing articles are proposed, checked and withdrawn.',
    '/disclosures':'See the rules for sponsored listings, related businesses and independent offer comparisons.',
    '/privacy':'Understand what data is retained when you sign in or contact a supplier and how to request deletion.',
    '/cookies':'Set optional measurement preferences and review the cookies used for account and form functionality.',
    '/accessibility':'Find keyboard controls, theme options and ways to report a barrier on a directory page.',
    '/help':'Get help comparing prices, submitting a request, claiming a listing or tracking a quote.',
    '/data/changelog':'Review historic supplier removals and publication dates for changes to the directory.',
}


def allowed(path, screens, held):
    if path in HELD or path.startswith(('/shop/', '/recipes/')) or '{' in path:
        return False
    if path.startswith('/guides/') and env('GUIDES')!='approved':
        return False
    if path in held:
        return False
    return screens.get(path,('', ''))[1] in ('','Trust','Resources')


def indexed(v):
    return (live() and v.method in ('GET','HEAD') and v.code==200 and
            not v.env.get('QUERY_STRING') and v.path in getattr(v,'published',set()))


def document_title(title,brand):
    # Keep full product and merchant names even if the optional suffix does not fit.
    full=title+' | '+brand
    return title if len(full)>60 or brand in title else full


def description(v):
    if v.desc:
        return v.desc
    if v.path.startswith('/suppliers-in/') and v.path in v.titles:
        return v.title+'. Compare reported order minimums, review dates and shipping evidence before asking for a sample.'
    if v.path.startswith('/scents/'):
        return v.title+'. Check scent notes, listed suppliers, buying considerations and available price records.'
    return SUMMARIES.get(v.path,v.title+' · Pure Fragrance Trade directory.')


def metadata(v,brand):
    if not indexed(v):
        return '<meta name="robots" content="noindex,nofollow">'
    base=origin()
    url=base+v.path
    publisher={'@id':base+'/#publisher'}
    site={'@id':base+'/#site'}
    graph=[{'@type':'Organization',**publisher,'name':brand,'url':base+'/',
            'logo':base+'/mark.png','email':env('SUPPORT')},
           {'@type':'WebSite',**site,'name':brand,'url':base+'/','publisher':publisher}]
    page={'@type':'WebPage','@id':url+'#page','url':url,'name':v.title,
          'description':description(v),'inLanguage':'en','isPartOf':site,'publisher':publisher}
    graph.append(page)
    if v.path!='/':
        parent='/'+v.path.split('/')[1]
        trail=['/']+([parent] if parent!=v.path and parent in v.published else [])+[v.path]
        page['breadcrumb']={'@id':url+'#breadcrumbs'}
        graph.append({'@type':'BreadcrumbList',**page['breadcrumb'],'itemListElement':[
            {'@type':'ListItem','position':i,'name':v.titles[k] if k!='/' else 'Home','item':base+k}
            for i,k in enumerate(trail,1)]})
    entity=None
    if v.path=='/faq':
        from research import questions
        page['@type']='FAQPage'
        page['mainEntity']=[{'@type':'Question','name':r['question'],'@id':url+'#'+r['key'],
            'acceptedAnswer':{'@type':'Answer','text':r['answer'],'citation':base+r['path']}}
            for r in questions(v)]
    elif v.path=='/data':
        entity={'@type':'Dataset','name':'Fragrance oil supplier directory',
                'description':description(v),'url':url,'license':'https://creativecommons.org/licenses/by/4.0/',
                'isBasedOn':'https://fragranceoils.com/data','creator':{'@type':'Organization','name':'FragranceOils.com'},'publisher':publisher,
                'distribution':[{'@type':'DataDownload','encodingFormat':mime,'contentUrl':base+path}
                 for mime,path in [('application/json','/data/fragrance-oil-suppliers.json'),('text/csv','/data/fragrance-oil-suppliers.csv')]]}
    elif v.path.startswith('/suppliers/'):
        record=v.shops[v.path.split('/')[-1]]
        entity={'@type':'Organization','name':record['name'],'url':record['website'],
                'address':{'@type':'PostalAddress','addressCountry':record['country']}}
        if record.get('source_check'):
            page['citation']=record['source_check']['url']
    elif v.path in v.scents:
        scent=v.scents[v.path]
        entity={'@type':'DefinedTerm','name':scent['name'],'description':scent['description'],
                'termCode':v.path.split('/')[-1],'url':url,'inDefinedTermSet':base+'/oils'}
        page['citation']=base+'/methodology'
        from editorial_review import active
        release=v.changes.get(('release',v.path),{})
        if active(release):page['citation']=[page['citation'],release['evidence']]
    elif v.schema=='Article':
        entity={'@type':'Article','headline':v.title,'publisher':publisher,'description':description(v),
                'mainEntityOfPage':{'@id':page['@id']}}
        from guide_evidence import evidence
        entity['citation']=[r['url'] for r in evidence(v.path)['sources']]
        approval=v.articles.get(v.path,{})
        if approval.get('byline') and approval.get('release'):
            entity['author']={'@type':'Person','name':approval['byline']}
            entity['dateModified']=approval['release']
            if approval['evidence'] not in entity['citation']:entity['citation'].append(approval['evidence'])
    elif getattr(v,'listing',None):
        page['@type']='CollectionPage'
        entity={'@type':'ItemList','itemListElement':[
            {'@type':'ListItem','position':i,'url':base+k,'name':v.titles[k]}
            for i,k in enumerate((path for path in v.listing if path in v.published),1)]}
    if entity:
        entity['@id']=url+'#entry'
        page['mainEntity']={'@id':entity['@id']}
        graph.append(entity)
    data=json.dumps({'@context':'https://schema.org','@graph':graph}).replace('<',r'\u003c')
    social={'og:url':url,'og:type':'article' if v.schema=='Article' else 'website',
            'og:description':description(v),'og:site_name':brand,'og:image':base+'/studio.webp',
            'og:image:width':'1200','og:image:height':'800','og:image:alt':'Perfume bottles with jasmine flowers and citrus'}
    feeds={'/faq':'faq','/research':'research','/suppliers':'suppliers','/oils':'scents'}
    alternate=('<link rel="alternate" type="application/json" href="'+base+'/api/'+feeds[v.path]+'">'
               if v.path in feeds else '')
    return alternate+('<link rel="canonical" href="'+escape(url)+'">'+
            ''.join(f'<meta property="{k}" content="{escape(x)}">' for k,x in social.items())+
            '<meta name="twitter:card" content="summary_large_image">'+
            '<script type="application/ld+json">'+data+'</script>')
