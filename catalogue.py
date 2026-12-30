"""Public sourcing, comparisons and resources."""
from portal import *
import research
from urllib.parse import urlencode
NOTES={
'Aquatic':'Marine salt, cucumber and rain accords range from airy mineral notes to sweeter melon. Ask whether an ocean blend leans citrus or seaweed.',
'Floral':'Rose and geranium often share a green edge. Jasmine, tuberose and gardenia can feel creamier. Ask for a single-flower sample beside a bouquet.',
'Fruity':'Apple and pear can open crisp and green. Berry, peach and tropical blends can read as juice, jam or candy. Specify the effect you want.',
'Gourmand':'Vanilla, caramel, coffee and toasted sugar sit on a spectrum from dry roasted to creamy. Ask for colour-change observations in your intended base.',
'Musk':'Clean linen, skin musk and cashmere differ in texture and sweetness. Compare them on separate blotters and record how each finishes.',
'Oriental':'This legacy category groups amber, incense and balsamic notes. Request resinous, powdery or spiced examples to narrow a broad label.',
'Woody':'Cedar and vetiver often read dry. Sandalwood and warm wood accords can feel creamy. Describe the grain, smoke or polish you want.',
'Fresh':'Tea, cotton and green leaves can give a clean impression without a marine note. Compare sharp openings with softer laundry accords.',
'Citrus':'Bergamot, mandarin and lemon range from bitter peel to sweet pulp. Distinguish a composed fragrance from a specific botanical extract.',
'Spicy':'Cinnamon, clove and cardamom can read warm or cool. Specify spice intensity and ask for the exact composition reference.'}
def search(v):
    return '<form class="search" role="search" action="/search"><input aria-label="Search scents, suppliers or guides" type="search" name="q" list="suggestions" autocomplete="off" placeholder="Search oils or suppliers…" value="'+e(v.q.get('q',''))+'"><datalist id="suggestions"></datalist><button>Search</button></form>'
def quote_link(shop='',item=''):
    return action('/request-quote?'+urlencode(dict(shop=shop,item=item)),'Request a quote')
def oilcard(v,k,pack=''):
    x=v.scents[k];rows=[r for r in v.prices if r['scent']==k and (not pack or r['pack']==pack) and r['status']!='unavailable']
    shopcount=len(set(r['supplier'] for r in rows))
    s='Request a current quote'
    if rows:
        samples=[]
        for measure in ('oz','fl oz'):
            r=next((row for row in rows if row['unit']==measure),None)
            if r:
                samples.append(f"{cash(r['price_cents'])} for {r['pack']} · {r['status']} · {r['checked']}")
        s=' / '.join(samples)
    target=k+'?'+urlencode({'size':'16','unit':'oz'}) if pack=='16 oz' else k
    return card(target,x['name'],s,x['family']+'  /  '+str(shopcount)+(' supplier' if shopcount==1 else ' suppliers'))
def home(v):
    v.desc='Find fragrance oil suppliers by country and scent. Compare dated pack prices, scale fragrance blends and request quotes.'
    v.schema='WebSite'
    variants=[f'/studio-{w}.webp {w}w' for w in (480,768) if f'/studio-{w}.webp' in ASSETS]
    responsive=''
    if variants:
        candidates=', '.join(variants+['/studio.webp 1200w'])
        responsive=f' srcset="{candidates}" sizes="(max-width: 740px) 91vw, (max-width: 1070px) 42vw, (max-width: 1340px) 46vw, 616px"'
    scope='Compare pack prices' if any(r['current'] for r in v.prices) else 'Compare historical pack prices'
    popular=''.join(a('/oils/'+x,x.title()) for x in ('lavender','vanilla','sandalwood'))
    hero=f"""<section class="hero"><div><small>Fragrance oil directory</small>
        <h1>Compare oils.<br><em>Find suppliers.</em></h1>
        <p>{scope} for {len(v.scents)} fragrance oils. Find suppliers across {len(v.countries)} countries and request a fresh quote.</p>
        {search(v)}<div class="popular">Try {popular}</div></div>
        <figure class="studio"><figcaption>Fragrance oil sourcing<br>Compare packs by weight or volume</figcaption>
        <img src="/studio.webp"{responsive} width="1200" height="800" alt="Perfume bottles with jasmine flowers and citrus" fetchpriority="high"></figure></section>"""
    tools=[
        ('/suppliers',f'{len(v.shops)} suppliers','Browse by location and minimum order','<circle cx="16" cy="16" r="13"/><ellipse cx="16" cy="16" rx="6" ry="13"/><path d="M3 16h26M6 8q10 5 20 0M6 24q10-5 20 0"/>'),
        ('/scents',f'{len(v.families)} scent families','Explore notes from citrus to woody','<path d="M16 28Q2 28 2 13Q16 14 16 28ZM16 28Q30 28 30 13Q16 14 16 28ZM11 14Q10 8 16 3Q22 8 21 14M16 12v15"/>'),
        ('/fragrance-oil-calculator','Batch calculator','Scale a blend by weight or volume','<path d="M10 3h12M13 3v10L4 26q-1 3 3 3h18q4 0 3-3l-9-13V3M9 20h14"/><circle cx="15" cy="24" r="1"/>')]
    shortcuts='<div class="sourcing">'+''.join(
        f'<a href="{url}"><svg aria-hidden="true" viewBox="0 0 32 32">{icon}</svg><span><strong>{title}</strong>{note}</span></a>'
        for url,title,note,icon in tools)+'</div>'
    answers=''.join(f'<details><summary>{e(question)}</summary><p>{e(answer)}</p>{a(path,v.titles[path])}</details>'
        for _,question,answer,path in research.QUESTIONS[:3])
    return (hero+shortcuts+'<div class="row">'+h('Compare 16 oz bottles')+a('/oils?size=16&unit=oz','All oils →')+'</div>'
        +sub('USD per bottle by weight, before delivery. Historical prices need a fresh quote.')
        +grid(oilcard(v,k,'16 oz') for k in ('/oils/lavender','/oils/amber','/oils/rose'))
        +'<div class="row">'+h('Buyer questions')+a('/faq','All answers →')+'</div>'+answers
        +h('Start sourcing')+a('/research','Compare country data')+' · '+a('/request-quote','Request a quote')
        +grid(card(k,x['title'],x['summary'],'Guide') for k,x in EDIT.items() if k in ('/guides/what-is-ifra','/guides/how-to-choose-fragrance-oil-supplier','/guides/bulk-fragrance-oils')))

