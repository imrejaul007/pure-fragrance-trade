# Phase acceptance register

The original 72 tasks and acceptance criteria are tracked below. See [release review](RELEASE.md) for implementation evidence and outstanding dependencies.

## 0 · Set the launch scope

Agree who operates Pure Fragrance Trade, who it serves and how offers will be ranked. Signed scope, rights register, owners and a launch checklist. No external service is assumed to be connected.

| Owner | Task | Acceptance test |
|---|---|---|
| Product | Name the operator, contact address, launch territory, domain and reporting currency. Keep a named fallback if the domain is unavailable. | Record a decision and owner for each field. Keep preview access private until the production domain is provisioned. |
| Editor | Match the 164 reference URLs to the working build. Preserve four removal records separately from the 61 active suppliers. | Reconcile against the page ledger. Give each proposed redirect or retirement a reason and destination. |
| Product | Decide whether related brands can be listed. Define common qualification rules, ownership disclosures and the treatment of sponsorship. | A related supplier can win or lose on the same published criteria. Unverified in-house offers are excluded. |
| Editor | Create a register for copy, photos, fonts, icons, marks, datasets, outbound redirects and code provenance. Record source, permission, version and replacement owner. | Account for every external dependency. Retain attribution for both CC BY datasets. Quarantine uncertain assets. |
| Operations | Capture a baseline backup of the service configuration and database. Identify the rollback owner and where incident alerts go. | Recover a copy outside production and compare counts, permissions and a known price. |

## 1 · Build the production foundation

Separate development, staging and production. Make updates reversible. A clean checkout builds a working staging service and a failed build leaves the old release available.

| Owner | Task | Acceptance test |
|---|---|---|
| Backend | Version migrations for suppliers, source evidence, products, pack variants, price observations, content revisions and change history. Keep test data separate. | Replaying imports preserves identifiers, history and manually corrected records. Enforce unique source IDs and foreign keys. |
| Backend | Keep the dedicated SQLite catalogue for the initial read workload. Introduce a separately backed-up transactional store for accounts, submissions, permissions and queued messages before accepting writes. | Run a concurrent write and restore rehearsal. Adopt PostgreSQL if multiple workers contend for writes. Reseeding the catalogue cannot remove enquiries. |
| Operations | Create isolated staging and production services, restricted database accounts, secret injection, access logging and environment-specific configuration. | A staging submission cannot write to production. Repository and build artefacts contain no live secrets. |
| Engineering | Add continuous integration for schema tests, seed validation, link checks, route coverage and browser smoke tests. Pin dependencies and record release identifiers. | A deliberately broken route and duplicate price fixture fail before publication. |
| Operations | Set up off-host encrypted backups and restore drills. Proposed targets are at most 24 hours of lost catalogue edits and four hours to restore service. Use more frequent backups for new enquiries. | Record the actual recovery time and lost-write window. Approve targets before public traffic. |
| Backend | Define stable read APIs for suppliers, scents, offers and versioned datasets. Add pagination, date filters, currency, units and consistent empty/error results. | API and HTML agree on representative rows. No user details or internal notes appear in the public response. |

## 2 · Unify the design and page templates

Give every page a consistent Pure Fragrance Trade identity on phone and desktop. Approve templates using real short, long, empty and missing-data examples.

