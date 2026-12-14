CREATE TABLE IF NOT EXISTS suppliers (
 slug TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT NOT NULL, status TEXT NOT NULL,
 verified_at TEXT, document TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS by_country ON suppliers(country,status);
CREATE TABLE IF NOT EXISTS scents (
 path TEXT PRIMARY KEY, name TEXT NOT NULL, family TEXT NOT NULL, description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prices (
 scent TEXT NOT NULL REFERENCES scents(path), supplier TEXT NOT NULL REFERENCES suppliers(slug),
 pack TEXT NOT NULL, price_cents INTEGER NOT NULL CHECK(price_cents > 0),
 unit_cents INTEGER NOT NULL CHECK(unit_cents > 0), approx INTEGER NOT NULL CHECK(approx IN (0,1)),
 checked TEXT NOT NULL, flashpoint TEXT, ifra_candle TEXT, phthalate_free TEXT,
 PRIMARY KEY(scent,supplier,pack,checked)
);
CREATE INDEX IF NOT EXISTS by_scent ON prices(scent,checked,unit_cents);
CREATE TABLE IF NOT EXISTS pages (
 path TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, html TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS internal_links (
 origin TEXT REFERENCES pages(path), destination TEXT REFERENCES pages(path),
 PRIMARY KEY(origin,destination)
);
CREATE TABLE IF NOT EXISTS imports (
 digest TEXT PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
PRAGMA user_version=1;
