from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]

class ReleaseUnits(unittest.TestCase):
    def shell(self,script,*args):
        return subprocess.run(['bash','-eu','-c','source deploy/release-checks.sh\n'+script,'test',*args],
                              cwd=ROOT,capture_output=True,text=True)

    def test_each_unit_is_required(self):
        script="""
systemctl() {
  if [[ $1 == show ]]; then
    if [[ $2 == "$BAD" ]]; then echo failed; else echo success; fi
  else
    [[ $3 != "$BAD" ]]
  fi
}
BAD=$1
check_services example
"""
        self.assertEqual(self.shell(script,'').returncode,0)
        for unit in ['example.service','example-jobs.timer','example-backup.timer',
                     'example-jobs.service','example-backup.service']:
            result=self.shell(script,unit)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(unit,result.stderr)

    def test_pre_start_failure_preserves_both_databases(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            data,backup,current,release=[root/n for n in ('data','backup','current','build')]
            for folder in (data,backup,release):folder.mkdir()
            files=['directory.sqlite3','operations.sqlite3','operations.sqlite3-wal','directory.sqlite3-shm']
            for name in files+['keep']:(data/name).write_text(name)
            current.symlink_to(backup)
            def quarantine():
                return self.shell('quarantine_first_seed "$@"',data,backup,current,release)
            self.assertNotEqual(quarantine().returncode,0)
            self.assertTrue(current.is_symlink())
            self.assertFalse(list(backup.iterdir()))
            current.unlink()
            current.symlink_to(release)
            self.assertEqual(quarantine().returncode,0)
            self.assertFalse(current.is_symlink())
            self.assertEqual(list(data.iterdir()),[data/'keep'])
            for name in files:self.assertEqual((backup/('failed-'+name)).read_text(),name)