def directory(v):
    p=v.path;q=v.q
    if p=='/suppliers-in':return grid(card('/suppliers-in/'+slug(c),c,str(sum(i['country']==c for i in v.shops.values()))+' listed','Supplier location')for c in v.countries)+a('/suppliers-in/united-arab-emirates','UAE research pilot')
    if p=='/scents':return grid(card('/scents/'+slug(c),c,NOTES.get(c,''),str(sum(c in i['scents']for i in v.shops.values()))+' suppliers')for c in v.families)
    if p.startswith('/suppliers/'):
        k=p.split('/')[-1];s=v.shops.get(k)
        if not s:return None
        minimum=s['min_order_qty']or 'Ask for the sample and order minimums'
        offers=[x for x in v.prices if x['supplier']==k]
        where=', '.join(filter(None,[s['city'],s['country']]))
        v.desc=f"{s['name']} in {where}. Minimum — {minimum}. Profile date — {s['verified_at'] or 'unknown'}. Confirm dispatch before ordering."
        from supplier_terms import brief
        out=tag('Profile date · '+(s['verified_at'] or 'unknown'))+' '+a('/suppliers-in/'+slug(s['country']),where)+h('Buying from '+s['name'])
        out+=sub(s['buyer_summary'])
        out+=sub('Listed scent families · '+(', '.join(s['scents']) or 'Unknown'))
        out+=sub('Published minimum · '+minimum)
        if accepts_quotes(s):out+=sub(brief(s))
        if s['minimum_unit']:
            out+=sub('Comparable quantity · '+s['minimum_quantity']+' '+s['minimum_unit']+'. Confirm whether this is a sample or trade pack.')
        if offers:
            out+=sub(f"{len(offers)} pack records across {len({o['scent'] for o in offers})} scents. Current offers · {sum(o['current'] for o in offers)}.")
        else:
            out+=sub('No comparable pack is recorded. Ask for the quantity, currency and delivery terms together.')
        out+='<div class="tabs">'+''.join(a('/scents/'+slug(c),c)for c in s['scents'])+'</div>'
        out+=table('Record|Evidence',[['Shipping destinations',e(', '.join(s['ships_to'])or 'Unknown')],['Reported documentation',e(', '.join(s['certifications'])or 'Unknown')],['Minimum order',e(minimum)],['Samples',e(s.get('samples')or 'Unknown')],['Dispatch point',e(s.get('dispatch')or 'Unknown')],['Applications',e(s.get('applications')or 'Ask for product-specific evidence')],['Source',a(s.get('evidence')or 'https://fragranceoils.com'+p,'Source record')],['Affiliation',e(s.get('affiliation')or 'Undeclared')]])
        if s.get('legal_name'):out+=sub('Legal name · '+s['legal_name'])
        if s.get('aliases'):out+=sub('Also listed as · '+s['aliases'])
        evidence=s.get('source_check')
        if evidence:
            if not s['verified_at']:
                v.desc=s['name']+' in '+where+'. '+evidence['note'].split('. ')[0].rstrip('.')+'.'
            out+=h('What the source shows')+sub(evidence['note'])+a(evidence['url'],evidence['scope'].capitalize()+' · reviewed '+evidence['date']+' ↗')
            out+=sub('This dated observation covers only the linked page. Confirm terms, availability and dispatch with the seller.')
        inquiry=quote_link(k)
        if not accepts_quotes(s):
            v.desc=s['name']+'. '+evidence['note']
            out='<p class="notice" role="status">Direct enquiries paused. '+e(evidence['note'])+'</p>'+out
            inquiry=a('/request-quote?item=/oils','Ask the directory for alternatives','button')
        if len(v.desc)>160:
            detail=('Check sample terms, minimums and dispatch with the supplier.' if accepts_quotes(s)
                    else 'Direct enquiries paused. Review the source note and ask for alternatives.')
            v.desc=s['name']+' in '+where+'. '+detail
        out+='<div class="line">'+a(s['website'],'Visit supplier ↗','button outline')+inquiry+v.save(p)+'</div>'
        from business import evidence_for
        for doc in evidence_for(v,k):
            out+=a(doc['url'],doc['title']+' · '+doc['sku']+' · '+doc['revision']+' · review by '+doc['expiry']+' ↗')
        out+=sub("A source check records the date a listing was reviewed. Shipment, ownership and individual products need separate evidence.")
        out+=a("/verification","How to read this record")+" · "+a("/guides/how-to-choose-fragrance-oil-supplier","How to compare suppliers")
        return out+h('Listed packs')+prices(v,offers)+a('/report-correction?item='+p,'Suggest a correction')+' · '+a('/suppliers/claim?shop='+k,'Claim this supplier')+' · '+a('/listing-dispute?shop='+k,'Dispute this listing')
    c=next((c for c in v.countries if '/suppliers-in/'+slug(c)==p),'')
    family=next((f for f in v.families if '/scents/'+slug(f)==p),'')
    if p!='/suppliers' and not (c or family):return None
    out=''
    if c:out=sub('These businesses list a location in '+c+'. Confirm local stock, sample delivery, export paperwork and freight to your postcode. Location alone does not establish dispatch origin.')
    if family:
        priced={r['scent'] for r in v.prices}
        keys=[key for key,oil in v.scents.items() if oil['family']==family and key in priced]
        out=sub(NOTES.get(family,'Confirm the scent profile with the supplier.'))
        out+=grid(oilcard(v,key) for key in keys) if keys else sub('No pack prices are recorded for this family yet. Browse suppliers below and ask about sample sizes.')
        out+=a('/guides/how-to-choose-fragrance-oil-supplier','Guide to shortlisting suppliers →')+h(family+' suppliers')
    c=c or q.get('country','');family=family or q.get('family','')
    if p=='/suppliers':
        out+=a('/suppliers-in','Browse countries →')+' · '+a('/suppliers/claim','List a business')
        out+='<form class="filters">'+inp('name','Name or alias','search',q.get('name',''),False)+select('country','Country',['']+v.countries,c)+select('family','Family',['']+v.families,family)+inp('ships','Ships to','text',q.get('ships',''),False)+inp('moq','Minimum or unit','text',q.get('moq',''),False)+select('proof','Record',['','Dated','Undated','Documents','Shipping listed','Source linked','Enquiries paused'],q.get('proof'))+inp('since','Dated since','date',q.get('since',''),False)+inp('use','Application','text',q.get('use',''),False)+'<button>Apply filters</button>'+a('/suppliers','Clear')+'</form>'+v.save(p+'?'+urlencode(q))
    results=[]
    v.listing=[]
    for k,s in filtered_shops(v.shops,dict(q,country=c,family=family)):
        v.listing.append('/suppliers/'+k)
        note='Minimum · '+(s['min_order_qty'] or 'Ask supplier')+'  /  '+(s['verified_at'] or 'Original check undated')
        if not accepts_quotes(s):note='Enquiries paused · wind-down announced'
        results.append(card('/suppliers/'+k,s['name'],note,s['country']))
    matches=[v.shops[url.split('/')[-1]] for url in v.listing]
    if p.startswith('/suppliers-in/'):
        count=sum(bool(s['min_order_qty']) for s in matches)
        dated=sum(bool(s['verified_at']) for s in matches)
        explicit=sum(ships_to(s,c) for s in matches)
        v.desc=f'{len(matches)} suppliers based in {c}. {count} list a minimum and {dated} have a source check date. Confirm stock and delivery directly.'
        out+=h('What the records show')+sub(v.desc)+sub(f'{explicit} explicitly mention {c} as a destination. Worldwide claims are separate.')
        out+=research.local_terms(v,c)+research.location(v,c)
        out+=a('/suppliers?'+urlencode({'ships':c}),'Find listings that name '+c+' as a destination')+' · '+a('/guides/where-to-buy-fragrance-oils-wholesale','How to compare wholesale terms')
    if p=='/suppliers':
        active_filters={k:q[k] for k in ('country','family','ships','name','moq','use','proof','since') if q.get(k)}
        query='?'+urlencode(active_filters) if active_filters else ''
        out+=a('/api/suppliers.csv'+query,'Download matching suppliers (CSV)')+' · '+a('/api/suppliers'+query,'View matching records (JSON)')
        out+=sub('Shipping filters match named destinations only. Enter Worldwide to see general claims. Check the exact postcode and material with the supplier.')
    if family:
        v.desc=f'{family} fragrance oils from {len(matches)} listed suppliers. Compare recorded minimums and sourcing evidence.'
    return out+sub(str(len(results))+' matches')+grid(results)+quote_link(item=p)
