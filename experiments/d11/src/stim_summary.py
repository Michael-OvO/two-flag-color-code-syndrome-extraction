"""Summary of the Stim campaign: stim_summary.py LIST 'glob' -> counts by reported distance, coverage of LIST."""
import sys, json, glob, collections
lst = [tuple(l.split()) for l in open(sys.argv[1]) if l.strip()]
res = {}
t = 0.0
for fn in glob.glob(sys.argv[2]):
    for l in open(fn):
        try:
            r = json.loads(l)
        except Exception:
            continue
        res[(r["placement"], r["pi"])] = r["distance"]; t += r["time_s"]
cov = [res.get(s) for s in lst]
c = collections.Counter(x for x in cov if x is not None)
print(json.dumps({"list": sys.argv[1], "schedules": len(lst), "done": sum(x is not None for x in cov), "missing": sum(x is None for x in cov),
                  "exact_distance_histogram (11 means: no undetectable logical of <= 10 mechanisms)": dict(sorted(c.items())),
                  "extra_results_not_in_list": len(set(res) - set(lst)), "solver_cpu_s": round(t)}))
