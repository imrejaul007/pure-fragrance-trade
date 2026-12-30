"""English and Arabic research pilot. No candidate here is a verified offer."""
from portal import *

UAE='/suppliers-in/united-arab-emirates'
ARABIC={'/research':'/ar/research','/faq':'/ar/faq','/request-quote':'/ar/request-quote','/':'/ar','/suppliers':'/ar/suppliers','/oils':'/ar/oils',UAE:'/ar/uae','/scents':'/ar/scents','/suppliers-in':'/ar/suppliers-in'}
ENGLISH={v:k for k,v in ARABIC.items()}
LABELS={'/ar/research':'مركز أبحاث التوريد','/ar/faq':'الأسئلة الشائعة','/ar':'دليل زيوت العطور','/ar/suppliers':'مورّدو زيوت العطور','/ar/oils':'مقارنة أسعار الزيوت','/ar/uae':'التوريد من الإمارات'}
from destinations import COUNTRIES
import arabic_buying
NAMES={'amber':'العنبر','banana':'الموز','bergamot':'البرغموت','brown-sugar':'السكر البني','cashmere':'الكشمير',
       'cherry':'الكرز','cinnamon':'القرفة','coconut':'جوز الهند','coffee':'القهوة','cotton-candy':'غزل البنات',
       'diva':'ديفا','gardenia':'الغاردينيا','honey':'العسل','honeysuckle':'زهر العسل','jasmine':'الياسمين','lavender':'الخزامى',
       'leather':'الجلد','love-spell':'لوف سبيل','mahogany-teakwood':'الماهوجني وخشب الساج','marshmallow':'المارشميلو',
       'nag-champa':'ناغ تشامبا','palo-santo':'بالو سانتو','patchouli':'الباتشولي','pink-sugar':'السكر الوردي',
       'rose':'الورد','sandalwood':'خشب الصندل','strawberry':'الفراولة','vanilla':'الفانيليا','vanilla-bean':'قرون الفانيليا','white-tea':'الشاي الأبيض'}
RESEARCH=[
 ('CandleStart','https://candlestart.com/wholesale-candle-supplies-uae',
  'CandleStart lists a Jebel Ali location and volume pricing without a wholesale minimum. It advertises same-day delivery to Dubai, Sharjah and Abu Dhabi. Confirm the cutoff, oil code and trial size before ordering.',
  'يذكر المتجر موقعاً في جبل علي وأسعاراً حسب الكمية من دون حد أدنى للجملة. يعلن عن توصيل في اليوم نفسه إلى دبي والشارقة وأبوظبي. تحقّق من وقت إغلاق الطلبات ورمز الزيت وحجم العيّنة.'),
 ('Samawa','https://samawa.ae/products/samawa-fragrance-oil-inspired-by-mancera-rose-vanila-pfb-113-1kg',
  'Samawa showed AED 525 for PFB-113, a 1 kg can with GTIN 8605610001137. The listing marked it in stock and named France as the origin. The store estimates 1–3 business days for standard UAE delivery. Ask for a dated stock and freight quote. A UAE store is not proof of UAE manufacture.',
  'عرض متجر سماوة عبوة PFB-113 بوزن كيلوغرام واحد مقابل ٥٢٥ درهماً، برقم GTIN 8605610001137. ذكرت الصفحة أن المنتج متوفر وأن بلد المنشأ فرنسا. يُقدّر المتجر التوصيل العادي داخل الإمارات بيوم إلى ثلاثة أيام عمل. اطلب تأكيداً مؤرّخاً للمخزون والتكلفة، فمكان البيع لا يحدّد بلد التصنيع.'),
 ('The Scent Connection','https://www.scentconnectiondxb.com/wholesale-fragrance-oils/',
  'The Scent Connection offers samples on request without a minimum. Some oils start at 30 g. The seller describes same-day processing for stocked UAE orders and 2–5 business days for GCC distribution. Confirm the sample fee and distinguish dispatch from arrival.',
  'تتوفر العيّنات عند الطلب دون حد أدنى، وتبدأ كميات بعض الزيوت من ٣٠ غراماً. يذكر المورّد أن طلبات الإمارات المتوفرة تُجهّز في اليوم نفسه، وأن التوزيع الخليجي يستغرق يومين إلى خمسة أيام عمل. اسأل عن رسوم العيّنة وموعد الوصول الفعلي.')]
