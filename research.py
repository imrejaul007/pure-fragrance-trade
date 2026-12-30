"""Read-only directory evidence and buying questions. No price estimates."""
from urllib.parse import urlencode
from portal import a, e, h, inp, slug, sub, table
from trade import accepts_quotes, ships_to, today

BRIEFS={
    'amber':('How sweet should my amber sample be?',
             'Ask for a dry resin impression beside a softer vanilla amber. Record which finish you prefer and give the chosen code when you reorder.'),
    'bergamot':('What should I ask for in a bergamot brief?',
                'Specify bitter peel, juicy citrus or a tea-like finish. Ask whether the quotation covers a composed accord or a botanical oil and keep those prices separate.'),
    'cherry':('How can I avoid a candy-like cherry?',
              'Request a tart fruit sample alongside an almond-led cherry. Record the balance of fruit and sweetness after the opening fades.'),
    'cinnamon':('Which cinnamon direction should I specify?',
                'Compare a dry bark impression with sweet baked spice. Ask for the exact sample reference and the supplier’s application documents for that version.'),
    'coconut':('How do I describe a fresh coconut?',
               'Use coconut water, fresh flesh or toasted cream as separate prompts. Specify whether a vanilla finish would suit the brief before requesting two coded samples.'),
    'coffee':('How can I compare coffee samples fairly?',
              'Ask for black espresso and a milky latte under separate references. Score roast, bitterness and caramel sweetness independently before choosing a bulk pack.'),
    'cotton-candy':('How can I specify cotton candy without a berry note?',
                    'Ask for plain spun sugar and fruit-tinted sugar separately. Check whether the supplier uses the same reference for every pack of your preferred version.'),
    'gardenia':('What distinguishes two gardenia briefs?',
                'Compare a green floral opening with a creamy white-flower impression. If you want gardenia alone, ask which supporting flowers the seller describes.'),
    'honey':('How can I request a less sugary honey?',
             'Describe beeswax, floral nectar and dark syrup separately. Ask for a waxy sample and a nectar sample, then record which one fits your reference.'),
    'honeysuckle':('What should I compare in honeysuckle samples?',
                   'Ask for a leafy vine impression and a sweeter nectar profile. Note how prominent the green note remains after the floral opening.'),
    'jasmine':('Which jasmine sample should I choose first?',
               'Request one bright, green floral and one richer evening-flower interpretation. Ask whether the quote describes a fragrance blend or an extracted material.'),
    'lavender':('What if my lavender sample smells too herbal?',
                'Request a softer floral version beside a sharp aromatic version. Quote both codes at the same weight and check whether the supplier distinguishes them by name or revision.'),
    'leather':('How can I describe the leather finish I want?',
               'Specify soft suede, polished hide or a smoky saddle impression. Ask for separate samples if the supplier groups these under one listing.'),
    'love-spell':('Can I reorder by the Love Spell name alone?',
                  'Request the maker’s reference and revision. Compare fruit sweetness and floral intensity against your retained sample before treating another listing as a substitute.'),
    'mahogany-teakwood':('Which wood note should lead a mahogany teakwood brief?',
                         'Specify dry timber, smooth polished wood or an aromatic finish. Ask whether the same code covers both the sample and the larger bottle.'),
    'nag-champa':('How can I narrow a Nag Champa brief?',
                  'Describe the balance between incense smoke, flowers and warm wood. Ask for two versions that differ on just one of these points.'),
    'patchouli':('How can I compare patchouli styles?',
                 'Request earthy, leafy and smoother woody options. If a seller describes an aged oil, ask for the lot and dates behind that description.'),
    'pink-sugar':('Which pink sugar sample fits a fruit-led brief?',
                  'Compare a bright berry opening with a caramel-led version. Record how much sweetness remains when the fruit fades and retain the chosen code.'),
    'rose':('How can I specify a rose that smells freshly cut?',
            'Ask for green stem and dewy petal impressions beside a jammy rose. Keep any quote for a botanical extract separate from the price of a composed fragrance.'),
    'sandalwood':('How should I compare sandalwood quotations?',
                  'Ask whether each reference is a fragrance accord or a botanical material. Compare creamy and dry wood impressions within the same material type.'),
    'strawberry':('How do I describe a tart strawberry?',
                  'Ask for a green, just-picked fruit sample and a jam-like sample. Specify whether cream or candy notes would conflict with your target.'),
    'vanilla':('What should I compare before ordering vanilla in bulk?',
               'Request dry pod and sweet custard samples. Ask for observations on colour over time in your own base and confirm which version the bulk price covers.')
}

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

