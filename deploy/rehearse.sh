#!/usr/bin/env bash
# Run without root, using fictional data unless a source directory is specified.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
sandbox=$(mktemp -d)
trap 'rm -rf -- "$sandbox"' EXIT
env -i PATH="$PATH" HOME="$sandbox" PYTHONDONTWRITEBYTECODE=1 python3 rehearsal.py "${1:--}" "$sandbox"
