# Pure Fragrance Trade · Acceptance register

18 December 2026 · [32-item follow-up](RECHECK.md) · [Original criteria](PLAN.md) · [Release guide](RELEASE.md) · [Audit decisions](AUDIT-FIXES.md)

**Release decision — hold public launch.** The code supports a restricted pilot. Production indexing, payment collection and retail require separate evidence. The public crawl in CI uses a fictional domain with guides enabled.

| Status | Tasks | How to read this register |
|---|---:|---|
| Tested | 44 | The implementation is present and automated checks cover the relevant behaviour. Scope is limited to those checks. |
| Review | 11 | Code or content is available. People must still check evidence, usability or claims. |
| External | 11 | Acceptance depends on the host, provider, production data or real participants. |
| Documented | 2 | The private pilot decision and conditional estimate are recorded. Neither authorises selling. |
| Decision | 4 | The operator must choose or approve commercial, policy or launch details. |

Each row follows the order of the 72 tasks in the plan. The evidence column records the most relevant file for inspection. An automated test cannot certify a supplier or establish traffic, rankings or real payment delivery.

## 0 · Set the launch scope

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 01 | Product | Name the operator, contact address, launch territory, domain and reporting currency | Decision | [launch.py](launch.py) · Supply the approved origin, operator, mailbox and launch territory. USD remains the comparison currency. |
| 02 | Editor | Match the 164 reference URLs to the working build | Tested | [tests/test_directory.py](tests/test_directory.py) · The route ledger and all original action placements run against a disposable database. |
| 03 | Product | Decide whether related brands can be listed | Decision | [catalogue.py](catalogue.py) · Declare ownership and any related suppliers. Commercial status is excluded from price sorting. |
| 04 | Editor | Create a register for copy, photos, fonts, icons, marks, datasets, outbound redirects and code provenance | Review | [Source register](PROVENANCE.md) · Confirm source permissions, image ownership and the person responsible for replacements. |
| 05 | Operations | Capture a baseline backup of the service configuration and database | Review | [recovery.py](recovery.py) · The 18 December private upgrade preserved the service units and database pair. Restoring a copy checked both databases and a reference price. Confirm the incident contact and private configuration custody. |

## 1 · Build the production foundation

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 06 | Backend | Version migrations for suppliers, source evidence, products, pack variants, price observations, content revisions and change history | Tested | [tests/test_records.py](tests/test_records.py) · The legacy offer key migrates with rows preserved. Repeat imports retain previous versions. |
| 07 | Backend | Keep the dedicated SQLite catalogue for the initial read workload | Tested | [tests/test_workflows.py](tests/test_workflows.py) · Concurrency, reseeding and restored activity are exercised with synthetic users. |
| 08 | Operations | Create isolated staging and production services, restricted database accounts, secret injection, access logging and environment-specific configuration | Tested | [Hostinger staging test](deploy/check-staging.sh) · Two identical submissions through the private staging socket produced one staging ticket and zero matching production tickets. Separate database owners and private file modes passed. The service removed its temporary state on stop. |
| 09 | Engineering | Add continuous integration for schema tests, seed validation, link checks, route coverage and browser smoke tests | Tested | [deploy/check.sh](deploy/check.sh) · Build, unit checks, recovery and browser journeys run in GitHub Actions. |
| 10 | Operations | Set up off-host encrypted backups and restore drills | External | [offsite.py](offsite.py) · CI tests decryption with a disposable key when GnuPG is available and simulates remote transport. Configure an independent encrypted repository and conduct a timed restore. |
| 11 | Backend | Define stable read APIs for suppliers, scents, offers and versioned datasets | Tested | [portal.py](portal.py) · JSON, CSV, scoped filters, date ranges and paginated results are covered by fixtures. |