def switch(v):
    translated=getattr(v,'translations',{})
    if v.ar:target=ENGLISH.get(v.path,v.path[3:] if v.path[3:] in translated else '/')
    else:target=ARABIC.get(v.path,'/ar'+v.path if v.path in translated else '/ar')
    keep={'/ar/request-quote':('shop','item'),'/ar/suppliers':('country','family','name','use','moq','ships','proof','since'),'/ar/oils':('oil','unit','size','state')}
    fields=keep.get(v.path if v.ar else target,())
    if v.path.startswith(('/oils/','/ar/oils/')):fields=('unit','size','state')
    query=urlencode({k:v.q[k] for k in fields if k in v.q})
    return a(target+('?'+query if query else ''),'EN' if v.ar else 'عربي')

def uae(ar):
    out=tag('دراسة السوق · ١٧ ديسمبر ٢٠٢٦' if ar else 'Market research · 17 December 2026')
    out+=sub('هذه ملاحظات من صفحات المتاجر وقد تكون قديمة. لم نتحقّق من المخزون أو بلد التصنيع. لا تدخل هذه الأمثلة في ترتيب الأسعار أو عدد المورّدين.' if ar else
             'These observations come from public store pages, including cached listings. They establish neither current stock nor manufacturing origin. They are excluded from rankings and directory totals.')
    for name,link,en,arabic in RESEARCH:
        out+='<article>'+h(name)+sub(arabic if ar else en)+a(link,'المصدر لدى المتجر ↗' if ar else 'Check merchant source ↗')+'</article>'
    return out+h('قبل طلب عرض السعر' if ar else 'Before requesting a quote')+sub(
        'حدّد رمز الزيت والكمية والإمارة واطلب سعر العيّنة وتكلفة التوصيل وموعد الإرسال. لا تقارن اللتر بالكيلوغرام دون معرفة الكثافة.' if ar else
        'Specify product code, quantity and emirate. Request sample cost, dispatch date and freight separately. Compare kilograms and litres only with product-specific density.')+a(
        '/suppliers/claim','تقديم بيانات المورّد بالإنجليزية' if ar else 'Submit a UAE listing')+' · '+a(
        '/ar/suppliers?country=India' if ar else '/suppliers-in/india','مورّدون في الهند' if ar else 'Compare Indian suppliers')

