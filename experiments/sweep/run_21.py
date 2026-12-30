"""Rebuild the standalone audit and compare the complete ordered valid lists.

From the checkout root, use python3 /path/to/run_21.py OUTPUT_DIRECTORY.
No project Python imports or external dependencies are needed.
"""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from verify_21 import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cert", type=Path, default=Path("certify/results"))
    args = parser.parse_args()
    src = Path(__file__).with_name("twentyone.cpp")
    args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="suffix-") as tmp:
        exe = Path(tmp) / "audit"
        subprocess.run([os.environ.get("CXX", "c++"), "-O3", "-std=c++20", src, "-o", exe], check=True)
        subprocess.run([exe, args.out], check=True)
    verify(args.out / "common_witnesses.tsv")
    summary = json.loads((args.cert / "certificate_summary.json").read_text())["distances"]
    for d in ("5", "7", "9"):
        name = f"d{d}_valid.txt"
        valid = (args.out / name).read_bytes()
        sha = hashlib.sha256(valid).hexdigest()
        if (
            not summary[d]["certified"]
            or sha != summary[d]["valid_list_sha256"]
            or valid != gzip.decompress((args.cert / (name + ".gz")).read_bytes())
        ):
            raise ValueError(f"valid-list mismatch at d={d}")
        print(name, valid.count(b"\n"), sha, "OK")


if __name__ == "__main__":
    main()