def prices(v,rows):
    result=''
    for unitname in ['oz','fl oz']:
        eligible=[x for x in rows if x['pack'].split(' ',1)[1]==unitname]
        if not eligible:continue
        items=[]
        groups={}
        for x in eligible:
            if x['current']:
                groups.setdefault((x['scent'],x['pack']),set()).add(x['supplier'])
        ranks={}
        for x in eligible:
            s=v.shops[x['supplier']]
            key=x['scent'],x['pack']
            rank='—'
            if x['current'] and len(groups.get(key,()))>1:
                seen=ranks.setdefault(key,{})
                if x['supplier'] not in seen:
                    seen[x['supplier']]=len(seen)+1
                    rank=str(seen[x['supplier']])
            evidence=a(x['source_url'],x['checked'])+'<br>'+e(x['sku'] or 'No merchant SKU on file')
            items.append([rank,a(x['scent'],v.scents[x['scent']]['name'])+'<br>'+a('/suppliers/'+x['supplier'],s['name']),
                e(x['pack']),cash(x['price_cents']),cash(x['unit_cents']),e(s['min_order_qty'] or 'Ask'),
                e(x['status']),evidence])
        label='By weight' if unitname=='oz' else 'By volume'
        result+=h(label)+table('Rank|Oil & supplier|Pack|USD|USD / '+unitname+'|Minimum|Record|Source date and SKU',items)
    return (result or sub('No comparable packs. Try all sizes or ask for a quote.'))+sub('Prices exclude freight and tax. Only available offers for the same scent and exact pack can be ranked. Request current documents for your use.')+a('/methodology','How ranks work')
def pack_matches(row,item,filters):
    n=row['quantity']
    return (not item or row['scent']==item) and all(
        not filters.get(key) or filters[key]==row[field] for key,field in [('state','status'),('unit','unit')]
    ) and {'small':n<=4,'mid':4<n<16,'16':n==16,'large':n>16,'':True}.get(filters.get('size',''),False)


