#!/bin/bash
set -eu
ulimit -c 0
mkdir -p proofs
emit() {
    local stock=$1 target=$2 lo=$3 hi=$4
    shift 4
    local name="9-9-$stock-$((2*hi+target-2))"
    local path="proofs/$name.qp"
    build/emit 9 9 "$stock" "$target" "$lo" "$hi" --bits 20 --slots 16 "$@" --proof "$path" >"results/emit-$name.log"
    build/verify < "$path" >"results/verify-$name.log" || return 1
    cat "results/verify-$name.log"
    zstd -q -f -3 "$path" -o "$path.zst"
    zstd -q -dc "$path.zst" | cmp - "$path"
}
if [ "$#" -gt 0 ];then emit "$@";exit;fi
for k in 0 1 2 3; do
    case "$k" in
      0) d=8;;
      1) d=10;;
      2) d=13;;
      3) d=18;;
    esac
    emit "$k" 2 "$((d-1))" "$((d-1))" --order
    emit "$k" 2 "$((d-1))" "$d" --order
done
