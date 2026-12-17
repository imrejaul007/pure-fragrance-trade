"""Page releases require a dated decision by a second reviewer."""
from trade import today,date,url,check,revision

QUESTIONS={
    '/oils/banana':('Which banana profile should I sample?',
        'Ask for green peel and ripe fruit versions. Compare each on the same schedule and record the exact product code before requesting a repeat pack.'),
    '/oils/brown-sugar':('How can I tell brown sugar from caramel?',
        'Request two samples with molasses and buttery notes described separately. Compare the same pack weight and ask for the cost of a repeat batch.'),
    '/oils/cashmere':('What does cashmere mean in a fragrance listing?',
        'It can describe a soft musk or a warmer woody impression. Ask which direction the blend takes and whether a second sample comes from the same formulation.'),
    '/oils/diva':('Do similarly named Diva oils have the same composition?',
        'A shared reference name cannot identify the formula. Compare the supplier code, revision and sample against your approved reference before switching.'),
    '/oils/marshmallow':('Which marshmallow sample suits my brief?',
        'Specify powdery sweetness or a toasted finish. Ask whether the quoted variant is the same one sampled and request observations on colour in your intended base.'),
    '/oils/palo-santo':('Is this a botanical distillate or a composed fragrance?',
        'The listing name alone cannot answer that. Request the product identity and, for a botanical claim, the species, extraction method, origin and lot record.'),
    '/oils/vanilla-bean':('How should I compare vanilla bean with vanilla?',
        'Request both supplier codes. Compare dark pod and custard impressions on separate samples and check colour-change observations before comparing cost.'),
    '/oils/white-tea':('How should I specify a white tea fragrance?',
        'Describe whether you want a leafy tea note, a citrus opening or a soft musk finish. Get separate sample codes for each option and confirm the reorder pack.')
}
POLICIES={'/about','/terms','/privacy','/cookies','/accessibility','/editorial-policy','/methodology','/verification','/disclosures'}
TARGETS=set(QUESTIONS)|POLICIES

def active(record):
    return record and record.get('due','')>=str(today()) and record.get('decision')=='release'

def propose(v,f):
    path=f.get('item','')
    check(path in TARGETS and f.get('decision') in ('release','hold'))
    text=f.get('text','').strip()
    check(12<=len(text)<=8000,'Add the complete decision or policy text.')
    due=date.fromisoformat(f.get('due',''))
    check(due>today(),'Set a future review date.')
    payload=dict(text=text,decision=f['decision'],evidence=url(f.get('evidence','')),
                 due=due.isoformat(),recorded=str(today()))
    return revision(v.db,v.uid,'release',path,payload)

def controls(v):
    from portal import select,area,inp,table,a,e,h,sub
    rows=[]
    for path in sorted(TARGETS):
        doc=v.changes.get(('release',path),{})
        label='Released' if active(doc) else 'Held' if path not in v.published else 'Base copy'
        rows.append([a(path,v.titles[path]),label,e(doc.get('due','—')),a(doc['evidence'],'Evidence') if doc else '—'])
    audit=[]
    for path,(question,_) in sorted(QUESTIONS.items()):
        packs=[r for r in v.prices if r['scent']==path]
        audit.append([a(path,v.titles[path]),e(question),len({r['supplier'] for r in packs}),
                      len(packs),sum(bool(r['sku']) for r in packs),sum(r['current'] for r in packs),
                      e(max((r['checked'] for r in packs),default='—'))])
    return (h('Oil evidence')+sub('Check the buying question and the underlying pack records before release. A dated observation alone cannot establish current availability.')+
            table('Page|Buying question|Suppliers|Packs|With SKU|Current|Latest observation',audit)+
            h('Page decisions'))+table('Page|Decision|Review by|Record',rows)+sub(
        'A second reviewer must publish each decision. A release note appears on the oil page. A policy release replaces the base copy. A hold or expired decision removes search eligibility.')+v.form(
        'release-proposal',select('item','Page',{p:v.titles[p] for p in sorted(TARGETS)})+
        select('decision','Decision',['hold','release'])+area('text','Review note or full replacement policy')+
        inp('evidence','Public source','url')+inp('due','Next review','date'),'Submit for independent review')
