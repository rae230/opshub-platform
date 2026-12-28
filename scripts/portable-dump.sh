#!/usr/bin/env bash
# Wrap a PostgreSQL custom dump for transport, or recover to a new private file.
set -euo pipefail
umask 077
if [[ $# != 4 || ( $1 != seal && $1 != open ) ]]; then
  echo "Usage: bash scripts/portable-dump.sh seal|open INPUT NEW_OUTPUT KEY_FILE" >&2
  exit 2
fi
action=$1
source_file=$2
target=$3
key=$4
test -f "$source_file" && test -s "$source_file" || exit 2
if [[ ! -f $key || -L $key || ! -O $key ]] || (( 8#$(stat -c %a -- "$key") & 077 )); then
  echo "Use a private owner-only key file" >&2
  exit 2
fi
if ! LC_ALL=C grep -qxE '[a-f0-9]{64}' "$key" || [[ $(awk 'END{print NR}' "$key") != 1 ]]; then
  echo "Expected one random 32-byte key encoded as lowercase hex" >&2
  exit 2
fi
if [[ -e $target || -L $target ]]; then
  echo "Refusing to overwrite an existing destination" >&2
  exit 2
fi
work=$(mktemp -d)
partial=
cleanup_dump() {
  if [[ -n $partial ]]; then rm -f -- "$partial"; fi
  gpgconf --homedir "$work" --kill gpg-agent >/dev/null 2>&1 || true
  rm -rf -- "$work"
}
trap cleanup_dump EXIT
partial=$(mktemp -- "$(dirname -- "$target")/.opshub.XXXXXXXX")
gpg_args=(--no-options --homedir "$work" --batch --quiet --pinentry-mode loopback --no-symkey-cache --passphrase-fd 3)
check_dump() {
  if [[ $(head -c 5 -- "$1") != PGDMP ]]; then
    echo "Expected a PostgreSQL custom archive" >&2
    exit 1
  fi
}
if [[ $action == seal ]]; then
  check_dump "$source_file"
  gpg "${gpg_args[@]}" --symmetric --cipher-algo AES256 --compress-algo none 3<"$key" <"$source_file" >"$partial"
  gpg "${gpg_args[@]}" --decrypt 3<"$key" <"$partial" | cmp -s -- "$source_file" -
else
  gpg "${gpg_args[@]}" --decrypt 3<"$key" <"$source_file" >"$partial"
  check_dump "$partial"
fi
# Atomic no-replace publication on a filesystem supporting hard links.
ln -T -- "$partial" "$target"