| Owner | Task | Acceptance test |
|---|---|---|
| Design | Create an original logo and visual system. Specify typography, light and dark palettes, spacing, controls, card styles, table density and focus states. | Check the design at 320, 390, 768 and 1440 px. Keyboard focus stays visible and long names fit. |
| Frontend | Build a shared header, mobile menu, global search, country shortcut, footer, breadcrumbs and account navigation. | Reach a country in two clicks. Menus and suggestions work with keyboard, touch, escape and browser history. |
| Frontend | Replace repeated HTML with data-driven templates for directories, profiles, country, family, price table, article, recipe, product, form and dashboard views. | One changed supplier name appears consistently in profile, lists, comparisons and downloads on the next publish. |
| Design | Replace externally hosted source imagery with owned or licensed files. Prepare responsive renditions, dimensions, alternative text and fallbacks. | Block the original image CDN in staging. Key pages retain usable images and stable spacing. |
| Frontend | Implement waiting, no match, error, stale, unavailable, permission denied and success states. Include field errors, retry and recovery paths. | A failed request retains input without resubmitting automatically. Screen readers announce errors. |
| Frontend | Rebuild the homepage around a scent search, comparable pack selection, dated examples, family navigation, supplier lookup, guides and calculator. | A first-time visitor can find a supplier or compare a 16 oz pack without instructions. |

## 3 · Complete supplier discovery

Make 61 supplier profiles, 14 country pages and 10 scent families useful and traceable. Every profile has an evidence status, source and correction path. All rollups reconcile.

| Owner | Task | Acceptance test |
|---|---|---|
| Data | Normalize aliases, legal and trading names, country, city, dispatch site, product range, pack units, minimums, destinations and evidence status. | Preserve supplier wording on ambiguous minimums. Distinguish unknown from zero and dispatch origin from headquarters. |
| Data | Prioritize the 19 records without verification dates. Recheck the other 42 dated records. Store evidence URLs, field-level dates and reviewer names. | Each active record becomes dated and reviewed, explicitly unknown or held for correction. A blank date never earns a verified label. |
| Editor | Write a distinct buyer summary for each supplier, including sampling, commercial fit, supported applications and exact published limitations. | An editor can trace every claim. Related companies and commercial placements are labelled. |
| Frontend | Build search by business, country, family and alias. Add filters for documented shipping, MOQ units, applications, review dates and records with published evidence. | Combine two filters, share the URL, use back navigation and clear all. Explain zero matches and unknown values. |
| Data | Generate country pages from verified locations. Include regional buying questions, shipping evidence and local supplier comparisons. | Reconcile active country totals to 61. No claim of domestic fulfilment or duty-free supply follows from address alone. |
| Editor | Create family reference pages covering note examples, subfamilies, related scents, available prices, suppliers and applicable guides. | All ten families work even when no price is available. Multi-family suppliers can appear in multiple groups. |
| Operations | Create a transparent change and removal process. Retain dates and observations for the four historical entries, with a reconsideration channel. | A removed supplier disappears from active search and rankings while its dated record remains in the historical dataset. |

## 4 · Make price comparisons dependable

Turn 499 historical observations into a maintainable price service. Trace every displayed price to a seller, product, pack, source, currency and timestamp.

| Owner | Task | Acceptance test |
|---|---|---|
| Data | Map the 92 supplier–scent combinations to exact products and variants. Register permitted feeds, merchant submissions or manual checks as sources. | Match all 499 original rows or record an explicit exception. Keep the historical snapshot separate from later observations. |
| Backend | Store quantity, mass or volume, gross pack price, original currency, evidence, stock claim, timestamp and a stable offer key. Retain price history. | A reimport creates no duplicate. A revised price keeps the previous observation and date. |
| Pricing | Compare like quantities and units. Separate fluid ounces from ounces by weight. Only use density supported for the specific material. Show conversion inputs. | Without density, incompatible units are in separate groups. Display total spend, MOQ and pack alongside every advertised unit price. |
| Frontend | Implement small, middle, 16 oz and all-size views, mobile tables, per-shop ranks, no-stock handling, and a shareable comparison with current selections. | The Lavender fixture exposes the difference between a $332.80 bulk purchase and a $20.37 bottle. Recheck all ten historical seller changes. |
| Pricing | Publish the ranking formula, tie-breaks, handling of missing taxes and shipping, and separation of sponsored slots. Add optional delivered-cost views where inputs exist. | A paid account cannot alter the organic sort. Omitted freight is visible. A single seller is described as a listing. |
| Backend | Schedule approved sources, with proposed daily checks for automated feeds and weekly manual review. Mark missed checks and remove stale records from current-price summaries. | Simulate no response, a large jump, a changed unit and a discontinued SKU. Keep the previous good value dated and queue anomalies. |
| Editor | Describe each scent and where variants differ. Link to the relevant family, source shop, comparable scents and alert settings. | All 30 pages have distinct summaries. Each technical label has provenance or an explicit missing status. |
| QA | Reconcile the homepage, search cards, product rankings, data API and CSV after a test import. | Verify cent-level arithmetic, order and timestamp on all fixtures. No 400 oz price is presented as a small-bottle offer. |

