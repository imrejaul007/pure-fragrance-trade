"""Inline public form errors. Only the form's own controls may be repopulated."""
from portal import e
from trade import email,url

ROUTES={'/contact':'contact','/report-correction':'correction','/listing-dispute':'dispute','/suppliers/claim':'claim'}
AR={
    'shop':'هذا المورّد غير متاح. اختر جهة أخرى وراجع الطلب.',
    'email':'أدخل بريداً إلكترونياً صحيحاً.',
    'subject':'أدخل اسم الزيت أو وصفاً لا يتجاوز ٢٤٠ حرفاً.',
    'application':'أدخل الاستخدام المقصود في ٢٤٠ حرفاً أو أقل.',
    'destination':'أدخل بلد التسليم في ٢٤٠ حرفاً أو أقل.',
    'quantity':'أدخل كمية لا تقل عن ٠٫٠٠١ باستخدام الأرقام من 0 إلى 9 والنقطة العشرية.',
    'unit':'اختر وحدة من القائمة.',
    'preference':'اختر وسيلة تواصل متاحة.',
    'body':'اختصر التفاصيل إلى ١٢٠٠٠ حرف أو أقل.',
    'consent':'راجع الطلب ووافق على مشاركة التفاصيل قبل المتابعة.'
}

def problem(v,f):
    if f['kind']=='dispute' and f.get('shop') not in v.shops:
        return 'shop','Choose a listed business.'
    if f['kind']=='claim' and f.get('shop') and f['shop'] not in v.shops:
        return 'shop','Choose a current listing or New business.'
    if f['kind']!='dispute':
        try:email(f.get('email',''))
        except ValueError:return 'email','Enter a valid email address for your receipt.'
    if not 0<len(f.get('subject',''))<=240:
        return 'subject','Enter a subject or business name of up to 240 characters.'
    if not 0<len(f.get('body',''))<=12000:
        return 'body','Describe your request in 1 to 12,000 characters.'
    if f['kind'] in ('claim','dispute'):
        try:
            if len(url(f.get('proof','')))>240:raise ValueError
        except ValueError:return 'proof','Use a public HTTPS evidence URL of up to 240 characters.'
    if f.get('consent')!='yes':return 'consent','Review the consent statement and tick the box to continue.'

def render(v,markup,key,message):
    v.code=422
    # Restrict the target to known controls, including when the error is server-generated.
    if key not in (*AR,'proof'):raise ValueError('Unknown form control')
    marker='name="'+key+'"'
    markup=markup.replace(marker,marker+' id="invalid-field" aria-invalid="true" aria-describedby="form-error" autofocus',1)
    return '<div role="alert"><a id="form-error" href="#invalid-field">'+e(AR[key] if v.ar else message)+'</a></div>'+markup
