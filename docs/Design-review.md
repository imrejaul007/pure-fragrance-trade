# Pure Fragrance Trade · 30 December 2026

## Upgrade sequence

1. Start with the rendered directory at 8e2ae14. Move from a generic search and three identical cards to a price and supplier search, direct quote route, dedicated sourcing tools and visible evidence. Retain the existing URL contract.
2. Give the English and Arabic pages the same visual identity, including the standalone shop. Use warm paper, claret ink, copper detail and a botanical drop. Reduce rounded panels. Make the tables easy to scan and fix RTL arrow overlap.
3. Expose source-linked buyer answers and read-only data links. Preserve private and approval gates. Keep catalogue and historical records separate from current offers.
4. Test responsive layouts, image fallback, keyboard behaviour, quotes, calculations, release metadata and the independent shop. Repeat on an approved origin before release.

## What buyers see

The 65 raw supplier records resolve to 61 visible listings in 14 countries. All 499 pack observations were historical, most recently dated 14 November 2026. None established current stock. The homepage now identifies historical comparisons and oil pages pair the dated summary with a quote link. Always confirm the exact variant, unit, destination and date. Country counts describe listing addresses, not delivery coverage.

The old homepage placed three equal cards below a large image. The quote route sat in the footer. Arabic started with a bare list and an arrow overlapping RTL headings. The redesign uses one bilingual identity, a dedicated navigation action, illustrated quick links, separate weight and volume labels, explicit filter defaults and a smaller question index. Short answer lists expand automatically. The new comparison tables retain keyboard scrolling and pin the first column on larger screens.

## Five-site benchmark

One public entry page per competitor, reviewed in Chromium and in the retrieved HTML. The comparison includes the direct directory and four alternatives used for sourcing. These are page samples. Counts describe markup, not rankings or sitewide compliance. All five had a canonical and description. The counts below give H1 / H2 / JSON-LD scripts / linked anchors / images missing an alt attribute. The last count needs manual context and is not a count of confirmed accessibility failures.

| Entry and counts | Interface and SEO | AEO and GEO evidence | AXO and action for our portal |
|---|---|---|---|
| [FragranceOils](https://fragranceoils.com/) · 1 / 3 / 1 / 44 / 0 | Dark hero, product-type tabs, one search and direct scent links. Comparison intent in title. | Clear comparison promise, Organization markup. Popularity labels alone do not explain freshness. | Search form and category links. We expose dated examples and link the underlying method. |
| [CandleScience](https://www.candlescience.com/fragrance-oil/) · 1 / 7 / 2 / 213 / 5 | Utility header, quick order and fragrance finder. Candle and soap intent in title. Some tiles were still loading during capture. | A 30-day bestseller window gives a clear time frame. Store and breadcrumb data identify the source and hierarchy. | Two forms. A finder helps narrow intent. We separate unit, size and availability in the comparison form. |
| [The Flaming Candle](https://www.theflamingcandle.com/fragrance-oils/) · 1 / 12 / 4 / 345 / 9 | Split editorial image, visual categories, best sellers and top-rated links. | FAQPage, ItemList and product offers make answers and commercial entities explicit. | Five forms and labelled category paths. Our historical records must stay out of live offer markup. |
| [Nature’s Garden](https://www.naturesgardencandles.com/collections/fragrance-oils) · 1 / 25 / 4 / 571 / 53 | Promotion strip and circular image categories for use, family and colour. Broadest navigation sample. | Question and Answer objects alongside product and shipping information. Many headings compete for attention. | Five forms. Retain direct family navigation while keeping the first decision small. |
| [PerfumersWorld](https://www.perfumersworld.com/) · 2 / 7 / 2 / 257 / 74 | Full-screen brand image and two large routes. Language selection adds a second H1. | Organization, ContactPoint, SearchAction and OfferCatalog establish business and search context. | Three forms. Make direct language switching and quote access visible without an opening gate. |
| Pure Fragrance Trade · original local preview · 1 / 2 / 0 / 60 / 0 | One search and general introduction. Mobile menu omitted a direct quote action. | Existing methodology, dataset and pack pages were stronger than the homepage suggested. Preview intentionally omits structured data. | One search form. Now links to key tools, answers and quotes, with discoverable read-only feeds on eligible pages. |

## Search and answer quality

- **SEO.** Tested the server-rendered site in a local release fixture with a reserved domain. The sitemap had 128 URLs with unapproved guides and 143 with fixture guide approval. The crawl checks headings, unique descriptions, canonical links, structured data, internal destinations and fragments. Filtered and account URLs remain excluded. No Arabic subpaths appeared in the fixture sitemap. Keep translation review separate from launch and add reciprocal alternates only for approved equivalents.
- **AEO.** The homepage answers three recurring pack questions. The FAQ now emits JSON-LD from the same questions and answers displayed on the page, with stable anchors and supporting links. Filtered results do not emit that graph. Test queries include “16 fl oz”, “historical” and “delivery”.
- **GEO.** Generative search systems need evidence they can attribute. Keep observation dates, supplier names, unit basis, exclusions and original source references beside comparisons. Retain the CC BY attribution. Review stale variants before claiming availability. Never convert listed country into an inferred shipping promise.
- **AXO.** Here this means agent experience, with accessible controls tested separately. Four eligible routes link to JSON for questions, research, suppliers and scents. Existing APIs support read-only retrieval. For versioned lists, keep the returned result version when paging and restart if it changes. No automatic order or enquiry submission was introduced.

## Verification and release

113 unit tests passed. Chromium covered 320, 390, 768 and 1440 pixels, reduced viewport checks, keyboard access, script-free comparisons, English and Arabic routes, mobile navigation, slow image loading, dark theme and fallback. Shop checks exercised the private build and simulated public build, category selection and delivered-cost comparison. A simulated public build does not authorize publication.

Rollback and normal restore passed. Repeat the encrypted backup rehearsal on a host that permits the GPG agent socket. Confirm operator, domain, contacts and publication permissions before making the directory indexable. A production origin could not be verified. No production database, mail provider or payment setting was changed.

After release, compare search-to-detail visits, quote starts and confirmed receipts by language. Check canonical URLs against the live sitemap, run mobile field performance checks, and review which dated answers appear in search results. No authenticated analytics, live ranking, AI citation frequency or conversion data was available for this review.