def arabic(v):
    p=v.path
    if p=='/ar/request-quote':
        from bilingual import form
        v.title='طلب عرض سعر'
        v.desc='حدّد الرائحة والكمية وبلد التسليم ثم راجع طلبك قبل مشاركته مع المورّد.'
        return form(v)
    if p not in LABELS:return render(v)
    v.title=LABELS[p]
    v.desc=v.title+' · دليل تجريبي للمقارنة بين المورّدين والعبوات والأسعار المسجّلة.'
    if p in ('/ar/research','/ar/faq'):
        from research import page
        return page(v)
    if p=='/ar/uae':
        based,named=country_summary(v)
        return sub(f'الموردون المسجلون في الإمارات {len(based)}. الموردون الذين يذكرون الشحن إلى الإمارات بالاسم {len(named)}.')+grid(card('/ar/suppliers/'+s['slug'],s['name']) for s in based)+uae(True) if based else sub(f'لا توجد حالياً سجلات مقرّها الإمارات. عدد الموردين الذين يذكرون الشحن إليها بالاسم {len(named)}.')+uae(True)
    out=tag('نسخة تجريبية')+sub('تحقّق من رمز المنتج وسعر العبوة وبلد الإرسال قبل الشراء. يمكنك طلب عرض سعر بالعربية.')
    out+=a('/ar/request-quote','طلب عرض سعر')
    if p=='/ar':
        out=('<section class="hero"><div><small>دليل التوريد</small><h1>'+e(v.title)+'</h1>'+out+
             '</div><figure class="studio"><figcaption>زيوت العطور</figcaption>'
             '<img src="/studio.webp" width="1200" height="800" alt="زيوت عطرية مع الياسمين والحمضيات" fetchpriority="high"></figure></section>')
        return out+grid([card('/ar/suppliers','ابحث عن مورّد','تصفّح حسب البلد أو اسم الشركة.'),
            card('/ar/oils','قارن أسعار العبوات','افصل الوزن عن الحجم وتحقّق من تاريخ تسجيل السعر.'),
            card('/ar/scents','العائلات العطرية'),card('/ar/suppliers-in','الموردون حسب البلد'),
            card('/ar/uae','دراسة السوق الإماراتية','أمثلة من متاجر في دبي وأسئلة مهمّة قبل الشراء.')])
    q=v.q
    if p=='/ar/suppliers':
        locations={'':'كل البلدان',**{x:COUNTRIES.get(x,x) for x in v.countries}}
        families={'':'كل العائلات',**{f:{'Floral':'زهري','Woody':'خشبي','Musk':'مسكي','Oriental':'شرقي','Aquatic':'مائي','Citrus':'حمضي','Fruity':'فاكهي','Gourmand':'حلوي','Fresh':'منعش','Spicy':'متبّل'}.get(f,f) for f in v.families}}
        out+=sub('عنوان المورّد لا يضمن توفّر التوصيل إلى بلدك.')
        proof={'':'كل السجلات','Dated':'مؤرّخة','Undated':'بلا تاريخ','Documents':'مستندات','Shipping listed':'وجهات معلنة','Source linked':'مصدر مرفق','Enquiries paused':'التواصل متوقف'}
        extra=(inp('ships','وجهة الشحن بالعربية أو الإنجليزية','search',q.get('ships',''),False)+
               inp('moq','الحد الأدنى للطلب','search',q.get('moq',''),False)+
               inp('use','الاستخدام','search',q.get('use',''),False)+
               select('proof','بيانات السجل',proof,q.get('proof'))+
               inp('since','تاريخ المراجعة من','date',q.get('since',''),False))
        out+='<form class="filters">'+inp('name','اسم الشركة','search',q.get('name',''),False)+select('country','بلد المورّد',locations,q.get('country'))+select('family','العائلة العطرية',families,q.get('family'))+extra+'<button>بحث</button>'+a(p,'مسح')+'</form>'
        cards=[card('/ar/suppliers/'+k,s['name'],locations[s['country']], 'التواصل متوقّف مؤقتاً' if not accepts_quotes(s) else 'بيانات المورّد')
               for k,s in filtered_shops(v.shops,q)]
        return out+(grid(cards) if cards else sub('لا توجد نتائج مطابقة. جرّب بلداً آخر أو امسح عوامل التصفية.'))
    scents={k:NAMES.get(k[6:],r['name']) for k,r in v.scents.items()}
    units={'':'الوزن والحجم','oz':'أونصة وزنية','fl oz':'أونصة سائلة'}
    states={'available':'متاح حسب المورّد','unavailable':'غير متاح','historical':'سعر تاريخي','stale':'يحتاج إلى تحديث'}
    sizes={'':'كل الأحجام','small':'حتى ٤','mid':'أكثر من ٤ وأقل من ١٦','16':'١٦ بالضبط','large':'أكثر من ١٦'}
    term=q.get('q','').casefold()
    out+='<form class="filters">'+inp('q','ابحث باسم الرائحة','search',term,False)+select('oil','الرائحة',{'':'كل الروائح',**scents},q.get('oil'))+select('unit','الوحدة',units,q.get('unit'))+select('size','حجم العبوة',sizes,q.get('size'))+select('state','حالة السعر',{'':'كل الحالات',**states},q.get('state'))+'<button>مقارنة</button>'+a(p,'مسح')+'</form>'
    out+=sub('الأسعار بالدولار الأمريكي قبل الشحن والضريبة. قارن العبوات من الوحدة نفسها. الأسعار التاريخية لا تضمن سعر اليوم.')
    from catalogue import pack_matches
    rows=[]
    for r in v.prices:
        if not pack_matches(r,q.get('oil',''),q):continue
        if term not in (scents[r['scent']]+' '+v.scents[r['scent']]['name']).casefold():continue
        n=r['quantity']
        date_ar='/'.join(reversed(r['checked'].split('-')))
        rows.append([a('/ar'+r['scent'],scents[r['scent']]),a('/ar/suppliers/'+r['supplier'],r['name']),
            f'{n:g} '+units[r['unit']],f"{r['price_cents']/100:.2f} دولار",states[r['status']],a(r['source_url'],date_ar)])
    return out+(table('الرائحة|المورّد|العبوة|السعر|الحالة|تاريخ المصدر',rows) if rows else sub('لا توجد عبوات مطابقة. غيّر الرائحة أو حجم العبوة.'))

