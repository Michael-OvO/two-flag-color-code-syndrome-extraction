"""Theorem T6 (repeated rounds) and Lemma (propagation in the memory experiment)
on explicit circuits.

Circuit: data qubits prepared in |0> (RZ); R rounds of flagged extraction
(each round runs every X-check and every Z-check gadget on fresh ancillas and
flags, in the order 'XZ', 'ZX' or 'alt' = X and Z gadgets alternating check
by check); transversal Z readout of the data.  X-sector detectors: Z-check
outcome differences m_t + m_(t-1) (m_0 = 0), every X-check flag outcome, and
readout syndrome + m_R; observable: readout parity.  Faults: the X parts of
all single faults (X after every preparation, X-type Paulis after every
CNOT, every Z-basis measurement flip, readout flips included).

(a) lower bound (every order): no undetectable logical fault set of weight
    < w*(S), by exhaustive meet in the middle over the fault signatures;
(b) realisation (sub-round orders XZ, ZX): a minimum bad set of the column
    model placed in round t by the rules of the realisability lemma
    (location (j,k): X on the ancilla after event k-1, or after its
    preparation if k = 0; flag f: flip of its measurement; data q: X on q
    after the CNOT of the first X-check gadget containing q) uses distinct
    locations, triggers no detector and flips the observable.
Together: d_circ^X(R) = w*(S).  D3 (R = 1, 2, 3) and D5 valid and invalid
schedules (R = 1, 2, 3).  All orders used here are whole-gadget orders,
which satisfy the crossing condition of Assumption as:rounds; determinism of
the detectors, CNOT-level interleavings, full depolarizing noise and idle
noise are covered by multiround_stim.py."""
from common import (Circuit, Code, Report, build_round, canonical_placements, dp_witness, kappa, load_valid,
                    min_bad_weight, mitm_min_bad, mu_table, random_schedules, rng)

SEED = 59
ROUNDS = (1, 2, 3)
SUB_ROUND_ORDERS = ("XZ", "ZX")
N_D5_VALID = 6
D5_INVALID_WANTED = {2: 3, 3: 3, 4: 3}      # {w*: number of D5 schedules}
N_CANDIDATES = 400                          # random schedules searched for the invalid ones
OBSERVABLE = 1                              # bit 0 of a signature; the detectors are the higher bits


