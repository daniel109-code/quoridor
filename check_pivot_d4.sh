set -eu -o pipefail
python3 -u reply_tree.py --deadline 64 --start 'd2 d6 d3 d5 b2h c5h e3 d4' --manifest pivot-d4.manifest --choices pivot-d4.lines --audit "$@"
