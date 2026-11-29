"""Generate every analysis figure and a JSON summary of every quoted number.

    python -m twoflag.analysis.make_figures [--out figures] [--sample 100000]
                                            [--automorphisms] [--cb3]

Figures (PNG + PDF, in ``--out``; default ``<repo>/figures``):
  gadget_timeline       the event timeline of an example D9-valid gadget, with a hook fault
  patches               the d = 5, 7, 9 patches; d = 9 shows a weight-8 witness of a
                        D7-valid but D9-invalid schedule
  danger_profiles       the two universal danger profiles (boundary / interior octagon)
  toll_vs_danger        per oriented block condition: patterns by (mu, kappa), valid vs invalid
  toll_table            the 16 x 16 toll table of the example schedule
  min_weight_histograms minimum bad-set weight over the space (D5 exact on all 954 x 8!;
                        D7, D9 exact on a uniform random sample, via the C++ verifier)

The summary ``analysis_summary.json`` (gitignored, regenerable) holds the
literature checks, symmetry groups, orbit counts, toll-class counts, block
types, the local-rule exactness check and the description of the D9-valid set.
Runtime is a few minutes; ``--automorphisms`` adds the code-automorphism search
(about 10 more minutes) and ``--cb3`` the 270,270-gadget three-flag CB census.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from ..codes import get_code
from ..schedule import Schedule, all_placements
from ..tables import schedule_kappa
from . import literature, plots, structure, symmetry
from .common import N_PERMS, PERMS, danger_profiles, load_valid

ROOT = Path(__file__).resolve().parents[2]


def _schedule(pid: int, rank: int) -> Schedule:
    return Schedule(tuple(int(x) for x in PERMS[rank]), all_placements()[pid])


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def witness_on_block(schedule: Schedule, d: int):
    """(block, E, kappa(E), data-error qubits) of a cheapest single-block witness, or None if none < d."""
    code = get_code(d)
    kap = schedule_kappa(schedule, 13).astype(np.int64)
    best = None
    for b, m in enumerate(danger_profiles(d)):
        tot = kap + m
        tot[0] = d
        E = int(np.argmin(tot + 0.01 * m))  # prefer few completing data faults
        if tot[E] < d and (best is None or tot[E] < best[0]):
            best = (int(tot[E]), b, E)
    if best is None:
        return None
    _, b, E = best
    row = code.weight8[b]
    e_mask = code.embed(row, E)
    m = int(danger_profiles(d)[b][E])
    F = plots.min_weight_data_error(d, code.syndrome(e_mask), (bin(e_mask).count("1") + 1) % 2, m)
    hook = [q for q in code.checks[row] if e_mask >> q & 1]
    return b, E, int(kap[E]), hook, list(F)


def min_weight_histograms(sample: int, seed: int = 2026) -> tuple[dict, dict]:
    """D5 exact over the whole space; D7 and D9 exact on a uniform sample (C++ verifier)."""
    from .. import cppcore

    hists: dict[int, dict[int, int]] = {}
    w5 = structure.block_minimum(5, 0)  # exact at d = 5 (single weight-8 block)
    vals, counts = np.unique(w5, return_counts=True)
    hists[5] = {int(v): int(c) for v, c in zip(vals, counts)}
    rng = np.random.default_rng(seed)
    notes = {5: "all 38,465,280 schedules"}
    for d in (7, 9):
        pids = rng.integers(0, 954, sample)
        ranks = rng.integers(0, N_PERMS, sample)
        sched = [(int(p), tuple(int(x) for x in PERMS[r])) for p, r in zip(pids, ranks)]
        w, _ = cppcore.min_weights(d, sched)
        vals, counts = np.unique(np.array(w), return_counts=True)
        hists[d] = {int(v): int(c) for v, c in zip(vals, counts)}
        notes[d] = f"uniform sample of {sample:,}"
    return hists, notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "figures"))
    ap.add_argument("--sample", type=int, default=100_000)
    ap.add_argument("--automorphisms", action="store_true")
    ap.add_argument("--cb3", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    t0 = time.time()
    summary: dict = {}

    def log(msg):
        print(f"[{time.time() - t0:7.1f}s] {msg}", flush=True)

    # ---------------------------------------------------------- literature
    nogo = {}
    for d in (5, 7, 9):
        r = literature.pato_no_go(d, classify=(d == 5))
        nogo[d] = {"n_schedules": r.n_schedules, "max_min_weight": r.max_min_weight,
                   "no_go_holds": r.no_go_holds, "min_weight_hist": r.min_weight_hist,
                   "exact": d == 5}
        if d == 5:
            nogo[d]["pato_families"] = r.family_counts
            nogo[d]["minimum_witness_types"] = {f"kappa={k},wt={w},mu={m}": n
                                                for (k, w, m), n in sorted(r.witness_types.items())}
    summary["pato_single_flag_no_go"] = nogo
    summary["cb_def6"] = [literature.cb_census(2)] + ([literature.cb_census(3)] if a.cb3 else [])
    log("literature checks done")

    # ---------------------------------------------------------- structure
    st: dict = {"local_rule_exact": {}, "block_pass_counts": {}}
    for d in (5, 7, 9):
        passes = structure.per_block_pass(d)
        st["block_pass_counts"][d] = [int(p.sum()) for p in passes]
        st["local_rule_exact"][d] = bool(np.array_equal(np.logical_and.reduce(passes),
                                                        symmetry.valid_matrix(d)))
    st["block_types"] = [b.__dict__ for b in structure.block_types()]
    st["danger_histograms"] = {d: structure.danger_histogram(d) for d in (5, 7, 9)}
    refs = structure.reference_profiles()
    groups = {}
    for name, ref in refs.items():
        g = [tuple(int(x) for x in p) for p in PERMS if np.array_equal(ref[symmetry.pattern_action(p)], ref)]
        groups[name] = g
        st[f"danger_table_{name}"] = structure.danger_table(ref, g)
        st[f"aut_{name}"] = {"order": len(g), "label_orbits": symmetry.label_orbits(g)}
    st["describe_d9"] = structure.describe_valid_set(9)
    st["describe_d7"] = {k: v for k, v in structure.describe_valid_set(7).items() if k != "classes"}
    summary["structure"] = st
    log("structure done")

    # ---------------------------------------------------------- symmetry
    sym: dict = {}
    D8 = set(symmetry.dihedral_group())
    for d in (5, 7, 9):
        L = symmetry.validity_stabilizer(d)
        per_block = symmetry.profile_group(d, per_block=True)
        e = {"validity_stabilizer_order": len(L), "label_orbits": symmetry.label_orbits(L),
             "generators": symmetry.generators(L),
             "per_block_profile_aut_orders": [len(g) for g in per_block],
             "profile_permuting_group_order": len(symmetry.profile_group(d)),
             "D8_intersect_stabilizer": sorted(D8 & set(L)),
             "orbits_under_L_and_reversal": symmetry.orbits(d, L),
             "toll_classes": symmetry.toll_classes(d, L).__dict__}
        if a.automorphisms:
            S = symmetry.AutSearch.preserving_blocks(get_code(d))
            e["block_preserving_automorphism_order"] = S.order() if d <= 7 else None
            e["induced_block_group_orders"] = [len(S.induced_block_group(b, g)) for b, g in enumerate(per_block)]
            e["uniform_relabellings_realised_by_code_automorphisms"] = sum(S.realizes_uniform(s) for s in L)
        sym[d] = e
        log(f"symmetry d={d} done")
    summary["symmetry"] = sym

    # ---------------------------------------------------------- figures
    figs = []
    p9, r9 = load_valid(9)
    ex = _schedule(int(p9[0]), int(r9[0]))
    code9 = get_code(9)
    figs += plots.save(plots.plot_gadget_timeline(ex, support=code9.checks[code9.weight8[0]], fault_at=5,
                                                  title=f"D9-valid gadget: pi = {''.join(map(str, ex.pi))}, "
                                                        f"placement {ex.placement}; X fault on the ancilla before event 5"),
                       out, "gadget_timeline")
    # a D7-valid, D9-invalid schedule and its weight-8 witness
    p7, r7 = load_valid(7)
    s9 = set(zip(p9.tolist(), r9.tolist()))
    bad = next((p, r) for p, r in zip(p7.tolist(), r7.tolist()) if (p, r) not in s9)
    bad_s = _schedule(*bad)
    wit = witness_on_block(bad_s, 9)
    summary["example_witness_d9"] = {"schedule": {"pi": bad_s.pi, "placement": bad_s.placement},
                                     "block": wit[0], "E": wit[1], "kappa": wit[2], "hook_qubits": wit[3],
                                     "data_errors": wit[4], "weight": wit[2] + len(wit[4])}
    import matplotlib.pyplot as plt

    fig, axs = plt.subplots(1, 3, figsize=(17, 6.2), facecolor=plots.SURFACE,
                            gridspec_kw={"width_ratios": [1, 1.5, 2]})
    plots.plot_patch(5, axs[0])
    plots.plot_patch(7, axs[1])
    plots.plot_patch(9, axs[2], hook_qubits=wit[3], data_errors=wit[4],
                     title=f"d = 9: weight-{wit[2] + len(wit[4])} witness of a D7-valid schedule\n"
                           f"{wit[2]} gadget faults on block {wit[0]} leave the orange error, "
                           f"{len(wit[4])} red data faults complete a logical")
    fig.tight_layout()
    figs += plots.save(fig, out, "patches")
    figs += plots.save(plots.plot_danger_profiles(), out, "danger_profiles")
    # toll vs danger: the irredundant oriented conditions of D9 plus the boundary one
    fig, axs = plt.subplots(2, 3, figsize=(13, 7.4), facecolor=plots.SURFACE)
    for row, (s, label) in enumerate(((ex, "D9-valid"), (bad_s, "D7-valid, D9-invalid"))):
        kap = schedule_kappa(s, 13)
        for col, b in enumerate((0, 1, 3)):
            mu = danger_profiles(9)[b] - 4
            bt = next(x for x in st["block_types"] if x["d"] == 9 and x["block"] == b)
            plots._style(axs[row, col])
            plots.plot_toll_vs_danger(kap, mu, ax=axs[row, col],
                                      title=f"{label}: block {b} ({bt['type']})")
    fig.tight_layout()
    figs += plots.save(fig, out, "toll_vs_danger")
    figs += plots.save(plots.plot_toll_table(schedule_kappa(ex, 13), title="toll table of the D9-valid example"),
                       out, "toll_table")
    hists, notes = min_weight_histograms(a.sample)
    summary["min_weight_histograms"] = {"hists": hists, "notes": notes}
    figs += plots.save(plots.plot_min_weight_histograms(hists, notes), out, "min_weight_histograms")
    summary["figures"] = figs
    summary["example_certificate_d9_block0"] = structure.certificate(ex, 9, 0, max_required=2)
    (out / "analysis_summary.json").write_text(json.dumps(_jsonable(summary), indent=1))
    log(f"wrote {len(figs)} figure files and analysis_summary.json to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