## 5 · Publish original guides, formulas and tools

Develop the full resource library with a documented review process. 15 guides, 10 recipes, nine shop detail pages and two resource tools have a recorded disposition.

| Owner | Task | Acceptance test |
|---|---|---|
| Editor | Implement content briefs, drafts, preview, editorial and technical review, version history, scheduling and rollback. Assign authors with genuine credentials. | Each page has an accountable editor, evidence, change date, next review and an approved or held status. |
| Editor | Expand all 15 guides into original answers with a worked example, decision criteria, sources, FAQs, limitations and related directory links. | Each guide solves its own buying question. Check overlap and consolidate duplicate advice. |
| Technical reviewer | Review all ten concentrate formulas. Explain percentage basis, rounding, scaling and test observations separately from any finished-product use. | Concentrate proportions total 100%. Hold practical use claims without applicable evidence. No unsupported suitability claims. |
| Frontend | Keep the calculator’s nine starting presets and reconcile them to 15 usage-reference rows. Explicitly label added-oil mass versus finished-batch percentage and require density for conversion. | Check 500 g of base at 8% gives 40 g added. A 500 g finished batch at 8% yields 460 g base. Reject invalid or missing conversion data. |
| Editor | Publish eight product concept pages with format, pack target, linked blend, research status and opt-in interest form. Maintain the seven-seller perfume comparison separately. | No price, checkout, review or stock claim is invented. Switching application does not transfer a formula approval. |
| Data | Maintain versioned supplier and usage-rate CSV and JSON, field definitions, attribution, missing-value rules, archive links and a corrections form. | Published counts equal downloads. Keep reusable data separate from private fields. Only issue price exports with documented permission. |
| Editor | Prepare system copy for form errors, empty results, consent notices, alerts, delivery failures, claim decisions and content corrections. | Review each state with a real example and a next action. No prototype confirmation remains in production. |

## 6 · Enable enquiries, accounts and alerts

Connect buyer actions to durable records, with clear recipient and delivery status. A test buyer can request a quote, receive confirmation, track a response and stop notifications.

| Owner | Task | Acceptance test |
|---|---|---|
| Backend | Add optional buyer accounts, account verification, sign-in, recovery, session expiry, logout, export and deletion requests. Preserve anonymous browsing. | Two buyer accounts cannot view one another’s records. Expired recovery links fail clearly. |
| Frontend | Create saved shops, comparison lists, saved searches and settings for units, destinations and notifications. Offer an explicit local-draft import. | Browser drafts remain private until selected. A returning signed-in buyer can resume on another device. |
| Backend | Replace 85 quote placements with one validated flow. Preselect context, confirm recipient, ask for application, quantity, unit, destination and contact preference. | One confirmed request produces one reference and one routed case. Duplicate submission, blocked recipient and unmatched destination are handled. |
| Operations | Build a queue for acknowledgement, matching, supplier responses, follow-up, rejection, expiry and closure. Separate lead status from message delivery status. | A case can be rerouted with a reason and no accidental disclosure to another recipient. |
| Backend | Connect 30 price-alert forms to scent, exact pack, currency, unit and threshold. Evaluate only fresh comparable observations. | One genuine crossing produces one notification. Stale, duplicate, incompatible and out-of-stock events are suppressed. |
| Backend | Connect 16 waitlist placements to eight product lists, 15 update placements to topic preferences, and the contact and listing forms to their own queues. | Test all 148 form placements. Consent for a quote never automatically creates a marketing subscription. |
| Operations | Configure the sender domain, confirmation, unsubscribe and suppression handling, delivery retries and an administrative failure queue. | Test confirmation, duplicate signup, opt-out, bounce and retry against controlled addresses. Production sends require approved sender and recipient settings. |

