"""Lemma (noiseless round), gadget part: for every event string (all 2970
labelled two-flag strings, admissible or not, and the fixed weight-4 string),
the CNOT sequence of the X-check gadget has the same Clifford tableau as the
bare fan-out prod_q CNOT(a -> q) tensored with the identity on the flags, and
the same holds for the Hadamard-dual Z-check gadget.  Hence a noiseless
gadget measures X(S) (resp. Z(S)) and leaves every flag in its initial
state, so each flag outcome is deterministic (0).  Uses stim tableaus."""
import stim

from common import IDENTITY, W4_EVENTS, Report, events, labelled_strings

ANCILLA = 0                 # qubit layout of one gadget: ancilla, then the data qubits, then the flags
EXAMPLE = "D1DDD1DDD2D2"


def gadget_circuit(gadget_events, n_data: int, n_flags: int, dual: bool, with_flags: bool = True) -> stim.Circuit:
    """The CNOTs of a gadget (X-check: ancilla -> target; dual: target -> ancilla),
    with or without the CNOTs to the flags."""
    lines = []
    for kind, x in gadget_events:
        if kind == "f" and not with_flags:
            continue
        target = 1 + x if kind == "d" else 1 + n_data + x
        lines.append(f"CX {target} {ANCILLA}" if dual else f"CX {ANCILLA} {target}")
    lines.append(f"I {n_data + n_flags}")       # so that the circuit acts on all qubits, also without flag CNOTs
    return stim.Circuit("\n".join(lines))


def main() -> int:
    report = Report("gadget_noiseless")
    cases = [(W4_EVENTS, 4, 1)] + [(events(IDENTITY, seq), 8, 2) for seq in labelled_strings()]
    mismatches = {False: 0, True: 0}            # by ``dual``
    for gadget_events, n_data, n_flags in cases:
        for dual in (False, True):
            flagged = stim.Tableau.from_circuit(gadget_circuit(gadget_events, n_data, n_flags, dual))
            bare = stim.Tableau.from_circuit(gadget_circuit(gadget_events, n_data, n_flags, dual, with_flags=False))
            mismatches[dual] += flagged != bare
    report.check("X-check gadgets equal bare fan-out (flags untouched)", mismatches[False] == 0,
                 f"{len(cases)} event strings, {mismatches[False]} mismatches")
    report.check("Z-check (dual) gadgets equal bare fan-in (flags untouched)", mismatches[True] == 0,
                 f"{len(cases)} event strings, {mismatches[True]} mismatches")
    # The fan-out maps X_a -> X_a X(S), so measuring X on the ancilla measures X(S); a flag's Z is unchanged.
    tableau = stim.Tableau.from_circuit(gadget_circuit(events(IDENTITY, EXAMPLE), 8, 2, dual=False))
    ancilla_x = tableau.x_output(ANCILLA)
    report.check("back-propagated ancilla X equals X_a X(S)", str(ancilla_x) == "+X" + "X" * 8 + "__",
                 f"X_a -> {ancilla_x}")
    first_flag = 1 + 8
    flag_z = tableau.z_output(first_flag)
    report.check("flag Z unchanged", str(flag_z) == "+" + "_" * 9 + "Z_", f"Z_f -> {flag_z}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
