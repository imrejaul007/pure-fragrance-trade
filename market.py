"""English and Arabic research pilot. No candidate here is a verified offer."""
from portal import *

UAE='/suppliers-in/united-arab-emirates'
ARABIC={'/':'/ar','/suppliers':'/ar/suppliers','/oils':'/ar/oils',UAE:'/ar/uae','/scents':'/ar/scents','/suppliers-in':'/ar/suppliers-in'}
ENGLISH={v:k for k,v in ARABIC.items()}
LABELS={'/ar':'دليل زيوت العطور','/ar/suppliers':'مورّدو زيوت العطور','/ar/oils':'مقارنة أسعار الزيوت','/ar/uae':'التوريد من الإمارات'}
COUNTRIES={'India':'الهند','Germany':'ألمانيا','United Kingdom':'المملكة المتحدة','France':'فرنسا','Australia':'أستراليا',
           'United States':'الولايات المتحدة','New Zealand':'نيوزيلندا','South Africa':'جنوب أفريقيا','Brazil':'البرازيل',
           'Italy':'إيطاليا','Spain':'إسبانيا','Netherlands':'هولندا','Poland':'بولندا','Canada':'كندا','United Arab Emirates':'الإمارات العربية المتحدة'}
NAMES={'amber':'العنبر','banana':'الموز','bergamot':'البرغموت','brown-sugar':'السكر البني','cashmere':'الكشمير',
       'cherry':'الكرز','cinnamon':'القرفة','coconut':'جوز الهند','coffee':'القهوة','cotton-candy':'غزل البنات',
       'diva':'ديفا','gardenia':'الغاردينيا','honey':'العسل','honeysuckle':'زهر العسل','jasmine':'الياسمين','lavender':'الخزامى',
       'leather':'الجلد','love-spell':'لوف سبيل','mahogany-teakwood':'الماهوجني وخشب الساج','marshmallow':'المارشميلو',
       'nag-champa':'ناغ تشامبا','palo-santo':'بالو سانتو','patchouli':'الباتشولي','pink-sugar':'السكر الوردي',
       'rose':'الورد','sandalwood':'خشب الصندل','strawberry':'الفراولة','vanilla':'الفانيليا','vanilla-bean':'قرون الفانيليا','white-tea':'الشاي الأبيض'}
RESEARCH=[
 ('CandleStart','https://candlestart.com/wholesale-candle-supplies-uae',
  'The Jebel Ali shop lists candle fragrance oils and advertises wholesale orders without a minimum. Confirm the selected pack, sample fee and delivery area.',
  'يعرض متجر جبل علي زيوتاً عطرية للشموع ويذكر أن طلبات الجملة متاحة دون حد أدنى. تأكّد من حجم العبوة ورسوم العيّنات ومنطقة التوصيل.'),
 ('Samawa','https://samawa.ae/products/samawa-fragrance-oil-inspired-by-mancera-rose-vanila-pfb-113-1kg',
  'The PFB-113 listing displayed AED 525 for 1 kg. Its availability labels conflict and its same-day delivery fees differ. Ask for a written stock and freight quote before comparing costs.',
  'عرضت صفحة الصنف PFB-113 سعراً قدره ٥٢٥ درهماً للكيلوغرام. اختلفت بيانات التوفّر ورسوم التوصيل في اليوم نفسه، لذا اطلب تأكيداً خطياً للسعر والمخزون والشحن.'),
 ('The Scent Connection','https://www.scentconnectiondxb.com/wholesale-fragrance-oils/',
  'The Dubai supplier offers samples on request and lists starting quantities of 30 g for some oils. Confirm the minimum and dispatch time for each composition.',
  'يتيح المورّد في دبي طلب عيّنات، وتبدأ كمية الطلب لبعض الزيوت من ٣٠ غراماً. تحقّق من الحد الأدنى وموعد الإرسال لكل تركيبة.')]
def switch(v):
    translated=getattr(v,'translations',{})
    if v.ar:target=ENGLISH.get(v.path,v.path[3:] if v.path[3:] in translated else '/')
    else:target=ARABIC.get(v.path,'/ar'+v.path if v.path in translated else '/ar')
    keep={'/ar/suppliers':('country','family','name'),'/ar/oils':('oil','unit','size','state')}
    fields=keep.get(v.path if v.ar else target,())
    query=urlencode({k:v.q[k] for k in fields if k in v.q})
    return a(target+('?'+query if query else ''),'EN' if v.ar else 'عربي')