def oils(v):
    p=v.path;q=v.q;item=p if p in v.scents else q.get('oil','');size=q.get('size','')
    out=''
    if p in v.scents:
        d=v.scents[p];v.desc=d['description']
        out=a('/scents/'+slug(d['family']),d['family'])+sub(v.desc)
        if p in editorial_review.QUESTIONS:
            question,answer=editorial_review.QUESTIONS[p]
            out+=h(question)+sub(answer)
            record=v.changes.get(('release',p),{})
            if editorial_review.active(record):out+=sub(record['text'])
        elif p.split('/')[-1] in research.BRIEFS:
            question,answer=research.BRIEFS[p.split('/')[-1]]
            out+=h(question)+sub(answer)
        out+=a('/faq','More buyer questions')+' · '+a('/research','Check coverage')
    filters=select('oil','Scent',{'':'All oils',**{k:x['name']for k,x in v.scents.items()}},item) if p not in v.scents else ''
    filters+=select('size','Pack size',{'':'All sizes','small':'Up to 4','mid':'Over 4 and under 16','16':'Exactly 16','large':'Over 16'},size)+select('unit','Unit',{'':'All units','oz':'oz · weight','fl oz':'fl oz · volume'},q.get('unit'))+select('state','Status',{'':'All statuses','available':'Available','historical':'Historical','stale':'Stale','unavailable':'Unavailable'},q.get('state'))
    out+='<form class="filters">'+filters+'<button>Compare</button>'+a(p,'Clear')+'</form>'
    if p=='/oils':out+=sub('Check total spend first. A 400 oz pack and a 16 oz bottle have very different purchase costs.')
    rows=[r for r in v.prices if pack_matches(r,item,q)]
    if p in v.scents:
        csv_args={'scent':p[6:]}
        if q.get('unit'):csv_args['unit']=q['unit']
        if q.get('state'):csv_args['status']=q['state']
        if not live() or env('PRICE_EXPORTS')=='approved':
            out+=a('/api/prices.csv?'+urlencode(csv_args),'Download scent prices across all sizes (CSV)')
        suppliers={r['supplier'] for r in rows}
        current_rows=[x for x in rows if x['current']]
        current_count=len(current_rows)
        coverage=f"{len(rows)} pack record{'s' if len(rows)!=1 else ''} from {len(suppliers)} supplier{'s' if len(suppliers)!=1 else ''}"
        summary=f"{coverage}. {current_count} currently listed as available."
        if rows:
            summary+=" Latest observation "+max(x['checked'] for x in rows)+"."
        if not current_rows:
            summary+=' Request a new quote before purchasing.'
        v.desc=f"{v.title}. {coverage}. {current_count} listed as available."
        if rows:v.desc+=' Last checked '+max(x['checked'] for x in rows)+'.'
        if not current_count:v.desc+=' Request a fresh quote.'
        out+='<div class="evidence">'+sub(summary)+quote_link(item=item)+'</div>'
        if len(suppliers)==1:
            out+=tag('Single supplier')+sub('This selection has no competing seller. Use the price as a reference only.')
        for measure in ('oz','fl oz'):
            candidates=[r for r in rows if r['unit']==measure and r['status']!='unavailable']
            if not candidates:continue
            sample=next((r for r in candidates if r['current']),next((r for r in candidates if r['quantity']==16),candidates[0]))
            out+=sub(f"{sample['pack']} example · {sample['name']} · USD {cash(sample['price_cents'])} ({cash(sample['unit_cents'])} per {measure}) · {sample['checked']} · {sample['status']}. Freight excluded.")
    if not item and p=='/oils':
        out+=grid(oilcard(v,k)for k in v.scents if any(r['scent']==k for r in rows)) if not q else grid(card(k+'?'+urlencode(q),v.scents[k]['name'],str(sum(r['scent']==k for r in rows))+' matching packs',v.scents[k]['family'])for k in v.scents if any(r['scent']==k for r in rows))
        return out+action('/compare?'+urlencode(q),'View full comparison')
    out+=v.save(p+'?'+urlencode(q))+prices(v,rows)+quote_link(item=item)
    if rows:
        choices={digest(json.dumps([r[k] for k in ('scent','supplier','sku','pack','checked','revision','price_cents')])):r
                 for r in rows if r['status']!='unavailable'}
        opts={key:' · '.join(filter(None,(v.scents[r['scent']]['name'],r['name'],r['sku'],r['pack'],cash(r['price_cents']),r['status']))) for key,r in choices.items()}
        if opts:
            out+='<details><summary>Estimate delivered cost for one pack</summary><form class="panel">'+''.join(hid(k,q[k])for k in ('size','oil','unit','state')if k in q)+select('choice','Pack',opts,q.get('choice'))+''.join(inp(k,n+' USD','number',q.get(k,''),True,'step=".01" min="0" max="9999999"')for k,n in [('shipping','Freight'),('tax','Tax and duties')])+'<button>Calculate total</button></form></details>'
            if q.get('choice') and q['choice'] not in opts:
                out+=sub('This pack record has changed. Choose a current record before calculating delivery.')
            if q.get('choice') in opts and all(re.fullmatch(r'[0-9]{1,7}(?:[.][0-9]{1,2})?',q.get(k,''))for k in ('shipping','tax')):
                x=choices[q['choice']]
                total=x['price_cents']+sum(int(Decimal(q[k])*100)for k in ('shipping','tax'))
                out+=sub(opts[q['choice']]+' · Estimated delivered total '+cash(total)+' · '+cash(unit(total,x['pack']))+' per '+x['pack'].split(' ',1)[1]+'. Confirm order minimums separately.')
    if item in v.scents:
        packs=sorted(set(r['pack'] for r in v.prices if r['scent']==item),key=lambda s:float(s.split()[0]))
        out+=h('Set a price alert')+sub('We check new published offers for the exact pack at or below your total USD budget. '+('Confirm by email.' if configured()else 'Email delivery is offline. Alerts remain pending.'))+v.form('subscribe',v.address()+select('pack','Exact pack',packs)+inp('price','Total pack threshold in USD','number','',True,'step=".01" min=".01"')+agree('Send me price alerts for this selection.'),'Create alert',kind='alert',item=item)
        history=allrows(v.db,"SELECT supplier,pack,cents,date,status,sku FROM offers JOIN revisions ON revision=id WHERE state='published' AND scent=? ORDER BY date DESC, revision DESC",item)
        if history:out+=h('Published price history')+table('Supplier|SKU|Pack|USD|Date|Status at observation',([e(r[0]),e(r[5]),e(r[1]),cash(r[2]),e(r[3]),e(r[4])] for r in history if r[0]in v.shops))
        out+=h('Explore this family')+grid(oilcard(v,k)for k,d in v.scents.items() if d['family']==v.scents[item]['family']and k!=item)
    return out
