"""Lemma (noiseless gadgets): for every event string (all 2970 labelled two-flag
strings, admissible or not, and the fixed weight-4 string), the CNOT sequence
of the X-check gadget has the same Clifford tableau as the bare fan-out
prod_q CNOT(a -> q) tensored with the identity on the flags, and the same
holds for the Hadamard-dual Z-check gadget.  Hence a noiseless gadget
measures X(S) (resp. Z(S)) and leaves every flag in its initial state, so
each flag outcome is deterministic (0).  Uses stim tableaus."""
import stim

from common import Report, W4_EVENTS, events, labelled_strings


def gadget_circuit(evs, n_data: int, n_flags: int, dual: bool, with_flags: bool = True) -> stim.Circuit:
    # qubit 0 = ancilla, 1..n_data = data, then flags
    c = stim.Circuit()
    for kind, x in evs:
        if kind == "d":
            t = 1 + x
        elif with_flags:
            t = 1 + n_data + x
        else:
            continue
        c.append("CX", [t, 0] if dual else [0, t])
    # pad so that both circuits act on the same number of qubits
    c.append("I", [n_data + n_flags])
    return c


def main() -> int:
    rep = Report("gadget_noiseless")
    cases = [("w4", W4_EVENTS, 4, 1)] + [(s, events(tuple(range(8)), s), 8, 2) for s in labelled_strings()]
    bad = {False: 0, True: 0}
    for name, evs, nd, nf in cases:
        for dual in (False, True):
            t_flag = stim.Tableau.from_circuit(gadget_circuit(evs, nd, nf, dual, True))
            t_bare = stim.Tableau.from_circuit(gadget_circuit(evs, nd, nf, dual, False))
            if t_flag != t_bare:
                bad[dual] += 1
    rep.check("X-check gadgets equal bare fan-out (flags untouched)", bad[False] == 0,
              f"{len(cases)} event strings, {bad[False]} mismatches")
    rep.check("Z-check (dual) gadgets equal bare fan-in (flags untouched)", bad[True] == 0,
              f"{len(cases)} event strings, {bad[True]} mismatches")
    # The bare fan-out maps X_a -> X_a X(S) and Z_q -> Z_a Z_q: it measures X(S).
    t = stim.Tableau.from_circuit(gadget_circuit(events(tuple(range(8)), "D1DDD1DDD2D2"), 8, 2, False, True))
    xa = t.x_output(0)
    ok = str(xa) == "+X" + "X" * 8 + "__"
    rep.check("back-propagated ancilla X equals X_a X(S)", ok, f"X_a -> {xa}")
    zf = t.z_output(9)
    rep.check("flag Z unchanged", str(zf) == "+" + "_" * 9 + "Z_", f"Z_f -> {zf}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
