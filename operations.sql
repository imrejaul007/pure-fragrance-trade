PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY, email TEXT UNIQUE COLLATE NOCASE, password TEXT NOT NULL,
 role TEXT NOT NULL DEFAULT 'buyer', shop TEXT NOT NULL DEFAULT '', verified INTEGER DEFAULT 0,
 preferences TEXT DEFAULT '{}', active INTEGER DEFAULT 1, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(
 digest TEXT PRIMARY KEY, user INTEGER REFERENCES users, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS tokens(
 digest TEXT PRIMARY KEY, purpose TEXT, ref TEXT, expires INTEGER);
CREATE TABLE IF NOT EXISTS tickets(
 id TEXT PRIMARY KEY, kind TEXT, user INTEGER REFERENCES users, contact TEXT,
 shop TEXT, subject TEXT, body TEXT, state TEXT, created INTEGER, changed INTEGER, nonce TEXT UNIQUE);
CREATE INDEX IF NOT EXISTS ticket_scope ON tickets(kind,shop,state);
CREATE TABLE IF NOT EXISTS replies(id INTEGER PRIMARY KEY, ticket TEXT REFERENCES tickets,
 author INTEGER REFERENCES users, body TEXT, created INTEGER);
CREATE TABLE IF NOT EXISTS saved(user INTEGER REFERENCES users, item TEXT, PRIMARY KEY(user,item));
CREATE TABLE IF NOT EXISTS subscriptions(
 id TEXT PRIMARY KEY, email TEXT COLLATE NOCASE, kind TEXT, item TEXT, pack TEXT, cents INTEGER,
 state TEXT, created INTEGER, last_event TEXT DEFAULT '', unsubscribe TEXT UNIQUE,
 UNIQUE(email,kind,item,pack));
CREATE TABLE IF NOT EXISTS outbox(
 id INTEGER PRIMARY KEY, recipient TEXT, subject TEXT, body TEXT, event TEXT UNIQUE,
 state TEXT, attempts INTEGER DEFAULT 0, next_attempt INTEGER, created INTEGER);
CREATE TABLE IF NOT EXISTS revisions(
 id INTEGER PRIMARY KEY, kind TEXT, subject TEXT, payload TEXT, state TEXT, owner INTEGER,
 reviewer INTEGER, reason TEXT, created INTEGER, published INTEGER);
CREATE INDEX IF NOT EXISTS latest ON revisions(kind,subject,state,id);
CREATE TABLE IF NOT EXISTS offers(
 revision INTEGER REFERENCES revisions, scent TEXT, supplier TEXT, pack TEXT, cents INTEGER, date TEXT,
 sku TEXT, url TEXT, status TEXT, PRIMARY KEY(revision,scent,supplier,pack,sku));
CREATE TABLE IF NOT EXISTS events(day TEXT, event TEXT, route TEXT, count INTEGER DEFAULT 1,
 PRIMARY KEY(day,event,route));
CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, actor INTEGER, verb TEXT, ref TEXT, created INTEGER);
CREATE TABLE IF NOT EXISTS limits(key TEXT, window INTEGER, count INTEGER, PRIMARY KEY(key,window));
CREATE TABLE IF NOT EXISTS bills(shop TEXT PRIMARY KEY, customer TEXT UNIQUE, subscription TEXT, state TEXT, updated INTEGER);
CREATE TABLE IF NOT EXISTS billing_events(id TEXT PRIMARY KEY, event TEXT, created INTEGER);
CREATE TABLE IF NOT EXISTS jobs(job TEXT PRIMARY KEY, detail TEXT, checked INTEGER);

CREATE TABLE IF NOT EXISTS owners(shop TEXT PRIMARY KEY, user INTEGER REFERENCES users);
CREATE TABLE IF NOT EXISTS invitations(id TEXT PRIMARY KEY, shop TEXT, email TEXT COLLATE NOCASE,
 inviter INTEGER REFERENCES users, state TEXT, expiry INTEGER);
CREATE TABLE IF NOT EXISTS publication(revision INTEGER PRIMARY KEY REFERENCES revisions, release_on TEXT);

CREATE TABLE IF NOT EXISTS mail_ids(
 outbox_id INTEGER PRIMARY KEY REFERENCES outbox, message_id TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS suppressed(
 address_hash TEXT PRIMARY KEY, reason TEXT NOT NULL, recorded INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS outbox_due ON outbox(state,next_attempt);

CREATE TABLE IF NOT EXISTS case_owners(
 ticket TEXT PRIMARY KEY REFERENCES tickets, owner INTEGER NOT NULL REFERENCES users, assigned INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS match_proposals(
 id TEXT PRIMARY KEY, ticket TEXT NOT NULL REFERENCES tickets, shop TEXT NOT NULL,
 proposed_by INTEGER NOT NULL REFERENCES users, expires INTEGER NOT NULL, state TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS pending_match ON match_proposals(ticket) WHERE state='pending';

CREATE TABLE IF NOT EXISTS payment_log(
 event TEXT PRIMARY KEY REFERENCES billing_events(id), mode TEXT NOT NULL,
 merchant TEXT NOT NULL, customer TEXT NOT NULL, subscription TEXT NOT NULL,
 invoice TEXT NOT NULL, price TEXT NOT NULL, result TEXT NOT NULL, currency TEXT NOT NULL,
 amount INTEGER NOT NULL, paid_until INTEGER NOT NULL, receipt TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS payment_customer ON payment_log(mode,customer,subscription);
CREATE INDEX IF NOT EXISTS payment_invoice ON payment_log(mode,invoice);
CREATE TABLE IF NOT EXISTS plan_views(
 mode TEXT NOT NULL, shop TEXT NOT NULL, customer TEXT NOT NULL, subscription TEXT NOT NULL,
 state TEXT NOT NULL, updated INTEGER NOT NULL, paid_until INTEGER NOT NULL,
 PRIMARY KEY(mode,shop), UNIQUE(mode,customer), UNIQUE(mode,subscription));

CREATE TABLE IF NOT EXISTS routed_quotes(
 ticket TEXT PRIMARY KEY REFERENCES tickets, shop TEXT NOT NULL, routed INTEGER NOT NULL);
INSERT OR IGNORE INTO routed_quotes SELECT id,shop,changed FROM tickets
 WHERE kind='quote' AND shop<>'' AND state IN ('routed','answered','follow-up');

CREATE TABLE IF NOT EXISTS editorial_work(
 revision INTEGER PRIMARY KEY REFERENCES revisions,
 brief TEXT NOT NULL, previous INTEGER REFERENCES revisions,
 technical_by INTEGER REFERENCES users, technical_note TEXT, checked INTEGER, fingerprint TEXT);
