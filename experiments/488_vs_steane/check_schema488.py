"""Verification gates for schema488.py (task S6 in TASKS.md).

Gate 1, locations: fault locations per round and per check type, counted with the
  convention of Table I of Pato-Tansuwannont-Brown (gates = CX + H, preparation and
  measurement = R + M). Calibrated on the baseline's own concatenated Steane schema,
  which must give 216 / 96.
Gate 2, distance: a memory circuit assembled only from the schema's circuits (ideal
  round, noisy round, ideal round, transversal readout) must have exact circuit
  distance 9 on valid schedules and the predicted value below 9 on invalid ones. The
  exact search is twoflag_stim's dem_mindist. Both memory bases are run: Z basis (X
  faults, X-check flags matter) and X basis (Z faults, Z-check flags matter).
Gate 3, model agreement: on schedules with known w* (certified valid, certified
  w* = 8 on V7 minus V9, and random invalid ones), the schema's circuit distance equals
  the w* predicted by the twoflag verifier.

Usage: python experiments/488_vs_steane/check_schema488.py [--steane-schema PATH] [--random N]
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
import time
from pathlib import Path

import stim

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import schema488  # noqa: E402
from twoflag_stim.distance import exact_distance  # noqa: E402

N = schema488.N_DATA
P_DEM = 0.001   # any p > 0; the DEM structure, not the rates, decides the distance


# --------------------------------------------------------------------------- gate 1
def locations(circuit_text: str) -> tuple[int, int]:
    gates = prep_meas = 0
    for line in circuit_text.splitlines():
        parts = line.split()
        if not parts:
            continue
        g, qs = parts[0], parts[1:]
        if g == "CX":
            gates += len(qs) // 2
        elif g == "H":
            gates += len(qs)
        elif g in ("R", "M"):
            prep_meas += len(qs)
    return gates, prep_meas


# --------------------------------------------------------------------------- gate 2
def memory_circuit(sch: dict, basis: str) -> stim.Circuit:
    """Data prepared in |0> (basis Z) or |+> (basis X); rounds ideal, noisy, ideal, each
    the Z-type checks then the X-type checks (the baseline's ZX order); noiseless
    transversal readout. Detectors: every check outcome against the previous round in
    the sector where it is deterministic, every flag of the noisy round, and the readout
    against the last round. Observable: Z^n (basis Z) or X^n (basis X)."""
    det_type = "Z" if basis == "Z" else "X"   # checks whose outcomes are deterministic
    layout = sch["record_layout"]
    n_checks = len(sch["checks"])
    syn_pos = [pos for pos, e in enumerate(layout) if e[0] == "syn"]
    flag_pos = [pos for pos, e in enumerate(layout) if e[0] == "flag"]
    assert [layout[pos][1] for pos in syn_pos] == list(range(n_checks))
    c = stim.Circuit()
    c.append("R" if basis == "Z" else "RX", range(N))
    m = 0                                       # measurements so far
    rec: list[dict[str, list[int]]] = []        # per round: type -> ancilla meas indices
    for kind in ("ideal", "noisy", "ideal"):
        r = {}
        flag_meas = []
        for t in ("Z", "X"):
            circ = stim.Circuit(sch[f"{kind}_measure_{t.lower()}"])
            assert circ.num_measurements == len(layout)
            c += circ
            r[t] = [m + pos for pos in syn_pos]
            if kind == "noisy":
                flag_meas += [(t, m + pos) for pos in flag_pos]
            m += len(layout)
        if kind == "noisy":
            for _, k in flag_meas:
                c.append("DETECTOR", [stim.target_rec(k - m)])
        if rec:
            for i in range(n_checks):
                a, b = r[det_type][i], rec[-1][det_type][i]
                c.append("DETECTOR", [stim.target_rec(a - m), stim.target_rec(b - m)])
        else:
            if det_type == "Z":   # first-round Z checks on |0>^n are deterministic 0
                for i in range(n_checks):
                    c.append("DETECTOR", [stim.target_rec(r["Z"][i] - m)])
            else:
                for i in range(n_checks):
                    c.append("DETECTOR", [stim.target_rec(r["X"][i] - m)])
        rec.append(r)
    c.append("M" if basis == "Z" else "MX", range(N))
    data = list(range(m, m + N))
    m += N
    for i, sup in enumerate(sch["checks"]):
        c.append("DETECTOR", [stim.target_rec(data[q] - m) for q in sup]
                 + [stim.target_rec(rec[-1][det_type][i] - m)])
    c.append("OBSERVABLE_INCLUDE", [stim.target_rec(data[q] - m) for q in range(N)], 0)
    return c


def circuit_distance(placement: str, pi, max_weight: int = 9, timeout: float = 1800) -> dict:
    sch = schema488.schema(placement, pi, P_DEM)
    out = {}
    for basis in ("Z", "X"):
        t0 = time.time()
        res = exact_distance(memory_circuit(sch, basis), max_weight, want_witness=False,
                             timeout=timeout)
        out[basis] = (res.distance, round(time.time() - t0, 1))
    return out


# --------------------------------------------------------------------------- inputs
def load_list(d: int) -> list[tuple[str, str]]:
    with gzip.open(ROOT / "certify" / "results" / f"d{d}_valid.txt.gz", "rt") as f:
        return [tuple(line.split()) for line in f if line.strip()]


def twoflag_wstar(rows: list[tuple[str, str]]) -> list[int]:
    """w* at d = 9 predicted by the twoflag verifier (capped at 9)."""
    from twoflag.schedule import Schedule
    from twoflag.verify import Verifier
    v = Verifier.for_distance(9)
    return [v.min_bad_weight(Schedule(tuple(int(ch) for ch in pi), placement))
            for placement, pi in rows]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steane-schema", help="baseline concatenated Steane schema JSON (gate 1 calibration)")
    ap.add_argument("--random", type=int, default=2, help="random invalid schedules for gate 3")
    ap.add_argument("--valid", type=int, default=2, help="certified valid schedules for gate 2")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--skip-distance", action="store_true")
    args = ap.parse_args(argv)
    report = {}

    # gate 1
    if args.steane_schema:
        st = json.load(open(args.steane_schema))
        report["locations_concatenated_steane"] = {t: locations(st[f"noisy_measure_{t}"]) for t in "xz"}
    sch = schema488.schema("12DDD1DDDD2D", "06723145", 0.001)
    report["locations_488"] = {t: locations(sch[f"noisy_measure_{t}"]) for t in "xz"}
    print(json.dumps(report, indent=1), flush=True)
    if args.skip_distance:
        return 0

    # gates 2 and 3
    rng = random.Random(args.seed)
    v9 = load_list(9)
    v7 = load_list(7)
    v9set = set(v9)
    gap = [r for r in v7 if r not in v9set]          # certified w* = 8 at d = 9
    from twoflag_stim.placements import placement_strings, lehmer_unrank
    rows = [("valid", r) for r in rng.sample(v9, args.valid)]
    rows += [("V7-V9 (w*=8)", rng.choice(gap))]
    for _ in range(args.random):
        pl = placement_strings()[rng.randrange(954)]
        pi = "".join(map(str, lehmer_unrank(rng.randrange(40320))))
        rows.append(("random", (pl, pi)))
    predicted = twoflag_wstar([r for _, r in rows])
    results = []
    for (label, (pl, pi)), w in zip(rows, predicted):
        d = circuit_distance(pl, pi)
        ok = d["Z"][0] == w and d["X"][0] == w
        results.append({"set": label, "placement": pl, "pi": pi, "twoflag_wstar": w,
                        "circuit_distance_Z_basis": d["Z"], "circuit_distance_X_basis": d["X"],
                        "agree": ok})
        print(json.dumps(results[-1]), flush=True)
    report["distance"] = results
    report["all_agree"] = all(r["agree"] for r in results)
    print("ALL AGREE" if report["all_agree"] else "MISMATCH", flush=True)
    return 0 if report["all_agree"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
