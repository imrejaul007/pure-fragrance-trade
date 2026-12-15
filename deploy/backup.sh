#!/bin/bash
set -euo pipefail
umask 077
dir=/opt/pure-fragrance-trade/backups/hourly
mkdir -p "$dir"
dest=$(mktemp -d "$dir/$(date -u +%Y%m%d-%H%M).XXXXXXXX")
venv/bin/python maintenance.py backup "$dest"
venv/bin/python maintenance.py restore-check "$dest" >/dev/null
# Retain three days of hourly snapshots. Pre-release snapshots are outside this directory.
find "$dir" -mindepth 2 -maxdepth 2 -type f \( -name '*.sqlite3' -o -name 'manifest.json' -o -name 'manifest.tmp' \) -mmin +4320 -delete
find "$dir" -mindepth 1 -maxdepth 1 -type d -empty -delete
