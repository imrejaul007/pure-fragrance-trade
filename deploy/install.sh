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
for settings in /etc/"$service"{,-backup}.env; do
if [[ -f "$settings" ]] && grep -Eq '^[[:space:]]*(PFT_DB|PFT_OPERATIONS)[[:space:]]*=' "$settings"; then
 echo "A database override exists. Reconcile the service and backup paths before this upgrade."
 exit 1
fi
done
db=$state/directory.sqlite3
for tool in python3 runuser curl systemctl flock; do command -v "$tool" >/dev/null; done
exec 9>/run/pure-fragrance-trade-install.lock
flock -n 9
if [[ -e "$unit" && ! -L "$root/current" ]]; then echo 'Existing service outside this installer. Stopping.'; exit 1; fi
legacy=0
if [[ $# == 1 && $1 == --catalogue-only-upgrade ]]; then legacy=1
elif [[ $# != 0 ]]; then echo 'Unknown deployment option' >&2; exit 1; fi
source_dir=-
if [[ -L "$root/current" ]]; then
  [[ -f "$db" && ( -f "$state/operations.sqlite3" || $legacy == 1 ) ]] || {
    echo 'An existing installation needs its database pair. Check legacy migrations before upgrading.'
    exit 1
  }
  source_dir=$state
else
  [[ ! -e "$root/current" ]] || { echo 'Unmanaged release path'; exit 1; }
  for f in "$db" "$state/operations.sqlite3"; do
    if compgen -G "$f*" >/dev/null; then echo 'Existing database or journal requires recovery'; exit 1; fi
  done
  [[ $legacy == 0 ]] || { echo 'Existing database found without a release. Stopping.'; exit 1; }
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
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git diff --quiet HEAD -- || { echo 'Tracked changes in checkout. Stopping before migration.' >&2; exit 1; }
  bash deploy/stage.sh "$release" "$(git rev-parse HEAD)"
else
  [[ ! -e .git ]] || { echo 'Git checkout could not be verified.' >&2; exit 1; }
  cp -r data web tests deploy *.py *.sql requirements.txt "$release/"
  if [[ -f REVISION && $(cat REVISION) =~ ^[0-9a-f]{40}$ ]]; then
    cp REVISION "$release/REVISION"
  else
    echo local > "$release/REVISION"
  fi
fi
install -d -m 700 -o "$service" -g "$service" "$state/inbox"
cd "$release"
source deploy/release-checks.sh
if [[ ! -s web/assets/studio-480.webp || ! -s web/assets/studio-768.webp ]]; then bash deploy/images.sh; fi
python3 -m venv venv
venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
env -i PATH="$PATH" HOME="$release" venv/bin/python -m unittest discover -s tests
umask 077
if (( legacy )); then
  runuser -u "$service" -- env -i PATH="$PATH" PYTHONDONTWRITEBYTECODE=1 "$release/venv/bin/python" rehearsal.py --bootstrap-legacy "$state" "$root/current"
fi
# Exercise the prior release on synthetic data before stopping a running service.
if [[ -L "$root/current" && -f "$root/current/operations.sql" ]]; then
  runuser -u "$service" -- env -i PATH="$PATH" PYTHONDONTWRITEBYTECODE=1 "$release/venv/bin/python" rollback_drill.py "$root/current"
fi
# Ensure the migration and representative pages work before any downtime.
runuser -u "$service" -- env -i PATH="$release/venv/bin:$PATH" bash deploy/rehearse.sh "$source_dir"
old=''
if [[ -L "$root/current" ]]; then old=$(readlink -e "$root/current"); fi
if [[ -n $old && -f $old/operations.sql ]]; then
  runuser -u "$service" -- env -i PATH="$release/venv/bin:$PATH" bash deploy/rollback-drill.sh "$old"
fi
backup=$(mktemp -d "$root/backups/release.XXXXXXXX")
# Keep the installed unit files, including any local edits. Never copy secrets.
for name in "$service.service" "$service"-{jobs,backup}.{timer,service}; do
  if [[ -f /etc/systemd/system/$name ]]; then
    install -m 600 "/etc/systemd/system/$name" "$backup/$name"
  fi
done
if [[ -n $old ]]; then printf '%s\n' "$old" > "$backup/previous"; fi
phase=drain
rollback(){
 trap - ERR
 echo "Install interrupted at $phase. Release snapshot: $backup" >&2
 if [[ $phase == exposed ]]; then
   # The process may already have received orders or sent receipts. A rewind
   # here could silently erase activity or repeat a provider handoff.
   echo 'Keeping the active database pair. Check service and timers before a code rollback.' >&2
   exit 1
 fi
 if [[ $phase == migrate && -n $old ]]; then
   # No service or job has seen this migration. Restore both stopped stores.
   venv/bin/python maintenance.py restore-check "$backup/pair"
   for file in directory.sqlite3 operations.sqlite3; do
     for suffix in -wal -shm -journal; do
       if [[ -e $state/$file$suffix ]]; then mv "$state/$file$suffix" "$backup/failed-$file$suffix"; fi
     done
     install -m 600 -o "$service" -g "$service" "$backup/pair/$file" "$state/$file"
   done
   ln -sfnT "$old" "$root/current"
 elif [[ $phase == migrate ]]; then
   quarantine_first_seed "$state" "$backup" "$root/current" "$release"
 fi
 if [[ $phase == migrate ]]; then
   for name in "$service.service" "$service"-{jobs,backup}.{timer,service}; do
     if [[ -f $backup/$name ]]; then
       install -m 644 "$backup/$name" "/etc/systemd/system/$name"
     else
       rm -f "/etc/systemd/system/$name"
     fi
   done
   systemctl daemon-reload
 fi
 if [[ -n $old ]]; then
   systemctl start "$service"
   for job in jobs backup; do
     if [[ -f "$backup/$service-$job.timer" ]]; then systemctl start "$service-$job.timer"; fi
   done
 fi
 exit 1
}
trap rollback ERR
if [[ -n $old ]]; then
  for job in jobs backup; do
    if [[ -f "$backup/$service-$job.timer" ]]; then systemctl stop "$service-$job.timer"; fi
    deadline=$((SECONDS+180))
    while true; do
      if [[ ! -f "$backup/$service-$job.service" ]]; then break; fi
      worker=$(systemctl show "$service-$job.service" -p ActiveState --value)
      [[ $worker =~ ^(activating|active|deactivating)$ ]] || break
      (( SECONDS < deadline )) || { echo 'Worker did not drain' >&2; false; }
      sleep 2
    done
  done
  systemctl stop "$service"
  PFT_DB="$db" venv/bin/python maintenance.py backup "$backup/pair"
  venv/bin/python maintenance.py restore-check "$backup/pair"
fi
phase=migrate
runuser -u "$service" -- env -i PATH="$PATH" PFT_DB="$db" PYTHONDONTWRITEBYTECODE=1 "$release/venv/bin/python" directory.py seed
ln -sfnT "$release" "$root/current"
install -m 644 "deploy/$service.service" "$unit"
install -m 644 deploy/$service-{jobs,backup}.{service,timer} /etc/systemd/system/
systemctl daemon-reload
# A start failure can occur after the process has accepted a request.
phase=exposed
systemctl restart "$service"
curl --max-time 12 --retry-max-time 90 --retry 8 --retry-connrefused --retry-delay 1 --fail --silent --show-error http://127.0.0.1:18643/healthz | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="ok" and d["prices"]>=499 and d["scents"]>=30; print(d)'
curl --max-time 12 --fail --silent http://127.0.0.1:18643/ | grep 'Pure Fragrance Trade' >/dev/null
systemctl enable "$service"
systemctl start "$service-backup.service" "$service-jobs.service"
systemctl enable --now "$service-jobs.timer" "$service-backup.timer"
check_services "$service"
bash deploy/verify.sh
trap - ERR
echo "Installed $release with $db. The service is bound to loopback only."
