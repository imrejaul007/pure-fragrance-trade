# Oil page review · 17 December 2026

The [original inventory](data/pages.json) flagged two pages with a shared title, 70 long titles and six long descriptions. The [rendered metadata test](tests/test_discovery.py) revisits all 164 original paths. It checks distinct titles and descriptions, including pages withheld from search. The 60 and 160 character limits are editorial targets. Search systems choose their own snippets.

## Eight individual decisions

**Keep all eight out of search pending evidence.** Each has a distinct buying question. The [imported observations](data/prices.json) for these pages cover 70 packs. The latest date on each is 14 November 2026. None establishes a current offer or equivalence between merchants.

| Page | Packs | Sellers | Specific evidence to request before release |
|---|---:|---:|---|
| [Banana](editorial_review.py) | 6 | 1 | Obtain the variant code and a seller description distinguishing green peel from ripe fruit. Describe this as a single seller reference. |
| Brown sugar | 11 | 2 | Separate molasses and caramel styles. Verify the actual pack weight and repeat price for each code. |
| Cashmere | 5 | 1 | Get the merchant’s musk or woody profile and formulation revision. Retain a single seller label. |
| Diva | 9 | 2 | Confirm each seller’s product identity. Avoid a composition or equivalence claim based on a shared reference name. |
| Marshmallow | 11 | 2 | Identify toasted and powdery variants. Request colour observations for the intended base before making performance claims. |
| Palo santo | 6 | 1 | Distinguish a composed oil from a botanical distillate. Require species, extraction method, origin and lot documentation for a botanical claim. |
| Vanilla bean | 11 | 2 | Compare the vanilla and vanilla bean codes separately and obtain test evidence for any discolouration claim. |
| White tea | 11 | 2 | Obtain sample and repeat pack codes for the leafy, citrus or musk direction being quoted. |

## Recheck and release

Open `/admin/visibility` to compare the live record counts, supplier coverage, SKU coverage, active offers and latest dates. Open each oil to inspect the linked sources. Record the specific claim supported by the evidence, a public source and the next review date. A second reviewer must publish the decision. Release of a reference article does not confer current status on its prices.

A released page displays the note, review source and deadline. The source is included in the page's structured citations. A hold, withdrawal or expired decision removes eligibility. The old environment list cannot bypass the review. [Workflow tests](tests/test_completion.py) exercise release, expiry and reversal using fictional evidence.
