"""Check individual local prices against kdp11's independent distance oracle."""
import argparse
import subprocess
from pathlib import Path

from audit_chain import require, toll

from twoflag.family import ROW_ORDER


def check(binary: Path, d: int):
    lines = subprocess.check_output([binary, "--distance", str(d), "--profiles"], text=True).splitlines()
    expected = {row for row, face in enumerate(ROW_ORDER[d]) if face[0] == "oct"}
    count = 0
    for line in lines:
        _, _, _, row, kind, *entries = line.split()
        if kind != "eta":
            continue
        i = int(row)
        expected.remove(i)
        _, a, b = ROW_ORDER[d][i]
        local = toll((a+b) % 2, a+b == (d-5)//2)
        require([int(x) for x in entries] == [d - t for t in local], (d, row))
        count += len(local)
    require(not expected, (d, expected))
    print(f"d={d} all {count} single-block completion costs matched", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    for distance in (5, 7, 9, 11):
        check(args.binary.resolve(), distance)
