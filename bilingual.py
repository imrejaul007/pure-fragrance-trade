"""Arabic buyer forms. Submit stable field values to the shared quote workflow."""
from portal import a, agree, area, e, h, inp, select, sub, table
from trade import accepts_quotes, json, configured

QUOTE = '/ar/request-quote'
FIELDS = {'email':'البريد الإلكتروني','subject':'الزيت أو الرائحة المطلوبة',
          'application':'الاستخدام المقصود','quantity':'الكمية','unit':'الوحدة',
          'destination':'بلد التسليم','preference':'طريقة التواصل','body':'التفاصيل'}
UNITS = {'kg':'كيلوغرام','g':'غرام','ml':'ملليلتر','L':'لتر',
         'oz':'أونصة وزنية','fl oz':'أونصة سائلة','units':'قطعة'}
CONTACT = {'Email':'البريد الإلكتروني','Account thread':'المحادثة في حسابي'}
DESK = 'فريق مطابقة الطلبات مع المورّدين'
NOTICE = a('/privacy','سياسة الخصوصية بالإنجليزية')


def form(v, values=None):
    values = v.q if values is None else values
    selected = values.get('shop','')
    recipients = {'':DESK,**{key:s['name'] for key,s in v.shops.items() if accepts_quotes(s)}}
    if selected not in recipients:
        return sub('طلبات التواصل مع هذا المورّد متوقفة حالياً.')+a(QUOTE,'البحث عن مورّد آخر')
    prefs = json.loads(v.user['preferences']) if v.uid else {}
    subject = v.translations.get(values.get('item'),'')
    controls = inp('email',FIELDS['email'],'email',values.get('email',v.user['email'] if v.uid else ''),attrs='dir="ltr"')
    controls += select('shop','الجهة المستلمة',recipients,selected)
    controls += inp('subject',FIELDS['subject'],v=values.get('subject',subject))
    controls += inp('application',FIELDS['application'],v=values.get('application',''))
    controls += inp('quantity',FIELDS['quantity'],'number',values.get('quantity',''),attrs='step="any" min=".001"')
    controls += select('unit',FIELDS['unit'],UNITS,values.get('unit',prefs.get('unit')))
    controls += inp('destination',FIELDS['destination'],v=values.get('destination',prefs.get('destination','')))
    controls += select('preference',FIELDS['preference'],CONTACT if v.uid else {'Email':CONTACT['Email']},values.get('preference'))
    controls += area('body',FIELDS['body'],values.get('body',''),False)
    controls += agree('أوافق على حفظ الطلب ومراجعته ومشاركة بيانات التواصل والتفاصيل مع المورّد الذي اخترته.')
    return sub('راجع الكمية والوحدة وبلد التسليم قبل الإرسال. لا يضمن تسجيل الطلب وصوله إلى المورّد.') + v.form(
        'preview-quote',controls,'مراجعة الطلب',kind='quote') + NOTICE


def preview(v, key, fields):
    recipient = v.shops[key]['name'] if key else DESK
    rows = [[label,e((UNITS if k=='unit' else CONTACT if k=='preference' else {}).get(fields[k],fields[k]))]
            for k,label in FIELDS.items()]
    v.title='مراجعة الطلب'
    return (h('الجهة المستلمة')+sub(recipient)+table('البند|طلبك',rows)+
            v.form('ticket',agree('أوافق على إرسال هذا الطلب إلى الجهة المحددة.'),'إرسال الطلب',kind='quote',shop=key,**fields)+
            v.form('edit-quote','','تعديل الطلب','inline',shop=key,**fields)+NOTICE)


def receipt(v, ref, state, queued):
    v.title='تم تسجيل الطلب'
    message = 'أُحيل الطلب إلى حساب المورّد.' if state=='routed' else 'بانتظار مراجعة فريق الدليل.'
    if configured() and queued:
        message+=' أُضيف الإيصال إلى قائمة الرسائل الصادرة.'
    return h('رقم الطلب')+'<p><bdi dir="ltr">'+e(ref)+'</bdi></p>'+sub(message+' احتفظ بالرقم للمتابعة.')+a('/ar/suppliers','العودة إلى دليل المورّدين')
