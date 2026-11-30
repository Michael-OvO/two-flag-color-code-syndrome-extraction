"""Physical-circuit cross-check at d = 11 with the repo's independent Stim package (private copy):
exact circuit-level fault distance of Experiment A (noiseless round, one noisy round, noiseless round,
noiseless readout; X sector) from the full hyperedge detector error model, searched exactly up to
weight 10 by twoflag_stim/dem_mindist.cpp.   usage: stim_d11.py LIST [maxweight] [exp]
The D11 supports are injected into twoflag_stim.circuits.CODES at run time (nothing else is changed)."""
import sys, time, json
from gen488 import d11_rows
import twoflag_stim.circuits as C
from twoflag_stim.circuits import experiment_a, experiment_b
from twoflag_stim.distance import exact_distance, dem_of, dem_mechanisms
from twoflag_stim.placements import parse_schedule

n, rows, _ = d11_rows()
C.CODES[11] = (n, [list(s) for s in rows])
lst = [l.split() for l in open(sys.argv[1]) if l.strip()]
maxw = int(sys.argv[2]) if len(sys.argv) > 2 else 10
exp = sys.argv[3] if len(sys.argv) > 3 else "A"
TOK = {"D": "d"}
for P, pi in lst:
    toks, seen = [], {}
    for ch in P:
        if ch == "D":
            toks.append("d")
        else:
            toks.append(f"f{ch}{'e' if ch in seen else 's'}"); seen[ch] = 1
    placement = " ".join(toks)
    t = time.time()
    if exp == "A":
        circ = experiment_a(11, [int(x) for x in pi], placement)
    elif exp == "AX":
        circ = experiment_a(11, [int(x) for x in pi], placement, basis="X")
    else:
        circ = experiment_b(11, [int(x) for x in pi], placement, R=int(exp[1:]))
    dem = dem_of(circ)
    res = exact_distance(circ, maxw, want_witness=False)
    print(json.dumps({"placement": P, "pi": pi, "exp": exp, "qubits": circ.num_qubits, "detectors": dem.num_detectors,
                      "mechanisms": len(dem_mechanisms(dem)), "searched_up_to": maxw,
                      "distance": res.distance if res.distance <= maxw else f">={maxw + 1}", "time_s": round(time.time() - t, 2)}), flush=True)