GUIDES={
    '/guides/what-is-ifra': ('A quote says R-07B but the certificate covers R-07A. Hold the order and ask for the matching revision.','Does the name identify the formula?','No. Match both the code and revision.'),
    '/guides/fragrance-oil-per-pound-of-soap': ('A pound of oils is about 453.6 g. A hypothetical 9 g fragrance addition is 1.98% of that oil weight. The finished bar has a different denominator.','Can I use the mould volume?','Weigh the actual ingredients for the basis stated on the reference.'),
    '/guides/bulk-fragrance-oils': ('A $332.80 drum of 400 oz costs $0.83 per oz rounded. A $20.37 bottle of 16 oz costs $1.27 per oz. For a 12 oz trial the bottle saves $312.43 up front.','Is the drum always cheaper?','Include freight, storage, shelf life and expected waste before choosing a tier.'),
    '/guides/cosmetic-grade-fragrance-oils': ('A supplier offers a body wash grade. Your brief says leave-on cream. Ask for the second application explicitly and keep the decision pending.','Does a cosmetic label cover every product?','Request evidence against your exact intended use.'),
    '/guides/where-to-buy-fragrance-oils-wholesale': ('Two 1 kg quotes cost $80 and $90. Freight is $23 and $5 respectively. Before taxes the second order costs $8 less.','Can a low minimum hide a higher spend?','Check the total basket minimum as well as the minimum per SKU.'),
    '/guides/how-to-make-fragrance-oil-for-soap': ('Record trial A against its unscented control. If only the scented bar changes colour, repeat with the same base and a second lot before committing.','What makes a comparison useful?','Change one variable and record the base, lot, dates and observed result.'),
    '/guides/ifra-compliant-fragrance-oils': ('An older certificate has the correct code. Ask the maker to confirm that it covers the current shipment and file the response with the order.','What if the use row is missing?','Keep the request open until the manufacturer resolves it.'),
    '/guides/best-fragrance-oils-for-reed-diffusers': ('Two diffuser samples have similar opening notes. Compare dated observations with the same vessel and reed specification before choosing.','Can I rely on a candle review?','Request a test in the chosen diffuser system.'),
    '/guides/best-fragrance-oils-for-bath-bombs': ('Compare two supplier samples against an unscented control. Record changes to dry appearance and packaging after storage.','Does a strong bottle scent predict the result?','Request observations for the intended bath product.'),
    '/guides/best-fragrance-oils-for-wax-melts': ('A blend performs well on day one but fades earlier than a second sample. Include the number of sessions in the buying brief.','Which supplier should I shortlist?','Prioritize repeatable results for the selected wax and warmer.'),
    '/guides/best-fragrance-oils-for-soap-making': ('Log fragrance code and cure date on two trial bars. Compare the same age at review so fresh and mature samples are not confused.','What if the supplier reports discolouration?','Ask for photos and the base specification before setting a colour target.'),
    '/guides/best-fragrance-oils-for-candles': ('A supplier reports strong performance in paraffin. A soy candle brief needs its own records for wax, vessel and wick.','Can I compare different jars directly?','Standardize the vessel and ask for a documented test report.'),
    '/guides/how-to-choose-fragrance-oil-supplier': ('Supplier A offers a smaller sample. Supplier B can repeat the batch and documents changes. Score repeatability separately from sample cost.','What should I keep on file?','Save the dated quote, SKU, delivery terms, test outcome and document revision.'),
    '/guides/fragrance-oil-usage-rates': ('At a hypothetical 8%, 500 g of starting wax takes 40 g of oil. A 500 g finished total at 8% contains 460 g of base and 40 g of oil.','Which percentage belongs in my sheet?','Write the denominator beside every figure before comparing.'),
    '/guides/fragrance-oils-vs-essential-oils': ('A buyer wants a named botanical origin but receives a jasmine-style accord quote. Request identity, extraction and lot evidence before treating it as an extract.','Can I substitute by scent name?','Treat a change of material as a new sourcing and assessment decision.'),
}
if set(GUIDES)!={k for k in EDIT if k.startswith('/guides/')}:
    raise ValueError('Every guide needs its own example and question')

def guide_links(v):
    if v.path=='/guides/where-to-buy-fragrance-oils-wholesale':
        candidates=[(k,x) for k,x in v.shops.items() if accepts_quotes(x) and x['country']=='India' and x['min_order_qty']]
        if not candidates:return ''
        candidates.sort(key=lambda pair:pair[1]['name'])
        return h('Example shortlist from India')+sub('The first three listed businesses alphabetically with published minimums. These records do not confirm export, stock or suitability.')+grid(
            card('/suppliers/'+k,x['name'],x['min_order_qty']+' minimum · '+(', '.join(x['ships_to']) or 'Destinations unknown'),x['verified_at'] or 'No recorded check')
            for k,x in candidates[:3])+a('/suppliers-in/india','All India listings')
    return ''