class MemoryExperiment:
    """The R-round memory experiment of one schedule: the explicit circuit and,
    for every measurement, the detectors and observable that its flip toggles."""

    def __init__(self, code: Code, pi, seq, n_rounds: int, order: str):
        self.code = code
        self.n_rounds = n_rounds
        self.circuit = Circuit()
        self.data = [self.circuit.qubit() for _ in range(code.n)]
        for q in self.data:
            self.circuit.add("RZ", q)
        round_of_measurement = []
        for t in range(n_rounds):
            build_round(code, pi, seq, order=order, circ=self.circuit, data=self.data)
            round_of_measurement += [t] * (len(self.circuit.tags) - len(round_of_measurement))
        for q in range(code.n):
            self.circuit.add("MZ", self.data[q], tag=("read", q))
        self.toggles = [self._toggled_by(tag, t) for tag, t in zip(self.circuit.tags, round_of_measurement)]
        self.toggles += [self._toggled_by(tag, None) for tag in self.circuit.tags[len(round_of_measurement):]]

    def _toggled_by(self, tag, t) -> int:
        """Signature bits toggled by a flip of the measurement ``tag`` of round t.

        Bit layout after the observable: per round the r difference detectors
        m_t + m_(t-1) and the X-check flags; then the r final detectors."""
        r = self.code.r
        bits_per_round = r + self.code.n_flags

        def difference(round_, row):
            return 1 << (1 + round_ * bits_per_round + row)

        def final(row):
            return 1 << (1 + self.n_rounds * bits_per_round + row)

        kind, number = tag
        if kind == "zanc":              # m_t enters its own difference detector and the next one (or the final one)
            return difference(t, number) | (difference(t + 1, number) if t + 1 < self.n_rounds else final(number))
        if kind == "xflag":
            return 1 << (1 + t * bits_per_round + r + number)
        if kind == "read":
            toggled = OBSERVABLE
            for row, support in enumerate(self.code.checks):
                if number in support:
                    toggled ^= final(row)
            return toggled
        return 0                        # X-check outcomes and Z-check flags are not X-sector detectors

    def signature(self, fault) -> int:
        """The detectors and observable toggled by one fault."""
        _, _, flips = self.circuit.effect(fault)
        signature = 0
        measurement = 0
        while flips:
            if flips & 1:
                signature ^= self.toggles[measurement]
            flips >>= 1
            measurement += 1
        return signature

    def has_no_logical_below(self, weight: int) -> bool:
        """(a): no set of fewer than ``weight`` X-type faults toggles the observable and no detector."""
        signatures = {self.signature(fault) for _, fault in self.circuit.single_faults(paulis="x")}
        signatures.discard(0)
        return mitm_min_bad(sorted(signatures), weight - 1) == weight

    def realising_faults(self, labels, t: int) -> list[tuple]:
        """(operation index, fault) for each column label, placed in round t."""
        code, circuit = self.code, self.circuit
        faults = []
        for label in labels:
            if label.startswith("data"):        # X on q after the CNOT of the first X-check gadget containing q
                q = int(label.removeprefix("data"))
                row = min(row for row, support in enumerate(code.checks) if q in support)
                gadget = circuit.gadgets[("X", row)][t]
                op = next(op for op in gadget["cx"] if circuit.ops[op][2] == self.data[q])
                faults.append((op, (op + 1, 1 << self.data[q], 0)))
            elif label.startswith("flag"):      # flip of the flag's measurement
                flag = int(label.removeprefix("flag"))
                n_w4 = len(code.w4)
                row = code.w4[flag] if flag < n_w4 else code.w8[(flag - n_w4) // 2]
                gadget = circuit.gadgets[("X", row)][t]
                op = gadget["flag_meas"][0 if flag < n_w4 else (flag - n_w4) % 2]
                faults.append((op, ("flip", circuit.meas_index[op])))
            else:                               # 'w4[row]loc{k}' or 'w8[row]loc{k}': X on the ancilla before event k
                row = int(label[label.index("[") + 1:label.index("]")])
                k = int(label[label.index("loc") + 3:])
                gadget = circuit.gadgets[("X", row)][t]
                op = gadget["prep"] if k == 0 else gadget["cx"][k - 1]
                faults.append((op, (op + 1, 1 << gadget["anc"], 0)))
        return faults

    def realisation_is_undetected_logical(self, labels, weight: int, t: int) -> bool:
        """(b): the bad set ``labels`` placed in round t uses ``weight`` distinct
        locations, toggles no detector and toggles the observable."""
        faults = self.realising_faults(labels, t)
        locations = [op for op, _ in faults]
        total = 0
        for _, fault in faults:
            total ^= self.signature(fault)
        return len(set(locations)) == len(locations) == weight and total == OBSERVABLE


def check_d3(report: Report, gen) -> None:
    code = Code(3)
    labels, w = dp_witness(code, None, None, 4)
    lower_bound = realisation = True
    for n_rounds in ROUNDS:
        for order in ("XZ", "ZX", "alt"):
            experiment = MemoryExperiment(code, None, None, n_rounds, order)
            lower_bound &= experiment.has_no_logical_below(w)
            if order in SUB_ROUND_ORDERS:
                realisation &= experiment.realisation_is_undetected_logical(labels, w, int(gen.integers(n_rounds)))
    report.check("D3: no undetectable logical of weight <= 2 (R = 1,2,3; XZ, ZX, alt)", lower_bound and w == 3)
    report.check("D3: weight-3 realisation undetected and logical (XZ, ZX)", realisation)


def d5_cases(gen) -> list[tuple]:
    """Listed D5-valid schedules and random schedules with the wanted values of w*, as (pi, seq)."""
    code = Code(5)
    mu = mu_table(5, 5)
    placements = canonical_placements()
    cases = []
    valid = load_valid(5)
    if valid:
        for i in gen.choice(len(valid), N_D5_VALID, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    wanted = dict(D5_INVALID_WANTED)
    for pi, seq in random_schedules(N_CANDIDATES, gen):
        w = min_bad_weight(code, kappa(pi, seq, cap=5), 5, True, mu)
        if wanted.get(w, 0) > 0:
            wanted[w] -= 1
            cases.append((pi, seq))
        if not any(wanted.values()):
            break
    return cases


def check_d5(report: Report, gen) -> None:
    code = Code(5)
    mu = mu_table(5, 5)
    cases = d5_cases(gen)
    histogram = {}
    lower_bound_failures = realisation_failures = n_realisations = 0
    for pi, seq in cases:
        labels, w = dp_witness(code, pi, seq, 6)
        assert w == min_bad_weight(code, kappa(pi, seq, cap=5), 5, True, mu)
        histogram[w] = histogram.get(w, 0) + 1
        for n_rounds in ROUNDS:
            for order in SUB_ROUND_ORDERS:
                experiment = MemoryExperiment(code, pi, seq, n_rounds, order)
                lower_bound_failures += not experiment.has_no_logical_below(w)
                t = int(gen.integers(n_rounds))
                realisation_failures += not experiment.realisation_is_undetected_logical(labels, w, t)
                n_realisations += 1
            lower_bound_failures += not MemoryExperiment(code, pi, seq, n_rounds, "alt").has_no_logical_below(w)
    report.note("D5 schedules by w*", dict(sorted(histogram.items())))
    report.check("D5: no undetectable logical of weight < w*(S) (R = 1,2,3; XZ, ZX, alt)", lower_bound_failures == 0,
                 f"{len(cases)} schedules, {lower_bound_failures} failures")
    report.check("D5: weight-w* realisation in a random round is undetected and logical (XZ, ZX)",
                 realisation_failures == 0, f"{n_realisations} circuits, {realisation_failures} failures")


def main() -> int:
    report = Report("multiround")
    gen = rng(SEED)
    check_d3(report, gen)
    check_d5(report, gen)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
