"""Preserve seller wording. Convert only explicit single quantities within one dimension."""
from decimal import Decimal
import re

UNITS={'kg':('mass','g',1000),'g':('mass','g',1),'ml':('volume','ml',1),
       'l':('volume','ml',1000),'litre':('volume','ml',1000),'liter':('volume','ml',1000)}
LABELS={
    'unknown':('No quantity on file. Ask for the smallest sample and repeat pack.',
               'لم تُذكر الكمية. اطلب حجم العينة وأصغر عبوة لإعادة الطلب.'),
    'value_only':('This statement covers basket value. Ask about the minimum per scent.',
                  'المعلومة تخص قيمة الطلب. اسأل عن الحد الأدنى لكل رائحة.'),
    'supplier_terms':('Keep the seller’s wording. Confirm the unit and which quantity applies to a repeat order.',
                      'تأكد من الوحدة والكمية المطلوبة عند إعادة الطلب مع المورّد.'),
    'mass':('Listed by weight. Request the price per gram for the same product code.',
            'الكمية بالوزن. اطلب سعر الغرام لرمز المنتج نفسه.'),
    'volume':('Listed by volume. Request the price per millilitre for the same product code.',
              'الكمية بالحجم. اطلب سعر الملليلتر لرمز المنتج نفسه.')
}

def minimum(raw):
    text=(raw or '').strip().casefold()
    kind='supplier_terms' if text else 'unknown'
    quantity=unit=None
    if text=='no minimum order value':kind='value_only'
    match=re.fullmatch(r'([0-9]{1,12}(?:[.][0-9]{1,9})?)\s*(ml|l|litre|liter|kg|g)',text)
    if match and Decimal(match[1])>0:
        kind,unit,multiplier=UNITS[match[2]]
        quantity=format((Decimal(match[1])*multiplier).normalize(),'f')
    return dict(minimum_type=kind,minimum_quantity=quantity,minimum_unit=unit)

def matches(shop,term):
    explicit=minimum(term)
    if explicit['minimum_quantity'] is not None:
        return explicit==minimum(shop.get('min_order_qty'))
    return term.casefold() in (shop.get('min_order_qty') or '').casefold()

def brief(shop,ar=False):
    kind=shop['minimum_type']
    parts=[LABELS[kind][int(ar)]]
    if not shop.get('dispatch'):
        parts.append('لم يتأكد موقع الإرسال.' if ar else 'Dispatch site unconfirmed.')
    if not shop.get('samples') and 'sample' not in (shop.get('min_order_qty') or '').casefold():
        parts.append('اسأل عن تكلفة العينة وتوفرها.' if ar else 'Ask about sample availability and cost.')
    if not shop.get('applications'):
        parts.append('اطلب وثائق الاستخدام المقصود.' if ar else 'Request evidence for your intended application.')
    return ' '.join(parts)


def sourcing_summary(shop,offers,ar=False):
    """Distinguish a lead for sampling from a priced pack or suspended listing."""
    from trade import accepts_quotes
    from destinations import COUNTRIES,destination
    name=shop['name']
    if not accepts_quotes(shop):
        return (f'طلبات التواصل مع {name} متوقفة. راجع إشعار المورّد واختر بديلاً قبل طلب عيّنة.' if ar else
                f'Enquiries to {name} are paused. Read the supplier notice and shortlist another source before requesting samples.')
    parts=[]
    def add(en,arabic):parts.append(arabic if ar else en)
    current=sum(bool(r['current']) for r in offers)
    if current:
        add(f"{name} has {current} available pack listing{'s' if current!=1 else ''}. Match the sample code and unit to the repeat order.",
            f'عدد العبوات المدرجة كمتاحة لدى {name} هو {current}. طابق رمز العيّنة ووحدتها مع طلب التوريد.')
    elif offers:
        add(f'No pack is listed as available for {name}. Obtain a dated offer before budgeting.',
            f'لا يوجد عرض متاح حالياً ضمن سجلات العبوات لدى {name} وعددها {len(offers)}. اطلب سعراً مؤرّخاً قبل تقدير التكلفة.')
    else:
        add(f'Use {name} for a sample enquiry. No pack price is on file for comparison.',
            f'يمكنك الاستفسار عن عيّنة من {name}. لا يوجد سعر مسجّل للعبوة يمكن مقارنته.')
    amount=shop.get('min_order_qty')
    if amount:
        add(f'The listing says “{amount}”. Ask for separate sample and repeat-order terms.',
            f'الشرط المدرج هو «{amount}». اطلب شروطاً منفصلة للعيّنات والطلبات المتكررة.')
    locations={destination(x):x for x in shop.get('ships_to',[]) if destination(x)!='worldwide'}
    if locations:
        first=next(iter(locations))
        place=next((x for x in COUNTRIES if x.casefold()==first),locations[first])
        add(f'For delivery to {place}, confirm freight and the dispatch point before comparing totals.',
            f'للشحن إلى {COUNTRIES.get(place,place)}، تحقّق من التكلفة ومكان الإرسال قبل مقارنة الإجمالي.')
    elif shop.get('ships_to'):
        add('The worldwide claim gives no country list. Check your postcode and carrier.',
            'لا يحدّد وصف الشحن العالمي البلدان. تأكّد من الرمز البريدي وشركة النقل.')
    else:
        add('No shipping destination is listed. Ask whether the seller serves your market.',
            'لم تُذكر وجهات للشحن. اسأل عن إمكانية التوصيل إلى بلدك.')
    if shop.get('certifications'):
        add('Treat listed claims as leads. Request the dated document for the exact code and intended use.',
            'اطلب الوثيقة المؤرخة الخاصة برمز المنتج والاستخدام المطلوب للتحقق من المعلومات المدرجة.')
    return ' '.join(parts)