FAMILIES=dict(zip(['Aquatic','Citrus','Floral','Fresh','Fruity','Gourmand','Musk','Oriental','Spicy','Woody'],
    ['مائية','حمضية','زهرية','منعشة','فاكهية','حلوة','مسكية','شرقية','توابل','خشبية']))
STATES={'available':'متاح حسب آخر رصد','historical':'سعر سابق','unavailable':'غير متاح','stale':'بحاجة لتحديث'}
DETAILS={'/':'دليل زيوت العطور','/oils':'أسعار زيوت العطور','/suppliers':'دليل الموردين',
        '/suppliers-in':'الموردون حسب البلد','/scents':'العائلات العطرية',UAE:'موردو زيوت العطور في الإمارات'}


def routes(v):
    result=dict(DETAILS)
    result.update({k:NAMES.get(k.split('/')[-1],x['name']) for k,x in v.scents.items()})
    result.update({'/suppliers/'+k:x['name'] for k,x in v.shops.items()})
    result.update({'/scents/'+slug(f):FAMILIES.get(f,f) for f in v.families})
    result.update({'/suppliers-in/'+slug(c):'الموردون في '+COUNTRIES.get(c,c) for c in v.countries})
    return result


def country_summary(v):
    based=[s for s in v.shops.values() if destination(s['country'])==destination('UAE')]
    named=[s for s in v.shops.values() if ships_to(s,'UAE')]
    return based,named


