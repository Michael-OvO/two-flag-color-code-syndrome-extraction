"""Lemma (relabelling): kappa_{pi,P}(E) = kappa_{id,P}(pi^{-1} E), where
(pi^{-1} E) has time bit g equal to local bit pi(g) of E.  The table computed
directly from the columns of (pi, P) is compared with the base table read
through pi; the push-forward is a group action (Pi_{pi o sigma} = Pi_pi Pi_sigma);
and the location columns of (pi, P) are the images of those of (id, P) under
the permutation of local indices."""
import numpy as np

from common import (IDENTITY, Report, base_kappa, canonical_placements, events, kappa_direct, labelled_strings,
                    rng, suffix_columns, time_index)


def push(T, pi):
    return T[time_index(pi)]


def main() -> int:
    rep = Report("relabeling")
    g = rng(31)
    P = canonical_placements()
    bad = 0
    n = 0
    for _ in range(1500):
        seq = P[int(g.integers(len(P)))]
        pi = tuple(int(x) for x in g.permutation(8))
        n += 1
        if not np.array_equal(kappa_direct(pi, seq), base_kappa(seq)[time_index(pi)]):
            bad += 1
    rep.check("kappa_{pi,P} == kappa_{id,P} o pi^{-1} (canonical placements)", bad == 0, f"{n} cases, {bad} mismatches")
    L = labelled_strings()
    bad = 0
    for _ in range(500):
        seq = L[int(g.integers(len(L)))]
        pi = tuple(int(x) for x in g.permutation(8))
        if not np.array_equal(kappa_direct(pi, seq), base_kappa(seq)[time_index(pi)]):
            bad += 1
    rep.check("same identity on arbitrary labelled strings (incl. empty windows)", bad == 0, f"500 cases, {bad} mismatches")
    bad = 0
    for _ in range(500):
        T = g.integers(0, 9, 256)
        a = tuple(int(x) for x in g.permutation(8))
        b = tuple(int(x) for x in g.permutation(8))
        ab = tuple(a[b[i]] for i in range(8))
        if not np.array_equal(push(T, ab), push(push(T, b), a)):
            bad += 1
    rep.check("push-forward is a group action", bad == 0, f"500 cases, {bad} mismatches")
    bad = 0
    for _ in range(500):
        seq = P[int(g.integers(len(P)))]
        pi = tuple(int(x) for x in g.permutation(8))
        c0 = suffix_columns(events(IDENTITY, seq))
        c1 = suffix_columns(events(pi, seq))
        for (d0, f0), (d1, f1) in zip(c0, c1):
            img = 0
            for gg in range(8):
                if d0 >> gg & 1:
                    img |= 1 << pi[gg]
            if img != d1 or f0 != f1:
                bad += 1
    rep.check("columns of (pi,P) = Pi(columns of (id,P))", bad == 0, f"{bad} mismatching columns")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
