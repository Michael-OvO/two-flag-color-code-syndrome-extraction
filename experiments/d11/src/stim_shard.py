"""Resumable shard driver for the Stim cross-check at d = 11 (see stim_d11.py).
usage: stim_shard.py LIST OUT k nshards [maxweight] [exp] [seconds]
Processes the lines i of LIST with i % nshards == k that are not yet in OUT; appends one JSON line each.
Stops by itself after `seconds` (default 2200) so that no run exceeds the 40-minute rule."""
import sys, time, json, os
from gen488 import d11_rows
import twoflag_stim.circuits as C
from twoflag_stim.circuits import experiment_a, experiment_b
from twoflag_stim.distance import exact_distance

n, rows, _ = d11_rows()
C.CODES[11] = (n, [list(s) for s in rows])
lst = [l.split() for l in open(sys.argv[1]) if l.strip()]
out, k, ns = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
maxw = int(sys.argv[5]) if len(sys.argv) > 5 else 10
exp = sys.argv[6] if len(sys.argv) > 6 else "A"
budget = float(sys.argv[7]) if len(sys.argv) > 7 else 2200.0
done = set()
if os.path.exists(out):
    for l in open(out):
        try:
            r = json.loads(l); done.add((r["placement"], r["pi"]))
        except Exception:
            pass
t0 = time.time()
with open(out, "a") as f:
    for i, (P, pi) in enumerate(lst):
        if i % ns != k or (P, pi) in done:
            continue
        if time.time() - t0 > budget:
            break
        toks, seen = [], set()
        for ch in P:
            if ch == "D":
                toks.append("d")
            else:
                toks.append(f"f{ch}{'e' if ch in seen else 's'}"); seen.add(ch)
        t = time.time()
        pil = [int(x) for x in pi]
        if exp == "A":
            circ = experiment_a(11, pil, " ".join(toks))
        elif exp == "AX":
            circ = experiment_a(11, pil, " ".join(toks), basis="X")
        else:
            circ = experiment_b(11, pil, " ".join(toks), R=int(exp[1:]))
        res = exact_distance(circ, maxw, want_witness=False)
        f.write(json.dumps({"placement": P, "pi": pi, "exp": exp, "searched_up_to": maxw,
                            "distance": res.distance, "time_s": round(time.time() - t, 2)}) + "\n")
        f.flush()