QUESTIONS.extend([
    ('stock','Does a dated profile mean the oil is in stock?',
     'A profile date describes a listing check. Use the pack date and availability for the exact product code, then confirm dispatch with the supplier.','/verification'),
    ('freight','How do I request a delivered price?',
     'Give the product code, intended use, quantity, unit and destination. Ask the seller to show the bottle price, freight, taxes and quote expiry separately.','/request-quote'),
    ('receipt','Does a receipt mean a seller accepted my enquiry?',
     'The reference confirms the directory stored the request. Wait for a supplier response and check its terms before placing an order.','/help'),
    ('sources','How do I check the source of the figures?',
     'Open the data page for attributed files and definitions. The live directory includes published changes, so a saved snapshot may give a different count.','/data')
])

AR=[
    ('هل يشحن المورّد إلى عنواني؟','ابحث عن بلد التسليم ثم أكّد الرمز البريدي والصنف والكمية مع المورّد. بلد المورّد وحده لا يثبت إمكانية التوصيل.','/ar/suppliers'),
    ('هل تاريخ مراجعة المورّد يثبت توفّر الزيت؟','يخص التاريخ بيانات المورّد. راجع تاريخ رصد العبوة ورمز المنتج واسأل عن موعد الإرسال.','/ar/research'),
    ('لماذا لا يظهر سعر حالي؟','السعر السابق لا يثبت توفّر المخزون اليوم. بعد أكثر من سبعة أيام على آخر رصد يُستبعد العرض من الأسعار الحالية.','/ar/oils'),
    ('هل الأونصة الوزنية تساوي الأونصة السائلة؟','الأولى تقيس الكتلة والثانية تقيس الحجم. قارن عبوات بالوحدة والكمية نفسيهما. يتطلب التحويل معرفة كثافة الزيت المحدد.','/ar/oils'),
    ('كيف أطلب السعر شاملاً التوصيل؟','اذكر رمز المنتج والاستخدام والكمية والوحدة وبلد التسليم. اطلب تفصيل الشحن والضرائب ومدة صلاحية العرض.','/ar/request-quote'),
    ('هل رقم الطلب يعني موافقة المورّد؟','يؤكد الرقم تسجيل طلبك في الدليل فقط. انتظر رد المورّد وراجع شروط العرض قبل الشراء.','/ar/request-quote')
]


def questions(v,query='',ar=False):
    from catalogue import GUIDES
    from editorial_review import QUESTIONS as HELD_QUESTIONS
    items=[(f'answer-{i}',*r) for i,r in enumerate(AR)] if ar else list(QUESTIONS)
    if not ar:
        items.extend((path.split("/")[-1],question,answer,path) for path,(_,question,answer) in GUIDES.items() if path in v.published)
        for path in v.scents:
            if path in v.published:
                pair=HELD_QUESTIONS.get(path) or BRIEFS.get(path.split('/')[-1])
                if pair:items.append(('oil-'+path.split('/')[-1],*pair,path))
    words=query.casefold().split()
    return [dict(key=key,question=q,answer=answer,path=p) for key,q,answer,p in items
            if all(w in (q+' '+answer+' '+p+' '+v.titles.get(p,'')).casefold() for w in words)]


