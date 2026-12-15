"""Optional encrypted off-host copies. Restore checks always use a new temporary location."""
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from recovery import rehearse
from trade import check,env

TAG='pure-fragrance-trade-pair'

def run(*args):
    check(env('OFFSITE')=='enabled','Off-site replication is disabled.')
    location=os.getenv('RESTIC_REPOSITORY','')
    check(location.startswith(('s3:','b2:','azure:','gs:','rest:https://','sftp:','rclone:')),
          'A dedicated remote repository is required.')
    secret=Path(os.getenv('RESTIC_PASSWORD_FILE',''))
    check(secret.is_file() and not secret.stat().st_mode & 0o077,'Set the private repository password file.')
    result=subprocess.run(['restic','--no-cache',*map(str,args)],stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1800)
    check(result.returncode==0,'Restic failed. Inspect the repository and available space before retrying.')
    return result.stdout.decode()

def replicate(directory):
    directory=Path(directory).resolve()
    before=rehearse(directory)
    check({p.name for p in directory.iterdir()}=={'directory.sqlite3','operations.sqlite3','manifest.json'},
          'Use the isolated production snapshot directory.')
    lines=run('backup','--json','--tag',TAG,directory).splitlines()
    snapshots=[item['snapshot_id'] for item in map(json.loads,lines)
               if item.get('message_type')=='summary' and item.get('snapshot_id')]
    check(len(snapshots)==1 and re.fullmatch('[0-9a-f]{8,64}',snapshots[0]),'Missing snapshot identifier.')
    return {'snapshot':snapshots[0],'snapshot_started':before['snapshot_started']}

def restore_check(snapshot='latest'):
    check(snapshot=='latest' or re.fullmatch('[0-9a-f]{8,64}',snapshot),'Invalid snapshot identifier.')
    with TemporaryDirectory() as tmp:
        run('restore',snapshot,'--tag',TAG,'--target',tmp)
        manifests=list(Path(tmp).rglob('manifest.json'))
        check(len(manifests)==1,'Expected one snapshot pair.')
        return rehearse(manifests[0].parent)

if __name__=='__main__':
    import sys
    if sys.argv[1:2]==['copy'] and len(sys.argv)==3:report=replicate(sys.argv[2])
    elif sys.argv[1:2]==['check'] and len(sys.argv) in (2,3):report=restore_check(*sys.argv[2:])
    else:sys.exit('Use copy DIRECTORY or check [snapshot ID]')
    print(json.dumps(report))
