"""Lemma (single-fault mapping) and Lemma (realisability) on the real circuit.

For one round of flagged extraction (X sub-round and Z sub-round, both
orders), every single circuit fault -- any nontrivial Pauli after any
preparation or CNOT, any measurement flip, any Pauli on a data qubit -- is
propagated with an explicit Pauli frame.  Its X-sector effect (data X part,
X-check flag flips) must be 0 or one of the column vectors of the model, and
its Z-sector effect (data Z part, Z-check flag flips) must be 0 or one of the
Z-sector column vectors (the same vectors when the Z-check gadgets use the
same event order; the reversed vectors in the reversed variant).

Realisability: every column is the X-effect of a single X-type fault with
zero Z-effect, and the faults chosen for distinct columns sit at distinct
locations (with and without time-0 data faults)."""
from common import (Code, REVERSAL, Report, W4_EVENTS, build_round, column_list, random_schedules,
                    rng)


def split_effect(circ, n, fault):
    x, z, flips = circ.effect(fault)
    xf = zf = 0
    j = 0
    while flips:
        if flips & 1:
            tag = circ.tags[j]
            if tag[0] == "xflag":
                xf ^= 1 << tag[1]
            elif tag[0] == "zflag":
                zf ^= 1 << tag[1]
        flips >>= 1
        j += 1
    mask = (1 << n) - 1
    return (x & mask, xf), (z & mask, zf)


def colset(code, pi, seq, reverse=False):
    if reverse:
        pr = None if pi is None else tuple(pi[i] for i in REVERSAL)
        sr = None if seq is None else seq[::-1]
        cols = column_list(code, pr, sr, W4_EVENTS[::-1])
    else:
        cols = column_list(code, pi, seq)
    return cols


def run_case(rep, code, pi, seq, order, zrev, label):
    circ, data = build_round(code, pi, seq, order=order, z_events_reversed=zrev)
    assert data == list(range(code.n))
    cx = {(dm, fm) for _, dm, fm in colset(code, pi, seq)}
    cz = {(dm, fm) for _, dm, fm in colset(code, pi, seq, reverse=zrev)}
    nf = badx = badz = 0
    for loc, fault in circ.single_faults(data_qubits=range(code.n), paulis="full"):
        ex, ez = split_effect(circ, code.n, fault)
        nf += 1
        if ex != (0, 0) and ex not in cx:
            badx += 1
        if ez != (0, 0) and ez not in cz:
            badz += 1
    ok = rep.check(f"{label} single faults map to columns", badx == 0 and badz == 0,
                   f"{nf} single faults; X-sector misses {badx}, Z-sector misses {badz}")
    # realisability
    cols = column_list(code, pi, seq)
    first_zcx = {}
    for row in range(code.r):
        for rec in circ.gadgets[("Z", row)]:
            for i in rec["cx"]:
                c_, t_ = circ.ops[i][1], circ.ops[i][2]
                if c_ < code.n and c_ not in first_zcx:
                    first_zcx[c_] = i
    for variant in ("time0", "zcnot"):
        locs, wrong = [], 0
        for lab, dm, fm in cols:
            if lab.startswith("data"):
                q = int(lab[4:])
                if variant == "time0":
                    loc, fault = ("data", q), (0, 1 << q, 0)
                else:
                    i = first_zcx[q]
                    loc, fault = ("cx", i), (i + 1, 1 << q, 0)
            elif lab.startswith("flag"):
                f = int(lab[4:])
                j = circ.tags.index(("xflag", f))
                loc, fault = ("meas", j), ("flip", j)
            else:
                gname, k = lab.split("loc")
                row = int(gname[3:-1])
                rec = circ.gadgets[("X", row)][0]
                k = int(k)
                i = rec["prep"] if k == 0 else rec["cx"][k - 1]
                loc, fault = ("op", i), (i + 1, 1 << rec["anc"], 0)
            ex, ez = split_effect(circ, code.n, fault)
            if ex != (dm, fm) or ez != (0, 0):
                wrong += 1
            locs.append(loc)
        rep.check(f"{label} realisability ({variant})", wrong == 0 and len(set(locs)) == len(locs),
                  f"{len(cols)} columns, {wrong} wrong effects, {len(locs) - len(set(locs))} shared locations")
    return ok


def main() -> int:
    rep = Report("fault_mapping")
    g = rng(7)
    run_case(rep, Code(3), None, None, "XZ", False, "D3 XZ")
    run_case(rep, Code(3), None, None, "ZX", True, "D3 ZX zrev")
    c5 = Code(5)
    for i, (pi, seq) in enumerate(random_schedules(6, g)):
        run_case(rep, c5, pi, seq, "XZ" if i % 2 == 0 else "ZX", i % 3 == 0, f"D5 #{i} {seq} {''.join(map(str, pi))}")
    c7 = Code(7)
    for i, (pi, seq) in enumerate(random_schedules(2, g)):
        run_case(rep, c7, pi, seq, "XZ", i == 1, f"D7 #{i} {seq} {''.join(map(str, pi))}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
