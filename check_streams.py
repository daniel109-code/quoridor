#!/usr/bin/env python3
"""Replay a manifest of 7x7 P2 proofs with five walls each, without assuming any prior results."""
from pathlib import Path
import argparse
from side_plan import Evidence
from opening_plan import load

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verify'))
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    arg.add_argument('manifest',type=Path)
    opt=arg.parse_args()
    facts=Evidence()
    opt.draft=False
    load(facts,opt)
    print('All streams verified.',facts.files,'files,',facts.amount,'claims.')
if __name__=='__main__':main()
