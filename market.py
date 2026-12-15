"""English and Arabic research pilot. No candidate here is a verified offer."""
from portal import *

UAE='/suppliers-in/united-arab-emirates'
ARABIC={'/':'/ar','/suppliers':'/ar/suppliers','/oils':'/ar/oils',UAE:'/ar/uae'}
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
    target=ENGLISH.get(v.path,'/') if v.ar else ARABIC.get(v.path,'/ar')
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
    v.title=LABELS[p]
    v.desc=v.title+' · دليل تجريبي للمقارنة بين المورّدين والعبوات والأسعار المسجّلة.'
    if p=='/ar/uae':return uae(True)
    out=tag('نسخة تجريبية')+sub('تحقّق من رمز المنتج وسعر العبوة وبلد الإرسال قبل الشراء. صفحات التفاصيل ونماذج الطلبات باللغة الإنجليزية.')
    if p=='/ar':
        return out+grid([card('/ar/suppliers','ابحث عن مورّد','تصفّح حسب البلد أو اسم الشركة.'),
            card('/ar/oils','قارن أسعار العبوات','افصل الوزن عن الحجم وتحقّق من تاريخ تسجيل السعر.'),
            card('/ar/uae','دراسة السوق الإماراتية','أمثلة من متاجر في دبي وأسئلة مهمّة قبل الشراء.')])
    q=v.q
    if p=='/ar/suppliers':
        locations={'':'كل البلدان',**{x:COUNTRIES.get(x,x) for x in v.countries}}
        families={'':'كل العائلات',**{f:{'Floral':'زهري','Woody':'خشبي','Musk':'مسكي','Oriental':'شرقي','Aquatic':'مائي','Citrus':'حمضي','Fruity':'فاكهي','Gourmand':'حلوي','Fresh':'منعش','Spicy':'متبّل'}.get(f,f) for f in v.families}}
        out+='<form class="filters">'+inp('name','اسم الشركة','search',q.get('name',''),False)+select('country','بلد المورّد',locations,q.get('country'))+select('family','العائلة العطرية',families,q.get('family'))+'<button>بحث</button>'+a(p,'مسح')+'</form>'
        out+=sub('عنوان المورّد لا يضمن توفّر التوصيل إلى بلدك.')
        cards=[card('/suppliers/'+k,s['name'],locations[s['country']], 'التواصل متوقّف مؤقتاً' if not accepts_quotes(s) else 'التفاصيل بالإنجليزية')
               for k,s in sorted(v.shops.items()) if (not q.get('country') or s['country']==q['country'])
               and (not q.get('family') or q['family'] in s['scents'])
               and q.get('name','').casefold() in (s['name']+' '+(s.get('aliases') or '')).casefold()]
        return out+(grid(cards) if cards else sub('لا توجد نتائج مطابقة. جرّب بلداً آخر أو امسح عوامل التصفية.'))
    scents={k:NAMES.get(k[6:],r['name']) for k,r in v.scents.items()}
    units={'':'الوزن والحجم','oz':'أونصة وزنية','fl oz':'أونصة سائلة'}
    states={'available':'متاح حسب المورّد','unavailable':'غير متاح','historical':'سعر تاريخي','stale':'يحتاج إلى تحديث'}
    sizes={'':'كل الأحجام','small':'حتى ٤','mid':'أكثر من ٤ وأقل من ١٦','16':'١٦ بالضبط','large':'أكثر من ١٦'}
    out+='<form class="filters">'+select('oil','الرائحة',{'':'كل الروائح',**scents},q.get('oil'))+select('unit','الوحدة',units,q.get('unit'))+select('size','حجم العبوة',sizes,q.get('size'))+select('state','حالة السعر',{'':'كل الحالات',**states},q.get('state'))+'<button>مقارنة</button>'+a(p,'مسح')+'</form>'
    out+=sub('الأسعار بالدولار الأمريكي قبل الشحن والضريبة. قارن العبوات من الوحدة نفسها. الأسعار التاريخية لا تضمن سعر اليوم.')
    rows=[]
    for r in v.prices:
        if any(q.get(k) and q[k]!=r[field] for k,field in (('oil','scent'),('unit','unit'),('state','status'))):continue
        n=r['quantity']
        if not {'small':n<=4,'mid':4<n<16,'16':n==16,'large':n>16,'':True}.get(q.get('size',''),False):continue
        date_ar='/'.join(reversed(r['checked'].split('-')))
        rows.append([a(r['scent'],scents[r['scent']]),a('/suppliers/'+r['supplier'],r['name']),
            f'{n:g} '+units[r['unit']],f"{r['price_cents']/100:.2f} دولار",states[r['status']],a(r['source_url'],date_ar)])
    return out+(table('الرائحة|المورّد|العبوة|السعر|الحالة|تاريخ المصدر',rows) if rows else sub('لا توجد عبوات مطابقة. غيّر الرائحة أو حجم العبوة.'))
