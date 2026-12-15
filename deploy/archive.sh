#!/bin/bash
# Only ciphertext leaves this host. Never install a private decryption key here.
set -euo pipefail
umask 077
source_dir=${1:?paired snapshot directory}
fingerprint=${PFT_BACKUP_FINGERPRINT:?approved encryption key fingerprint}
recipient=${PFT_BACKUP_PUBLIC_KEY:?armored public key file}
[[ $fingerprint =~ ^[A-Fa-f0-9]{40}$ || $fingerprint =~ ^[A-Fa-f0-9]{64}$ ]]
[[ -s $source_dir/directory.sqlite3 && -s $source_dir/operations.sqlite3 && -s $source_dir/manifest.json ]]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export GNUPGHOME="$tmp/keys"
mkdir -m 700 "$GNUPGHOME"
gpg --batch --no-options --import "$recipient"
archive="$tmp/pair.gpg"
tar -C "$source_dir" -cf - manifest.json directory.sqlite3 operations.sqlite3 |
 gpg --batch --no-options --trust-model always --recipient "$fingerprint" --output "$archive" --encrypt
if [[ -n ${2:-} ]]; then
 # Offline rehearsal only. No configured remote is consulted.
 (set -o noclobber; cat "$archive" >"$2")
 exit
fi
remote=${PFT_BACKUP_REMOTE:?dedicated rclone remote and directory}
config=${PFT_BACKUP_CONFIG:?root-only rclone config file}
[[ $remote =~ ^[a-zA-Z0-9_][a-zA-Z0-9_-]*:[a-zA-Z0-9_./-]+$ ]]
target="${remote%/}/$(basename "$source_dir").tar.gpg"
rclone --config "$config" copyto --immutable "$archive" "$target"
expected=$(sha256sum < "$archive")
received=$(rclone --config "$config" cat "$target" | sha256sum)
[[ "$received" == "$expected" ]] || { echo "Remote ciphertext mismatch" >&2; exit 1; }
echo 'Verified encrypted remote backup'