## 7 · Build supplier and administrator workflows

Let authorized staff and suppliers maintain the directory without editing source code. An approved correction reaches public pages, prices and exports with a traceable revision.

| Owner | Task | Acceptance test |
|---|---|---|
| Backend | Implement buyer, supplier, reviewer, pricing editor and administrator permissions. Scope every change to an organization or role. | Test access across two suppliers, a buyer and an editor. An unapproved user cannot publish or export another organization’s data. |
| Operations | Create new listing, existing business claim, proof review, duplicate resolution, corrections, disputes, suspension and reinstatement workflows. | A pending claim makes no public change. Notify the applicant of approval or rejection and preserve the reason. |
| Frontend | Build supplier overview, profile editing, product import, shipping and MOQ fields, media and document updates, lead inbox and reporting. | A supplier can submit changes and see the review state. Private documents require explicit review before publication. |
| Backend | Build CSV import preview, required-field checks, per-row errors, duplicate detection and rollback for supplier offers. | A mixed file displays accepted and rejected rows before commit. Repeating an accepted upload creates no extra offers. |
| Frontend | Build staff queues for accounts, suppliers, claims, offers, evidence, guides, products, messages, waitlists, sponsors and scheduled jobs. | A reviewer can locate overdue records, compare revisions, publish, undo and see who made each change. |
| Operations | Set response and escalation targets for leads, disputes, corrections and stale data. Establish named on-call cover. | Each queue has an owner and an overdue view. Run one complete incident and one supplier correction rehearsal. |

## 8 · Prepare discovery, trust and measurement

Make approved public content understandable to buyers and search systems, with reliable conversion reporting. Every route has a visibility decision. A test crawl finds no private information or invalid canonical destinations.

| Owner | Task | Acceptance test |
|---|---|---|
| Search | Choose a single HTTPS origin and canonical path rules. Generate XML sitemaps from approved records. Exclude filters, internal search, accounts, drafts, audit, staging and moderation pages. | Crawl the release candidate. All sitemap destinations return 200 with matching canonical and approved visibility. |
| Search | Review all eight previously excluded scent pages individually. Check the duplicate source titles, 70 long titles and six long descriptions against newly written metadata. | Publish distinct intent and evidence for eligible pages. Source flags never automatically decide production indexing. |
| Search | Add visible answers, update dates, authors, cited methodology, comparison tables and suitable structured data for each template. Provide stable catalogue identifiers and licensed feed links. | Validate markup against visible fields. Never mark concepts as in-stock offers or fabricate ratings. Test representative sourcing questions. |
| Editor | Finalize about, ownership, editorial standards, ranking, sponsorship, privacy, cookies, terms, correction process, accessibility and data licences with the operator. | Every live form links to the applicable notice. Paid placement is visibly labelled. Archive approved policy versions. |
| Analytics | Measure searches, no results, filters, comparison changes, supplier clicks, quote steps, response, claims, alert confirmation and waitlist conversion. Include WhatsApp only if enabled. | Validate one event per action. Exclude personal form contents and raw contact details from analytics. Test consent and opt-out states. |
| Analytics | Create reports by market, family, source and device. Connect the chosen webmaster and analytics properties after domain verification. | Report visits, qualified leads, response time, no-result rate and price freshness. Record baselines before setting growth targets. |

## 9 · Pilot and release the directory