def usage_reference():
    return table('Application|Range (%)|Basis|Reported category',(
        [e(r['application']),e(r['min_percent'])+'–'+e(r['max_percent']),e(r['basis']),e(r['ifra_category'])]
        for r in load('fragrance-oil-usage-rates')['rates']))


def editorial(v):
    p=v.path
    if p in ('/guides','/recipes','/shop'):
        out=sub({'/guides':'Practical answers for sourcing, sampling and buying fragrance oils.','/recipes':'Ten concentrate studies by weight. These are exploratory scent profiles with no finished-use approval.','/shop':'Eight proposed products and a separate seller comparison. Interest lists do not place orders.'}[p])
        if p=='/guides':out+=a('/faq','Search buyer questions')+' · '+a('/research','Check the evidence by country')
        return out+grid('<div>'+card(k,x['title'],x.get('summary')or ' · '.join(x.get('spec',x.get('parts',[]))[:3])or 'Seven seller records',{'/recipes':'Concentrate','/shop':'Research','/guides':'Buying guide'}[p])+'</div>'for k,x in EDIT.items()if k.startswith(p+'/'))
    x=EDIT[p]
    if p in GUIDES:
        v.desc=x['summary'];v.schema='Article';ex,question,answer=GUIDES[p]
        linked=guide_links(v)
        if p=='/guides/fragrance-oil-usage-rates':
            linked+='<h2 id="how-much-fragrance-oil-per-pound-of-wax">How to calculate a quantity per pound of wax</h2>'+sub('Multiply 453.592 g of wax by the specified base percentage divided by 100. Confirm that the rate uses wax weight before applying this calculation.')+usage_reference()
        related={
            'what-is-ifra':'ifra-compliant-fragrance-oils',
            'ifra-compliant-fragrance-oils':'cosmetic-grade-fragrance-oils',
            'cosmetic-grade-fragrance-oils':'what-is-ifra',
            'fragrance-oil-usage-rates':'fragrance-oil-per-pound-of-soap',
            'fragrance-oil-per-pound-of-soap':'best-fragrance-oils-for-soap-making',
            'best-fragrance-oils-for-soap-making':'how-to-make-fragrance-oil-for-soap',
            'how-to-make-fragrance-oil-for-soap':'best-fragrance-oils-for-bath-bombs',
            'best-fragrance-oils-for-bath-bombs':'fragrance-oil-usage-rates',
            'how-to-choose-fragrance-oil-supplier':'where-to-buy-fragrance-oils-wholesale',
            'where-to-buy-fragrance-oils-wholesale':'bulk-fragrance-oils',
            'bulk-fragrance-oils':'how-to-choose-fragrance-oil-supplier',
            'best-fragrance-oils-for-candles':'best-fragrance-oils-for-wax-melts',
            'best-fragrance-oils-for-wax-melts':'best-fragrance-oils-for-candles',
            'best-fragrance-oils-for-reed-diffusers':'fragrance-oils-vs-essential-oils',
            'fragrance-oils-vs-essential-oils':'best-fragrance-oils-for-reed-diffusers'}
        following='/guides/'+related.get(p.rsplit('/',1)[-1],'how-to-choose-fragrance-oil-supplier')
        linked+=h('Related sourcing question')+a(following,v.titles[following])
        approval=v.changes.get(('article',p))
        if approval and approval.get('due','')<str(today()):
            linked+=sub('The review date has passed. This page is awaiting another editorial check.')
        label='Buying guide' if p in v.published else 'Buying guide · editorial draft'
        from guide_evidence import article
        return article(v,x,ex,question,answer,linked,label)
    if 'sellers'in x:
        return sub('Historical seller descriptions and USD per ml, before delivery. Check the latest ingredients, price and shipping directly.')+table('Seller|Product|Size|Price|USD/ml|Format|US delivery',([e(z['name']),a(z['url'],z['product']),e(z['fields'].get('Size','')),e(z['fields'].get('Price','')),e(z['unit']),e(z['fields'].get('Format','')),e(z['fields'].get('US shipping',''))]for z in x['sellers']))
    if 'spec'in x:
        out=tag('Interest only')+h(x['spec'][0])+sub('Proposed format · '+x['spec'][1])+sub(NOTES.get(x['spec'][2].title(),''))+sub('In development. The scent study below is a creative reference only. No release date, price or order has been confirmed.')+v.newsletter('waitlist',p)
    else:
        from studies import review
        audit=review(p,x['parts'])
        out=(tag('Concentrate study')+sub('Shares total 100% of the concentrate by mass. The initial table shows a 100 g study. For each row multiply total grams by its share and divide by 100.')+
             '<section class="panel" id="recipe">'+
             inp('mass','Total concentrate in grams','number',100,True,'step="0.001" min="0.001" disabled')+
             '<noscript>Automatic scaling needs JavaScript. The table stays at 100 g.</noscript>'+
             table('Accord|Share|Grams',([e(part.rsplit(' ',1)[0]),str(share)+'%',
                '<output data-share="'+str(share)+'">'+str(share)+'.000</output>']
                for part,share in zip(x['parts'],audit['shares'],strict=True)))+
             '<p id="scale-status" role="status">Total 100.000 g</p></section>'+
             sub('The table assigns whole milligrams first, then distributes remaining milligrams to the largest fractional remainders in row order. Small batches can distort the intended proportions.')+
             h('What still needs review')+sub(audit['question'])+
             sub('No test results are on file. No application or finished-product limit has been assessed. Record the material code, supplier, lot, base and observation dates separately.')+v.save(p))
        if x['links']:out+=h('Interested in '+v.titles[x['links'][0]]+'?')+v.newsletter('waitlist',x['links'][0])
    return out+h('Related reading')+grid(card(k,v.titles[k]) for k in x['links']+['/guides/what-is-ifra','/fragrance-oil-calculator'])