def coverage(v,c):
    local={k:s for k,s in v.shops.items() if s['country']==c}
    rows=[x for x in v.prices if x['supplier'] in local]
    return dict(country=c,path='/suppliers-in/'+slug(c),listed=len(local),
                open_for_enquiries=sum(accepts_quotes(s) for s in local.values()),
                current_suppliers=len({r['supplier'] for r in rows if r['current']}),
                listed_minimum=sum(bool(s['min_order_qty']) for s in local.values()),
                named_destination=sum(ships_to(s,c) for s in v.shops.values()),
                dated_profiles=sum(bool(s['verified_at']) for s in local.values()),
                latest_source_note=max((s['source_check']['date'] for s in local.values() if s.get('source_check')),default=None),
                **{state:sum(x['status']==state for x in rows) for state in ('available','historical','stale','unavailable')})


def location(v,c):
    r=coverage(v,c)
    if v.ar:
        return (sub(f"الحد الأدنى مذكور لدى {r['listed_minimum']} من المورّدين. عدد المورّدين المتاحين للاستفسارات {r['open_for_enquiries']}.")+
                sub(f"عدد العبوات ذات السعر الحالي {r['available']}. عدد الأسعار السابقة {r['historical']}.")+
                a('/ar/suppliers?'+urlencode({'ships':c}),f"مورّدون يذكرون الشحن إلى هذا البلد في الدليل بأكمله ({r['named_destination']})")+' · '+a('/ar/research','بيانات الدليل'))
    return (sub(f"Across the directory, {r['named_destination']} listings name {c} for delivery. Of the businesses based in {c}, {r['open_for_enquiries']} accept enquiries through this directory.")+
            sub(f"Pack records for local suppliers — {r['available']} current, {r['historical']} historical, {r['stale']} overdue for review and {r['unavailable']} unavailable.")+
            a('/research','Compare directory coverage')+' · ')


def page(v):
    ar=v.ar
    if v.path=='/faq':return faq(v)
    if v.path.endswith('/faq'):
        query=v.q.get('q','')
        v.desc=('إجابات عن مواقع المورّدين وتواريخ الأسعار ووحدات القياس وطلبات الشراء.' if ar else
                'Find answers about sampling fragrance oils, pack units, historical prices, supplier records and quote requests.')
        rows=questions(v,query,ar)
        out='<form class="search">'+inp('q','ابحث في الأسئلة' if ar else 'Search questions and answers','search',query,False)+'<button>'+('بحث' if ar else 'Search')+'</button></form>'
        if query:out+=a(v.path,'كل الأسئلة' if ar else 'Clear search')
        if not rows:return out+sub('جرّب كلمة أخرى.' if ar else 'No answers found. Try a scent name or a single word such as pack.')
        for r in rows:
            label='المزيد' if ar else v.titles.get(r['path'],'Read more')
            out+='<details><summary>'+e(r['question'])+'</summary>'+sub(r['answer'])+a(r['path'],label)+'</details>'
        return out
    from market import COUNTRIES
    rows=[coverage(v,c) for c in v.countries]
    v.desc=('قارن بيانات الدليل حسب بلد المورّد ووجهات الشحن المذكورة وأسعار العبوات الحالية والسابقة.' if ar else
            'Compare the directory’s supplier records by country, named shipping destinations, source dates and pack availability.')
    out=sub(v.desc) if ar else summary(v)
    out+=sub('تُحسب وجهات الشحن المذكورة بالاسم من جميع المورّدين. بقية الأرقام حسب بلد المورّد. هذه الأرقام تصف سجلات الدليل فقط.' if ar else
             'Each row groups listings by business location. The delivery column counts suppliers anywhere that name that destination. General worldwide claims are excluded. These figures measure directory coverage, not market share.')
    headers='البلد|السجلات|الحد الأدنى مذكور|يذكرون التوصيل|آخر ملاحظة للمصدر' if ar else 'Location|Listed|Minimum stated|Name this delivery destination|Latest source note'
    if not ar:headers+='|Dated profiles|Enquiries open|Suppliers with current offers'
    out+=table(headers,([a(('/ar' if ar else '')+r['path'],COUNTRIES.get(r['country'],r['country']) if ar else r['country']),
                         r['listed'],r['listed_minimum'],r['named_destination'],e(r['latest_source_note'] or '—')]+([] if ar else [r['dated_profiles'],r['open_for_enquiries'],r['current_suppliers']]) for r in rows))
    out+=h('حالة أسعار العبوات' if ar else 'Pack prices by supplier location')
    out+=sub('كل عبوة لها سجل مستقل. تاريخ مراجعة المصدر لا يؤكد المخزون. اطلب سعراً جديداً للعبوات التي لا تحمل سعراً حالياً.' if ar else
             'The source date is the most recent linked observation in each country. It does not verify every listing or establish stock. The table below counts the latest records by supplier, oil, pack and product code. Ask for a fresh quote before relying on an older price.')
    out+=table('البلد|حالية|سابقة|تحتاج إلى مراجعة|غير متاحة' if ar else 'Location|Current|Historical|Stale|Unavailable',
               ([e(COUNTRIES.get(r['country'],r['country']) if ar else r['country']),r['available'],r['historical'],r['stale'],r['unavailable']] for r in rows))
    if ar:return out+a('/ar/faq','الأسئلة الشائعة')+' · '+a('/ar/uae','دراسة الإمارات')+' · '+a('/data','المصادر بالإنجليزية')
    return out+interpretation(v)+' · '+' · '.join(a(p,t) for p,t in [
                                            ('/api/research','Coverage in JSON'),('/suppliers-in/united-arab-emirates','UAE research pilot')])

