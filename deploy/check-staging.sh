#!/usr/bin/env bash
# Root-only, disposable QA service. No proxy or provider credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
root=/opt/pure-fragrance-trade
release=$(readlink -e "$root/current")
[[ $EUID == 0 && $release =~ ^/opt/pure-fragrance-trade/releases/build[.][A-Za-z0-9]+$ ]]
build=${release##*/}
template=pure-fragrance-trade-stage@.service
unit=pure-fragrance-trade-stage@$build.service
exec 8>/run/pure-fragrance-trade-stage.lock
flock -n 8
exec 9>/run/pure-fragrance-trade-install.lock
flock -n 9
[[ $(readlink -e "$root/current") == "$release" ]]
if systemctl is-active --quiet "$unit"; then echo 'Staging already in use'; exit 1; fi
if [[ -e /etc/systemd/system/$template ]]; then
  cmp "deploy/$template" "/etc/systemd/system/$template"
else
  install -m 0644 "deploy/$template" "/etc/systemd/system/$template"
fi
systemctl daemon-reload
trap 'systemctl stop "$unit"' EXIT
systemctl start "$unit"
stage=/run/pft-qa-$build
for attempt in {1..60}; do
  if [[ -S $stage/web.sock ]]; then break; fi
  systemctl is-active --quiet "$unit" || exit 1
  sleep 0.5
done
test -S "$stage/web.sock"
prod=/var/lib/pure-fragrance-trade
[[ $(stat -c %u "$prod") != $(stat -c %u "$stage") ]]
[[ $(stat -c %a "$stage") == 700 ]]
"$release/venv/bin/python" -I deploy/check_staging.py "$stage" "$prod"
systemctl stop "$unit"
trap - EXIT
test ! -e "$stage"
echo "Isolated staging stopped and runtime data removed"
