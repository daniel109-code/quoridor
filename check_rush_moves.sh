#!/bin/bash
set -eu -o pipefail
python3 -u fixed_plan.py --verify build/verify --recipe recipes/rush-cross recipes/rush-close recipes/rush-switch recipes/rush-right --start 'd2 d6 d3 d5 f1h d4 d5 d5h' --start 'd2 d6 d3 d5 b1h d4 d5 d5h' --csv rush-rescue.csv