## 2 · Unify the design and page templates

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 12 | Design | Create an original logo and visual system | Tested | [Browser checks](tests/browser_smoke.py) · Four widths from 320 to 1440 pixels, long names, focus, theme and reflow tested. Complete physical device and rights review separately. |
| 13 | Frontend | Build a shared header, mobile menu, global search, country shortcut, footer, breadcrumbs and account navigation | Tested | [tests/browser_smoke.py](tests/browser_smoke.py) · Keyboard menu, theme and four viewport widths run in Chrome. |
| 14 | Frontend | Replace repeated HTML with data-driven templates for directories, profiles, country, family, price table, article, recipe, product, form and dashboard views | Tested | [catalogue.py](catalogue.py) · Shared templates consume approved records. Filtered CSV and JSON use the same matching logic. |
| 15 | Design | Replace externally hosted source imagery with owned or licensed files | Review | [Image fallback](web/assets/app.css) · The local studio image now preserves layout when blocked. Browser tests check intrinsic dimensions and blocked-CDN behaviour. [Browser checks](tests/browser_smoke.py) confirm delivery of the 480 and 768 pixel versions with blocked-image fallback. Rights approval remains open. |
| 16 | Frontend | Implement waiting, no match, error, stale, unavailable, permission denied and success states | Tested | [Recovery tests](tests/test_recovery_duty.py) and [quote tests](tests/test_pilot.py) cover contact, correction, claim, dispute and bilingual quote validation. Errors identify the field, preserve editable text and require renewed consent. Network loss is outside response-based recovery. Human assistive technology checks remain under task 60. |
| 17 | Frontend | Rebuild the homepage around a scent search, comparable pack selection, dated examples, family navigation, supplier lookup, guides and calculator | Tested | [tests/browser_smoke.py](tests/browser_smoke.py) · Home, directory, price detail, calculator and request flow are exercised. |

## 3 · Complete supplier discovery

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 18 | Data | Normalize aliases, legal and trading names, country, city, dispatch site, product range, pack units, minimums, destinations and evidence status | Tested | [Supplier terms](supplier_terms.py) · [Tests](tests/test_guide_evidence.py) compare minimums in CSV and JSON for 61 profiles. Explicit quantities convert only within the same dimension. Ambiguous units, sample tiers and missing quantities retain their meaning. Seller identity and dispatch evidence require separate review. |
| 19 | Data | Prioritize the 19 records without verification dates | Review | [Link review](data/source-checks.json) · Rechecked all 61 sources, with four relying on indexed excerpts. The [review worksheet](supplier_review.py) prioritises the 19 undated profiles across five fields per supplier. Obtain named human review and seller confirmation. |
| 20 | Editor | Write a distinct buyer summary for each supplier, including sampling, commercial fit, supported applications and exact published limitations | Review | [Profile summaries](supplier_terms.py) · [Tests](tests/test_guide_evidence.py) compare 61 distinct English and 61 Arabic summaries across pages, JSON and CSV. Reviewed pack changes and withdrawals update the copy. Check commercial fit and intended applications with each seller. |
| 21 | Frontend | Build search by business, country, family and alias | Tested | [tests/test_completion.py](tests/test_completion.py) · Location, family, evidence, alias and minimum filters share one server implementation. |
| 22 | Data | Generate country pages from verified locations | Tested | [Country reconciliation](tests/test_pilot.py) · The 14 country pages reconcile to 61 listings and 499 historical packs. English and Arabic pages separate listed location from named delivery destinations. Confirm actual fulfilment directly. |
| 23 | Editor | Create family reference pages covering note examples, subfamilies, related scents, available prices, suppliers and applicable guides | Tested | [tests/test_crawl.py](tests/test_crawl.py) · Family links, related oils, active suppliers and route metadata are checked by the crawl. |
| 24 | Operations | Create a transparent change and removal process | Tested | [tests/test_discovery.py](tests/test_discovery.py) · The removal archive remains available. Old edits cannot revive a delisted business. |

## 4 · Make price comparisons dependable

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 25 | Data | Map the 92 supplier–scent combinations to exact products and variants | Review | [Pack review](RECHECK.md) · All 499 rows have explicit outcomes. Five refer to a discontinued formula. Seller-level SKU and supply confirmation remain outstanding. |
| 26 | Backend | Store quantity, mass or volume, gross pack price, original currency, evidence, stock claim, timestamp and a stable offer key | Tested | [trade.py](trade.py) · Offer records carry merchant, scent, SKU, date, pack, amount, URL and availability. |
| 27 | Pricing | Compare like quantities and units | Tested | [tests/test_records.py](tests/test_records.py) · Volume and weight remain separate. Only compatible current packs enter rankings. |
| 28 | Frontend | Implement small, middle, 16 oz and all-size views, mobile tables, per-shop ranks, no-stock handling, and a shareable comparison with current selections | Tested | [catalogue.py](catalogue.py) · Size boundaries exclude 15 oz from the exact 16 oz group. Tables show pack and unit prices. |
| 29 | Pricing | Publish the ranking formula, tie-breaks, handling of missing taxes and shipping, and separation of sponsored slots | Tested | [tests/test_completion.py](tests/test_completion.py) · The delivered estimate binds to its source. Sponsor display leaves the price response unchanged. |
| 30 | Backend | Schedule approved sources, with proposed daily checks for automated feeds and weekly manual review | External | [reconciliation.py](reconciliation.py) · The scheduled worker refreshes the weekly review count. Staff exports distinguish candidate links and approved observations. Supply authorized production feeds. |
| 31 | Editor | Describe each scent and where variants differ | Tested | [tests/test_pilot.py](tests/test_pilot.py) · All 30 pages have distinct sampling questions, variant guidance, linked comparisons, alert forms and a missing SKU notice on historical observations. Editorial release remains separate under task 54. |
| 32 | QA | Reconcile the homepage, search cards, product rankings, data API and CSV after a test import | Tested | [tests/test_records.py](tests/test_records.py) · Observed prices, revision replacement, withdrawal and history are tested separately. [Versioned exports](tests/test_release_guard.py) also compare cents and units with JSON. |

