# Release review | Pure Fragrance Trade

[Task-by-task evidence and outstanding decisions](ACCEPTANCE.md)

**Disposition — private preview.** This is the software implementation and verification record. Live commerce, operator approvals and independent external testing remain open. The original acceptance criteria are preserved in PLAN.md. No external emails or real transactions are needed to run the tests.

| Phase | Implemented in this release | Work remaining for acceptance |
|---|---|---|
| 0 · Scope | Brand, original assets, route inventory, licence notes, removal archive and USD methodology | Operator, domain, related companies, named contacts, rights sign-off and response owners |
| 1 · Platform | Dedicated SQLite catalogue and activity store, migrations, isolated fixture test, automated checks, release rollback, local hourly backups and optional encrypted off-site replication | Separate always-on staging host if needed, encrypted off-host destination, recovery targets and monitored recovery exercise |
| 2 · Interface | Shared responsive templates, search, keyboard navigation, theme control, error and empty states, local illustration and new mark | Human screen reader, zoom and visual sign-off across devices |
| 3 · Directory | 61 profiles, 14 country pages, ten families, conditional summaries, multi-filter queries, applications and correction intake | Scoped observations now cover all 61 records. Confirm trading terms separately, especially for 19 originally undated shops. Confirm dispatch, application and samples independently. Unknown fields remain unknown |
| 4 · Offers | 499 dated observations, 92 seller and scent pairs, weight and volume separated, group ranks, delivered estimate, historical records, preview, withdrawal, approved local source intake and alerts | Confirm candidate matches against actual SKU evidence, merchant feed permissions, independent anomaly review and current price checks |
| 5 · Resources | 15 rewritten guides and examples, ten scalable studies, eight concepts, seller comparison, 15 presets, 15 reference rows, downloads and editorial revisions | Specialist reviews, named approvals, scheduled release dates for reviewed copy, current source documents and claim clearance. No formula has approval for use |
| 6 · Buyer | Sign-in, verification, recovery, saved views, request references, replies, thresholds, separate opt-ins, buyer-approved supplier matching, export and deletion requests | Sender and domain, trusted provider receipt export, email journey with controlled recipients, confirmed recipients for unassigned requests. Account erasure requests are manually reviewed |
| 7 · Workspaces | Organization-scoped leads, claims, access controls, proposed listing edits, media links, CSV approval, anomaly flags, scheduled editorial releases, team invitations, priced replies and withdrawal, staff history, assigned cases and overdue views | Operator and supplier ownership approvals, document inspection, escalation duty roster, dispute pilot. Private files are not uploaded |
| 8 · Discovery | Origin-gated indexing, canonical URLs, schema, XML, noindex controls, dated policy releases, review queues, trust pages and optional aggregate counts | Production crawl, individual decisions on eight held oils, policy approval, Search Console and real market reports. No external pixels activated |
| 9 · Release | Test suite, release identifier, loopback checks, service definitions and recovery scripts | DNS, TLS, external uptime checks, monitored rollback, five consenting buyers and three supplier participants, 24-hour, seven-day and 30-day reviews |
| 10 · Supplier plans | Owner-only hosted billing, invoice access, paid export controls, event reconciliation, sponsor dates and consented impressions | Commercial terms and provider configuration, invoice, entitlement, payment, refund, downgrade, tax and reconciliation exercises. Live charging disabled |
| 11 · Market pilots | English directory, 124 Arabic RTL pilot routes, three UAE merchant observations and confirmed interest reporting | Native Arabic review, full translation, verified UAE sellers, AED packs, dispatch evidence and demand review. No purchase, fulfilment or returns system is enabled |

## Evidence from the December follow-up

