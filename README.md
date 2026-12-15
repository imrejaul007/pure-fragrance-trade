# Pure Fragrance Trade

[Audit fixes, verification and launch controls](AUDIT-FIXES.md)

A server-rendered fragrance directory for buyers, suppliers and reviewers. The service uses Python and two dedicated SQLite files. The brand mark and photography are local. The public deployment default is a private loopback preview.

[Release coverage and outstanding decisions](RELEASE.md) · [Original task list and acceptance criteria](PLAN.md) · [New logo](web/assets/mark.png)

## Run locally

Use a clean virtual environment with Python 3.12 or later. The unit tests and seed command use the standard library.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python directory.py seed
python directory.py tick
gunicorn --bind 127.0.0.1:18643 directory:application
```

Run `bash deploy/check.sh` against a temporary database. To include the browser suite, install Playwright 1.51.0 and its Chromium build in the test environment and set `BROWSER_TEST=1`. Set `CHROMIUM` if using a local browser binary. The suite uses an isolated HTTP fixture on loopback port 8133. Never use deployment credentials in the test runner.

## Data and rights

The initial catalogue contains 61 active and four historical records, 30 oils, 499 price observations and 4,156 legacy internal links. The original route inventory in data/pages.json has 164 entries. Device drafts and the internal audit bring the baseline to 166. The old web/pages and web/components templates are retained solely to rebuild the baseline for the audit. The portal renders the current pages from catalogue records and editorial.json. It does not publish raw baseline assets or execute their scripts on the new storefront.

The supplier and usage-rate downloads preserve their original attribution and licence metadata. Source [FragranceOils.com](https://fragranceoils.com/data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The portal adapts field labels and filters active suppliers. Historical price records are purchasing research, with no new licence granted. Recheck permissions before syndicating prices. Supplier marks and linked content belong to their owners. Text was independently rewritten with AI assistance. The mark and studio illustration were generated for this release. Fonts are local system fonts. No permission to claim third-party verification, stock, or safety approval is inferred.

## Hostinger release

Run `bash deploy/install.sh` from the verified Git checkout as root on the designated Ubuntu server. The installer builds a separate release, runs isolated tests, backs up the existing catalogue and operational data, seeds the catalogue, then switches the current symlink and checks the web service and timers. It does not edit a shared reverse proxy or DNS. The deployment writes its commit to REVISION. Routes under /account, /supplier and /admin require the appropriate session. /audit.html requires an administrator. /healthz returns aggregate counts.

Paths are /opt/pure-fragrance-trade/current, /var/lib/pure-fragrance-trade/directory.sqlite3 and /var/lib/pure-fragrance-trade/operations.sqlite3. The private operations database contains accounts, consent, cases, messages, evidence and revisions. Reseeding the catalogue never clears that file. Both services use a dedicated OS user. Keep /etc/pure-fragrance-trade.env readable only by root and restart the web service after configuration changes.

- Set PFT_ORIGIN to the approved HTTPS origin, PFT_OPERATOR to the operator name and PFT_SUPPORT to the approved address. Set PFT_PUBLIC=1 only after launch review. Publish the upstream through a TLS reverse proxy to 127.0.0.1 port 18643. Enforce the canonical hostname and validate trusted proxy headers at the edge. Do not expose SQLite, operational paths or staging through a web root.
- Mail uses PFT_SMTP_HOST, PFT_SMTP_PORT, PFT_SMTP_USER, PFT_SMTP_PASSWORD and PFT_SENDER with STARTTLS. Test a controlled recipient before accepting outside traffic. Offline requests are held and expire without automatic replay. Reissue verification links after configuration. Never put these settings in Git or chat.
- Bootstrap only after independently verifying the operator. As the service user with PFT_DB set, run `python maintenance.py grant account@example.org` for a registered, verified address. This invalidates its sessions. Use a second verified reviewer for approvals. There is no default password.
- Optional hosted billing uses PFT_STRIPE_SECRET, PFT_STRIPE_PRICE, PFT_PLAN_DESCRIPTION and PFT_STRIPE_WEBHOOK. Point signed subscription events at /billing/webhook. Live mode additionally requires PFT_CHARGES=approved and public launch configuration. PFT_SPONSORS=approved controls dated placements separately. Leave both off pending an end-to-end sandbox exercise and terms.
- A five-minute timer checks price thresholds, processes the mail queue and validates trusted local files named inbox/SUPPLIER-SLUG.csv under the data directory. Publish source files atomically. The expected columns are sku,scent,pack,price_usd,checked,url,status. Dates use YYYY-MM-DD. Packs use oz or fl oz. Human approval is required. Check /admin for invalid feeds and /admin/offers to approve or withdraw. Historical rows cannot trigger alerts.

## Recovery

The hourly systemd timer stores paired, integrity-checked local snapshots under /opt/pure-fragrance-trade/backups/hourly for three days. Pre-release copies are separate. Arrange a separate encrypted off-host destination before taking real leads. Test a restore to a new directory, validate both files, verify the known lavender row and compare enquiry counts. For a code rollback stop the timers and app, switch current to the preceding verified release, restore matching unit files, reload systemd and retest health. Keep the operations file and all new submissions intact. Restore a database only after reconciling any later writes and taking another snapshot. Never roll back customer activity as a side effect of a code change.

## Deployment verification

After installation, compare the installed revision to the intended checkout. Check the timers, both databases and the live loopback response with the dedicated verification command.

```sh
bash deploy/verify.sh
```

The verification command does not create accounts, submit quotes or send mail. A successful local result does not establish public DNS or HTTPS availability. Mobile and desktop captures of the home, directory, lavender and shop pages are available in the directory-previews artifact on successful GitHub Actions runs for 14 days.
