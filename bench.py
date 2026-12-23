"""Measure serial and aggregate throughput for a fixed, known 9×9 query."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import platform
import re
import resource
import subprocess
import time

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--bin", type=Path, default=Path("portable"))
    args = parser.parse_args()
    if not 1 <= args.workers <= 128:
        parser.error("Choose between 1 and 128 workers")
    flags = ["--bits", "20", "--slots", "32", "--trim", "--order",
             "--local", "--loop", "--shift"]
    command = [str(args.bin / "vector"), "9","9","3","2","18","18", *flags]
    def run(_):
        proc = subprocess.run(command, capture_output=True, text=True, check=True)
        match = re.search(r"plies=36 PROVEN move=- t=18 .*?nodes=(\d+)",proc.stdout)
        if not match:
            raise RuntimeError(proc.stdout + proc.stderr)
        return int(match.group(1))
    print(platform.system(), platform.machine(), flush=True)
    print(" ".join(command), flush=True)
    for count in sorted({1,args.workers}):
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=count) as pool:
            nodes = list(pool.map(run,range(count)))
        elapsed = time.perf_counter()-start
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime
        if len(set(nodes)) != 1:
            raise RuntimeError("The fixed query had inconsistent work counts")
        print(f"{count} worker(s) × {nodes[0]:,} nodes, all proved P2 by 36 plies",flush=True)
        print(f"  {elapsed:.3f} s wall, {cpu:.3f} s CPU, {sum(nodes)/elapsed/1e6:.3f} million nodes/s total, "
              f"{sum(nodes)/cpu/1e6:.3f} million nodes/CPU second",flush=True)
if __name__ == "__main__":
    main()