def uae(ar):
    out=tag('دراسة السوق · ١٥ ديسمبر ٢٠٢٦' if ar else 'Market research · 15 December 2026')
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
    if p not in LABELS:return render(v)
    v.title=LABELS[p]
    v.desc=v.title+' · دليل تجريبي للمقارنة بين المورّدين والعبوات والأسعار المسجّلة.'
    if p=='/ar/uae':
        based,named=country_summary(v)
        return sub(f'الموردون المسجلون في الإمارات {len(based)}. الموردون الذين يذكرون الشحن إلى الإمارات بالاسم {len(named)}.')+grid(card('/ar/suppliers/'+s['slug'],s['name']) for s in based)+uae(True) if based else sub(f'لا توجد حالياً سجلات مقرّها الإمارات. عدد الموردين الذين يذكرون الشحن إليها بالاسم {len(named)}.')+uae(True)
    out=tag('نسخة تجريبية')+sub('تحقّق من رمز المنتج وسعر العبوة وبلد الإرسال قبل الشراء. نماذج الطلبات متاحة باللغة الإنجليزية.')
    if p=='/ar':
        return out+grid([card('/ar/suppliers','ابحث عن مورّد','تصفّح حسب البلد أو اسم الشركة.'),
            card('/ar/oils','قارن أسعار العبوات','افصل الوزن عن الحجم وتحقّق من تاريخ تسجيل السعر.'),
            card('/ar/scents','العائلات العطرية'),card('/ar/suppliers-in','الموردون حسب البلد'),
            card('/ar/uae','دراسة السوق الإماراتية','أمثلة من متاجر في دبي وأسئلة مهمّة قبل الشراء.')])
    q=v.q
    if p=='/ar/suppliers':
        locations={'':'كل البلدان',**{x:COUNTRIES.get(x,x) for x in v.countries}}
        families={'':'كل العائلات',**{f:{'Floral':'زهري','Woody':'خشبي','Musk':'مسكي','Oriental':'شرقي','Aquatic':'مائي','Citrus':'حمضي','Fruity':'فاكهي','Gourmand':'حلوي','Fresh':'منعش','Spicy':'متبّل'}.get(f,f) for f in v.families}}
        out+='<form class="filters">'+inp('name','اسم الشركة','search',q.get('name',''),False)+select('country','بلد المورّد',locations,q.get('country'))+select('family','العائلة العطرية',families,q.get('family'))+'<button>بحث</button>'+a(p,'مسح')+'</form>'
        out+=sub('عنوان المورّد لا يضمن توفّر التوصيل إلى بلدك.')
        cards=[card('/ar/suppliers/'+k,s['name'],locations[s['country']], 'التواصل متوقّف مؤقتاً' if not accepts_quotes(s) else 'بيانات المورّد')
               for k,s in sorted(v.shops.items()) if (not q.get('country') or s['country']==q['country'])
               and (not q.get('family') or q['family'] in s['scents'])
               and q.get('name','').casefold() in (s['name']+' '+(s.get('aliases') or '')).casefold()]
        return out+(grid(cards) if cards else sub('لا توجد نتائج مطابقة. جرّب بلداً آخر أو امسح عوامل التصفية.'))
    scents={k:NAMES.get(k[6:],r['name']) for k,r in v.scents.items()}
    units={'':'الوزن والحجم','oz':'أونصة وزنية','fl oz':'أونصة سائلة'}
    states={'available':'متاح حسب المورّد','unavailable':'غير متاح','historical':'سعر تاريخي','stale':'يحتاج إلى تحديث'}
    sizes={'':'كل الأحجام','small':'حتى ٤','mid':'أكثر من ٤ وأقل من ١٦','16':'١٦ بالضبط','large':'أكثر من ١٦'}
    term=q.get('q','').casefold()
    out+='<form class="filters">'+inp('q','ابحث باسم الرائحة','search',term,False)+select('oil','الرائحة',{'':'كل الروائح',**scents},q.get('oil'))+select('unit','الوحدة',units,q.get('unit'))+select('size','حجم العبوة',sizes,q.get('size'))+select('state','حالة السعر',{'':'كل الحالات',**states},q.get('state'))+'<button>مقارنة</button>'+a(p,'مسح')+'</form>'
    out+=sub('الأسعار بالدولار الأمريكي قبل الشحن والضريبة. قارن العبوات من الوحدة نفسها. الأسعار التاريخية لا تضمن سعر اليوم.')
    rows=[]
    for r in v.prices:
        if any(q.get(k) and q[k]!=r[field] for k,field in (('oil','scent'),('unit','unit'),('state','status'))):continue
        if term not in (scents[r['scent']]+' '+v.scents[r['scent']]['name']).casefold():continue
        n=r['quantity']
        if not {'small':n<=4,'mid':4<n<16,'16':n==16,'large':n>16,'':True}.get(q.get('size',''),False):continue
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
    if path=='/':
        return out+h('ما الذي تبحث عنه؟')+grid(card('/ar'+k,DETAILS[k]) for k in ('/oils','/suppliers','/scents','/suppliers-in',UAE))
    if path in ('/scents','/suppliers-in'):
        return out+grid(card(ARABIC.get(k,'/ar'+k),t) for k,t in v.translations.items() if k.startswith(path+'/'))
    if path.startswith('/scents/'):
        term=v.q.get('q','').casefold()
        out+='<form class="filters">'+inp('q','اسم الرائحة بالعربية أو الإنجليزية','search',term,False)+'<button>بحث</button></form>'
        keys=[k for k,x in v.scents.items() if path=='/scents/'+slug(x['family'])
              and term in (v.translations[k]+' '+x['name']).casefold()]
        if keys:
            return out+grid(card('/ar'+k,v.translations[k],v.scents[k]['name'],
                FAMILIES.get(v.scents[k]['family'],v.scents[k]['family'])) for k in keys)
        return out+sub('لا توجد أسعار مسجلة لهذا البحث. يمكنك تصفّح الموردين.')+a('/ar/suppliers','دليل الموردين')
    if path in v.scents:
        rows=[r for r in v.prices if r['scent']==path]
        out+=h(v.scents[path]['name'])+sub('قارن العبوات من الحجم والوحدة نفسيهما. الأونصة السائلة تقيس الحجم، والأونصة تقيس الوزن.')
        for unit,label in [('oz','أونصة بالوزن'),('fl oz','أونصة سائلة')]:
            group=[r for r in rows if r['unit']==unit]
            if not group:continue
            out+=h(label)+table('المورد|العبوة|سعر العبوة بالدولار|التاريخ|الحالة',(
                [a('/ar/suppliers/'+r['supplier'],r['name']),e(r['pack']),
                 format(r['price_cents']/100,'.2f'),e(r['checked']),STATES[r['status']]] for r in group))
        return out+action('/request-quote?'+urlencode({'item':path}),'طلب عرض سعر بالإنجليزية')
    if path.startswith('/suppliers/'):
        key=path.split('/')[-1]
        s=v.shops[key]
        out+=table('البند|التفاصيل',[
            ['بلد المورد',e(COUNTRIES.get(s['country'],s['country']))],
            ['الحد الأدنى المسجل',e(s['min_order_qty'] or 'غير محدد')],
            ['وجهات الشحن المعلنة',e('، '.join(COUNTRIES.get(c,'حول العالم' if c=='Worldwide' else c) for c in s['ships_to']) or 'غير محددة')],
            ['آخر مراجعة للسجّل',e(s['verified_at'] or 'لم يسجل تاريخ')],
            ['العائلات العطرية',e('، '.join(FAMILIES.get(f,f) for f in s['scents']) or 'غير محددة')]])
        out+=sub('بلد المورد لا يحدد وجهة التوصيل. تواصل معه للتأكد من الشحن إلى مدينتك.')
        if not accepts_quotes(s):return out+tag('طلبات التواصل متوقفة مؤقتاً')
        return out+a(s['website'],'زيارة موقع المورد')+' · '+a('/request-quote?shop='+key,'طلب عرض سعر بالإنجليزية')
    country=next((c for c in v.countries if path=='/suppliers-in/'+slug(c)),None)
    if not country:return None
    shops=[s for s in v.shops.values() if country==s['country']]
    return out+sub('عدد الموردين المسجلين '+str(len(shops)))+grid(card('/ar/suppliers/'+s['slug'],s['name'],
        COUNTRIES.get(s['country'],s['country'])) for s in shops)