## 5 · Publish original guides, formulas and tools

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 33 | Editor | Implement content briefs, drafts, preview, editorial and technical review, version history, scheduling and rollback | Tested | [Editorial desk](editorial_desk.py) · Draft ownership, version history, update previews, evidence, dated technical checks, editorial decisions, scheduling and withdrawal are covered by [tests](tests/test_editorial_desk.py). Real bylines and qualifications still need verification. |
| 34 | Editor | Expand all 15 guides into original answers with a worked example, decision criteria, sources, FAQs, limitations and related directory links | Tested | [Guide exercises](guide_evidence.py) · Fifteen distinct cases and no duplicate body paragraphs. The India shortlist is consolidated. Publication still needs verified bylines and editorial approval. |
| 35 | Technical reviewer | Review all ten concentrate formulas | Review | [Study checks](tests/browser_smoke.py) · All ten studies passed scaling, rounding and minimum mass checks. Practical approvals and specialist test results remain open. |
| 36 | Frontend | Keep the calculator’s nine starting presets and reconcile them to 15 usage-reference rows | Tested | [tests/browser_smoke.py](tests/browser_smoke.py) · The browser exercises all fifteen presets, both percentage bases and density conversion. |
| 37 | Editor | Publish eight product concept pages with format, pack target, linked blend, research status and opt-in interest form | Tested | [catalogue.py](catalogue.py) · Eight interest-only concepts and the separate seller comparison retain their distinct purpose. |
| 38 | Data | Maintain versioned supplier and usage-rate CSV and JSON, field definitions, attribution, missing-value rules, archive links and a corrections form | Tested | [catalogue.py](catalogue.py) · The [snapshot manifest](datasets.py) checks all CSV and JSON values, file hashes, field definitions and counts. Original records have separate links. Public price CSV requires distribution approval. |
| 39 | Editor | Prepare system copy for form errors, empty results, consent notices, alerts, delivery failures, claim decisions and content corrections | Review | [Form feedback](form_feedback.py) · Invalid inputs have a linked error and the status notices describe the next action without exposing staff notes. Verify the wording and actual support contact with the operator. |

## 6 · Enable enquiries, accounts and alerts

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 40 | Backend | Add optional buyer accounts, account verification, sign-in, recovery, session expiry, logout, export and deletion requests | Tested | [Account tests](tests/test_workflows.py) · Registration, verification, recovery, logout, expired sessions, device revocation, export isolation and duplicate deletion requests covered. Live provider acceptance is tracked in 46. |
| 41 | Frontend | Create saved shops, comparison lists, saved searches and settings for units, destinations and notifications | Tested | [workspace.py](workspace.py) · Saved items belong to the account. Import of old drafts requires a user action. |
| 42 | Backend | Replace 85 quote placements with one validated flow | Tested | [tests/browser_smoke.py](tests/browser_smoke.py) · Desktop and mobile checks reach confirmation. A repeated nonce does not create another case. |
| 43 | Operations | Build a queue for acknowledgement, matching, supplier responses, follow-up, rejection, expiry and closure | Tested | [matching.py](matching.py) · An unassigned enquiry requires explicit approval of the proposed recipient. Decline, expiry and account scope are enforced. |
| 44 | Backend | Connect 30 price-alert forms to scent, exact pack, currency, unit and threshold | Tested | [trade.py](trade.py) · Only current matching packs trigger the threshold. Stale and missing offers do not send alerts. |
| 45 | Backend | Connect 16 waitlist placements to eight product lists, 15 update placements to topic preferences, and the contact and listing forms to their own queues | Tested | [tests/test_completion.py](tests/test_completion.py) · Double opt-in, duplicate submission handling and confirmed versus pending interest remain separate from orders. |
| 46 | Operations | Configure the sender domain, confirmation, unsubscribe and suppression handling, delivery retries and an administrative failure queue | External | [tests/test_operations.py](tests/test_operations.py) · A local TLS server receives confirmation and recovery messages. Reconciliation, uncertainty, bounce and complaint paths use fixture receipts. Confirm actual mail receipts. |

