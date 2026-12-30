# Pure Fragrance Trade

[Acceptance register for all 72 tasks](ACCEPTANCE.md) · [Audit fixes, verification and launch controls](AUDIT-FIXES.md)

A server-rendered fragrance directory for buyers, suppliers and reviewers. The service uses Python and two dedicated SQLite files. The brand mark and illustration are local. The public deployment default is a private loopback preview.

[Release coverage and outstanding decisions](RELEASE.md) · [Original task list and acceptance criteria](PLAN.md) · [New logo](web/assets/mark.png)

## Checking outstanding work

Run `node tools/phase-report.mjs` from the repository root with Node 22 or later to list the owner and status of each outstanding item across phases 0–11. Add `--json` to include the evidence and remaining requirements. This reads the register and checks its totals. It does not repeat the original tests or approve a launch.

Run `node trade-storefront/check.mjs` for isolated preview and simulated public builds. The test uses a reserved example domain and checks the transition back to private mode. With Node installed, the browser suite also checks storefront filters, product selection and quotation comparison in English and Arabic. These checks do not contact the external enquiry desk.

## Buying and review tools

- `/research` shows the coverage of the current directory by listed country, with original profile dates, reported minimums, enquiry availability and current pack evidence. Country counts describe the directory only.
- `/faq` searches directory answers, scent briefs and up to 15 guide questions. Each answer links to its supporting page. Only eligible guides contribute answers. Filtered results remain outside the sitemap.
- `/listing-dispute` lets a verified account raise an ownership or listing issue. Assign a separate reviewer in the claims queue. The reviewer records a decision without changing ownership. A real access change requires separate review.
- English and Arabic quote forms support editing without JavaScript. The delivery filter and routing logic use the same country aliases. A general worldwide shipping claim does not establish delivery to a specific country.

## Run locally