Launch the working directory once the checks pass. Keep unready functions unavailable. Written go or hold decision, verified public health and a tested rollback path.

| Owner | Task | Acceptance test |
|---|---|---|
| QA | Exercise all 166 existing routes and every added launch route, API, download and redirect. Test empty states, invalid input and unsupported URLs. | Zero failed critical journeys or private data exposures. All 148 form locations resolve to a tested workflow or are explicitly disabled. |
| QA | Test phone, tablet, desktop, keyboard, screen reader, zoom, both themes and slow connections. Check all tiers of the mobile price comparison. | Record evidence for search to supplier, quote and reply, alert and opt-out, claim and moderation, calculator and download. |
| Engineering | Rehearse database recovery, mail outage, feed outage, delayed job, permissions checks and reversal to the prior release. | The old release serves valid data after rollback. Queued requests remain traceable and are delivered at most once. |
| Operations | Run a closed pilot with consenting suppliers and buyers. Proposed sample is three suppliers and five buyers across at least two countries. | Each pilot journey has an observed result and any blocking issue has a retest. No real leads go to unconfirmed recipients. |
| Operations | Connect the approved domain to the Hostinger reverse proxy with TLS and redirects. Retain loopback for the application. Remove preview-only restrictions solely on approved routes. | Verify external HTTPS, certificate renewal, uptime check, redirects, sitemap, private access and sender delivery. Keep audit and drafts off public indexes. |
| Product | Review uptime, error rate, broken outbound destinations, undelivered requests, consent and search performance after 24 hours, seven days and 30 days. | Assign owners to regressions. Pause affected features if results are unreliable and publish corrections where appropriate. |

## 10 · Optional paid supplier plans

Offer paid business tools only after buyer and supplier workflows are stable. A complete billing lifecycle passes in a sandbox before any real charge.

| Owner | Task | Acceptance test |
|---|---|---|
| Product | Choose free and paid entitlements, currency, invoice issuer, taxes, trial, cancellation and refund rules. Treat reference prices as research only. | Signed rate card and entitlement matrix. Keep the pricing page informational until approval. |
| Backend | Implement plan selection, hosted payment, verified payment events, renewal, failed-payment handling, downgrade, cancellation, refunds and downloadable invoices. | Replay an event without double billing. Failed or cancelled payments cannot grant lasting paid benefits. |
| Frontend | Add clearly identified sponsor placement, reporting and campaign dates. Keep organic rankings in a separate data path. | Compare a sponsored and unsponsored test result. Commercial status must not change price order or verification. |
| Operations | Reconcile provider events with invoices and run a customer-support exercise for cancellation and refund. | Finance can trace payment, entitlement and correction. Keep charging disabled if any discrepancy remains. |

## 11 · Optional market and commerce pilots

Test international demand and decide whether direct retail justifies a separate release. One measured pilot, documented coverage gaps and a decision to expand, hold or stop.

| Owner | Task | Acceptance test |
|---|---|---|
| Data | Evaluate a UAE supplier-origin pilot alongside the source’s 14 countries. Confirm actual sellers, sample access, dispatch terms and usable prices. Treat delivery markets separately. | Publish only evidence-backed coverage. Link existing India records where relevant without conflating the two markets. |
| Editor | Pilot English and Arabic versions of the highest-intent pages with regional terminology, right-to-left layouts, currency, unit and date conventions. | Native review and working language switch on every translated pair. Keep unreviewed versions unpublished. |
| Product | Use waitlist evidence to decide whether any of the eight concepts should become sellable SKUs. Confirm ownership, product documentation, costing, fulfilment and returns. | Approve an explicit merchant and product scope or keep the catalogue in interest-only mode. A waitlist never becomes an order. |
| Engineering | If retail is approved, estimate a separate release for stock, cart, checkout, payment, dispatch, tracking, cancellations, refunds and support. | Document real order acceptance tests and staffing before committing to dates. No live orders are assumed in this 16-week plan. |