## 7 · Build supplier and administrator workflows

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 47 | Backend | Implement buyer, supplier, reviewer, pricing editor and administrator permissions | Tested | [tests/test_workflows.py](tests/test_workflows.py) · Staff permissions, invitations, revocation, private replies and cross-business checks use separate accounts. |
| 48 | Operations | Create new listing, existing business claim, proof review, duplicate resolution, corrections, disputes, suspension and reinstatement workflows | Tested | [Claim and dispute tests](tests/test_completion.py) cover a two-person listing review, duplicate applications, ownership protection, decision notes, queued notifications, suspension and reinstatement. [Business checks](business.py) compare pending identities and check again during publication. Disputes require an independently assigned reviewer. Real proof and notification delivery still require operator checks. |
| 49 | Frontend | Build supplier overview, profile editing, product import, shipping and MOQ fields, media and document updates, lead inbox and reporting | Tested | [Supplier workflows](business.py) · Staff must check product scope, expiry and rights before publishing a link. [Tests](tests/test_editorial_desk.py) cover the supplier history, publication, expiry, SKU withdrawal and team isolation. Production documents need individual inspection. |
| 50 | Backend | Build CSV import preview, required-field checks, per-row errors, duplicate detection and rollback for supplier offers | Tested | [tests/test_evidence.py](tests/test_evidence.py) · Imports are validated and reviewed. Rejected feeds stay rejected until changed or deliberately resubmitted. |
| 51 | Frontend | Build staff queues for accounts, suppliers, claims, offers, evidence, guides, products, messages, waitlists, sponsors and scheduled jobs | Tested | [workspace.py](workspace.py) · Reviewer queues expose payloads, decisions, jobs and history. Case filters show open and overdue work. |
| 52 | Operations | Set response and escalation targets for leads, disputes, corrections and stale data | External | [Duty checks](duty.py) · A synthetic correction progressed through validation, duplicate submission, escalation, assignment and closure. The [tests](tests/test_recovery_duty.py) also simulate a missing feed and removal of duty access. Name the real duty administrator and confirm mail delivery on the host. |

## 8 · Prepare discovery, trust and measurement

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 53 | Search | Choose a single HTTPS origin and canonical path rules | External | [Launch probe](launch.py) · [Tests](tests/test_launch_graph.py) inject empty headings, duplicate titles, inconsistent social URLs, missing fragments and disconnected pages. Confirm the domain and run the full check externally after approval. |
| 54 | Search | Review all eight previously excluded scent pages individually | Tested | [Individual decisions](OIL-REVIEW.md) · Eight separate holds with reasons and evidence requests. [Rendered checks](tests/test_discovery.py) revisit 164 routes, including the shared title, 70 long titles and six long descriptions. A dated second review is required to release an oil. |
| 55 | Search | Add visible answers, update dates, authors, cited methodology, comparison tables and suitable structured data for each template | Tested | [discovery.py](discovery.py) · Canonical links, linked entities, descriptions, dated sources and breadcrumbs are exercised in the release crawl. |
| 56 | Editor | Finalize about, ownership, editorial standards, ranking, sponsorship, privacy, cookies, terms, correction process, accessibility and data licences with the operator | Decision | [editorial_review.py](editorial_review.py) · The visibility queue accepts versioned policy text and review dates. Operator sign-off is outstanding. |
| 57 | Analytics | Measure searches, no results, filters, comparison changes, supplier clicks, quote steps, response, claims, alert confirmation and waitlist conversion | Tested | [web/assets/app.js](web/assets/app.js) · Only consented interactions enter the optional event store. Raw form text is excluded. |
| 58 | Analytics | Create reports by market, family, source and device | External | [reporting.py](reporting.py) · Period-specific reply times, mail, price freshness and consented search activity are tested. Connect the real webmaster property after domain verification. |