Use a clean virtual environment with Python 3.12 or later. The unit tests and seed command use the standard library.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash deploy/images.sh
python directory.py seed
python directory.py tick
gunicorn --bind 127.0.0.1:18643 directory:application
```

Run `bash deploy/check.sh` against a temporary database. To include the browser suite, install Playwright 1.51.0 and its Chromium build in the test environment and set `BROWSER_TEST=1`. Set `CHROMIUM` if using a local browser binary. The suite uses an isolated HTTP fixture on loopback port 8133. Never use deployment credentials in the test runner.

Install ImageMagick with WebP support on the build host to generate 480 and 768 pixel versions of the studio illustration. The browser suite requires both. Without the tool the server installer retains the 1200 pixel original. Build before launching the server so its asset list includes the generated files.

## Supplier verification

Staff with source access can download /admin/supplier-review.csv from the sources desk. Preserve a private original. Review a copy in text mode so dates and identifiers stay intact. Work through undated listings first. Separate sample terms, dispatch, minimum quantity, applications and shipping coverage. A link check alone cannot establish any of those facts.

Keep the first nine columns unchanged. Enter confirmed, unknown, correction or hold in finding. Record the actual observation date (YYYY-MM-DD), public HTTPS evidence URL, accountable reviewer and a short explanation in the remaining columns. Never include private correspondence, signed links or contact details. Use the existing moderated profile revision process for corrections.

Run `python supplier_review.py original.csv reviewed.csv` outside the shared repository. The checker rejects missing fields, duplicate decisions, changed evidence and future dates. Exit 2 indicates unresolved rows, including paused profiles. Exit 0 means the worksheet is complete with no flagged exceptions. Neither outcome publishes or verifies seller data. Keep both files private.

## Data and rights

The initial catalogue contains 61 active and four historical records, 30 oils, 499 price observations and 4,156 legacy internal links. The original route inventory in data/pages.json has 164 entries. Device drafts and the internal audit bring the baseline to 166. The old web/pages and web/components templates are retained solely to rebuild the baseline for the audit. The portal renders the current pages from catalogue records and editorial.json. It does not publish raw baseline assets or execute their scripts on the new storefront.

The supplier and usage-rate downloads preserve their original attribution and licence metadata. Source [FragranceOils.com](https://fragranceoils.com/data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The portal adapts field labels and filters active suppliers. Historical price records are purchasing research, with no new licence granted. Recheck permissions before syndicating prices. Supplier marks and linked content belong to their owners. Text was independently rewritten with AI assistance. The mark and studio illustration were generated for this release. Fonts are local system fonts. No permission to claim third-party verification, stock, or safety approval is inferred.

## Hostinger release

For a host without a Git checkout, use the pft-release artifact from a successful main push. Match the commit in the archive filename and REVISION to the selected run. Check the archive digest against the SHA-256 printed by the packaging step, then run `sha256sum --check SHA256SUMS` and extract to a new empty directory outside any Git tree. Run the same installer there. The archive contains both browser-tested renditions and excludes live databases and settings. The packaging step extracts a copy and tests seed and maintenance against disposable data. Retention is 14 days. An artifact alone does not indicate a server deployment.

The Git installer refuses tracked edits and stages the application from the committed tree. Ignored assets and local overrides are excluded. Install ImageMagick on the VPS for smaller WebP files. The verification script compares each available image with its loopback response and checks the advertised srcset.

Run `bash deploy/install.sh` from the verified Git checkout as root on the designated Ubuntu server. The installer builds a separate release, runs isolated tests, backs up the existing catalogue and operational data, seeds the catalogue, then switches the current symlink and checks the web service and timers. It does not edit a shared reverse proxy or DNS. The deployment writes its commit to REVISION. Routes under /account, /supplier and /admin require the appropriate session. /audit.html requires an administrator. /healthz returns aggregate counts.

Paths are /opt/pure-fragrance-trade/current, /var/lib/pure-fragrance-trade/directory.sqlite3 and /var/lib/pure-fragrance-trade/operations.sqlite3. The private operations database contains accounts, consent, cases, messages, evidence and revisions. Reseeding the catalogue never clears that file. Both services use a dedicated OS user. Keep /etc/pure-fragrance-trade.env readable only by root and restart the web service after configuration changes.

- Set PFT_ORIGIN to the approved HTTPS origin, PFT_OPERATOR to the operator name and PFT_SUPPORT to the approved address. Set PFT_PUBLIC=1 only after launch review. Publish the upstream through a TLS reverse proxy to 127.0.0.1 port 18643. Enforce the canonical hostname and validate trusted proxy headers at the edge. Do not expose SQLite, operational paths or staging through a web root.
- Mail uses PFT_SMTP_HOST, PFT_SMTP_PORT, PFT_SMTP_USER, PFT_SMTP_PASSWORD and PFT_SENDER with STARTTLS. Test a controlled recipient before accepting outside traffic. Offline requests are held and expire without automatic replay. Reissue verification links after configuration. Never put these settings in Git or chat.
- Bootstrap only after independently verifying the operator. As the service user with PFT_DB set, run `python maintenance.py grant account@example.org` for a registered, verified address. This invalidates its sessions. Use a second verified reviewer for approvals. There is no default password.
- Optional hosted billing uses PFT_STRIPE_SECRET, PFT_STRIPE_PRICE, PFT_PLAN_DESCRIPTION and PFT_STRIPE_WEBHOOK. Point signed subscription events at /billing/webhook. Test credentials grant entitlements only while the application is private. Live mode additionally requires PFT_CHARGES=approved and public launch configuration. PFT_SPONSORS=approved controls dated placements separately. Leave both off pending an end-to-end sandbox exercise and terms.
- A five-minute timer checks price thresholds, processes the mail queue and validates trusted local files named inbox/SUPPLIER-SLUG.csv under the data directory. Publish source files atomically. The expected columns are sku,scent,pack,price_usd,checked,url,status. Dates use YYYY-MM-DD. Packs use oz or fl oz. Human approval is required. Check /admin for invalid feeds and /admin/offers to approve or withdraw. Historical rows cannot trigger alerts.

## Recovery

The hourly systemd timer stores paired, integrity-checked local snapshots under /opt/pure-fragrance-trade/backups/hourly for three days. Pre-release copies are separate. Arrange a separate encrypted off-host destination before taking real leads. Test a restore to a new directory, validate both files, verify the known lavender row and compare enquiry counts. For a code rollback stop the timers and app, switch current to the preceding verified release, restore matching unit files, reload systemd and retest health. Keep the operations file and all new submissions intact. Restore a database only after reconciling any later writes and taking another snapshot. Never roll back customer activity as a side effect of a code change.

## Deployment verification

After installation, compare the installed revision to the intended checkout. Check the timers, both databases and the live loopback response with the dedicated verification command.

```sh
bash deploy/verify.sh
```

The verification command does not create accounts, submit quotes or send mail. A successful local result does not establish public DNS or HTTPS availability. Mobile and desktop captures of the home, directory, lavender and shop pages are available in the directory-previews artifact on successful GitHub Actions runs for 14 days.

## Release controls and follow-up

- Open /admin/visibility for origin, operator, support, SMTP, reviewer capacity, timer freshness, data holds, message reconciliation and eligibility counts. Values are configuration and queue checks. They do not establish external delivery or indexing.
- /admin/sources and /admin/pack-review.csv are restricted to pricing staff and administrators. Each historical row has a disposition. The research date records when public search extracts were compared. Cached content may be older. Candidate names can be different blends. An exact pack and price coincidence does not establish SKU, formulation, stock, source date or permission. Prices are integer USD cents. A 25 lb pack is 400 oz by mass. A link may open a different default size. Confirm the exact variant independently before submitting an approved feed.
- In data/source-checks.json each dated observation is limited to its linked scope. The original profile date is independent. A hold excludes the profile from the sitemap, pauses new direct requests and excludes its offers from current rankings. After a fresh review, update the source record and remove the hold in a reviewed release. The original licensed snapshots are unchanged.
- Set PFT_EXPECTED_FEEDS to a comma-separated list of supplier slugs if a feed is expected before its first arrival. Missing and rejected files remain visible on /admin. Repeated scheduled reads preserve prior decisions. A corrected batch must contain a material change or be deliberately submitted by staff.
- The queue separates SMTP acceptance, confirmed delivery and ambiguous sends. Reconcile trusted provider reports against Message-ID in /admin/messages. Use a local CSV with the header message_id,outcome and one of delivered, bounced or complaint. Use bounced only for a confirmed permanent failure. Run `python maintenance.py mail-receipts /secure/provider-report.csv` as the service user against the correct database. Import only authenticated, independently verified reports. The import is atomic. Repeating the same receipt is safe. Bounces and complaints suppress the address. Ambiguous sends require investigation before sending anything further. Offline and expired verification requests are never replayed automatically.
- Each new backup contains a manifest with SHA-256 hashes and table counts. `python maintenance.py restore-check /path/to/backup` uses a private temporary directory and leaves live data untouched. Both read transactions open before copying begins. This is not a distributed transaction across the two databases. Store an encrypted copy with its manifest away from the host under separate access controls. The manifest is for corruption detection and must be protected with its files.
- `bash deploy/verify.sh` verifies the service and rehearses a recent backup on the host. For an independently reachable public release only, set PFT_ORIGIN to the approved origin and run `python launch.py` externally. This read-only probe checks crawler rules, sitemap destinations and exclusions, rendered canonical URLs, headings, JSON-LD presence and representative noindex responses. It exits nonzero on unexpected results and does not send mail, publish anything or submit a sitemap.

## Staff workflows

- In /admin/visibility, select an oil or policy, add a decision and evidence, then set the review deadline. A second reviewer must publish the change. Release text is visible to readers. Keep private notes out of this field. A hold or an expired release removes search eligibility. Withdrawing a revision returns to the previous effective version or base rules.
- The /admin/enquiries and /admin/claims queues support named assignment and an overdue view after 48 hours. The matching desk can suggest an active team for an unassigned quote. A verified account with a matching email can approve in its own thread. Guests need a working mail connection to receive a one-use link. A new suggestion cancels the previous one. An expired, declined or unconfirmed suggestion sends no request to a supplier. Previously routed requests keep the original recipient.
- Organic results and submissions remain independent of paid status. Only verified owners can manage the hosted billing portal or download paid aggregate activity. The subscription must be active with a matching paid period. Provider test and live events use separate plan views. Prior billing records need reconciliation before a new checkout. Check /admin/billing for late invoices, plan changes, duplicate subscriptions and refund reviews. Issue any authorized refunds in the provider dashboard. Never treat a hosted checkout redirect as a receipt.
- Market research is separate from authorized offers. The 124 Arabic pilot pages include all baseline supplier, country, family and oil detail pages. The UAE research page is /ar/uae. Supported directory and price filters survive language changes. The quote form includes Arabic preview, editing, consent and receipt. Account and supplier administration remain in English. Arabic pages stay out of the public search index pending review.

## Optional off-site recovery

The hourly unit always creates a local SQLite pair first. To opt in, install Restic on the host and provision a dedicated encrypted repository under separate access control. Set PFT_OFFSITE=enabled, RESTIC_REPOSITORY and RESTIC_PASSWORD_FILE only in the root-owned /etc/pure-fragrance-trade-backup.env service configuration. Use a private password file accessible to the backup service outside protected home directories. Store remote credentials separately from the application environment. Leave this feature unset without an authorized destination.

After each successful copy, the job reports its snapshot ID. During the first UTC hour it also restores a temporary copy of the latest tagged snapshot and compares file hashes, row counts and SQLite integrity. To check a specific snapshot, run `python offsite.py check SNAPSHOT_ID` under the configured backup environment. The recovery test never overwrites live data. Configure remote retention independently. Provider transport is simulated in tests. An operator still needs to demonstrate recovery from the actual remote account.

[Restic repository setup](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html) · [Restore procedure](https://restic.readthedocs.io/en/stable/050_restore.html) · [Stripe event reference](https://docs.stripe.com/billing/subscriptions/webhooks)


## Catalogue, privacy and billing checks

- Supply the complete baseline on every seed. Retain explicit delisted records. Keep the activity and catalogue paths separate. A partial catalogue fails before the existing import is replaced.
- Read /api/prices and /api/prices.csv with identical filters, page and limit. Capture X-Result-Version from the first response. Include it as the version parameter on subsequent pages. HTTP 409 means the results changed and the client should restart. X-Total-Count covers all matches before slicing. An available history query omits superseded offers. See [release tests](tests/test_release_guard.py).
- Closed requests need a recorded handoff to remain in a supplier inbox. The migration records existing routed, answered and follow-up threads. Earlier closed conversations without routing evidence stay private to the buyer and staff. Check the original activity log before any manual recovery.
- A new sponsored request needs explicit campaign approval, an eligible subscription, a matching paid period in the provider ledger and the sponsorship switch. The public site excludes test subscriptions. Review any legacy independently approved sponsorships before enabling that switch. Filtered searches omit placements entirely. No card data is collected by the application.
- A database outage returns HTTP 503 and Retry-After. Before opening a public origin, inspect every sitemap URL with the read-only launch probe. The automated fixture is separate from a live origin.
### Alternative public-key archive

Use this alternative only with the Restic option disabled. The hourly timer rehearses the local copy before retention. For encrypted off-host backup install GnuPG, tar and rclone. Use a separate root-only file at /etc/pure-fragrance-trade-backup.env. Set PFT_BACKUP_PUBLIC_KEY to a public key file in /etc, PFT_BACKUP_FINGERPRINT to its independently checked full encryption fingerprint, PFT_BACKUP_CONFIG to the protected rclone configuration path and PFT_BACKUP_REMOTE to the approved remote and directory. The service must be able to read the configuration and may not write under /etc. Use a dedicated destination with restricted read and create permissions, no delete privilege and its own retention policy. Leave all four settings absent until an off-host recipient is approved. A partially configured archive job fails visibly.

Keep private decryption keys only with the recovery team. The remote upload is immutable and the downloaded ciphertext is hashed before success. A failed remote check leaves the local backup intact. Alert on a failed timer job or more than 90 minutes since a verified remote copy. No remote has been selected in source control.

On a trusted, separate recovery host retrieve an approved archive, decrypt to a new private directory and check the three expected files. Run `python maintenance.py restore-check /path/to/restored` before any cutover. Rehearse with mail and billing disabled. Confirm the newest ticket, invoice, supplier and offer and record the measured recovery time. Restore live data only with the operator's explicit recovery decision, after preserving post-backup requests.

## December release checks

- Consult the [source register](PROVENANCE.md) before publication. The original datasets appear under /data. Check /api for field definitions, attribution, counts and SHA-256 fingerprints. Both /api/suppliers and /api/suppliers.csv support the same pagination and version checks as price queries. Follow the next link as provided. Restart on HTTP 409.
- Keep the public price CSV disabled until the operator records distribution permission. Set PFT_PRICE_EXPORTS=approved only after review. The private preview can still reconcile the files. Review rights to display observations and offer read-only JSON independently before public launch.
- The /admin/reports dashboard and /admin/traffic.csv support days=1, 7, 30 or 90. Markets describe listing locations or selected filters. Consent is required for traffic counts. These daily totals cannot identify a visitor or establish where a buyer lives.
- Run `bash deploy/rehearse.sh` to exercise a disposable installation with no mail, billing or public settings. A service user can provide the directory containing both SQLite files to test upgrade compatibility. The test reads copies and checks the row counts before removing the temporary directory.
- For the original six-table build only, use `bash deploy/install.sh --catalogue-only-upgrade` from the verified checkout. This checks the original schema, tests the migration on a copy and creates an empty operations file exclusively. It refuses to initialize over existing operations data or a newer release. If the bootstrap succeeded and a later step failed, use the ordinary upgrade command on retry after inspecting the existing pair.
- The installer saves deployed unit files and the prior release path. It drains the workers before snapshotting both databases. A migration error before restart restores the stopped pair. Once the service is started, a failed check retains the current databases to protect new requests. Review the failure before a code rollback. Run `bash deploy/verify.sh` after a successful install to verify the revision, timers, SQLite integrity, recent backup, private crawler settings when restricted, bilingual pages and exports.

## Buyer research and staff review

- Use /research and /ar/research for country counts and price evidence. The delivery column includes all suppliers naming the destination. Other columns use the listed business location. The research API supports a country filter at /api/research?country=India.
- Use /faq and /ar/faq to search buying questions. The English answers link to guides and oils eligible for publication. Each held article or oil still needs its own decision. The FAQ API accepts q and lang at /api/faq?lang=en&q=sample.
- Pricing staff and administrators can review the weekly workload at /admin/sources and download /admin/weekly-review.csv. Each exact product code is due seven days after its observation. The worker recalculates the count on every run. A review does not alter a price. Submit a fresh observation through the existing import and independent approval process.
- The private release check reads the currently listed supplier and country routes. It verifies successful responses, crawler restrictions, both job timestamps and the latest paired snapshot. A sample price is part of new backup manifests. Older manifests remain supported.

## Editorial and supplier review

The operations migration to version 7 adds a private editorial record linked to each new draft or proposal. At /admin/content save a private draft, check the preview and reopen the latest version to submit it. The byline, update, review window and public source can appear on the site after publication. Briefs and technical notes stay in staff views. Another qualified staff member checks the exact revision before the editorial decision. A change to the text requires a new check. Scheduled releases check reviewer access again. Withdraw an update to restore the previous applicable revision.

A supplier can track reviewed links under /supplier/documents. Only submit permanent public HTTPS URLs without credentials, query parameters or fragments. Before approving a link in /admin/media, inspect its contents, publication rights, product code and expiry. A link disappears when there is no matching published SKU, its review date passes or the listing is held.

## Upgrade rehearsal

Run `bash deploy/rollback-drill.sh /path/to/previous-release` from a trusted candidate checkout. This exercises the prior code, the candidate, a code rollback and a return to the candidate. The drill uses a temporary catalogue and operations database with fictional enquiries. It checks receipt counts, preserves both requests and restores a backup. The installer runs this drill before stopping an existing two-store release. CI runs both sides with the current checkout. An actual server rollback still requires an operator decision and review of writes since installation.

## Reading evidence and reports

- Compare the original `min_order_qty` with `minimum_type`, `minimum_quantity` and `minimum_unit` in the supplier API or CSV. For example, `/api/suppliers?moq=1000+g` also matches an explicit 1 kg minimum. Missing quantities stay blank in CSV and null in JSON. Read the original terms for ranges, unqualified ounces, order values and sample tiers.
- Check each guide's source scope in `/api/guides` and on the page. A draft can be read without being eligible for search. Under `/admin/visibility`, compare the eight oil questions against the linked pack records and [review notes](OIL-REVIEW.md). A legacy environment list cannot approve a held page.
- Open `/admin/reports` or download `/admin/operations.csv?days=7` with staff access. Choose 1, 7, 30 or 90 UTC calendar days including today. Requests and messages are grouped by creation time. First replies are measured from submission and from routing. An empty average indicates no qualifying reply. Overdue assignments and price status describe the snapshot at export time. A sent message needs a separate delivery receipt.
- Run `env -i PATH="$PATH" python3 rollback_drill.py /path/to/prior` with trusted previous application code for an isolated check of a restored database pair. The installer checks the previous two-store release before stopping the service. The [CI checks](deploy/check.sh) use the checked-out version on both sides. Use the separate rollback script above to test new writes across a reversal.

## Incident response and form recovery

Set `PFT_ON_CALL` to the address of an active, verified administrator to opt into staff alerts. Leave it unset until cover is agreed. The worker checks this account again before sending. Removing the account, disabling it or changing the duty address invalidates queued notices for the former recipient.

The worker counts open cases more than 48 hours past their last change, due pack reviews, feed incidents and delivery failures recorded against messages created in the past 24 hours. With working mail it queues at most one notice per category, duty address and UTC date. The message contains a count and a staff link. Check the live queue before acting. Cases stay open until staff handle them. If mail is offline, use the Duty review entry on the admin dashboard.

1. Check overdue claims, disputes, enquiries and corrections. Assign an active reviewer and check the due time in UTC. A dispute must have an independent reviewer.
2. Open the source desk for invalid, missing, stale, rejected or withdrawn feeds. Retain the previous dated record while checking the variant and unit. Follow the normal approval process for corrections.
3. Reconcile uncertain delivery with the provider before resending. Check the staff outbox after changing duty cover.

The public request forms render ordinary validation errors in the original form. Correct the indicated field and check consent again. A suspended quote recipient requires a fresh preview. Input recovery is limited to the returned HTML. For a connection failure, check the account or receipt before repeating the request.

## Supplier evidence and public crawl

`buyer_summary` and `buyer_summary_ar` are derived from each active listing and visible pack records. The profile, API and CSV share these values. A publication or withdrawal that changes a summary changes the supplier result version. Restart pagination on HTTP 409. Original licensed downloads remain unchanged.

Run `python launch.py` against the approved public origin only. It verifies distinct title text, headings, social URLs and descriptions, metadata, canonicals and structured data. It checks internal fragments and whether each sitemap page can be reached from the home page by following canonical links. It reports maximum depth and distinct internal page pairs. This probe only measures the advertised pages and designated exclusion samples.

## Private staging on the VPS

From a trusted checkout run `sudo bash deploy/check-staging.sh` after installation. The script locks out concurrent upgrades and runs a temporary service pinned to the active release. It uses a separate dynamic user, two temporary databases and a private Unix socket. It does not load the application's environment file. Only Unix sockets are permitted. There is no mail worker, provider connection or TCP listener.

The check submits a fictional enquiry twice, requires one matching ticket in staging and zero in the installed operations store, then stops the unit and verifies removal of runtime files. Production queries use read-only SQLite connections. The template remains available for another run. A changed installed template must be reviewed before replacing it. This technical test provides no evidence of a real buyer or supplier pilot.
