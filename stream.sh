#!/bin/bash
# One query per binary certificate. The output is accepted only after readback.
set -euo pipefail
ulimit -c 0
if [[ $# -lt 5 ]]; then
    echo 'usage: ./stream.sh W H K target turns [options, including --positive for wins]' >&2
    exit 2
fi
w=$1 h=$2 stock=$3 target=$4 turns=$5
shift 5
base=$w-$h-$stock-$((2*turns+target-2))
mkdir -p proofs results
file="proofs/$base.qb.zst"
build/stream "$w" "$h" "$stock" "$target" "$turns" "$turns" "$@" --proof - 2>"results/stream-$base.log" |
    zstd -q -T1 -3 -c >"$file.part"
zstd -q -dc "$file.part" | build/verify | tee "results/verify-$base.log"
mv "$file.part" "$file"
