#!/usr/bin/env bash
# File handling checks. The full database rehearsal is scripts/restore-test.sh.
set -euo pipefail
umask 077
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
openssl rand -hex 32 >"$scratch/key"
openssl rand -hex 32 >"$scratch/other"
printf 'PGDMP synthetic envelope fixture' >"$scratch/input"
wrap_dump() { bash scripts/portable-dump.sh "$1" "$scratch/$2" "$scratch/$3" "$scratch/$4"; }
expect_rejection() {
  if wrap_dump "$@" 2>/dev/null; then
    echo "Unexpected success" >&2
    exit 1
  fi
}
wrap_dump seal input backup key
wrap_dump open backup restored key
cmp "$scratch/input" "$scratch/restored"
test "$(stat -c %a "$scratch/restored")" = 600
expect_rejection open backup rejected other
test ! -e "$scratch/rejected"
expect_rejection seal input restored key
cmp "$scratch/input" "$scratch/restored"
chmod 640 "$scratch/key"
expect_rejection seal input unsafe key
test ! -e "$scratch/unsafe"
test -z "$(find "$scratch" -name '.opshub.*' -print -quit)"
echo "Round trip, private output, key mismatch, overwrite and cleanup checks passed"
