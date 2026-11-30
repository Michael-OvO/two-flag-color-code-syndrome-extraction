"""Schema JSON for the d = 9 4.8.8 color code with two-flag octagon gadgets, in the
format of Balint Pato's online pipeline (baseline/, SyndromeMeasurerWithSchema).

Gadget conventions copy baseline/concatenated_steane (CSSSingleFlagObservableMeasurement
with -separate_measure_reset true), so the comparison with the concatenated Steane code
uses identical circuits apart from the code and the octagon gadgets:

  Z-type check: flags R, H (|+>); ancilla R; CX data->ancilla and CX flag->ancilla in
                schedule order; M ancilla; flags H, M.
  X-type check: flags R (|0>); ancilla R, H; CX ancilla->data and CX ancilla->flag in
                schedule order; ancilla H, M; flags M.

Checks run one after another, never in parallel, as in the baseline. Measurement record
of each circuit: for every check in "checks" order, the ancilla, then its flags
(flag 1, flag 2). Squares carry one flag and octagons two, so the record has
24 + 18 + 2*6 = 54 bits per check type.

Noise (iti, as in the baseline's Noise.ITI): DEPOLARIZE1(p) after every H,
DEPOLARIZE2(p) after every CX, X_ERROR(p) after every reset and before every
measurement. No idle noise, no input noise.

The per-check CNOT order and flag positions come from twoflag_stim.circuits.make_layout
(the same convention as the certificate: the i-th data CNOT of an octagon acts on
support[pi[i]]; squares use "d f1s d d f1e d"). The same (placement, pi) runs on every
octagon and in both check types.

Extra JSON keys, ignored by the C++ schema reader, describe the measurement layout for
the decoder side (S7): "flags_per_check", "check_events", "schedule".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twoflag_stim.circuits import CODES, make_layout  # noqa: E402
from twoflag_stim.placements import string_to_tokens  # noqa: E402

D = 9
N_DATA, SUPPORTS = CODES[D]
N_CHECKS = len(SUPPORTS)
ANCILLA0 = N_DATA                  # ancilla of check i: 49 + i (as in the baseline)
FLAG0 = N_DATA + N_CHECKS          # flags follow all ancillas: 73, 74, ...


def placement_tokens(placement: str) -> str:
    """Accept a 12-character string over 1/2/D (certificate format) or a token string."""
    if set(placement) <= set("12D"):
        return " ".join(string_to_tokens(placement))
    return placement


def parse_pi(pi) -> list[int]:
    if isinstance(pi, str):
        return [int(c) for c in pi]
    return list(pi)


def check_gadgets(placement: str, pi) -> list[dict]:
    """One entry per check: its ancilla, flags and the time-ordered partner qubits."""
    layout = make_layout(D, parse_pi(pi), placement_tokens(placement), flagged="XZ")
    gadgets, next_flag = [], FLAG0
    for i, g in enumerate(layout.gadgets["Z"]):
        flags = list(range(next_flag, next_flag + len(g.flags)))
        next_flag += len(g.flags)
        events = [("d", q) if kind == "d" else ("f", flags[q]) for kind, q in g.events]
        gadgets.append({"ancilla": ANCILLA0 + i, "flags": flags, "events": events})
    # make_layout gives the X gadgets the same event order; check it.
    for gz, gx in zip(layout.gadgets["Z"], layout.gadgets["X"]):
        assert gz.events == gx.events
    return gadgets


class _Text:
    def __init__(self, p: float | None):
        self.p, self.lines = p, []

    def op(self, gate: str, *qubits: int):
        self.lines.append(f"{gate} " + " ".join(map(str, qubits)))
        if self.p is None:
            return
        if gate == "H":
            self.lines.append(f"DEPOLARIZE1({self.p}) " + " ".join(map(str, qubits)))
        elif gate == "CX":
            self.lines.append(f"DEPOLARIZE2({self.p}) " + " ".join(map(str, qubits)))
        elif gate == "R":
            self.lines.append(f"X_ERROR({self.p}) " + " ".join(map(str, qubits)))

    def measure(self, q: int):
        if self.p is not None:
            self.lines.append(f"X_ERROR({self.p}) {q}")
        self.lines.append(f"M {q}")


def measurement_circuit(gadgets: list[dict], check_type: str, p: float | None) -> str:
    """All checks of one type, one after another, in baseline gate order."""
    t = _Text(p)
    for g in gadgets:
        a, flags = g["ancilla"], g["flags"]
        for f in flags:
            t.op("R", f)
            if check_type == "Z":
                t.op("H", f)
        t.op("R", a)
        if check_type == "X":
            t.op("H", a)
        for kind, q in g["events"]:
            if check_type == "X":
                t.op("CX", a, q)
            else:
                t.op("CX", q, a)
        if check_type == "X":
            t.op("H", a)
        t.measure(a)
        for f in flags:
            if check_type == "Z":
                t.op("H", f)
            t.measure(f)
    return "\n".join(t.lines) + "\n"


def face_colors() -> dict[str, list[int]]:
    """Three-colouring of the faces (faces sharing an edge, i.e. two qubits, differ)."""
    sets = [set(s) for s in SUPPORTS]
    adj = [[j for j in range(N_CHECKS) if j != i and len(sets[i] & sets[j]) >= 2]
           for i in range(N_CHECKS)]
    color = [-1] * N_CHECKS

    def solve(k: int) -> bool:
        if k == N_CHECKS:
            return True
        for c in range(3):
            if all(color[j] != c for j in adj[k]):
                color[k] = c
                if solve(k + 1):
                    return True
        color[k] = -1
        return False

    if not solve(0):
        raise RuntimeError("faces are not 3-colourable")
    names = ["red", "green", "blue"]
    return {names[c]: [i for i in range(N_CHECKS) if color[i] == c] for c in range(3)}


def schema(placement: str, pi, p: float) -> dict:
    gadgets = check_gadgets(placement, pi)
    return {
        "checks": [[q for kind, q in g["events"] if kind == "d"] for g in gadgets],
        "indices": face_colors(),
        "noisy_measure_x": measurement_circuit(gadgets, "X", p),
        "noisy_measure_z": measurement_circuit(gadgets, "Z", p),
        "ideal_measure_x": measurement_circuit(gadgets, "X", None),
        "ideal_measure_z": measurement_circuit(gadgets, "Z", None),
        "input_noise": "",
        "flags_per_check": [len(g["flags"]) for g in gadgets],
        "check_events": [["d" if kind == "d" else f"f{g['flags'].index(q) + 1}"
                          for kind, q in g["events"]] for g in gadgets],
        "schedule": {"code": "488_d9", "placement": placement, "pi": parse_pi(pi),
                     "noise": "iti", "p": p},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--placement", required=True, help="e.g. 12DDD1DDDD2D (certificate format)")
    ap.add_argument("--pi", required=True, help="e.g. 06723145")
    ap.add_argument("-p", type=float, required=True)
    args = ap.parse_args(argv)
    json.dump(schema(args.placement, args.pi, args.p), sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
