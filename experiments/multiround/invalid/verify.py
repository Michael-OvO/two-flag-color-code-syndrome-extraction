"""Exact one- and two-unit increases in T6 distance at d=5.

Run with Python 3.10+ from any working directory.  --stim also compares the
complete single-fault signature sets against Stim's undecomposed detector
error model.  All code except for the optional Stim pass uses the stdlib.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from functools import reduce
from itertools import combinations
from operator import xor

# Literal supports from twoflag/codes.py, including their order.
ROWS = (
    (0, 1, 2, 3), (0, 2, 4, 5), (4, 5, 8, 9), (8, 9, 12, 13), (7, 11, 15, 16),
    (6, 7, 10, 11), (10, 11, 14, 15), (2, 3, 5, 6, 9, 10, 13, 14),
)
N = 17
GADGETS = tuple(f"{basis}{j}" for basis in "XZ" for j in range(8))


@dataclass(frozen=True)
class Case:
    name: str
    order: str
    placement: str
    # Run each gadget up to the indicated CNOT count. No count means finish.
    steps: str
    point: int
    # Checks to flip in addition to the suffix and point, indexed by memory.
    fix_z: tuple[int, ...]
    fix_x: tuple[int, ...]


CASES = (
    Case("gap1", "01243567", "D1DD1DD2DD2D",
         "X0 X1 X2 X3 X4 X5 X6 Z0 Z1 Z2 Z3 Z4 Z5 Z6 Z7:5 X7:7 Z7 X7",
         12, (7,), (7,)),
    Case("gap2", "01462357", "1DDDD12DDDD2",
         "X0 X3 X4 X5 X6 Z0 Z3 Z4 Z5 Z6 X2:1 X1 X7:2 Z1:4 Z7:10 X2 Z2 X7 Z1 Z7",
         4, (1, 7), (2, 7)),
)


def require(test, message):
    if not test:
        raise AssertionError(message)


def syndrome(sites):
    return tuple(j for j, row in enumerate(ROWS) if len(set(row) & set(sites)) % 2)


def local_audit():
    """Check the geometry used in the upper bound and the two examples."""
    h = set(ROWS[7])
    require(all(not syndrome(s) for s in ROWS), "noncommuting supports")
    require(all(syndrome(s) for k in (1, 3) for s in combinations(range(N), k)),
            "odd logical of weight <5")
    require(len({syndrome([q]) for q in range(N)}) == N, "equal data columns")
    require(max(len(syndrome([q])) for q in set(range(N)) - h) == 3,
            "external incidence differs from three")
    completions = {s: q for s in combinations(sorted(h), 4) for q in range(N)
                   if not syndrome((*s, q)) and q not in h}
    require(len(completions) == 10, "unexpected number of completable masks")
    for case in CASES:
        require(sorted(case.order) == list("01234567"), "permutation")
        require(sorted(case.placement) == list("1122DDDDDDDD"), "placement")
        for flag in "12":
            require("D" in case.placement.split(flag)[1], "empty flag window")
            require(case.placement[6:].count(flag) % 2 == 0, "suffix not neutral")
        suffix = tuple(sorted(ROWS[7][int(i)] for i in case.order[4:]))
        require(case.placement[6:].count("D") == 4 and completions[suffix] == case.point,
                "wrong completion")


@dataclass(frozen=True)
class Gate:
    op: str
    qubits: tuple[int, ...]
    tag: str = ""
    noisy: bool = True


def build(case: Case, rounds: int, memory: str, mode: str, idle: bool):
    """Build the actual gate order once. All resets and measurements are explicit."""
    aligned = mode == "aligned"
    own = "X" if memory == "Z" else "Z"
    data = tuple(range(N))
    gates = [Gate("R" + memory, data, noisy=not aligned)]
    detectors = []
    witness = set()
    first_free = N
    for t in range(rounds):
        # Optional round-start data faults. The aligned input itself is ideal.
        gates.append(Gate("idle", data))
        events, anc, flags = {}, {}, {}
        for g in GADGETS:
            row = ROWS[int(g[1])]
            count = 2 if len(row) == 8 else 1
            anc[g] = first_free
            flags[g] = tuple(range(first_free + 1, first_free + count + 1))
            first_free += count + 1
            gates.append(Gate("R" + g[0], (anc[g],)))
            gates.append(Gate("R" + ("Z" if g[0] == "X" else "X"), flags[g]))
            if len(row) == 8:
                order, placement = case.order, case.placement
            else:
                order, placement = "0123", "D1DD1D"
            it = iter(row[int(i)] for i in order)
            events[g] = [next(it) if v == "D" else flags[g][int(v) - 1] for v in placement]

        live = data + tuple(q for g in GADGETS for q in (anc[g], *flags[g]))
        pos = {g: 0 for g in GADGETS}
        times = {}
        for step in (GADGETS if mode == "subround" else case.steps.split()):
            g, _, stop = step.partition(":")
            end = int(stop) if stop else len(events[g])
            require(pos[g] < end <= len(events[g]), "bad segment")
            for k in range(pos[g], end):
                q = events[g][k]
                times[g, q] = len(gates)
                pair = (anc[g], q) if g[0] == "X" else (q, anc[g])
                gates.append(Gate("CX", pair, f"{t}/{g}/{k + 1}"))
                if idle:
                    gates.append(Gate("idle", tuple(s for s in live if s not in pair)))
            pos[g] = end
        require(all(pos[g] == len(events[g]) for g in GADGETS), "incomplete round")
        for i, a in enumerate(ROWS):
            for j, b in enumerate(ROWS):
                before = sum(times[f"Z{j}", q] < times[f"X{i}", q] for q in set(a) & set(b))
                require(before % 2 == 0, f"odd crossing on {i}, {j}")
        for g in GADGETS:
            gates.append(Gate("M" + g[0], (anc[g],), f"{t}/{g}"))
            for k, q in enumerate(flags[g]):
                name = f"{t}/{g}/flag{k}"
                gates.append(Gate("M" + ("Z" if g[0] == "X" else "X"), (q,), name))
                if g[0] == own:
                    detectors.append([name])
        if not aligned:
            for j in range(8):
                detectors.append([f"{t}/{memory}{j}"] + ([f"{t-1}/{memory}{j}"] if t else []))
        if t == 0:
            # One ancilla fault after six CNOTs in the first round.
            witness.add((f"0/{own}7/6", anc[own + "7"]))
            if mode == "interleaved":
                for j in (case.fix_z if memory == "Z" else case.fix_x):
                    witness.add((f"0/{memory}{j}", anc[memory + str(j)]))
        if idle:
            gates.append(Gate("idle", data))
    for q in data:
        gates.append(Gate("M" + memory, (q,), f"r{q}", noisy=not aligned))
    for j, row in enumerate(ROWS):
        detectors.append([f"r{q}" for q in row] + ([] if aligned else [f"{rounds-1}/{memory}{j}"]))
    observable = [f"r{q}" for q in data]
    # For the explicit witness we want the ordinary point in the same round
    # as the suffix. Insert it on the last or first *incident* gate, or at
    # round start if the measuring subround follows the faulty gadget.
    at_start = mode == "subround" and own == "X"
    start_idx = next(i for i, op in enumerate(gates) if op.op == "idle")
    gates[start_idx] = Gate("idle", data, "start")
    last = next(op for op in reversed(gates) if op.op == "CX" and
                op.tag.startswith("0/") and case.point in op.qubits)
    witness.add(("start" if at_start else last.tag, case.point))
    return gates, detectors, observable, witness


def frame_keys(circuit, memory):
    """Pull back detector bits through each CNOT, tracking all fault locations."""
    gates, detectors, observable, witness = circuit
    reads = {}
    for i, terms in enumerate([observable] + detectors):
        for term in terms:
            reads[term] = reads.get(term, 0) ^ (1 << i)
    frame = {}
    keys = set()
    present = set()
    injected = 0
    for gate in reversed(gates):
        if gate.op.startswith("M"):
            q, = gate.qubits
            frame[q] = reads.get(gate.tag, 0)
            require(not frame[q] or gate.op[1] == memory, "wrong measurement basis")
        if gate.noisy:
            for q in gate.qubits:
                key = frame.get(q, 0)
                keys.add(key)
                if (gate.tag, q) in witness:
                    present.add((gate.tag, q))
                    injected ^= key
        if gate.op == "CX":
            # The three nontrivial projected Pauli patterns at the same location.
            c, t = gate.qubits if memory == "Z" else reversed(gate.qubits)
            frame[c] = frame.get(c, 0) ^ frame.get(t, 0)
            keys.add(frame[c])
        elif gate.op.startswith("R"):
            for q in gate.qubits:
                frame[q] = 0
    require(present == witness and injected == 1, "explicit witness failed")
    return keys - {0}


def stim_keys(circuit, memory):
    """Independent full depolarizing extraction and deterministic witness replay."""
    import stim

    gates, detectors, observable, witness = circuit
    noisy, fixed = [], []
    index = {}
    for gate in gates:
        args = " ".join(map(str, gate.qubits))
        if gate.op != "idle":
            ideal = f"{gate.op} {args}"
            if gate.op.startswith("M"):
                index[gate.tag] = len(index)
                noisy.append(f"{gate.op}(0.001) {args}" if gate.noisy else ideal)
                if (gate.tag, gate.qubits[0]) in witness:
                    fixed.append(f"{'X' if memory == 'Z' else 'Z'}_ERROR(1) {args}")
                fixed.append(ideal)
                continue
            fixed.append(ideal)
            noisy.append(ideal)
        if gate.noisy:
            noisy.append(f"DEPOLARIZE{2 if gate.op == 'CX' else 1}(0.001) {args}")
            for q in gate.qubits:
                if (gate.tag, q) in witness:
                    fixed.append(f"{'X' if memory == 'Z' else 'Z'}_ERROR(1) {q}")
    declarations = []
    for i, terms in enumerate([observable] + detectors):
        kind = "DETECTOR" if i else "OBSERVABLE_INCLUDE(0)"
        declarations.append(kind + " " + " ".join(f"rec[{index[k]-len(index)}]" for k in terms))
    model = stim.Circuit("\n".join(noisy + declarations)).detector_error_model(decompose_errors=False)
    keys = set()
    for op in model:
        if op.type != "error":
            continue
        keys.add(reduce(xor, (1 if x.is_logical_observable_id() else 2 << x.val
                              for x in op.targets_copy()), 0))
    replay = stim.Circuit("\n".join(fixed + declarations))
    replay.detector_error_model(decompose_errors=False)  # rejects nondeterministic observables
    dets, obs = replay.compile_detector_sampler(seed=23).sample(shots=1, separate_observables=True)
    require(not dets.any() and obs[0, 0], "Stim witness replay failed")
    return keys - {0}


def distance_at_most_four(keys):
    """Exact meet-in-the-middle, grouping by the largest detector index.

    In a solution, two or four terms have the highest detector bit. For
    two, pair each with a lower term, padding with zero when needed. For
    four, pair within the highest group. No global quadratic table is needed.
    """
    if 1 in keys:
        return 1
    if any(v ^ 1 in keys for v in keys):
        return 2
    groups = defaultdict(list)
    for v in keys:
        groups[v.bit_length()].append(v)
    for high in groups.values():
        if any(a ^ b ^ 1 in keys for a, b in combinations(high, 2)):
            return 3
    lower = []
    for bit in sorted(groups):
        high = groups[bit]
        if len(high) >= 2:
            pairs = {a ^ b for a in high for b in lower}
            if any(v ^ 1 in pairs for v in pairs):
                return 4
        if len(high) >= 4:
            pairs = {a ^ b for a, b in combinations(high, 2)}
            if any(v ^ 1 in pairs for v in pairs):
                return 4
        lower.extend(high)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, nargs="+", default=[1, 2, 5])
    parser.add_argument("--stim", action="store_true", help="cross-check using Stim 1.16")
    args = parser.parse_args()
    if min(args.rounds) < 1:
        parser.error("round counts must be positive")
    local_audit()
    tested = 0
    for case in CASES:
        for mode in ("aligned", "subround", "interleaved"):
            for r in ([1] if mode == "aligned" else args.rounds):
                counts = set()
                expected = 2 if mode != "interleaved" else 2 + len(case.fix_z)
                for memory in "ZX":
                    baseline = None
                    for idle in (False, True):
                        c = build(case, r, memory, mode, idle)
                        keys = frame_keys(c, memory)
                        require(len(c[-1]) == expected, "incorrect number of witness faults")
                        if idle:
                            require(keys == baseline, "idles change the signatures")
                        baseline = keys
                        if args.stim:
                            require(stim_keys(c, memory) == keys, "Stim/Pauli-frame disagreement")
                        require(distance_at_most_four(keys) == expected, "wrong distance")
                        counts.add(len(keys))
                        tested += 1
                print(f"{case.name} {mode:<12} R={r} signatures={sorted(counts)} distance={expected}")
    print(f"PASS  {tested} circuits, both memories, idles on/off, Stim={args.stim}")


if __name__ == "__main__":
    main()
