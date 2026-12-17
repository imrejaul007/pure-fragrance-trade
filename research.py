"""Buyer questions and live catalogue coverage from the same records as comparison pages."""
from portal import a, e, h, inp, sub, table, slug
from trade import accepts_quotes, today

QUESTIONS = [
    ('packs', 'How do I compare two different pack sizes?',
     'Divide each total by its pack quantity using the same unit. Compare the cash needed for the whole pack as well. A lower unit cost can require a larger order.', '/methodology'),
    ('units', 'Are 16 oz and 16 fl oz the same quantity?',
     'One measures weight and the other measures volume. Keep the offers separate unless the supplier provides density for that exact material.', '/fragrance-oil-calculator'),
    ('age', 'Why is a historical price still visible?',
     'Historical observations show past pack sizes and amounts. A current offer needs a reviewed available variant observed within seven days. Ask for a dated quote before ordering.', '/oils'),
    ('location', 'Does a listing in my country guarantee local delivery?',
     'The country identifies the listed business. Check the dispatch point, destination, carrier, delivery charge and estimated date with the seller.', '/suppliers-in'),
    ('minimum', 'How can I check a supplier’s minimum order?',
     'Record the smallest pack per fragrance and ask whether the seller also requires a minimum total basket. A blank minimum means the directory has no figure.', '/suppliers'),
    ('coverage', 'How many shops have evidence for a comparison?',
     'Check the country table for listing coverage, dated profiles and current offers. Compare the same scent, pack and unit before drawing a price conclusion.', '/research'),
    ('matching', 'Who sees my request if I have no supplier in mind?',
     'An unassigned enquiry stays with the directory until you approve a proposed recipient. Keep the request reference to follow up.', '/request-quote'),
    ('sponsors', 'Can a sponsor move up the price table?',
     'Sponsorship uses a separate labelled placement. The comparison uses pack and price information and excludes sponsorship from the calculation.', '/disclosures'),
    ('corrections', 'How do I correct a listing or observation?',
     'Send the page address, the affected field, a dated public source and the correction. Leave out private account details.', '/report-correction'),
]

def faq(v):
    from catalogue import GUIDES
    v.desc='Find answers about fragrance oil prices, measurements, supplier locations, samples and enquiries, with links to the underlying records.'
    rows=QUESTIONS+[(path.split('/')[-1],question,answer,path)
                    for path,(_,question,answer) in GUIDES.items() if path in v.published]
    query=v.q.get('q','').strip()
    terms=query.casefold().split()
    matches=[r for r in rows if all(w in (' '.join(r[1:3])+' '+v.titles[r[3]]).casefold() for w in terms)]
    out=('<form action="/faq" method="get">'+inp('q','Search buyer questions','search',query,False)+
         '<button>Find answers</button></form>')
    if query:out+=sub(str(len(matches))+(' result' if len(matches)==1 else ' results'))+a('/faq','Clear search')
    if not matches:return out+sub('Try a pack size or a single word such as delivery.')+a('/contact','Ask the directory')
    out+='<div class="tabs" role="navigation" aria-label="Questions">'+''.join(a('#'+key,q) for key,q,_,_ in matches)+'</div>'
    for key,q,answer,path in matches:
        out+='<section id="'+key+'">'+h(q)+sub(answer)+a(path,v.titles[path])+'</section>'
    return out

def research(v):
    v.desc='Inspect fragrance oil directory coverage by supplier country, dated profiles and current pack evidence, with links to each country and source.'
    current=[row for row in v.prices if row['current']]
    sellers={row['supplier'] for row in current}
    pairs={(row['scent'],row['supplier']) for row in v.prices}
    dated=[x['checked'] for x in v.prices if x['checked']]
    out=sub('Catalogue as of '+str(today())+' UTC. Counts describe the records in this directory. They cannot measure national demand, imports or market share.')
    out+=h('What can I compare today?')
    out+=sub(f'{len(v.shops)} listed suppliers across {len(v.countries)} countries. The comparison covers {len(v.prices)} pack records across {len(pairs)} supplier and scent pairs.')
    if dated:out+=sub('Observation dates range from '+min(dated)+' to '+max(dated)+'.')
    out+=sub(f'{len(current)} current pack offers from {len(sellers)} suppliers.' if current else
             'No current pack offers. Request a fresh quote before using historical figures.')
    out+=a('/oils','Review pack records')+' · '+a('/request-quote','Request a quote')
    out+=h('Evidence by listed country')
    rows=[]
    for country in v.countries:
        shops={k:s for k,s in v.shops.items() if s['country']==country}
        rows.append([a('/suppliers-in/'+slug(country),country),len(shops),
                     sum(bool(s.get('verified_at')) for s in shops.values()),
                     sum(bool(s.get('min_order_qty')) for s in shops.values()),
                     sum(accepts_quotes(s) for s in shops.values()),len(sellers.intersection(shops))])
    out+=table('Listed country|Profiles|Dated profiles|Minimum recorded|Enquiries open|Suppliers with current offers',rows)
    out+=h('How to read the figures')+sub('Each active listing counts once in its listed country. A profile date comes from the original record. Checking a link later does not establish a missing date. An open enquiry means the directory accepts a request, with no guarantee of a reply.')
    out+=sub('Each pack uses the latest visible observation per seller, scent, pack and SKU. A reviewed variant replaces an unlabelled legacy pack. The current count excludes historical, stale and unavailable prices. Weight and volume remain separate.')
    return out+' · '.join(a(k,v.titles[k]) for k in ['/methodology','/verification','/data','/data/changelog','/faq','/report-correction'])
