"""Citations for specific sourcing questions. Each has a scope and a decision to make."""
REFERENCES={
    'ifra':('IFRA','Standards and certificates for fragrance mixtures',
            'https://ifrafragrance.org/initiatives-positions/safe-use-fragrance-science/ifra-standards'),
    'mass':('NIST','Handbook 133, Appendix E, measurement tables',
            'https://www.nist.gov/system/files/documents/2025/12/23/2026_NIST_HB133_AppendixE-20251222.pdf?v=8#page=19'),
    'cosmetics':('US FDA','Fragrances in cosmetics',
            'https://www.fda.gov/cosmetics/cosmetic-ingredients/fragrances-cosmetics'),
    'trade':('International Trade Administration','Pro forma invoice',
            'https://www.trade.gov/pro-forma-invoice'),
    'candle':('CandleScience','Container candle burn testing',
            'https://www.candlescience.com/learning/how-to-conduct-a-burn-test/'),
    'reeds':('CandleScience','Reed diffuser components',
            'https://www.candlescience.com/reed-diffusers-101-everything-you-need-to-get-started-with-heatless-home-fragrance/'),
    'soap':('Bramble Berry','Fragrance behaviour in soap',
            'https://www.brambleberry.com/how-to/how-to-work-with-misbehaving-fragrances.html'),
    'bath':('Bramble Berry','Moisture and packaging in bath bombs',
            'https://www.brambleberry.com/ingredient-information/bath-bomb-qa.html'),
    'plant':('US FDA','Essential oils and aromatherapy claims',
            'https://www.fda.gov/cosmetics/cosmetic-products/aromatherapy'),
    'melts':('Scentify','Cold and heated scent evaluation',
            'https://www.scentify.co.uk/pages/how-to-test-wax-melt-scent-throw'),
}

BRIEFS={
    'what-is-ifra':('ifra',
        'Who should provide the certificate?',
        'Ask the business that formulated the fragrance mixture for the certificate. Match its product identifier to the sample before reading any usage category.',
        'The IFRA guidance explains who prepares the document. It cannot identify the contents of an unlabelled sample.'),
    'ifra-compliant-fragrance-oils':('ifra',
        'Will a certificate for another product category work?',
        'Ask the supplier to identify the row for your finished product and explain any gap. Leave the batch decision open while the applicable category is unclear.',
        'The guidance describes conformity for specific uses. A certificate alone cannot establish finished product safety.'),
    'fragrance-oil-per-pound-of-soap':('mass soap',
        'How should I compare a quote in grams with a batch sheet in pounds?',
        'Convert the specified reference mass to grams before calculating a share. Keep the original mass and the conversion in separate columns so another buyer can reproduce the result.',
        'NIST supplies the conversion. The supplier article covers soap behaviour. Neither determines the allowable amount for your formula.'),
    'bulk-fragrance-oils':('trade mass',
        'How much of the bulk pack must I use to break even?',
        'Divide the delivered drum cost by the delivered price per unit of the smaller pack. A $300 drum against $2 per ounce breaks even at 150 usable ounces before storage losses. Compare that amount with expected consumption.',
        'The invoice checklist identifies terms and amounts to obtain. The break-even example uses hypothetical costs.'),
    'cosmetic-grade-fragrance-oils':('cosmetics ifra',
        'Can the label resolve a question about a particular component?',
        'Ask for the product-specific declaration and revision. A general fragrance entry on a US cosmetic label can cover a mixture, so the label may leave your component question unresolved.',
        'The FDA material describes the US context. Confirm any destination-specific requirements separately.'),
    'where-to-buy-fragrance-oils-wholesale':('trade',
        'What should appear on the first written quote?',
        'Request the product codes, pack count, currency, line totals, named delivery point and offer expiry. Ask the seller to quote samples separately so the repeat order can be compared on its own.',
        'The pro forma checklist identifies commercial fields. It provides no assurance of a particular seller’s stock or lead time.'),
    'how-to-make-fragrance-oil-for-soap':('soap ifra',
        'How do I separate an oil change from a base change?',
        'Ask for a test record that holds the base and process constant. If the maker changed the base and fragrance together, request a controlled comparison before attributing a difference to the oil.',
        'The merchant describes examples of fragrance behaviour in soap. Each supplier blend still needs its own evidence.'),
    'best-fragrance-oils-for-reed-diffusers':('reeds',
        'What if the supplier used different reeds?',
        'Ask the supplier to record reed material, count and exposed length with the carrier and bottle. A change in the delivery system makes a scent comparison harder to interpret.',
        'The guide identifies the parts of a diffuser. It does not verify evaporation rate or duration for a listed oil.'),
    'best-fragrance-oils-for-bath-bombs':('bath ifra',
        'What if the wrapped sample changes before use?',
        'Request a comparison with the same packaging and recorded storage conditions. Ask whether the unscented control changed too before rejecting the fragrance.',
        'The merchant discusses moisture sensitivity and storage. A packaging observation cannot establish suitability for bathing.'),
    'best-fragrance-oils-for-wax-melts':('melts',
        'Should I rank an unopened sample above a warmed one?',
        'Score the cold impression and the warmed result separately. Give each candidate the same observation windows and ask the tester to record the warmer and room.',
        'This is a merchant approach to sensory comparison. Its results cannot predict performance in a different room or warmer.'),
    'best-fragrance-oils-for-soap-making':('soap',
        'How can I shortlist a fragrance for a pale bar?',
        'Ask for dated photographs alongside an unscented control. Compare the same stage of cure and base colour, then flag any change that would affect your design.',
        'The supplier article describes possible changes in soap. Obtain observations for the exact blend and process.'),
    'best-fragrance-oils-for-candles':('candle',
        'Can I reuse the burn report after changing the jar?',
        'Record the vessel, wick, wax and fragrance identifiers on each report. Ask for a new evaluation of the changed combination before placing a production order.',
        'The merchant explains burn testing. The directory has no test result for your candle.'),
    'how-to-choose-fragrance-oil-supplier':('trade ifra',
        'How should I score a low quote with missing evidence?',
        'Mark required documentation as pending. Compare freight and payment terms only after each candidate has identified the matching product and the evidence for your application.',
        'The sources address commercial records and fragrance documentation separately. Neither certifies a directory listing.'),
    'fragrance-oil-usage-rates':('ifra mass',
        'Can I copy a percentage from one worksheet into another?',
        'First name the denominator. For example, 40 g added to 500 g of base is 8% of the base and about 7.41% of the 540 g total. Label both figures on the sheet.',
        'The arithmetic demonstrates a change of basis. The directory ranges are separate reference data and do not authorize a use.'),
    'fragrance-oils-vs-essential-oils':('plant cosmetics',
        'Does a botanical name settle what I am buying?',
        'Ask for the botanical identity, extraction description and lot record when purchasing an extract. For an accord, request its blend code and revision. Compare the quoted materials against that written brief.',
        'FDA guidance discusses claims and intended use in the US. These sources do not authenticate a botanical origin.')
}

