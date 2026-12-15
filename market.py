"""Read-only Arabic pilot. Catalogue evidence and seller names retain their source language."""
from portal import (a, action, card, grid, h, inp, select, sub, table, tag,
                    accepts_quotes, destination, e, ships_to, slug, urlencode)

UAE='/suppliers-in/united-arab-emirates'
OILS={
    'amber':'العنبر','banana':'الموز','bergamot':'البرغموت','brown-sugar':'السكر البني',
    'cashmere':'الكشمير','cherry':'الكرز','cinnamon':'القرفة','coconut':'جوز الهند',
    'coffee':'القهوة','cotton-candy':'غزل البنات','diva':'ديفا','gardenia':'الغاردينيا',
    'honey':'العسل','honeysuckle':'زهر العسل','jasmine':'الياسمين','lavender':'الخزامى',
    'leather':'الجلد','love-spell':'لوف سبيل','mahogany-teakwood':'الماهوجني وخشب الساج',
    'marshmallow':'المارشميلو','nag-champa':'ناغ تشامبا','palo-santo':'بالو سانتو',
    'patchouli':'الباتشولي','pink-sugar':'السكر الوردي','rose':'الورد','sandalwood':'الصندل',
    'strawberry':'الفراولة','vanilla':'الفانيليا','vanilla-bean':'قرون الفانيليا','white-tea':'الشاي الأبيض'
}
COUNTRIES=dict(zip(
    ['Australia','Brazil','Canada','France','Germany','India','Italy','Netherlands','New Zealand',
     'Poland','South Africa','Spain','United Kingdom','United States','United Arab Emirates'],
    ['أستراليا','البرازيل','كندا','فرنسا','ألمانيا','الهند','إيطاليا','هولندا','نيوزيلندا',
     'بولندا','جنوب أفريقيا','إسبانيا','المملكة المتحدة','الولايات المتحدة','الإمارات العربية المتحدة']))
FAMILIES=dict(zip(['Aquatic','Citrus','Floral','Fresh','Fruity','Gourmand','Musk','Oriental','Spicy','Woody'],
    ['مائية','حمضية','زهرية','منعشة','فاكهية','حلوة','مسكية','شرقية','توابل','خشبية']))
STATES={'available':'متاح حسب آخر رصد','historical':'سعر سابق','unavailable':'غير متاح','stale':'بحاجة لتحديث'}
LABELS={'/':'دليل زيوت العطور','/oils':'أسعار زيوت العطور','/suppliers':'دليل الموردين',
        '/suppliers-in':'الموردون حسب البلد','/scents':'العائلات العطرية',UAE:'موردو زيوت العطور في الإمارات'}


def routes(v):
    result=dict(LABELS)
    result.update({k:OILS.get(k.split('/')[-1],x['name']) for k,x in v.scents.items()})
    result.update({'/suppliers/'+k:x['name'] for k,x in v.shops.items()})
    result.update({'/scents/'+slug(f):FAMILIES.get(f,f) for f in v.families})
    result.update({'/suppliers-in/'+slug(c):'الموردون في '+COUNTRIES.get(c,c) for c in v.countries})
    return result


def language_link(v):
    path=v.path
    if v.ar:return path[3:] or '/'
    if path=='/' or path not in getattr(v,'translations',{}):return '/ar'
    return '/ar'+path


def country_summary(v):
    based=[s for s in v.shops.values() if destination(s['country'])==destination('UAE')]
    named=[s for s in v.shops.values() if ships_to(s,'UAE')]
    return based,named


def uae(v):
    based,named=country_summary(v)
    out=tag('Research pilot')+sub(f'{len(based)} UAE-based listings. {len(named)} listings name the UAE as a destination. General worldwide statements are excluded.')
    out+=sub('Confirm the dispatch point, exact oil, sample quantity, lead time and delivered AED quotation. Prices in the comparison tables are in USD.')
    if named:
        out+=h('Listings that name the UAE for delivery')+grid(card('/suppliers/'+r['slug'],r['name'],r['country']) for r in named)
    return out+a('/suppliers/claim','Submit a UAE supplier')+' · '+a('/suppliers-in/india','India directory')


def render(v):
    path=v.path[3:] or '/'
    if path not in v.translations:return None
    v.title=v.translations[path]
    v.desc='دليل تجريبي لمقارنة أسعار العبوات والتعرف إلى موردي زيوت العطور. '+v.title
    out=tag('نسخة تجريبية')+sub('الأسعار بالدولار الأمريكي قبل الشحن والضرائب. تأكد من السعر والتوفر مع المورد قبل الطلب.')
    if path=='/':
        return out+h('ما الذي تبحث عنه؟')+grid(card('/ar'+k,LABELS[k]) for k in ('/oils','/suppliers','/scents','/suppliers-in',UAE))
    if path in ('/scents','/suppliers-in'):
        return out+grid(card('/ar'+k,t) for k,t in v.translations.items() if k.startswith(path+'/'))
    if path=='/oils' or path.startswith('/scents/'):
        term=v.q.get('q','').casefold()
        out+='<form class="filters">'+inp('q','اسم الرائحة بالعربية أو الإنجليزية','search',term,False)+'<button>بحث</button></form>'
        keys=[k for k,x in v.scents.items() if (path=='/oils' or path=='/scents/'+slug(x['family']))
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
    if path==UAE:
        based,named=country_summary(v)
        out+=sub(f'عدد الموردين المسجلين في الإمارات {len(based)}. عدد الموردين الذين يذكرون الشحن إلى الإمارات بالاسم {len(named)}. عبارة الشحن العالمي وحدها لا تؤكد التوصيل.')
        if named:out+=h('الشحن إلى الإمارات')+grid(card('/ar/suppliers/'+s['slug'],s['name']) for s in named)
        if not based:return out+a('/ar/suppliers-in/india','الموردون في الهند')
    country=next((c for c in v.countries if path=='/suppliers-in/'+slug(c)),v.q.get('country',''))
    if path=='/suppliers':
        out+='<form class="filters">'+select('country','بلد المورد',{'':'جميع البلدان',**{c:COUNTRIES.get(c,c) for c in v.countries}},country)+'<button>عرض</button></form>'
    shops=[s for s in v.shops.values() if not country or country==s['country']]
    return out+sub('عدد الموردين المسجلين '+str(len(shops)))+(grid(card('/ar/suppliers/'+s['slug'],s['name'],
        COUNTRIES.get(s['country'],s['country'])) for s in shops) if shops else sub('لم يتم العثور على موردين.'))