MARKET_QUESTIONS={
    'Australia':('Can the same warehouse send a sample and a carton to my state? Ask for both freight quotes using your postcode.','هل يرسل المستودع نفسه العيّنة والكرتون إلى ولايتي؟ اطلب تكلفة الشحنتين حسب الرمز البريدي.'),
    'Brazil':('Is the minimum per scent or per order? Ask for separate prices in grams and millilitres if both formats are sold.','هل الحد الأدنى لكل رائحة أم للطلب؟ اطلب سعراً منفصلاً للغرام والملليلتر إن توفّرت الوحدتان.'),
    'Canada':('Which province will the oil ship from? Ask whether the ounce shown is a unit of weight or volume before comparing courier quotes.','من أي مقاطعة تنطلق الشحنة؟ تحقّق من نوع الأونصة قبل مقارنة تكاليف النقل.'),
    'France':('Does the listed address identify a sales office, a dispatch site or the manufacturer? Ask for the origin of the particular reference you sampled.','هل العنوان لمكتب مبيعات أم لموقع الشحن أم للمصنع؟ اسأل عن منشأ العيّنة المحددة.'),
    'Germany':('Does a waived order value minimum also cover a single test bottle? Ask for the smallest pack and the total to your delivery address.','هل يشمل إلغاء الحد الأدنى لقيمة الطلب عبوة تجريبية واحدة؟ اسأل عن أصغر عبوة والتكلفة حتى عنوانك.'),
    'India':('Can I order a small sample against the same code as a kilogram quote? Ask for the dispatch city, bulk lead time and sample credit separately.','هل رمز العيّنة الصغيرة يطابق رمز عبوة الكيلوغرام؟ اسأل عن مدينة الشحن ومدة التجهيز وخصم قيمة العيّنة.'),
    'Italy':('Can the seller quote a weighed sample and a repeat pack in the same unit? Ask whether the price covers packaging.','هل يمكن تسعير العيّنة والعبوة التالية بوحدة وزن واحدة؟ اسأل عن تكلفة التغليف.'),
    'Netherlands':('Can mixed fragrance codes count toward the opening order? Confirm which warehouse handles a cross-border reorder.','هل تُجمع عدة روائح لبلوغ الحد الأدنى للطلب الأول؟ اسأل عن مستودع إعادة الطلب عبر الحدود.'),
    'New Zealand':('What is the smallest sample dispatch, and does the carrier quote include delivery to my island and postcode?','ما أصغر شحنة عيّنات؟ وهل يشمل السعر التوصيل إلى جزيرتي ورمزي البريدي؟'),
    'Poland':('Can a trial bottle and a production pack be reserved together? Ask whether the quoted amount is per scent or for a mixed set.','هل يمكن حجز عبوة تجريبية وعبوة إنتاج معاً؟ وهل السعر للرائحة الواحدة أم للمجموعة؟'),
    'South Africa':('Where can I collect samples, and which products qualify for courier delivery to my suburb? Ask for both totals.','أين يمكن استلام العيّنات؟ وما الأصناف المتاحة للتوصيل إلى الحي؟ اطلب التكلفة في الحالتين.'),
    'Spain':('Is the dispatch point on the mainland or an island? Ask the seller to confirm the route and delivery time to your postcode.','هل نقطة الشحن في البر الرئيسي أم في جزيرة؟ اطلب تأكيد المسار ومدة التوصيل إلى عنوانك.'),
    'United Kingdom':('Does the quoted delivery service reach my postcode? Ask for separate sample and trade-carton dispatch dates.','هل تشمل خدمة الشحن رمزي البريدي؟ اسأل عن موعد إرسال العيّنة وموعد شحن الكرتون التجاري.'),
    'United States':('Which warehouse serves my ZIP code, and is the 16 oz pack sold by weight? Ask for a separate freight total for each warehouse.','أي مستودع يخدم رمزي البريدي؟ وهل تباع عبوة ١٦ أونصة بالوزن؟ اطلب تكلفة الشحن من كل مستودع.')
}


