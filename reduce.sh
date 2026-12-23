#!/bin/bash
# Keep only the proof records that support the final claim.
set -euo pipefail
f=${1%.qb.zst}
test -s "$f.qb.zst"
base=$(basename "$f")
mkdir -p results
idx=$(mktemp)
trap 'rm -f -- "$idx"' EXIT
zstd -qdc "$f.qb.zst" | build/reduce mark "$idx"
zstd -qdc "$f.qb.zst" | build/reduce copy "$idx" | zstd -q -T1 -5 -c >"$f.live.qb.zst.part"
zstd -qdc "$f.live.qb.zst.part" | build/verify | tee "results/verify-$base.live.log"
mv "$f.live.qb.zst.part" "$f.live.qb.zst"
