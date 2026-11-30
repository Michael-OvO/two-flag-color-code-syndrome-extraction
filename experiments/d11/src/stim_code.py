"""Stim exact distance for any member of the family given by a code file.  usage: stim_code.py d CODEFILE LIST maxweight [exp]"""
import sys, time, json
import twoflag_stim.circuits as C
from twoflag_stim.circuits import experiment_a, experiment_b
from twoflag_stim.distance import exact_distance, dem_of, dem_mechanisms
d = int(sys.argv[1])
lines = open(sys.argv[2]).read().split("\n")
n, r = map(int, lines[0].split())
C.CODES[d] = (n, [list(map(int, l.split())) for l in lines[1:1 + r]])
maxw = int(sys.argv[4]); exp = sys.argv[5] if len(sys.argv) > 5 else "A"
for l in open(sys.argv[3]):
    if not l.strip(): continue
    P, pi = l.split()[:2]
    toks, seen = [], set()
    for ch in P:
        if ch == "D": toks.append("d")
        else: toks.append(f"f{ch}{'e' if ch in seen else 's'}"); seen.add(ch)
    t = time.time(); pil = [int(x) for x in pi]
    if exp == "A": circ = experiment_a(d, pil, " ".join(toks))
    elif exp == "AX": circ = experiment_a(d, pil, " ".join(toks), basis="X")
    else: circ = experiment_b(d, pil, " ".join(toks), R=int(exp[1:]))
    dem = dem_of(circ)
    res = exact_distance(circ, maxw, want_witness=False)
    print(json.dumps({"d": d, "placement": P, "pi": pi, "exp": exp, "qubits": circ.num_qubits, "detectors": dem.num_detectors,
                      "mechanisms": len(dem_mechanisms(dem)), "searched_up_to": maxw, "distance": res.distance, "time_s": round(time.time() - t, 2)}), flush=True)