def local_terms(v,c):
    ar=v.ar
    prompt=MARKET_QUESTIONS.get(c)
    out=h('قبل طلب العيّنات' if ar else 'Before you order samples')
    if prompt:out+=sub(prompt[int(ar)])
    items=sorted((s for s in v.shops.values() if s['country']==c),key=lambda s:s['name'].casefold())
    missing='غير محدد' if ar else 'Ask supplier'
    return out+table('المورّد|المدينة المدرجة|الحد الأدنى|مكان الشحن' if ar else 'Supplier|Listed city|Order minimum|Dispatch site',
                     ([a(('/ar' if ar else '')+'/suppliers/'+s['slug'],s['name']),e(s.get('city') or missing),
                       e(s.get('min_order_qty') or missing),e(s.get('dispatch') or missing)] for s in items))


def faq(v):
    from catalogue import GUIDES
    v.desc='Find answers about fragrance oil prices, measurements, supplier locations, samples and enquiries, with links to the underlying records.'
    query=v.q.get('q','').strip()
    matches=[(r['key'],r['question'],r['answer'],r['path']) for r in questions(v,query)]
    out=('<form action="/faq" method="get">'+inp('q','Search buyer questions','search',query,False)+
         '<button>Find answers</button></form>')
    if query:out+=sub(str(len(matches))+(' result' if len(matches)==1 else ' results'))+a('/faq','Clear search')
    if not matches:return out+sub('No answers found. Try a pack size or a single word such as delivery.')+a('/contact','Ask the directory')
    out+=('<details open>' if len(matches)<=5 else '<details>')+'<summary>Browse '+str(len(matches))+' questions</summary><div class="tabs" role="navigation" aria-label="Questions">'+''.join(a('#'+key,q) for key,q,_,_ in matches)+'</div></details>'
    for key,q,answer,path in matches:
        out+='<section id="'+key+'">'+h(q)+sub(answer)+a(path,v.titles[path])+'</section>'
    return out

def summary(v):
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
    return out


def interpretation(v):
    out=''
    out+=h('How to read the figures')+sub('Each active listing counts once in its listed country. A profile date comes from the original record. Checking a link later does not establish a missing date. An open enquiry means the directory accepts a request, with no guarantee of a reply.')
    out+=sub('Each pack uses the latest visible observation per seller, scent, pack and SKU. A reviewed variant replaces an unlabelled legacy pack. The current count excludes historical, stale and unavailable prices. Weight and volume remain separate.')
    return out+' · '.join(a(k,v.titles[k]) for k in ['/methodology','/verification','/data','/data/changelog','/faq','/report-correction'])
