#!/usr/bin/env bash
# Stage only committed project files. Never include local overrides or ignored data.
set -euo pipefail
cd "$(dirname "$0")/.."
destination=${1:?empty staging directory required}
revision=${2:?expected revision required}
[[ -d "$destination" && -z "$(ls -A "$destination")" ]] || exit 1
[[ "$revision" =~ ^[0-9a-f]{40}$ && "$(git rev-parse HEAD)" == "$revision" ]] || exit 1
git archive --format=tar "$revision" -- data web tests deploy ':(top,glob)*.py' ':(top,glob)*.sql' requirements.txt | tar -x -C "$destination"
for item in directory.py operations.sql requirements.txt deploy/verify.sh web/assets/studio.webp data/source-checks.json; do
  [[ -s "$destination/$item" ]] || { echo "Incomplete release: $item" >&2; exit 1; }
done
printf '%s\n' "$revision" > "$destination/REVISION"
