"""Generate every analysis figure and a JSON summary of every quoted number.

    python -m twoflag.analysis.make_figures [--out figures] [--sample 100000] [--threads N]
                                            [--automorphisms] [--cb3]

Figures (PNG + PDF, in ``--out``; default ``<repo>/figures``):
  gadget_timeline       the event timeline of an example D9-valid gadget, with a hook fault
  patches               the d = 5, 7, 9 patches; d = 9 shows a weight-8 witness of a
                        D7-valid but D9-invalid schedule
  danger_profiles       the two type profiles (boundary / interior octagon)
  toll_vs_danger        per oriented block condition: patterns by (mu, kappa), valid vs invalid
  toll_table            the 16 x 16 toll table of the example schedule
  min_weight_histograms minimum bad-set weight over the space (D5 exact on all 954 x 8!;
                        D7, D9 exact on a uniform random sample, via the C++ verifier)

The summary ``analysis_summary.json`` holds the literature checks, symmetry
groups, orbit counts, toll-class counts, block types, the local-rule exactness
check and the description of the D9-valid set.  ``--automorphisms`` adds the
code-automorphism searches and ``--cb3`` the 270,270-gadget three-flag CB
census.
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .. import cppcore
from ..codes import get_code
from ..schedule import N_PERMS, Schedule
from . import literature, plots, structure, symmetry
from .common import (N_PATTERNS, N_PLACEMENTS, PERMS, danger_profiles, load_valid, min_weight_data_error,
                     schedule_toll_table, valid_matrix)

ROOT = Path(__file__).resolve().parents[2]
DISTANCES = (5, 7, 9)
HISTOGRAM_SEED = 2026
#: The example ancilla fault of the timeline figure sits just before this event.
TIMELINE_FAULT_EVENT = 5
#: The summary records the order of the block-permuting automorphism group up to this distance (None beyond).
MAX_DISTANCE_WITH_GROUP_ORDER = 7
#: D9 blocks shown in the toll-vs-danger figure: the two interior orientations, which decide D9
#: validity, and one boundary block.
TOLL_VS_DANGER_BLOCKS = (0, 1, 3)


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [_jsonable(v) for v in x]
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


# ===================================================================== summary sections
def literature_summary(three_flag_census: bool) -> dict:
    """The Pato single-flag no-go at d = 5, 7, 9 and the Chamberland-Beverland census."""
    no_go = {}
    for d in DISTANCES:
        exact = d == 5  # one weight-8 block: the per-block minimum is the exact minimum
        result = literature.pato_no_go(d, classify=exact)
        no_go[d] = {"n_schedules": result.n_schedules, "max_min_weight": result.max_min_weight,
                    "no_go_holds": result.no_go_holds, "min_weight_hist": result.min_weight_hist, "exact": exact}
        if exact:
            no_go[d]["pato_families"] = result.family_counts
            # At d = 5 the danger m_5 of the octagon is the boundary type profile, hence the key "mu".
            no_go[d]["minimum_witness_types"] = {f"kappa={kappa},wt={weight},mu={danger}": n
                                                 for (kappa, weight, danger), n in sorted(result.witness_types.items())}
    censuses = [literature.cb_census(2)] + ([literature.cb_census(3)] if three_flag_census else [])
    return {"pato_single_flag_no_go": no_go, "cb_def6": censuses}


def structure_summary() -> dict:
    """Per-block conditions, block types, danger tables and the description of the valid sets."""
    out: dict = {"local_rule_exact": {}, "block_pass_counts": {}}
    for d in DISTANCES:
        passes = structure.per_block_pass(d)
        out["block_pass_counts"][d] = [int(p.sum()) for p in passes]
        out["local_rule_exact"][d] = bool(np.array_equal(np.logical_and.reduce(passes), valid_matrix(d)))
    out["block_types"] = [asdict(block_type) for block_type in structure.block_types()]
    out["danger_histograms"] = {d: structure.danger_histogram(d) for d in DISTANCES}
    for name, profile in structure.type_profiles().items():
        group = symmetry.profile_automorphisms(profile)
        out[f"danger_table_{name}"] = structure.danger_table(profile, group)
        out[f"aut_{name}"] = {"order": len(group), "label_orbits": symmetry.label_orbits(group)}
    out["describe_d9"] = structure.describe_valid_set(9)
    out["describe_d7"] = {k: v for k, v in structure.describe_valid_set(7).items() if k != "classes"}
    return out


def code_automorphism_summary(d: int, stabilizer, profile_groups) -> dict:
    """What the code automorphisms that permute the octagons induce on the blocks."""
    search = symmetry.AutomorphismSearch.preserving_blocks(get_code(d))
    return {
        "block_preserving_automorphism_order": search.order() if d <= MAX_DISTANCE_WITH_GROUP_ORDER else None,
        "induced_block_group_orders": [len(search.induced_block_group(block, group))
                                       for block, group in enumerate(profile_groups)],
        "uniform_relabellings_realised_by_code_automorphisms": sum(search.realizes_uniform(sigma)
                                                                   for sigma in stabilizer),
    }


def symmetry_summary(code_automorphisms: bool, log) -> dict:
    """Validity stabilizers, profile groups, orbits and toll classes at d = 5, 7, 9."""
    octagon_symmetries = set(symmetry.dihedral_group())
    out = {}
    for d in DISTANCES:
        stabilizer = symmetry.validity_stabilizer(d)
        profile_groups = symmetry.profile_automorphism_groups(d)
        out[d] = {"validity_stabilizer_order": len(stabilizer), "label_orbits": symmetry.label_orbits(stabilizer),
                  "generators": symmetry.generators(stabilizer),
                  "per_block_profile_aut_orders": [len(group) for group in profile_groups],
                  "profile_permuting_group_order": len(symmetry.profile_permuting_group(d)),
                  "D8_intersect_stabilizer": sorted(octagon_symmetries & set(stabilizer)),
                  "orbits_under_L_and_reversal": symmetry.orbits(d, stabilizer),
                  "toll_classes": asdict(symmetry.toll_classes(d, stabilizer))}
        if code_automorphisms:
            out[d].update(code_automorphism_summary(d, stabilizer, profile_groups))
        log(f"symmetry d={d} done")
    return out


# ===================================================================== examples
def _schedule(placement_id: int, rank: int) -> Schedule:
    return Schedule.from_ids(placement_id, PERMS[rank])


def example_schedules() -> tuple[Schedule, Schedule]:
    """``(the first D9-valid schedule, the first D7-valid schedule that is not D9-valid)`` of the result files."""
    ids9, ranks9 = load_valid(9)
    ids7, ranks7 = load_valid(7)
    valid_at_9 = set(zip(ids9.tolist(), ranks9.tolist()))
    d7_only = next(pair for pair in zip(ids7.tolist(), ranks7.tolist()) if pair not in valid_at_9)
    return _schedule(int(ids9[0]), int(ranks9[0])), _schedule(*d7_only)


@dataclass(frozen=True)
class BlockWitness:
    """A bad set confined to one block: gadget faults leaving a local pattern, plus completing data errors."""

    block: int
    pattern: int
    toll: int  # number of gadget faults
    hook_qubits: list[int]  # the qubits of the pattern
    data_errors: list[int]

    @property
    def weight(self) -> int:
        return self.toll + len(self.data_errors)


def witness_on_block(schedule: Schedule, d: int) -> BlockWitness | None:
    """A cheapest single-block witness of weight below d, or None if there is none.

    Ties are broken towards few completing data errors, then the smallest
    pattern, then the first block.
    """
    code = get_code(d)
    toll = schedule_toll_table(schedule).astype(np.int64)
    profiles = danger_profiles(d)
    best = None  # (weight, block, pattern)
    for block, danger in enumerate(profiles):
        weight = toll + danger
        weight[0] = d  # the empty pattern is not a witness
        pattern = min(range(N_PATTERNS), key=lambda E: (weight[E], danger[E]))
        if weight[pattern] < d and (best is None or weight[pattern] < best[0]):
            best = (int(weight[pattern]), block, pattern)
    if best is None:
        return None
    _, block, pattern = best
    row = code.weight8[block]
    error = code.embed(row, pattern)
    data_errors = min_weight_data_error(d, code.syndrome(error), parity=(error.bit_count() + 1) % 2,
                                        max_weight=int(profiles[block][pattern]))
    hook_qubits = [q for q in code.checks[row] if error >> q & 1]
    return BlockWitness(block, pattern, int(toll[pattern]), hook_qubits, list(data_errors))


def min_weight_histograms(sample: int, threads: int | None = None, seed: int = HISTOGRAM_SEED) -> tuple[dict, dict]:
    """Histograms of the minimum bad-set weight: D5 over the whole space, D7 and D9 on a uniform sample.

    D5 has a single weight-8 block, so its per-block minimum is exact.  The
    samples are evaluated exactly by the C++ verifier.
    """

    def histogram(weights) -> dict[int, int]:
        values, counts = np.unique(weights, return_counts=True)
        return {int(v): int(c) for v, c in zip(values, counts)}

    hists = {5: histogram(structure.block_minimum(5, 0))}
    notes = {5: f"all {N_PLACEMENTS * N_PERMS:,} schedules"}
    rng = np.random.default_rng(seed)
    for d in (7, 9):
        placement_ids = rng.integers(0, N_PLACEMENTS, sample)
        ranks = rng.integers(0, N_PERMS, sample)
        schedules = [(int(p), tuple(int(x) for x in PERMS[r])) for p, r in zip(placement_ids, ranks)]
        weights, _ = cppcore.min_weights(d, schedules, threads=threads)
        hists[d] = histogram(np.array(weights))
        notes[d] = f"uniform sample of {sample:,}"
    return hists, notes


# ===================================================================== figures
def draw_figures(out_dir: Path, valid_example: Schedule, invalid_example: Schedule, witness: BlockWitness,
                 hists: dict, notes: dict) -> list[str]:
    """Draw and save the six figures; return the paths of the files written."""
    code9 = get_code(9)
    files = []
    timeline = plots.plot_gadget_timeline(
        valid_example, support=code9.checks[code9.weight8[0]], fault_at=TIMELINE_FAULT_EVENT,
        title=f"D9-valid gadget: pi = {''.join(map(str, valid_example.pi))}, placement {valid_example.placement}; "
              f"X fault on the ancilla before event {TIMELINE_FAULT_EVENT}")
    files += plots.save(timeline, out_dir, "gadget_timeline")

    patches = plots.plot_patches_with_witness(
        (5, 7, 9), hook_qubits=witness.hook_qubits, data_errors=witness.data_errors,
        witness_title=f"d = 9: weight-{witness.weight} witness of a D7-valid schedule\n"
                      f"{witness.toll} gadget faults on block {witness.block} leave the orange error, "
                      f"{len(witness.data_errors)} red data faults complete a logical")
    files += plots.save(patches, out_dir, "patches")

    files += plots.save(plots.plot_danger_profiles(), out_dir, "danger_profiles")

    type_name = {block_type.block: block_type.type for block_type in structure.block_types((9,))}
    panels = [[(schedule_toll_table(schedule), structure.block_type_profile(9, block),
                f"{label}: block {block} ({type_name[block]})") for block in TOLL_VS_DANGER_BLOCKS]
              for schedule, label in ((valid_example, "D9-valid"), (invalid_example, "D7-valid, D9-invalid"))]
    files += plots.save(plots.plot_toll_vs_danger_grid(panels), out_dir, "toll_vs_danger")

    toll_table = plots.plot_toll_table(schedule_toll_table(valid_example), title="toll table of the D9-valid example")
    files += plots.save(toll_table, out_dir, "toll_table")

    files += plots.save(plots.plot_min_weight_histograms(hists, notes), out_dir, "min_weight_histograms")
    return files


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "figures"), help="output directory (default: <repo>/figures)")
    parser.add_argument("--sample", type=int, default=100_000,
                        help="schedules sampled for the D7 and D9 histograms (default: 100000)")
    parser.add_argument("--threads", type=int, default=None,
                        help=f"generator threads (default: ${cppcore.THREADS_ENV}, else every core)")
    parser.add_argument("--automorphisms", action="store_true", help="also run the code-automorphism searches")
    parser.add_argument("--cb3", action="store_true", help="also run the three-flag Chamberland-Beverland census")
    args = parser.parse_args(argv)
    out_dir = Path(args.out)
    started = time.time()

    def log(message: str) -> None:
        print(f"[{time.time() - started:7.1f}s] {message}", flush=True)

    summary = literature_summary(three_flag_census=args.cb3)
    log("literature checks done")
    summary["structure"] = structure_summary()
    log("structure done")
    summary["symmetry"] = symmetry_summary(args.automorphisms, log)

    valid_example, invalid_example = example_schedules()
    witness = witness_on_block(invalid_example, 9)
    summary["example_witness_d9"] = {
        "schedule": {"pi": invalid_example.pi, "placement": invalid_example.placement},
        "block": witness.block, "E": witness.pattern, "kappa": witness.toll, "hook_qubits": witness.hook_qubits,
        "data_errors": witness.data_errors, "weight": witness.weight}
    hists, notes = min_weight_histograms(args.sample, args.threads)
    summary["min_weight_histograms"] = {"hists": hists, "notes": notes}
    # File names relative to --out: an absolute path would tie the summary to one machine.
    summary["figures"] = [Path(path).name for path in
                          draw_figures(out_dir, valid_example, invalid_example, witness, hists, notes)]
    summary["example_certificate_d9_block0"] = structure.certificate(valid_example, 9, 0, max_required=2)

    (out_dir / "analysis_summary.json").write_text(json.dumps(_jsonable(summary), indent=1))
    log(f"wrote {len(summary['figures'])} figure files and analysis_summary.json to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