def calculator_presets():
    # Only the label, range and denominator in the attributed reference define a preset.
    defaults={'Candles':8,'Wax melts':8,'Cold-process soap':4,'Melt-and-pour soap':2,
              'Lotion and leave-on':0.5,'Eau de parfum (alcohol)':15,'Room / linen spray':2,
              'Bath bombs':2,'Reed diffuser':20}
    result=[]
    for r in load('fragrance-oil-usage-rates')['rates']:
        name=r['application']
        result.append(dict(name=name,rate=defaults.get(name,r['min_percent']),
                           low=r['min_percent'],high=r['max_percent'],basis=r['basis'],
                           mode='finished' if r['basis']=='total weight' else 'base'))
    return result


def calculator(v):
    presets=calculator_presets()
    return (sub('This tool shows arithmetic only. A reference range does not approve a concentration for your formula. Confirm the product-specific limits and percentage basis with your supplier.')
        +'<form id="calc" class="panel">'
        +select('preset','Application',{i:r['name'] for i,r in enumerate(presets)})
        +'<script id="presets" type="application/json">'+json.dumps(presets).replace('<',r'\u003c')+'</script>'
        +'<p id="basis"></p>'
        +select('mode','Percentage basis',{'base':'Oil added to starting base','finished':'Oil included in finished weight'})
        +'<label><span id="mass-label">Starting base weight</span><input type="number" name="mass" value="500" required min="0.001" step="any"></label>'
        +select('unit','Weight unit',['g','kg','oz','lb'])
        +inp('rate','Oil percentage','number',8,True,'min="0" max="99.999" step="any"')
        +select('convert','Output',['Mass','Mass and ml'])
        +inp('density','Oil density in g/ml for volume','number','',False,'min="0.001" step="any"')
        +'<button>Calculate</button><output aria-live="polite"></output></form>'
        +'<noscript>Multiply the entered mass by the rate divided by 100. For a finished batch subtract that oil mass from the total to get the base.</noscript>'
        +h('Usage reference')+sub('Check the stated denominator before comparing percentages. Category values are historical source fields.')
        +usage_reference()+a('/data','Download source data')+' · '
        +a('/guides/fragrance-oil-usage-rates#how-much-fragrance-oil-per-pound-of-wax','How to calculate a quantity per pound of wax'))


