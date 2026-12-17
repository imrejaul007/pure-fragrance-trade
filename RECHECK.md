# Pure Fragrance Trade · Follow-up on the 32 open items

17 December 2026 · [Full register](ACCEPTANCE.md) · [Launch instructions](README.md)

## Phases 0–2 · Identity, deployment and interface

| IDs | Evidence and remaining requirement |
|---|---|
| 01, 03, 04 | The [source register](PROVENANCE.md) identifies the mark, studio illustration and data sources. The operator still needs to supply a public origin, legal identity, support contact, initial market, ownership disclosures and permission decisions. Do not label a seller independent without confirmation. |
| 05, 08, 10 | The installer checks a previous two-store release before stopping it. Verify the installed revision, isolated service, database permissions, current timers, recent local backup and off-host restoration on the VPS. A runner with a temporary key only tests the archive mechanics. Record who handles rollback and incidents. |
| 12, 15 | [Browser checks](tests/browser_smoke.py) exercise widths of 320, 390, 768 and 1440 CSS pixels, a long supplier name, local asset dimensions, disabled external HTTPS requests and an unavailable hero image. The fallback preserves the allocated height. The responsive layout uses one local WebP. No additional resized image files were made. Real device review and rights approval remain separate. |

## Phases 3–4 · Directory and commercial observations

**19 and 20.** The [link register](data/source-checks.json) covers 61 listings. The check records retrieval method separately from the original profile date. Gran Velada now points to its [candle fragrance category](https://granvelada.com/es/materiales-para-hacer-velas/hacer-velas-aromaticas/esencias-para-hacer-velas-aromaticas/). For Il Tempio Creativo, SA Candle Supply, Sisano and The Soap Kitchen the follow-up relied on indexed search extracts. A retrieved page may be cached. No verification date was invented for the 19 undated profiles. A named human reviewer must still confirm dispatch, sampling, application and commercial claims.

**25 and 30.** The [second pass](data/pack-checks.json) compares the 92 candidate product headings with the earlier research records. It found 91 consistent headings and one discontinued version. It also recorded 21 explicit SKU strings. These are leads for review. A heading does not prove the exact historical variant. The staff export at `/admin/pack-review.csv` retains the two observations independently.

| Outcome | Historical packs | Treatment |
|---|---:|---|
| Same displayed amount | 303 | Verify variant, stock, currency and distribution rights |
| Different amount | 29 | Request a dated replacement quotation |
| Multiple or promotional amounts | 28 | Check quantity breaks and validity |
| Unconfirmed pack | 134 | Verify the size and measurement basis directly |
| Discontinued version | 5 | Keep the old version separate from its successor |
| Total | 499 | No automatic publication |

Only an explicit size beside a single displayed dollar total was used for the second amount. Pound pack labels were converted to ounces by weight. Fluid ounces were kept separate. No amount was imputed from unit cost. The [Red Hot Cinnamon version notice](https://www.candlescience.com/fragrance/red-hot-cinnamon-fragrance-oil-v1/) is specific to that version. The [Lavender page](https://www.theflamingcandle.com/collections/room-scents/products/lavender-fragrance-oil?variant=50674614665494) illustrates why a fluid-ounce pack must be distinguished from a bulk pack by weight. Only approved feeds should be scheduled. The review queue also needs actual feed permissions and a designated pricing team.

## Phases 5–7 · Guides, accounts and operations

| IDs | Evidence and remaining requirement |
|---|---|
| 34 | Each of 15 guides has a distinct decision exercise, example, questions and scoped references. The repeated India shortlist now lives on the wholesale sourcing page. [Tests](tests/test_guide_evidence.py) compare body paragraphs, exercise text, source links, schema and API records. Byline and claim approval remain with the editorial desk. |
| 35 | Ten [studies](studies.py) state concentrate mass as their basis. The browser checks three numeric totals per study and verifies rejection below the milligram threshold. A specialist still needs actual materials, lots, application tests and dated results. No finished-use claim is approved. |
| 39, 40 | A second deletion request returns the existing review reference. A request does not erase an account. Session expiry, logout, device revocation, expired recovery and export isolation are covered by [account tests](tests/test_workflows.py). Confirm real support wording and mail delivery. |
| 46, 52 | The local STARTTLS exercise and staff duty rehearsal use synthetic data. Configure an approved sender and duty administrator. Check a controlled receipt, suppression, escalation and reassignment against actual provider records. |

## Phases 8–9 · Public release

| IDs | Required evidence |
|---|---|
| 53, 56, 58 | Approve ownership and policies, confirm the canonical origin, verify a webmaster property and collect a measured baseline. Run the public probe from outside the host. Do not submit the private preview. |
| 60, 62 | Review focus, zoom and reading order with real assistive technology. Recruit three consenting suppliers and five buyers across two markets. Record observed outcomes and retest failures. |
| 63, 64 | Confirm TLS and redirects after deployment. Measure uptime, errors, outbound links, delivery receipts, consent and search at 24 hours, seven days and 30 days from launch. These windows have not elapsed in a test run. |

## Phases 10–11 · Payments and market decisions

**65, 66 and 68.** Keep charging disabled pending a signed rate card, invoice issuer, tax handling and cancellation and refund terms. Compare independently exported provider events using [billing_check.py](billing_check.py). A matched export does not authorize a charge or resolve a refund.

Prepare a restricted CSV with the exact header `mode,event,kind,created,customer,subscription,invoice,currency,amount`. Use one row per supported provider event, UTC epoch seconds, provider identifiers and integer minor units. Use the paid amount on invoice events and the provider's cumulative refunded amount on refund events. For subscription lifecycle events use zero and the source currency if supplied. Do not include credentials or payment details.

Run `python billing_check.py /path/to/operations.sqlite3 /path/to/events.csv test START END` with numeric timestamps. The interval includes START and excludes END. Choose the mode explicitly. The read-only check flags mismatches and unlinked refunds. Empty comparisons cannot pass. Investigate discrepancies before any entitlement change. Never sum successive cumulative refund balances. Keep real exports outside Git.

**69 and 70.** [CandleStart](https://candlestart.com/wholesale-candle-supplies-uae), [Samawa](https://samawa.ae/products/samawa-fragrance-oil-inspired-by-mancera-rose-vanila-pfb-113-1kg) and [The Scent Connection](https://www.scentconnectiondxb.com/wholesale-fragrance-oils/) were checked against merchant pages. English and Arabic pilot pages now distinguish UAE sale, manufacturing origin, dispatch and arrival. The 1 kg listing is a seller observation. Confirm stock, sample cost and actual delivery, then obtain a native review.

**71 and 72.** Keep the eight concepts interest-only pending confirmed demand, fulfilment ownership and commercial approval. The [retail exit criteria](RELEASE.md) require stock reservation, order acceptance, refunds, returns, parcel tracing and staffed support before a launch date is set.
