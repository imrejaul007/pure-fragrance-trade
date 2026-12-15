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

CREATE TABLE IF NOT EXISTS matches(
 ticket TEXT PRIMARY KEY REFERENCES tickets, shop TEXT NOT NULL,
 decision TEXT NOT NULL, proposed INTEGER NOT NULL, decided INTEGER, reviewer INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS routed_quotes(
 ticket TEXT PRIMARY KEY REFERENCES tickets, shop TEXT NOT NULL, routed INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS billing_ledger(
 event_id TEXT PRIMARY KEY REFERENCES billing_events(id), customer TEXT NOT NULL,
 subscription TEXT NOT NULL, invoice TEXT NOT NULL, charge TEXT NOT NULL,
 currency TEXT NOT NULL, amount INTEGER NOT NULL, outcome TEXT NOT NULL,
 paid_until INTEGER NOT NULL, price TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ledger_customer ON billing_ledger(customer,subscription,invoice);
