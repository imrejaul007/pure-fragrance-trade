"""Local operational tasks. Run as the application user, except for root-owned snapshots."""
from directory import DB
from trade import *
import sys
def backup(target):
    target.mkdir(mode=0o700,parents=True,exist_ok=True)
    for file in (DB,opsfile(DB)):
        if not file.is_file():continue
        dest=target/file.name
        check(not dest.exists(),'Choose a new backup directory.')
        with closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True))as db,closing(sqlite3.connect(dest))as saved:
            db.backup(saved)
            check(one(saved,'PRAGMA integrity_check')[0]=='ok')
            check(not one(saved,'PRAGMA foreign_key_check'))
            if file==DB:
                check(one(saved,'SELECT COUNT(*) FROM prices')[0]>=499)
                check(one(saved,"SELECT price_cents FROM prices WHERE scent='/oils/lavender' AND pack='400 oz' AND price_cents=33280"))
        dest.chmod(0o600)
def grant(address):
    with closing(connect(DB))as db,db:
        user=one(db,'SELECT id FROM users WHERE email=? AND active=1 AND verified=1',email(address))
        check(user,'A verified account is required.')
        db.execute("UPDATE users SET role='admin',shop='' WHERE id=?",tuple(user))
        db.execute('DELETE FROM sessions WHERE user=?',tuple(user))
        log(db,None,'local admin grant',str(user[0]))
if __name__=='__main__':
    if sys.argv[1]=='backup':backup(Path(sys.argv[2]))
    elif sys.argv[1]=='grant':grant(sys.argv[2])
    else:sys.exit('Use backup or grant')
