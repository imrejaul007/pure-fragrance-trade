"""Explicit country aliases shared by buyer filters and quote routing."""
COUNTRIES={'India':'الهند','Germany':'ألمانيا','United Kingdom':'المملكة المتحدة','France':'فرنسا','Australia':'أستراليا',
           'United States':'الولايات المتحدة','New Zealand':'نيوزيلندا','South Africa':'جنوب أفريقيا','Brazil':'البرازيل',
           'Italy':'إيطاليا','Spain':'إسبانيا','Netherlands':'هولندا','Poland':'بولندا','Canada':'كندا','United Arab Emirates':'الإمارات العربية المتحدة'}
COUNTRIES.update({'Belgium':'بلجيكا','Portugal':'البرتغال','European Union':'الاتحاد الأوروبي'})
ALIASES={arabic:english.casefold() for english,arabic in COUNTRIES.items()}
ALIASES.update({'uae':'united arab emirates','usa':'united states','us':'united states',
                'uk':'united kingdom','eu':'european union','الإمارات':'united arab emirates',
                'الامارات':'united arab emirates','بريطانيا':'united kingdom',
                'الولايات المتحدة الأمريكية':'united states'})

def destination(value):
    key=' '.join(value.casefold().split())
    return ALIASES.get(key,key)
