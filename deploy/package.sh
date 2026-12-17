#!/usr/bin/env bash
# Package only after CI passes, using the exact WebP files exercised by Chromium.
set -euo pipefail
cd "$(dirname "$0")/.."
revision=${1:?commit required}
out=${2:?new output directory required}
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/app" "$scratch/check"
bash deploy/stage.sh "$scratch/app" "$revision"
cp web/assets/studio-{480,768}.webp "$scratch/app/web/assets/"
if find "$scratch/app" \( -type l -o -name '.env*' -o -name '*.sqlite*' -o -name '*.db' -o -name '*.pem' -o -name '*.key' \) -print -quit | grep -q .; then
  echo "Unexpected private file or symlink in release" >&2
  exit 1
fi
archive="pure-fragrance-trade-$revision.tar.gz"
tar -C "$scratch/app" -czf "$scratch/$archive" .
tar -C "$scratch/check" -xzf "$scratch/$archive"
diff -qr "$scratch/app" "$scratch/check"
(
 cd "$scratch/check"
 export PFT_DB="$scratch/check.sqlite3"
 python3 directory.py seed
 python3 directory.py tick
 python3 -c 'from portal import ASSETS; assert all(f"/studio-{w}.webp" in ASSETS for w in (480,768))'
)
mkdir "$out"
mv "$scratch/$archive" "$out/"
(cd "$out" && sha256sum "$archive" | tee SHA256SUMS && sha256sum --check SHA256SUMS)