- **Directory and markets.** All 61 active profiles retain the published minimum and have a dated source link in both languages. The [country checks](tests/test_pilot.py) reconcile the 14 markets separately from shipping destinations. The 499 imported pack records are historical. No current merchant price was established by the rehearsal.
- **Search and editorial.** The [oil review](OIL-REVIEW.md) records a separate hold for each of eight pages. The [guide tests](tests/test_guide_evidence.py) compare 15 visible source lists with structured citations. All ten concentrate studies have review questions and arithmetic checks. Specialist approval remains open.
- **Pilot.** [Five fictional buyers and three fictional suppliers](tests/test_operations_report.py) exercise duplicate submissions, access controls and replies across two markets. The test sends no external mail. The [operations report](reporting.py) separates receipt status from sent mail and current workload from period totals.
- **Recovery.** A local check with the earlier application code from `ae97b85` and disposable stores verified the restored reference price, one held receipt and five endpoints. A separate upgrade, rollback and return preserved two enquiries and their individual receipts. The local private crawl checked 313 pages. These exercises do not establish the revision, uptime or timer state on Hostinger.

## Verification

The 17 December changes add two routes to the public-mode test crawl. The test data contains 143 eligible pages when all guide drafts are enabled. The actual sitemap depends on operator settings, suspensions and dated decisions. The [research view](research.py) reports historical and current coverage separately. The [browser tests](tests/browser_smoke.py) check the FAQ filter and fragments, country totals and English and Arabic quote edits without JavaScript.

The installer now runs [host verification](deploy/verify.sh) before reporting success. It checks the web service and each timer separately, recent job execution, database integrity, the most recent hourly backup, eleven pages and hashes of all deployed assets including WebP variants. A failure before first startup preserves the partial stores in the release snapshot. After handing control to the service manager, the installer preserves the active stores in place to avoid losing new requests. Investigate any failure before restarting or rolling back.

The [mail test](tests/test_mail_transport.py) uses a temporary certificate on loopback. Real production mail, off-site replication and host status require separate evidence. The [billing tests](tests/test_billing.py) exercise test plan isolation, failed provider responses, signed event ordering and cancellation. No provider is contacted by those tests.

Run the tests from README.md. Automated coverage includes original page links and all 148 original action placements, additional screens, permissions, verification token reuse, account export, duplicate enquiries, cross-company access, response closure, exact-pack alerts, CSV publication and rollback, synthetic signed billing events, sitemap destinations, concurrent writes, reseed preservation and restore integrity. The suite also verifies team invitation scope, revocation, publication scheduling and withdrawal. These tests use fictional local accounts. They cannot prove email deliverability, provider behaviour or operator approval.

## Data handling

Only public supporting links belong in supplier proposals. Never submit private storage URLs. A different reviewer must publish a proposed edit. A new enquiry is required to change the selected recipient. Unmatched requests remain in the directory until ownership and destination are confirmed. Merchant observations older than seven days lose current status. The original 2026 observations stay historical regardless of age. The directory has no automatic authority to make a sale on behalf of any supplier.

## Pilot decisions and exit criteria

1. Confirm operator, support, rights, privacy and domain ownership. Verify the agreed public origin and TLS proxy from an independent network. Keep the original preview private. Require successful restore and recorded operator approval before outside enquiries.
2. Recruit three consenting suppliers and five consenting buyers from at least two markets. Give each participant a separate account. Run matching, decline, reply, correction, claim, alert and opt-out flows. Match request references and mail receipts. Record incidents and repeat failed journeys.
3. Run the public probe only on the approved release. Verify canonical URLs in webmaster tools and check rendered examples, crawler access, real user experience and response rates at 24 hours, seven days and 30 days. Pause a broken feature if reconciliation fails.
4. Test hosted checkout, renewal, failure, recovery, plan changes, cancellation, invoice links and refunds in a provider sandbox. Compare the signed event history and ledger. Obtain a written rate card and refund rules before enabling charges.
5. Keep the eight product concepts in interest-only mode. Review confirmed demand, supplier rights, cost and fulfilment before authorizing a retail project. A separate retail pilot would need catalogue and stock reservation, payment reconciliation, dispatch, returns and customer support. Acceptance needs a successful order, stock contention, cancellation, partial refund, lost parcel and return exercise. No retail launch date is assumed.

## UAE research record

