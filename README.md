# Pure Fragrance Trade

A fragrance directory and price comparison snapshot. The application serves 164 source-mapped pages, a local drafts screen and an interactive audit. It uses its own SQLite file and exposes read-only JSON endpoints for the catalogue.

## Run and test

Use Python 3.10 or newer on Linux. The seed and tests use the standard library.

```sh
python3 -m unittest discover -s tests -v
python3 directory.py seed
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/gunicorn --bind 127.0.0.1:18643 directory:application
```

The default database is `var/pure-fragrance-trade.sqlite3`. Set `PFT_DB` to an absolute path to change it. Keep it outside the web root and Git. Seeding imports the current snapshot transactionally, rebuilds rendered pages and the link graph, and retains dated prices. The read-only HTTP process does not need write access. Browser forms save drafts on the device. They never send email, schedule monitoring, enroll users or submit quotes.

## Hostinger VPS

The installer targets systemd on Ubuntu or Debian with Python 3.10+, python3-venv, curl, util-linux and network access for pip. Install missing dependencies through the system package manager. Review the checkout before running as root.

```sh
git clone https://github.com/imrejaul007/pure-fragrance-trade.git
cd pure-fragrance-trade
sudo bash deploy/install.sh
curl -fsS http://127.0.0.1:18643/healthz
```

The installer creates the system account and systemd service `pure-fragrance-trade`, stores the database in `/var/lib/pure-fragrance-trade/directory.sqlite3` and keeps versioned code in `/opt/pure-fragrance-trade/releases`. It checks port availability before first install and backs up an existing project database before reseeding. Subsequent deployments use a fresh checkout of the desired commit and the same command. An unsuccessful upgrade health check restores the prior release and database backup. Backup copies are local. Schedule separate off-host backups before collecting production records.

The listener is private on 127.0.0.1 port 18643. The installer leaves existing domains, firewall, reverse proxies and TLS untouched. To review through SSH, forward the port to your workstation. No public domain is configured. Review image permissions and arrange a dedicated TLS host before public launch. Keep the audit, test forms and unreviewed content out of a production search index.

## Data and maintenance

- `/api/scents`, `/api/prices?scent=lavender`, `/api/suppliers?country=India`, `/healthz` and `/audit.html` use the project database.
- Edit shared HTML in `web/shell.html`, individual page bodies in `web/pages` and supplier cards in `web/components`. Browser behaviour lives in `web/assets/interface.js`. The templates are trusted source files. Do not import untrusted HTML.
- The audit and normalized records use the snapshots in `data`. The price tables and cards are pre-rendered views of the November 14, 2026 observations. Regenerate or edit the affected views alongside any data updates before reseeding. There is no live merchant feed or automatic sync.
- 61 active supplier records, four historical removals, 30 priced scents, 499 pack prices and 4,156 internal page pairs are included. The full-size ranking can differ from the first offer at 16 oz. Volume-to-weight approximations require a density check.
- The private preview uses a different identity and local image cache. This GitHub edition uses Pure Fragrance Trade branding and references the source image URLs externally. Availability of images and referral destinations depends on the source hosts.

## Attribution

[FragranceOils.com supplier data](https://fragranceoils.com/data) and [usage reference](https://fragranceoils.com/guides/fragrance-oil-usage-rates) are published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original CSV and JSON downloads are included. Derived tables reformat lists, dates and field names. The interface is adapted from [FragranceOils.com](https://fragranceoils.com/) for comparison. Article summaries are rewritten. Price observations are dated facts. Some outbound links use source referral redirects. Branding and external images belong to their respective owners. The dataset licence does not cover all other assets. Sora is served from Google Fonts. Public-site styling includes Tailwind CSS and daisyUI.
