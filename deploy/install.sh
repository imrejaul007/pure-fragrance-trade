#!/usr/bin/env bash
# Run inside a trusted checkout as root on Debian or Ubuntu.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(id -u) -eq 0 ]] || { echo 'Run with sudo bash deploy/install.sh'; exit 1; }
service=pure-fragrance-trade
root=/opt/$service
state=/var/lib/$service
unit=/etc/systemd/system/$service.service
db=$state/directory.sqlite3
for tool in python3 runuser curl systemctl flock; do command -v "$tool" >/dev/null; done
exec 9>/run/pure-fragrance-trade-install.lock
flock -n 9
if [[ -e "$unit" && ! -L "$root/current" ]]; then echo 'Existing service outside this installer. Stopping.'; exit 1; fi
if [[ ! -L "$root/current" ]]; then
  [[ ! -e "$db" ]] || { echo 'Existing database found without a release. Stopping.'; exit 1; }
  python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",18643))'
fi
if ! id "$service" >/dev/null 2>&1; then
 useradd --system --user-group --home-dir "$state" --no-create-home --shell /usr/sbin/nologin "$service"
fi
install -d -m 755 "$root" "$root/releases"
install -d -m 700 -o "$service" -g "$service" "$state"
install -d -m 700 "$root/backups"
release=$(mktemp -d "$root/releases/build.XXXXXXXX")
chmod 755 "$release"
cp -r data web tests deploy directory.py schema.sql requirements.txt "$release/"
cd "$release"
python3 -m venv venv
venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
venv/bin/python -m unittest discover -s tests
old=$(readlink -f "$root/current" || true)
backup="$root/backups/$(date -u +%Y%m%dT%H%M%SZ)-$(basename "$release").sqlite3"
if [[ -f "$db" ]]; then
 python3 - "$db" "$backup" <<'PY'
import sqlite3,sys
from contextlib import closing
with closing(sqlite3.connect(sys.argv[1])) as live, closing(sqlite3.connect(sys.argv[2])) as saved:
    live.backup(saved)
PY
fi
rollback(){
 trap - ERR
 systemctl stop "$service" || true
 if [[ -f "$backup" && -d "$old" && "$old" != "$release" ]]; then
   install -m 600 -o "$service" -g "$service" "$backup" "$db"
   ln -sfnT "$old" "$root/current"
   install -m 644 "$old/deploy/$service.service" "$unit"
   systemctl daemon-reload
   systemctl start "$service"
 fi
 echo 'Deployment failed. Inspect the service journal and retained release.'
 exit 1
}
runuser -u "$service" -- env PFT_DB="$db" PYTHONDONTWRITEBYTECODE=1 "$release/venv/bin/python" directory.py seed
trap rollback ERR
ln -sfnT "$release" "$root/current"
install -m 644 "deploy/$service.service" "$unit"
systemctl daemon-reload
systemctl restart "$service"
curl --retry 8 --retry-connrefused --retry-delay 1 --fail --silent --show-error http://127.0.0.1:18643/healthz | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="ok" and d["prices"]>=499 and d["scents"]>=30; print(d)'
systemctl enable "$service"
trap - ERR
echo "Installed $release with $db. The service is bound to loopback only."