def render(v):
    path=v.path[3:] or '/'
    if path not in v.translations:return None
    v.title=v.translations[path]
    v.desc='دليل تجريبي لمقارنة أسعار العبوات والتعرف إلى موردي زيوت العطور. '+v.title
    out=tag('نسخة تجريبية')+sub('الأسعار بالدولار الأمريكي قبل الشحن والضرائب. تأكد من السعر والتوفر مع المورد قبل الطلب.')
    if path in ('/scents','/suppliers-in'):
        return out+grid(card(ARABIC.get(k,'/ar'+k),t) for k,t in v.translations.items() if k.startswith(path+'/'))
    if path.startswith('/scents/'):
        family=next((f for f in v.families if '/scents/'+slug(f)==path),'')
        out+=sub(arabic_buying.FAMILIES.get(family,'اطلب وصفاً للرائحة قبل اختيار العيّنة.'))
        out+=a('/ar/suppliers?'+urlencode({'family':family}),'مورّدو هذه العائلة')
        term=v.q.get('q','').casefold()
        out+='<form class="filters">'+inp('q','اسم الرائحة بالعربية أو الإنجليزية','search',term,False)+'<button>بحث</button></form>'
        keys=[k for k,x in v.scents.items() if path=='/scents/'+slug(x['family'])
              and term in (v.translations[k]+' '+x['name']).casefold()]
        if keys:
            return out+grid(card('/ar'+k,v.translations[k],v.scents[k]['name'],
                FAMILIES.get(v.scents[k]['family'],v.scents[k]['family'])) for k in keys)
        return out+sub('لا توجد أسعار مسجلة لهذا البحث. يمكنك تصفّح الموردين.')+a('/ar/suppliers','دليل الموردين')
    if path in v.scents:
        from catalogue import pack_matches
        rows=[r for r in v.prices if pack_matches(r,path,v.q)]
        family=v.scents[path]['family']
        out+=a('/ar/scents/'+slug(family),FAMILIES.get(family,family))
        out+=h('اختيار عيّنة '+v.title)+sub(arabic_buying.OILS.get(path[6:],'اطلب رمز العيّنة وتاريخ العرض.'))
        out+=a('/ar/faq','أسئلة المشترين')+' · '+a('/ar/research','بيانات السوق')
        out+=sub(f"عدد العبوات المطابقة {len(rows)}. عدد العروض الحالية {sum(r['current'] for r in rows)}.")
        out+='<form class="filters">'+select('size','حجم العبوة',{'':'كل الأحجام','small':'حتى ٤','mid':'أكثر من ٤ وأقل من ١٦','16':'١٦ بالضبط','large':'أكثر من ١٦'},v.q.get('size'))+select('unit','الوحدة',{'':'كل الوحدات','oz':'أونصة وزنية','fl oz':'أونصة سائلة'},v.q.get('unit'))+select('state','الحالة',{'':'كل الحالات',**STATES},v.q.get('state'))+'<button>مقارنة</button>'+a(v.path,'مسح الفلاتر')+'</form>'
        if not rows:out+=sub('لا توجد عبوات مطابقة. جرّب تغيير الفلاتر.')
        out+=h(v.scents[path]['name'])+sub('قارن العبوات من الحجم والوحدة نفسيهما. الأونصة السائلة تقيس الحجم، والأونصة تقيس الوزن.')
        for unit,label in [('oz','أونصة بالوزن'),('fl oz','أونصة سائلة')]:
            group=[r for r in rows if r['unit']==unit]
            if not group:continue
            out+=h(label)+table('المورد|العبوة|سعر العبوة بالدولار|التاريخ|الحالة',(
                [a('/ar/suppliers/'+r['supplier'],r['name']),f"{r['quantity']:g} "+label,
                 format(r['price_cents']/100,'.2f'),a(r['source_url'],'/'.join(reversed(r['checked'].split('-')))),STATES[r['status']]] for r in group))
        return out+action('/ar/request-quote?'+urlencode({'item':path}),'طلب عرض سعر')
    if path.startswith('/suppliers/'):
        key=path.split('/')[-1]
        s=v.shops[key]
        out+=table('البند|التفاصيل',[
            ['بلد المورد',e(COUNTRIES.get(s['country'],s['country']))],
            ['الحد الأدنى المسجل',e(s['min_order_qty'] or 'غير محدد')],
            ['وجهات الشحن المعلنة',e('، '.join(COUNTRIES.get(c,'حول العالم' if c=='Worldwide' else c) for c in s['ships_to']) or 'غير محددة')],
            ['آخر مراجعة للسجّل',e(s['verified_at'] or 'لم يسجل تاريخ')],
            ['العائلات العطرية',e('، '.join(FAMILIES.get(f,f) for f in s['scents']) or 'غير محددة')]])
        from supplier_terms import brief
        out+=sub(s['buyer_summary_ar'])
        if accepts_quotes(s):out+=sub(brief(s,ar=True))
        country_path='/suppliers-in/'+slug(s['country'])
        if country_path in v.translations:
            out+=a('/ar'+country_path,'قارن المورّدين في '+COUNTRIES.get(s['country'],s['country']))
        out+='<div class="tabs">'+''.join(a('/ar/scents/'+slug(f),FAMILIES.get(f,f)) for f in s['scents'] if '/scents/'+slug(f) in v.translations)+'</div>'
        if s.get('certifications'):out+=sub('المعلومات المعلنة عن الوثائق · '+'، '.join(s['certifications']))
        if s.get('affiliation'):out+=sub('العلاقة التجارية المعلنة · '+s['affiliation'])
        if s.get('dispatch'):out+=sub('مكان الإرسال · '+s['dispatch'])
        if s.get('samples'):out+=sub('العينات · '+s['samples'])
        if s.get('applications'):out+=sub('الاستخدامات · '+s['applications'])
        evidence=s.get('source_check')
        if evidence:
            out+=a(evidence['url'],'مصدر المورّد · '+ '/'.join(reversed(evidence['date'].split('-'))))
            out+=sub('يتعلّق هذا التاريخ بمراجعة الصفحة المرتبطة فقط. تحقّق من شروط العيّنة ورمز المنتج والمخزون مباشرة مع المورّد.')
        from business import evidence_for
        for doc in evidence_for(v,key):
            out+=a(doc['url'],doc['title']+' · '+doc['sku']+' · '+doc['revision']+' · تاريخ المراجعة '+doc['expiry'])

        out+=sub('بلد المورد لا يحدد وجهة التوصيل. تواصل معه للتأكد من الشحن إلى مدينتك.')
        out+=a('/report-correction?item='+path,'اقتراح تصحيح باللغة الإنجليزية')
        if not accepts_quotes(s):return out+tag('طلبات التواصل متوقفة مؤقتاً')
        return out+a(s['website'],'زيارة موقع المورد')+' · '+a('/ar/request-quote?shop='+key,'طلب عرض سعر')
    country=next((c for c in v.countries if path=='/suppliers-in/'+slug(c)),None)
    if not country:return None
    shops=[s for s in v.shops.values() if country==s['country']]
    from research import location,local_terms
    return out+sub('عدد الموردين المسجلين '+str(len(shops)))+local_terms(v,country)+location(v,country)+grid(card('/ar/suppliers/'+s['slug'],s['name'],
        COUNTRIES.get(s['country'],s['country'])) for s in shops)