The market pilot links to [CandleStart](https://candlestart.com/wholesale-candle-supplies-uae), [The Scent Connection](https://www.scentconnectiondxb.com/wholesale-fragrance-oils/) and [Samawa](https://samawa.ae/products/samawa-fragrance-oil-inspired-by-mancera-rose-vanila-pfb-113-1kg). The available Samawa snapshot showed conflicting availability and delivery fees. Keep it out of active offers until directly confirmed. Neither language version is a checkout page.

## Private VPS verification · 18 December 2026 IST

- The upgrade from ae97b85 to 354da59 ran 108 server tests and a rollback exercise with two fictional enquiries. Operations schema advanced from version 6 to 7. The service remained loopback-only. The installer preserved the previous service definitions and the database pair.
- The private crawl covered 313 pages. Six served assets matched the release, both database integrity checks passed and the local restore checked a reference price. The separate public-mode CI crawl used a fixture. No public search results were measured.
- Both scheduled services reported success. Four anonymous requests to staff or account exports returned HTTP 303. The service counted 61 active suppliers and 499 historical packs awaiting review. No incoming feed files were present.
- The [on-demand QA service](deploy/check-staging.sh) from debffc7 ran against the installed application under a different UID with a private socket. Two identical enquiries produced one temporary record, zero production matches and a successful teardown. This is a technical check only.
- The post-install snapshot had zero subscriptions in total. Consequently each of the eight product concepts had zero confirmed waitlist subscriptions in this store. Keep all eight interest-only for this private release. Lack of traffic during a restricted pilot cannot establish general market demand. A future decision needs actual opt-ins, a merchant, approved documentation, landed cost, fulfilment and returns coverage.
- Local recovery does not prove off-host recovery. Domain approval, sender and duty contacts, remote storage, provider trials, supplier verification and human review are still needed. No credentials, raw records or service settings belong in this log.

## Conditional retail estimate · task 72

This planning estimate assumes one merchant, one stock location, one delivery market, one currency, up to eight approved SKUs, a hosted checkout and a single tracked carrier. It excludes multi-seller settlements, international duties, procurement lead time and provider approval time. No live order is authorised. The eight waitlist entries remain concepts.

| Work | Engineering person-days | Evidence needed to pass |
|---|---:|---|
| Stock ledger, lots and reservations | 6–9 | Two buyers request the last unit concurrently. Only one reservation succeeds. Expiry releases it once. A recalled lot cannot be reserved. |
| Cart, shipping and final price | 5–8 | Reprice after an address or quantity change. Block an unsupported destination and require acceptance of any new total. |
| Hosted payment and order creation | 8–12 | A browser return without a verified payment creates no paid order. Duplicate and delayed provider events produce one order and one inventory movement. Reconcile a payment that arrives after reservation expiry. |
| Picking, dispatch and tracking | 5–8 | Record lot and carrier reference, confirm delivery, reject a duplicate shipment and open a trace for a missing parcel. |
| Cancellation, returns and refunds | 6–10 | Cancel before dispatch and release stock. Route a shipped cancellation to returns. Quarantine returned stock. Reconcile partial and full refunds without exceeding the original payment. |
| Support, reconciliation and recovery | 5–8 | Limit each buyer to their own order. Reassign a complaint, reconcile provider totals and restore a test order without sending a second parcel. |
| Total | 35–55 | Estimate only. No production trial has run. |

**Staffing assumption.** Two engineers at four delivery days each per week provide eight person-days per week. Allow five to seven weeks for implementation and a further one to two weeks for acceptance and corrections. Budget 8–12 QA days and 3–5 operations days separately. Assign a named warehouse lead and backup, finance approver, customer support owner and incident lead before the trial. Re-estimate if the merchant, carrier or tax model changes.

**Controlled pilot.** After approval, use one authorised low-value order with an agreed spend limit and consenting recipient. Record reservation, invoice, settlement, shipment, tracking, delivery and support timestamps in private records. Reconcile the actual refund and return separately. Exercise contention and simulated lost parcels in staging. Hold new orders if stock, charges or fulfilment diverge. Preserve support and refunds for existing orders. No launch date follows automatically.
