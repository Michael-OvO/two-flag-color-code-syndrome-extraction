"""Lemma A (an empty-window flag can be deleted): if no data event lies
between the two events of flag f, then kappa_S = kappa_{S minus f}.

Checked on all 1062 inadmissible labelled strings (uncapped, pi = id and a
random pi), for every empty-window flag; when both windows are empty also
kappa_S = kappa_bare.  The column-multiset identities used in the proof are
verified case by case (h = number of events of the other flag g inside the
window of f, sigma = column right after the window, 0 if none):
  h = 0:  cols(S) = cols(S - f) + {sigma, sigma + u_f}
  h = 1:  cols(S) = cols(S - f) + {sigma + u_f, sigma + u_f + u_g}
  h = 2:  cols(S) = cols(S - f - g) + {sigma, sigma + u_f, sigma + u_f, sigma + u_f + u_g}
The 9 single-flag strings with adjacent flag events reduce to the bare gadget."""
import itertools
from collections import Counter

import numpy as np

from common import (IDENTITY, Report, admissible, delete_flag, events, flag_chars, kappa_from_columns, labelled_strings,
                    rng, suffix_columns, window)


def cols(seq, pi=IDENTITY):
    return suffix_columns(events(pi, seq))


def tab(seq, pi=IDENTITY):
    return kappa_from_columns(cols(seq, pi))


def main() -> int:
    rep = Report("lemma_a")
    g = rng(53)
    bare = tab("D" * 8)
    I = [s for s in labelled_strings() if not admissible(s)]
    hist = Counter()
    bad_k = bad_bare = bad_cols = bad_rand = 0
    for s in I:
        for f in flag_chars(s):
            a, b = window(s, f)
            if "D" in s[a:b]:
                continue
            other = "2" if f == "1" else "1"
            h = s[a + 1:b].count(other)
            hist[h] += 1
            red = delete_flag(s, f)
            bad_k += not np.array_equal(tab(s), tab(red))
            pi = tuple(int(x) for x in g.permutation(8))
            bad_rand += not np.array_equal(tab(s, pi), tab(red, pi))
            uf = 1 << (int(f) - 1)
            ug = 1 << (int(other) - 1)
            cs = cols(s)
            sig = cs[b + 1] if b + 1 < len(cs) else (0, 0)
            add = lambda v, w: (v[0] ^ w[0], v[1] ^ w[1])
            if h == 0:
                extra = [sig, add(sig, (0, uf))]
                ok = Counter(cs) == Counter(cols(red)) + Counter(extra)
            elif h == 1:
                extra = [add(sig, (0, uf)), add(sig, (0, uf | ug))]
                ok = Counter(cs) == Counter(cols(red)) + Counter(extra)
            else:
                extra = [sig, add(sig, (0, uf)), add(sig, (0, uf)), add(sig, (0, uf | ug))]
                ok = Counter(cs) == Counter(cols(delete_flag(red, other))) + Counter(extra)
            bad_cols += not ok
        if all("D" not in s[slice(*window(s, f))] for f in flag_chars(s)):
            bad_bare += not np.array_equal(tab(s), bare)
    rep.note("empty-window (string, flag) pairs by h", dict(sorted(hist.items())))
    rep.check("kappa_S == kappa_(S - f), all inadmissible strings", bad_k == 0, f"{sum(hist.values())} cases, {bad_k} failures")
    rep.check("same with a random pi", bad_rand == 0, f"{bad_rand} failures")
    rep.check("both windows empty: kappa_S == kappa_bare", bad_bare == 0)
    rep.check("column-multiset identities for h = 0, 1, 2", bad_cols == 0, f"{bad_cols} failures")
    singles = ["".join("F" if i in (x, y) else "D" for i in range(10)) for x, y in itertools.combinations(range(10), 2)]
    empty = [s for s in singles if "D" not in s[s.index("F"):s.rindex("F")]]
    rep.check("9 adjacent single-flag strings reduce to the bare gadget",
              len(empty) == 9 and all(np.array_equal(tab(s), bare) for s in empty))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
