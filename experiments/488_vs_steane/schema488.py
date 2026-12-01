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
of each circuit (padded so that it alternates syndrome bit, flag bit, which the
baseline's time decoders assume: even positions are generators, odd ones flags):
  square:  ancilla, flag
  octagon: ancilla, flag 1, PAD, flag 2
PAD is a noiseless R/M of a spare qubit, always 0; the time decoder sees it as an extra
generator bit that never fires. Per check type: 18*2 + 6*4 = 60 bits, i.e. 24 real
syndrome bits, 30 flag bits and 6 pads.

Noise (iti, as in the baseline's Noise.ITI): DEPOLARIZE1(p) after every H,
DEPOLARIZE2(p) after every CX, X_ERROR(p) after every reset and before every
measurement. No idle noise, no input noise.

Idle noise (S9, --noise sd | wi2 | wi5 | wi10 | wi100 | wi1000, as in the baseline's
NOISE_MAP): the same gate noise, plus DEPOLARIZE1(p_idle) on every system qubit that is
idle in a moment, with p_idle = p (sd) or p / factor (wiN). This copies cirq's
with_noise on the baseline circuit, which is fully serial: every gate, reset and
measurement is its own moment, and the system qubits are all data, ancilla and flag
qubits of the circuit (here 103; the PAD qubit is not a system qubit and gets no noise).

The per-check CNOT order and flag positions come from twoflag_stim.circuits.make_layout
(the same convention as the certificate: the i-th data CNOT of an octagon acts on
support[pi[i]]; squares use "d f1s d d f1e d"). The same (placement, pi) runs on every
octagon and in both check types.

Extra JSON keys, ignored by the C++ schema reader, describe the layout for the decoder
side (S7):
  "flags_per_check", "check_events", "schedule";
  "record_layout": per record position ["syn", check] | ["flag", check, k] | ["pad"];
  "events_global": per check, the time-ordered partners, data qubit q as q and flag
      number g (global, in check order) as -(g+1);
  "lut_record_index", "lut_generator_index": the 54 lookup-table bits (per check: its
      syndrome bit, then its flags) as record positions, and the check index of each
      syndrome bit (-1 for a flag bit).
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
N_FLAGS = sum(1 if len(s) == 4 else 2 for s in SUPPORTS)   # 30
PAD_QUBIT = FLAG0 + N_FLAGS        # 103: noiseless padding measurement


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


IDLE_FACTOR = {"iti": None, "sd": 1, "wi2": 2, "wi5": 5, "wi10": 10, "wi100": 100, "wi1000": 1000}
SYSTEM_QUBITS = list(range(PAD_QUBIT))          # data, ancillas, flags


class _Text:
    def __init__(self, p: float | None, noise: str = "iti"):
        self.p, self.lines = p, []
        f = IDLE_FACTOR[noise]
        self.p_idle = None if (p is None or f is None) else p / f

    def idle(self, *busy: int):
        """One moment: idle depolarizing on every other system qubit."""
        if self.p_idle is None:
            return
        rest = [q for q in SYSTEM_QUBITS if q not in busy]
        self.lines.append(f"DEPOLARIZE1({self.p_idle}) " + " ".join(map(str, rest)))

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
        self.idle(*qubits)

    def measure(self, q: int):
        if self.p is not None:
            self.lines.append(f"X_ERROR({self.p}) {q}")
            self.idle(q)
        self.lines.append(f"M {q}")


def measurement_circuit(gadgets: list[dict], check_type: str, p: float | None,
                        noise: str = "iti") -> str:
    """All checks of one type, one after another, in baseline gate order."""
    t = _Text(p, noise)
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
        for k, f in enumerate(flags):
            if check_type == "Z":
                t.op("H", f)
            if k > 0:                       # PAD before every flag after the first
                t.lines += [f"R {PAD_QUBIT}", f"M {PAD_QUBIT}"]
            t.measure(f)
    return "\n".join(t.lines) + "\n"


def record_layout(gadgets: list[dict]) -> list[list]:
    out = []
    for i, g in enumerate(gadgets):
        out.append(["syn", i])
        for k in range(len(g["flags"])):
            if k > 0:
                out.append(["pad"])
            out.append(["flag", i, k])
    return out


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


def schema(placement: str, pi, p: float, noise: str = "iti") -> dict:
    gadgets = check_gadgets(placement, pi)
    layout = record_layout(gadgets)
    flag_number = {f: n for n, f in enumerate(f for g in gadgets for f in g["flags"])}
    lut = [pos for pos, e in enumerate(layout) if e[0] != "pad"]
    return {
        "record_layout": layout,
        "events_global": [[q if kind == "d" else -(flag_number[q] + 1) for kind, q in g["events"]]
                          for g in gadgets],
        "lut_record_index": lut,
        "lut_generator_index": [layout[pos][1] if layout[pos][0] == "syn" else -1 for pos in lut],
        "checks": [[q for kind, q in g["events"] if kind == "d"] for g in gadgets],
        "indices": face_colors(),
        "noisy_measure_x": measurement_circuit(gadgets, "X", p, noise),
        "noisy_measure_z": measurement_circuit(gadgets, "Z", p, noise),
        "ideal_measure_x": measurement_circuit(gadgets, "X", None),
        "ideal_measure_z": measurement_circuit(gadgets, "Z", None),
        "input_noise": "",
        "flags_per_check": [len(g["flags"]) for g in gadgets],
        "check_events": [["d" if kind == "d" else f"f{g['flags'].index(q) + 1}"
                          for kind, q in g["events"]] for g in gadgets],
        "schedule": {"code": "488_d9", "placement": placement, "pi": parse_pi(pi),
                     "noise": noise, "p": p},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--placement", required=True, help="e.g. 12DDD1DDDD2D (certificate format)")
    ap.add_argument("--pi", required=True, help="e.g. 06723145")
    ap.add_argument("-p", type=float, required=True)
    ap.add_argument("--noise", default="iti", choices=sorted(IDLE_FACTOR))
    args = ap.parse_args(argv)
    json.dump(schema(args.placement, args.pi, args.p, args.noise), sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
