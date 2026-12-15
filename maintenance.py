"""Local operational tasks. Run as the application user, except for root-owned snapshots."""
from directory import DB
from trade import *
import sys
from recovery import snapshot,rehearse

def backup(target):
    return snapshot(DB,target)

def feedback(path):
    with closing(connect(DB)) as db, db, Path(path).open(encoding='utf-8-sig',newline='') as stream:
        rows=csv.DictReader(stream)
        check(rows.fieldnames==['message_id','outcome'],'Expected message_id,outcome')
        for row in rows:receipt(db,row['message_id'],row['outcome'])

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
    elif sys.argv[1]=='restore-check':print(json.dumps(rehearse(sys.argv[2])))
    elif sys.argv[1]=='mail-receipts':feedback(sys.argv[2])
    else:sys.exit('Use backup, restore-check, mail-receipts or grant')
