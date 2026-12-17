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