## 9 · Pilot and release the directory

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 59 | QA | Exercise all 166 existing routes and every added launch route, API, download and redirect | Tested | [tests/test_directory.py](tests/test_directory.py) · The historical route ledger covers 166 paths and 148 action placements. Extra screens and new workflows have separate tests. |
| 60 | QA | Test phone, tablet, desktop, keyboard, screen reader, zoom, both themes and slow connections | Review | [Browser tests](tests/browser_smoke.py) · Browser accessibility trees, focus, reduced viewport widths, dark mode, throttled mobile and script-free quotes have automated checks. Human screen-reader and actual browser zoom testing remain. |
| 61 | Engineering | Rehearse database recovery, mail outage, feed outage, delayed job, permissions checks and reversal to the prior release | Tested | [Snapshot rehearsal](rollback_drill.py) · The earlier application served the restored price and retained one held receipt. The [code rollback](deploy/rollback-drill.sh) preserved both enquiries through upgrade, reversal and return on disposable data. [Failure tests](tests/test_release_units.py) simulate job failures. Check systemd and storage on the host separately. |
| 62 | Operations | Run a closed pilot with consenting suppliers and buyers | External | [Synthetic pilot](tests/test_operations_report.py) · Three supplier accounts and five fictional buyers exercise two destinations, private replies and reporting. Real consenting participants are still required. |
| 63 | Operations | Connect the approved domain to the Hostinger reverse proxy with TLS and redirects | External | [deploy/verify.sh](deploy/verify.sh) · The private VPS release passed a 313-page crawl with restricted robots and sitemap. Public DNS, TLS, proxy, redirects and delivery remain unverified. |
| 64 | Product | Review uptime, error rate, broken outbound destinations, undelivered requests, consent and search performance after 24 hours, seven days and 30 days | External | [Launch checks](launch.py) · Save dated operations and traffic reports, then reconcile with monitoring, mail receipts and search data at 24 hours, seven days and 30 days. The one-day filter starts at midnight UTC. Record the actual observation window. |

## 10 · Optional paid supplier plans

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 65 | Product | Choose free and paid entitlements, currency, invoice issuer, taxes, trial, cancellation and refund rules | Decision | [commerce.py](commerce.py) · Confirm rate card, billing entity, currency, taxes, trial and cancellation terms. Charging stays disabled by default. |
| 66 | Backend | Implement plan selection, hosted payment, verified payment events, renewal, failed-payment handling, downgrade, cancellation, refunds and downloadable invoices | External | [commerce.py](commerce.py) · Owner-only plan management, invoice access and payment reconciliation use simulated signed events. A public launch disables test entitlements. Hosted checkout recovery is tested against timeout and malformed replies. Test the provider sandbox. |
| 67 | Frontend | Add clearly identified sponsor placement, reporting and campaign dates | Tested | [tests/test_completion.py](tests/test_completion.py) · Sponsored placement has distinct dates, a visible label and consented impression counts. [Paid eligibility checks](tests/test_billing.py) cover renewal failure, replay and refund holds. Organic results remain independent. |
| 68 | Operations | Reconcile provider events with invoices and run a customer-support exercise for cancellation and refund | External | [Read-only comparison](billing_check.py) · Reconcile an independent event export by mode and time. Actual provider records, linked refunds and a support exercise remain necessary. |

## 11 · Optional market and commerce pilots

| ID | Owner | Task | Status | Evidence and remaining work |
|---|---|---|---|---|
| 69 | Data | Evaluate a UAE supplier-origin pilot alongside the source’s 14 countries | Review | [UAE pilot](market.py) · Updated three merchant observations in both languages. Confirm sample charges, freight and live availability before admitting offers. |
| 70 | Editor | Pilot English and Arabic versions of the highest-intent pages with regional terminology, right-to-left layouts, currency, unit and date conventions | Review | [Arabic buying guidance](arabic_buying.py) · 124 pilot routes include individual questions for all 30 oils and ten families. All 61 profiles link to dated evidence. Native review, regional units and current AED offers remain open. |
| 71 | Product | Use waitlist evidence to decide whether any of the eight concepts should become sellable SKUs | Documented | [Private pilot decision](RELEASE.md) · Zero subscriptions in the restored operations snapshot. Keep all eight concepts interest-only for this release. Review ownership, documentation, costing and fulfilment if demand emerges. |
| 72 | Engineering | If retail is approved, estimate a separate release for stock, cart, checkout, payment, dispatch, tracking, cancellations, refunds and support | Documented | [Conditional estimate](RELEASE.md) · 35–55 engineering days with staffing and order test scenarios. No launch date, live orders or approval are implied. |
