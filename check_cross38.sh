#!/bin/bash
set -eu -o pipefail
ulimit -c 0
rows=()
while IFS= read -r line;do rows+=(--start "$line");done <cross38.lines
python3 -u reply_tree.py --stock 10 --deadline 38 --deny --manifest cross38.manifest "${rows[@]}" "$@"
