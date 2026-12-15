#!/usr/bin/env bash
# Run inside a trusted checkout as root on Debian or Ubuntu.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(id -u) -eq 0 ]] || { echo 'Run with sudo bash deploy/install.sh'; exit 1; }
umask 077
unset PFT_OPERATIONS PFT_DB
service=pure-fragrance-trade
root=/opt/$service
state=/var/lib/$service
unit=/etc/systemd/system/$service.service
if [[ -f /etc/$service.env ]] && grep -Eq '^[[:space:]]*(PFT_DB|PFT_OPERATIONS)[[:space:]]*=' /etc/$service.env; then
 echo "A database override exists. Reconcile the service and backup paths before this upgrade."
 exit 1
fi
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
umask 022
cp -r data web tests deploy *.py *.sql requirements.txt "$release/"
git rev-parse HEAD > "$release/REVISION" || echo local > "$release/REVISION"
install -d -m 700 -o "$service" -g "$service" "$state/inbox"
cd "$release"
python3 -m venv venv
venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
env -i PATH="$PATH" HOME="$release" venv/bin/python -m unittest discover -s tests
umask 077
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
if [[ -f "$state/operations.sqlite3" ]]; then
 PFT_DB="$db" venv/bin/python maintenance.py backup "$backup.pair"
 venv/bin/python maintenance.py restore-check "$backup.pair"
fi
rollback(){
 trap - ERR
 systemctl stop "$service" || true
 for job in jobs backup; do
    systemctl disable --now "$service-$job.timer" 2>/dev/null || true
    if [[ -f "$old/deploy/$service-$job.timer" ]]; then
       install -m 644 "$old/deploy/$service-$job."{service,timer} /etc/systemd/system/
    fi
 done
 if [[ -f "$backup" && -d "$old" && "$old" != "$release" ]]; then
   install -m 600 -o "$service" -g "$service" "$backup" "$db"
   ln -sfnT "$old" "$root/current"
   install -m 644 "$old/deploy/$service.service" "$unit"
   systemctl daemon-reload
   systemctl start "$service"
   for job in jobs backup; do
     if [[ -f "$old/deploy/$service-$job.timer" ]]; then systemctl enable --now "$service-$job.timer"; fi
   done
 fi
 echo 'Deployment failed. Inspect the service journal and retained release.'
 exit 1
}
trap rollback ERR
if [[ -L "$root/current" ]]; then
  systemctl stop "$service-jobs.timer" "$service-backup.timer" 2>/dev/null || true
  for job in jobs backup; do
    while [[ $(systemctl show "$service-$job.service" -p ActiveState --value 2>/dev/null || true) =~ ^(activating|active|deactivating)$ ]]; do
      sleep 2
    done
  done
  systemctl stop "$service"
fi
runuser -u "$service" -- env -i PATH="$PATH" PFT_DB="$db" PYTHONDONTWRITEBYTECODE=1 "$release/venv/bin/python" directory.py seed
ln -sfnT "$release" "$root/current"
install -m 644 "deploy/$service.service" "$unit"
install -m 644 deploy/$service-{jobs,backup}.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl restart "$service"
curl --retry 8 --retry-connrefused --retry-delay 1 --fail --silent --show-error http://127.0.0.1:18643/healthz | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="ok" and d["prices"]>=499 and d["scents"]>=30; print(d)'
curl --fail --silent http://127.0.0.1:18643/ | grep 'Pure Fragrance Trade' >/dev/null
systemctl enable "$service"
systemctl start "$service-backup.service" "$service-jobs.service"
systemctl enable --now "$service-jobs.timer" "$service-backup.timer"
trap - ERR
echo "Installed $release with $db. The service is bound to loopback only."
