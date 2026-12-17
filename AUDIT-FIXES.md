# Fragrance Directory audit follow-up

This register refers to the 40 findings from 15 December 2026. The hosted preview is a separate static release. These changes apply to the Python application on GitHub. No production host, public release, external mail delivery or search placement is implied.

## Verification

Run `bash deploy/check.sh` in a clean development environment. Use `BROWSER_TEST=1 CHROMIUM=/path/to/chrome bash deploy/check.sh` for the browser journey. Tests use isolated SQLite stores. The crawl in tests/test_crawl.py uses a fictional origin and simulates a reviewed guide collection. It checks every sitemap page, its links, markup, reachability and the consistency of HTML and headers. Its route count is a test observation, not a target for the live index.

| Findings | Implementation and check | Production evidence still needed |
| --- | --- | --- |
| FD-01–04 | The private default blocks indexing. One eligibility decision controls metadata and response headers. A separate launch mode permits crawling public pages while keeping account areas restricted. Compare the two modes in tests/test_discovery.py. | Choose the canonical HTTPS domain, operator and support mailbox. Test the proxy signed out. Keep the original static preview restricted. |
| FD-05–08 | Canonical links, 308 slash normalization, live catalogue sitemap, server-side filters and guide links are covered by the crawl. A removed supplier disappears from the public listing and both data formats. | Inspect the final host and submit the clean sitemap. |
| FD-09–12 | Mass and volume have separate prices and rankings. Only current offers with the same exact pack and scent compete. Dated examples disclose size. Delivery estimates bind to the selected observation. | Obtain SKU-level evidence and fresh quotes. Legacy comparison rows remain historical. |
| FD-13–16 | Runtime records supply the pages and APIs together. Versioned observations retain distinct merchant SKUs. Tests cover migration, approval, withdrawal and new suppliers. The legacy page and link tables are for the restricted audit only. | Verify the first real feed, database backup and revision date before import. |
| FD-17–20 | Source dates, unknown fields, reported destinations and listing locations are distinct. The public offer table suppresses unsupported technical fields. Evidence links include SKU, revision and expiry when supplied. | Recheck 19 undated profiles and earlier dated checks. Verify minimum scope, documents, related companies and delivery conditions directly. |
| FD-21–24 | Consent, preview, durable ticket IDs, duplicate protection, a staff queue and operator alerts replace device-only requests. Draft controls apply only to old data. Paid plans and product concepts stay out of the sitemap. The app links directly to listed suppliers and retains data credit. | Test the actual mailbox, consent process, merchant URLs and commercial terms. A queue entry is not external receipt. |
| FD-25–28 | Shared branding, worked guide examples, supplier shortlists, linked profiles, a scoped comparison summary and a single responsive table per measurement replace duplicated panels. | Approve bylines, independent research and review dates. |
| FD-29–32 | Catalogue-based descriptions, social metadata, linked JSON-LD and source fields are covered by the release crawl. Only an approved SKU feed establishes a current observation. | Check external share previews and merchant evidence. |
| FD-33–36 | The calculator derives 15 applications from the reference table. It announces the denominator, total and resulting percentage. Search uses native suggestions. The browser suite checks keyboard menu dismissal. | Confirm the application categories and examples with a qualified reviewer before relying on them. Perform assistive-technology checks. |
| FD-37–40 | Local artwork and system fonts avoid third-party dependencies. Images have dimensions, assets revalidate via ETag, and private responses use no-store. Optional reporting tracks searches, supplier clicks, filters and pack changes. Tickets and replies are counted separately. | Measure production CWV, cache behavior, search coverage, consent and receipt reconciliation. |

## Operational controls

- `PFT_PUBLIC=1` only enables the indexing branch when `PFT_ORIGIN` is an HTTPS origin without a path, `PFT_OPERATOR` is populated and `PFT_SUPPORT` is provided. Set these in the service environment. Use a TLS proxy that enforces the preferred hostname. Do not use a public preview as a secondary origin.
- The public sitemap excludes drafts, internal pages, private workspaces, concepts, recipe studies, plans and pilot translations. Query variants receive noindex. The eight oil reviews in [editorial_review.py](editorial_review.py) require separate dated decisions and a second reviewer. The legacy `PFT_REVIEWED_OILS` setting no longer releases pages. See [the page review](OIL-REVIEW.md) for the initial evidence.
- An approved article update needs a byline, evidence, release date and review deadline. Review the entire underlying guide before publication. Past-due updates lose eligibility. Use `PFT_GUIDES=approved` only after review of the entire guide collection. Leave unset for per-page release.
- `/api` describes the read-only interface. For a quote comparison use `/api/prices?scent=amber&status=available&unit=oz&pack=16%20oz`. An empty list means no matching current offer. Missing supplier or scent IDs also set X-Filter-Result. The historical endpoint is `/api/prices/history`. API amounts are integer USD cents. No density is inferred. Verify the product code, merchant source and date before purchasing.
- A reported shipping destination is independent of location. `/api/suppliers?country=India` and `/api/suppliers?ships=India` answer different questions. A general Worldwide claim never triggers automatic routing to a specific country.
- For public enquiry handling, configure the sender and SMTP details in README.md. Verify a test contact, a matching quote and a manually routed quote using consenting recipients. Reconcile the saved reference, queue, provider receipt and supplier response. Confirm duplicate submissions do not create a second request.
- The operations upgrade preserves old offers and extends the key to include SKU. Back up both SQLite files before rollout. A rollback must preserve new enquiries and approved variants. Avoid downgrading the database in place.

## Public acceptance

Inspect /, /suppliers, /suppliers-in/india, /suppliers/aldrome, /oils/amber, /data and one approved guide. Check status, canonical, visible content, claims, structured data, images and mobile navigation. Compare the indexable set with Search Console and Bing Webmaster Tools. Measure field LCP, INP and CLS at the 75th percentile. Track answers across search services using a fixed query set, date, location, cited URL and units. No crawler setting or structured data guarantees citation.

## Follow-up on 15 December 2026

| Work | Evidence in this release | Remaining decision |
| --- | --- | --- |
| Supplier evidence | [61 observations](data/source-checks.json) include 19 listings without an original dated check. A wind-down notice pauses direct requests to Bitter Creek. Rustic Escentuals redirects to a Wholesale Supplies Plus collection. | Verify operating status, ownership, current terms and dispatch. A catalogue observation cannot verify a whole supplier. |
| Merchant reconciliation | [92 product candidates](data/merchant-research.json) cover the four retailers and 30 scent categories. Of 499 historical rows, 343 match a candidate pack and amount, 34 differ in amount and 122 have no comparable pack extracted. The staff export shows individual rows and any approved current SKUs. | These counts describe possible matches from public search extracts. Differences can reflect another product, date or variant. Confirm source rights and exact SKU before import. No candidate automatically changes availability. |
| Email and backups | [Operations tests](tests/test_operations.py) check temporary refusal, ambiguous handoff, suppression, expiry, incomplete backups and copy verification. | Verify the provider and sender with consenting recipients. Complete a separate encrypted off-host recovery drill. |
| Release | [Read-only checks](launch.py) exercise the public response contract. Browser coverage includes the held listing and a source-linked profile. | The original restricted preview is unchanged. Verify DNS, TLS, indexing, field performance and editorial sign-offs on the approved host. |

The source research was AI-assisted. Each research row provides its own URL. For the listing hold, see the [merchant announcement](https://ymlp.com/zsaUxw). For the shared storefront, see the [collection destination](https://www.wholesalesuppliesplus.com/collections/rustic-escentuals?src=re). The hold is a precaution during review and makes no claim that the business has ceased trading.
