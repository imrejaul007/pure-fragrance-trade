#!/usr/bin/env bash
# Build local WebP candidates from the trusted project illustration only.
set -euo pipefail
cd "$(dirname "$0")/../web/assets"
if command -v magick >/dev/null; then
  tool=magick
elif command -v convert >/dev/null; then
  tool=convert
else
  echo 'ImageMagick missing. Keeping the full-size local illustration.' >&2
  if [[ ${1:-} == --required ]]; then exit 1; fi
  exit 0
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for w in 480 768; do
  dest="$tmp/studio-$w.webp"
  "$tool" studio.webp -resize "${w}x" -strip -quality 82 "$dest"
  [[ $("$tool" "$dest" -format '%wx%h' info:) == "${w}x$((w*2/3))" ]]
  [[ $(wc -c < "$dest") -lt $(wc -c < studio.webp) ]]
  chmod 644 "$dest"
  wc -c "$dest"
done
mv "$tmp"/*.webp .
