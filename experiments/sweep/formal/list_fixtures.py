"""Compare every Lean screen bit against each certified list, independently of the census counts.

Run the comparison from the repository root with
    python3 experiments/sweep/formal/verify.py --lists
"""

import gzip
import hashlib
import io
import json
import sys
from itertools import combinations
from pathlib import Path

NRANKS = 40320


def unrank(k: int) -> bytes:
    """Orders.lean swaps positions in the map from time slots to physical labels."""
    pi = bytearray(b"01234567")
    for n in range(1, 8):
        k, j = divmod(k, n + 1)  # j is the original k divided by n! modulo n+1
        pi[n], pi[j] = pi[j], pi[n]
    return bytes(pi)


def placements() -> list[bytes]:
    rows = []
    for pos in combinations(range(12), 4):
        for names in (b"1122", b"1212", b"1221"):
            p = bytearray(b"D" * 12)
            for i, c in zip(pos, names, strict=True):
                p[i] = c
            if all(b"D" in p[p.index(c) : p.rindex(c)] for c in b"12"):
                rows.append(bytes(p))
    return sorted(rows)


def unpack(word: bytes) -> int:
    """Lean emits each Nat as least-significant limb first."""
    chunks = word.split(b",")
    if len(chunks) > NRANKS // 64 or any(not c.isdigit() or len(c) > 20 for c in chunks):
        raise ValueError("invalid screen word")
    return int.from_bytes(b"".join(int(c).to_bytes(8, "little") for c in chunks), "little")


def check(output: bytes, results: Path) -> None:
    orders = {unrank(k): k for k in range(NRANKS)}
    rows = placements()
    if len(orders) != NRANKS or len(rows) != 954:
        raise ValueError("incorrect schedule space")
    actual = {}
    for p, line in zip(rows, output.splitlines(), strict=True):
        name, a, b, c = line.split()
        if p != name:
            raise ValueError(f"placement mismatch, expected {p!r}, got {name!r}")
        actual[p] = (unpack(a), unpack(b), unpack(c))

    summary = json.loads((results / "certificate_summary.json").read_text())["distances"]
    for slot, d in enumerate((5, 7, 9)):
        valid = gzip.decompress((results / f"d{d}_valid.txt.gz").read_bytes())
        source = summary[str(d)]
        if not source["certified"] or hashlib.sha256(valid).hexdigest() != source["valid_list_sha256"]:
            raise ValueError(f"uncertified or altered d={d} list")
        expected = {p: bytearray(NRANKS // 8) for p in rows}
        previous = b""
        for line in io.BytesIO(valid):
            if line <= previous or len(line) != 22 or line[12:13] != b" " or not line.endswith(b"\n"):
                raise ValueError(f"malformed or out-of-order d={d} line {line!r}")
            previous = line
            k = orders[line[13:21]]
            expected[line[:12]][k // 8] |= 1 << (k % 8)
        for p in rows:
            want = int.from_bytes(expected[p], "little")
            got = actual[p][slot]
            if diff := want ^ got:
                k = (diff & -diff).bit_length() - 1
                direction = "extra" if got >> k & 1 else "missing"
                raise ValueError(f"d={d} {direction} in Lean: {p.decode()} {unrank(k).decode()} (k={k})")
        print(f"d={d} all {len(rows) * NRANKS:,} decisions match, {valid.count(bytes([10])):,} valid")


if __name__ == "__main__":
    check(sys.stdin.buffer.read(), Path(sys.argv[1]))