POLICIES={
'/methodology':('How to compare packs','Filter to a single scent and pack size. We separate mass and volume. Rank compares the first available offer per supplier within a single scent and exact pack. Historical, stale and unavailable offers have no rank. Within each group we sort by USD per stated unit rounded to cents, total price, then business name. Different scents are for browsing only. A single listing has no competing bid.','We divide the pack price by its stated quantity. No density is assumed. Freight, duties and local taxes are excluded. Add a written delivery quote before choosing. Sponsorship has no influence. A 16 fl oz bottle is measured by volume. A 16 oz bottle is sold by mass. Without a documented density for that product the prices cannot be converted reliably.'),
'/verification':('Evidence before purchase','A date on an imported profile records the original source check. It does not establish current stock or ownership. The linked source observation covers the specific catalogue entry or business notice only. Original profile dates are recorded separately. A claim needs an account, proof and staff review.','Request a dated offer and current product-specific documents. Submit evidence for corrections or reinstatement through the correction form.'),
'/editorial-policy':('Review and corrections','Guide examples are written for purchasing decisions. Source fields, calculations and editorial descriptions are separated. Proposed revisions need a second reviewer. Withdrawn revisions leave an internal record.','We hold technical claims pending documentation. Submit the page address, disputed detail and a dated source to request a review.'),
'/disclosures':('Commercial relationships','A supplier can apply for a profile without buying a plan. Related businesses must identify common ownership during review. Undeclared relationships are unknown.','Paid placements must carry a Sponsored label and an end date. Listings and comparisons use the same criteria regardless of payment.'),
'/privacy':('Information we keep','Accounts use an email address, password hash and session cookie. We retain requests, responses, preferences and review history on the service database. The selected supplier can see contact details and the request when routed. Do not submit sensitive files.','Notification lists are separate. Use your email link or account to stop updates. Request access or deletion through settings or contact. Retention terms and operator review are pending before public launch.'),
'/cookies':('Your choice','Session and security cookies support sign-in and form protection. Your browser can store the colour theme and legacy drafts locally. Optional aggregate counts exclude form content and email addresses.','You may change this choice at any time. Declining stops future optional counts.'),
'/accessibility':('Using the directory','Use the skip link, keyboard navigation and the theme switch. Wide comparison tables scroll horizontally. Zoom or use the text details for small values.','If a control blocks you, send the page link, browser, device and the task you were trying to complete.'),
'/terms':('Directory terms for preview','Use this service to research suppliers. A quote request does not place an order. Confirm identity, stock, specifications, payment and delivery directly. The directory does not certify products.','Respect the licences on downloads. Submit only information you may share. Accounts may be restricted for misleading listings or abusive requests. Operator approval is pending.'),
'/about':('A purchasing directory for fragrance oils','Pure Fragrance Trade brings supplier records, dated price observations, sourcing guides and blend studies together. Our comparisons display the full pack commitment alongside unit cost.','Operator · '+(env('OPERATOR')or 'Pending confirmation')+' / Support · '+(env('SUPPORT')or 'Use the contact form during preview.')),
'/pricing':('Basic directory access','Browse profiles and compare dated offers without a subscription. Businesses can apply for listing review.','Optional supplier tools are under evaluation. No paid placement can change organic order or establish a verification claim.'),
'/help':('Finding and contacting a supplier','Choose a scent, select an exact pack and unit, then review a supplier. Send one quote request per recipient. Sign in before sending to keep an enquiry thread.','To claim a business, verify your account, choose a record and provide evidence. For missing records, select a new listing. Updates remain pending until reviewed.')}
def public_page(v):
    p=v.path;q=v.q
    if p=='/':return home(v)
    if p in ('/research','/faq'):return research.page(v)
    if p in POLICIES:
        x,y,z=POLICIES[p]
        decision=v.changes.get(('release',p),{})
        if editorial_review.active(decision):y,z=decision['text'],''
        out='<article>'+h(x)+sub(y)+sub(z)+a('/report-correction','Report a correction')+' · '+a('/contact','Contact')+' · '+a('/suppliers/claim','Supplier application')+' · '+a('/listing-dispute','Dispute a listing')+'</article>'
        if p in ('/privacy','/terms','/disclosures'):
            if env('OPERATOR').strip():out+=h('Directory operator')+sub(env('OPERATOR').strip())
            if mailbox('SUPPORT'):out+=a('mailto:'+mailbox('SUPPORT'),mailbox('SUPPORT'))
        if p=='/cookies':out+=v.form('metrics',select('choice','Optional statistics',['no','yes'],v.cookies.get('pft_metrics','no')))
        return out
    if p=='/search':
        term=q.get('q','').casefold()
        found=list(v.matches(term))
        if term and v.method=='GET' and v.cookies.get('pft_metrics')=='yes':event(v.db,'search' if found else 'empty search',p)
        out=search(v)+sub(str(len(found))+' results')+v.save('/search?'+urlencode({'q':term}))
        if not found:
            import difflib
            options={label.lower().replace(' fragrance oil',''):k for k,label in v.titles.items() if k in v.scents or (k in v.published and k.startswith('/suppliers/'))}
            guesses=difflib.get_close_matches(term,options,n=4,cutoff=.52)
            return out+sub('Check spelling or search for one note at a time.')+(h('Did you mean…')+grid(card(options[t],v.titles[options[t]])for t in guesses) if guesses else '')+quote_link()
        for pref,title in [('/oils/','Oils'),('/suppliers/','Businesses'),('/scents/','Families'),('/suppliers-in/','Countries'),('/guides/','Buying guides'),('/recipes/','Scent studies'),('','More results')]:
            matches=[k for k in found if k.startswith(pref)]
            if matches:out+=h(title)+grid(card(k,v.titles[k],k)for k in matches)
            found=[k for k in found if k not in matches]
        return out
    if p in ('/oils','/compare') or p in v.scents:return oils(v)
    from market import UAE,ENGLISH,arabic,uae
    if p==UAE:
        from market import country_summary
        based,named=country_summary(v)
        summary=sub(f'{len(based)} UAE-based listings. {len(named)} listings explicitly name the UAE for delivery. Worldwide claims are excluded.')
        if named:summary+=a('/suppliers?ships=UAE','View sellers that name the UAE')
        return summary+(directory(v) if 'United Arab Emirates' in v.countries else '')+uae(False)
    if v.ar:return arabic(v)
    if p.startswith(('/suppliers','/scents')) and p!='/suppliers/claim':return directory(v)
    if p in EDIT or p in ('/shop','/guides','/recipes'):return editorial(v)
    if p=='/fragrance-oil-calculator':return calculator(v)
    if p=='/data':
        from datasets import manifest
        out=sub('These original snapshots are attributed to FragranceOils.com under CC BY 4.0. Credit the source and identify changes. The current directory below may differ.')
        for record in manifest():
            out+=h(record['title'])+sub(str(record['records'])+' records · '+record['cite_as'])
            out+=a(record['source'],'Source')+' · '+a(record['license_url'],'Licence')
            out+=table('Download|File size|SHA-256 fingerprint',(
                [a(info['path'],ext.upper()),str(info['bytes'])+' bytes','<code>'+e(info['sha256'])+'</code>']
                for ext,info in record['files'].items()))
            out+='<details><summary>Fields and method</summary>'+table('Field|Meaning',([e(field),e(note)] for field,note in record['definitions'].items()))+sub(record['notes'])+'</details>'
        return out+sub('Skip the leading attribution lines starting with # when importing CSV. Empty fields are unknown. A listed country identifies the supplier location. Check delivery separately. For percentages, read the basis column first.')+h('Current directory')+sub(str(len(v.shops))+' active profiles. Published changes and source notes appear in the current exports. Check the result version before combining pages.')+a('/api','Fields, versions and filters')+' · '+a('/api/suppliers','Current JSON')+' · '+a('/api/suppliers.csv','Current CSV')+' · '+a('/data/changelog','Revision history')+' · '+a('/report-correction','Report a correction')+v.newsletter('updates',p)
    if p=='/data/changelog':
        return sub('Initial import · 61 active records, four removals and 15 usage rows. Prices dated 14 November 2026 are historical.')+table('Record|Reason|Date',([e(x['name']),e(x['delist_reason']),e(x['verified_at']or 'Unknown')]for x in load('fragrance-oil-suppliers')['suppliers'] if x['status']!='active'))+table('Revision|Section|Published',([r[0],e(r[1]),stamp(r[2])]for r in v.db.execute("SELECT id,kind,published FROM revisions WHERE state='published' ORDER BY id DESC")))+a('/report-correction','Request reconsideration')
    if p=='/drafts':return sub('Legacy drafts stay on this browser until you delete them or clear device storage. No new drafts are saved here. Review imported text before sending a quote.')+'<div id="drafts"></div>'
    if p in ('/404','/503'):raise Status(int(p[1:]),'Try search or check back later.')
    from workspace import forms
    return forms(v)

