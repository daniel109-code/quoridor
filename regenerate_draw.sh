#!/bin/bash
# Rebuild four unpruned QP12 streams and compare each complete SHA-256 digest.
set -eu -o pipefail
ulimit -c 0
folder=${1:-build}
for who in 1 2;do
 for move in c5h d5h;do
  if test "$move" = c5h;then reply=e5;else reply=c5;fi
  key=7-7-5-draw.$move-$who
  expected=$(cut -d' ' -f1 "results/proof-$key.raw.sha256")
  actual=$("$folder/forever" 7 7 5 "$who" 85 85 --bits 19 --slots 40 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --fence 13 --loop --hints "hints/$key.hints" --limit 12250000 --proof - --line d2 d6 d3 d5 c1v d4 d5 "$move" "$reply" |sha256sum|cut -d' ' -f1)
  test "$actual" = "$expected"
  echo "$key raw proof reproduced $actual"
 done
done
