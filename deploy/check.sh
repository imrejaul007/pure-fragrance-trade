#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sandbox=$(mktemp -d)
export PFT_DB="$sandbox/directory.sqlite3"
server=''
cleanup(){
 if [[ -n $server ]]; then kill "$server" 2>/dev/null || true; fi
 rm -rf -- "$sandbox"
}
trap cleanup EXIT
# Run the fixture with no operator settings or provider credentials.
for setting in ${!PFT_@}; do
 case "$setting" in PFT_DB|PFT_CAPTURES) ;; *) unset "$setting" ;; esac
done
for script in deploy/*.sh; do bash -n "$script"; done
if [[ ${BROWSER_TEST:-0} == 1 ]]; then bash deploy/images.sh --required; fi
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
 mkdir "$sandbox/stage"
 bash deploy/stage.sh "$sandbox/stage" "$(git rev-parse HEAD)"
 test "$(cat "$sandbox/stage/REVISION")" = "$(git rev-parse HEAD)"
 test ! -e "$sandbox/stage/web/assets/studio-480.webp"
 test -f "$sandbox/stage/supplier_review.py"
 echo 'Committed release staging passed'
fi
python3 -m compileall -q -x '/(venv|[.]venv)/' *.py deploy/check_staging.py tests
python3 -m unittest discover -s tests
bash deploy/rollback-drill.sh "$PWD"
env -i PATH="$PATH" python3 rollback_drill.py .
python3 directory.py seed
python3 directory.py tick
bash deploy/rehearse.sh "$(dirname "$PFT_DB")"
python3 maintenance.py backup "$(dirname "$PFT_DB")/verified"
python3 maintenance.py restore-check "$sandbox/verified"
if command -v gpg >/dev/null; then
 (
  export GNUPGHOME="$sandbox/gnupg"
  mkdir -m 700 "$GNUPGHOME" "$sandbox/restore"
  gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'PFT fixture <fixture@example.org>' rsa2048 encr 1d
  PFT_BACKUP_FINGERPRINT=$(gpg --batch --with-colons --list-keys | awk -F: '$1=="fpr" {print $10; exit}')
  export PFT_BACKUP_FINGERPRINT PFT_BACKUP_PUBLIC_KEY="$sandbox/recipient.asc"
  gpg --batch --armor --export "$PFT_BACKUP_FINGERPRINT" > "$PFT_BACKUP_PUBLIC_KEY"
  bash deploy/archive.sh "$sandbox/verified" "$sandbox/fixture.gpg"
  gpg --batch --decrypt "$sandbox/fixture.gpg" | tar -xf - -C "$sandbox/restore"
  python3 maintenance.py restore-check "$sandbox/restore"
  echo 'Encrypted recovery drill passed'
 )
fi
if [[ ${BROWSER_TEST:-0} == 1 ]]; then
 python3 -c 'from wsgiref.simple_server import make_server; import directory; make_server("127.0.0.1",8133,directory.application).serve_forever()' 2>/dev/null &
 server=$!
 sleep 1
 kill -0 "$server"
 python3 tests/browser_smoke.py
 if command -v node >/dev/null; then
  node tools/phase-report.mjs --json >/dev/null
  node tools/editorial-review/directory-reconcile.test.mjs
  node trade-storefront/check.mjs
  python3 tests/storefront_browser.py
 elif [[ ${CI:-} == true ]]; then
  echo "Node is required for storefront checks" >&2
  exit 1
 fi
fi
