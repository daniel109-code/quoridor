#!/usr/bin/env bash
set -euo pipefail
mapfile -t sources < double.manifest
python3 -u double_plan.py --verify build/verify --tables --folder certificates/three-60 --recipe "${sources[@]}" --choices double-choices.lines --queue scratch/double.needs --csv double-evidence.csv --summary double7.csv
