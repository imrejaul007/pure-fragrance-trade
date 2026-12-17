#!/usr/bin/env bash
# Sourced by the installer and host verification. The caller sets errexit.
check_services() {
  local svc=$1 item
  for item in "$svc.service" "$svc-jobs.timer" "$svc-backup.timer"; do
    systemctl is-active --quiet "$item" || { echo "Inactive unit: $item" >&2; return 1; }
    systemctl is-enabled --quiet "$item" || { echo "Disabled unit: $item" >&2; return 1; }
  done
  for item in "$svc-jobs.service" "$svc-backup.service"; do
    [[ $(systemctl show "$item" --property=Result --value) == success ]] || {
      echo "Failed unit: $item" >&2
      return 1
    }
  done
}

# Only called before handing the new installation to systemd for the first time.
# Preserve partial stores for inspection and leave unrelated state untouched.
quarantine_first_seed() {
  local data=$1 snapshot=$2 current=$3 build=$4 file suffix
  if [[ -L $current ]]; then
    [[ $(readlink "$current") == "$build" ]] || return 1
    unlink "$current"
  elif [[ -e $current ]]; then
    return 1
  fi
  for file in directory.sqlite3 operations.sqlite3; do
    for suffix in '' -wal -shm -journal; do
      if [[ -f $data/$file$suffix ]]; then
        mv -- "$data/$file$suffix" "$snapshot/failed-$file$suffix"
      fi
    done
  done
}
