"""Arithmetic review of concentrate concepts. No production formula approvals."""
import re

QUESTIONS={
 'floral-soap-fragrance':'Does the rose remain distinct from the geranium in the proposed soap base? Ask for matched age and an unscented comparison.',
 'summer-aquatic-fragrance':'Choose either melon or cucumber for each version. Request separate records for the bottle impression and the proposed room spray.',
 'gourmand-bakery-candle':'Which spice accord is intended? Record its code and request separate wax colour observations for the caramel and vanilla versions.',
 'woody-masculine-cologne':'The study name refers to cologne while the related concept is a wax melt. Request evaluation in wax before comparing the two briefs.',
 'oriental-spice-perfume-oil':'Ask whether cinnamon and clove are names of accords or individual materials. The labels do not identify a grade or a finished perfume oil.',
 'amber-sandalwood-perfume':'The related concept uses reeds. Ask for carrier compatibility and dated diffuser observations separately from the perfume brief.',
 'vanilla-musk-body-lotion':'Tonka and sweet almond are alternatives. Give each proposal a distinct code and request a colour comparison in the intended lotion base.',
 'citrus-cologne':'Request the supplier identity and extraction or composition description of each citrus entry. A fruit name does not identify a material.',
 'clean-cotton-candle':'Ask how cotton and fresh linen differ in the supplier catalogue. Record the wick, vessel and wax associated with any candle test report.',
 'rose-oud-perfume':'Confirm whether the oud entry denotes an accord or a traceable distillate. Ask which rose and oud references the roll-on concept assumes.'
}


def review(path,parts):
    shares=[]
    for part in parts:
        match=re.fullmatch(r'(.+) ([1-9][0-9]?)%',part)
        if not match:raise ValueError('Check concentrate component in '+path)
        shares.append(int(match[2]))
    if sum(shares)!=100:raise ValueError('Concentrate shares must total 100%')
    return dict(basis='concentrate mass',total_percent=sum(shares),shares=shares,
                question=QUESTIONS[path.removeprefix('/recipes/')],
                finished_use_approved=False,test_results=None)