def evidence(path):
    keys,question,answer,scope=BRIEFS[path.removeprefix('/guides/')]
    records=[]
    for key in keys.split():
        publisher,title,url=REFERENCES[key]
        records.append(dict(publisher=publisher,title=title,url=url))
    return dict(question=question,answer=answer,scope=scope,sources=records,source_check='2026-12-17')


def article(view,guide,example,question,answer,links,label):
    from portal import a,e,h,sub,tag
    note=evidence(view.path)
    nav=[('decision','Buying decision'),('example','Worked example'),('questions','Questions'),('sources','Sources')]
    body=''.join('<'+t+'>'+e(text)+'</'+t+'>' for t,text in guide['body']
                 if text!='Before ordering' or view.path!='/guides/fragrance-oil-usage-rates')
    sources=''.join('<li>'+a(r['url'],r['publisher']+' · '+r['title'])+'</li>' for r in note['sources'])
    return ('<article>'+tag(label)+sub(guide['summary'])+
            '<div role="navigation" aria-label="In this guide" class="tabs">'+
            ''.join(a('#'+key,title) for key,title in nav)+'</div>'+
            '<section id="decision">'+body+'</section>'+links+
            '<section id="example">'+h('Worked example')+sub(example)+'</section>'+
            '<section id="questions">'+h('Buying questions')+'<h3>'+e(question)+'</h3>'+sub(answer)+
            '<h3>'+e(note['question'])+'</h3>'+sub(note['answer'])+a('/faq','More buying questions')+'</section>'+
            '<section id="sources">'+h('Check the evidence')+sub('Sources checked on '+note['source_check'])+
            '<ul>'+sources+'</ul>'+sub(note['scope'])+sub('Confirm current specifications with the manufacturer. No finished-use approval is implied.')+
            ' · '.join(a(k,t) for k,t in [('/data','Reference data'),('/methodology','Price methodology'),
                ('/editorial-policy','How we review corrections'),('/suppliers','Find a supplier'),
                ('/fragrance-oil-calculator','Batch calculator')])+'</section></article>'+
            view.save(view.path)+view.newsletter('updates',view.path))
