"""Compile the proof modules in an empty directory and audit theorem dependencies."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def chain(*names):
    return tuple("TwoFlag.Chain." + name for name in names)


def examples(*names):
    return chain(*("Examples." + name for name in names))


def census(*names):
    return chain(*("Census." + name for name in names))


def clifford(*names):
    return chain(*("Clifford." + name for name in names))


PROOFS = {
    "Chain": ("TwoFlag.Chain.transfer", "TwoFlag.Chain.all_lengths"),
    "Pairs": ("TwoFlag.Chain.physical_bound",),
    "Classify": ("TwoFlag.Chain.stabilization",),
    "Geometry": ("ChainGeometry.coverage", "ChainGeometry.qubit_unique"),
    "Rank": ("TwoFlag.Rank.zero_relation", "TwoFlag.Rank.count_identities"),
    "Recovery": ("TwoFlag.Recovery.square_recovered", "TwoFlag.Recovery.odd_outside"),
    "Span": ("BinarySpan.odd_span",),
    "Sharp": ("Sharp.sharp_toll",),
    "Bridge": ("TwoFlag.Chain.sharp_geometry", "TwoFlag.Chain.from_regrouping"),
    "Raw": (),
    "ClosedDot": ("TwoFlag.Chain.closedDot",),
    "Spin": ("TwoFlag.Chain.represent",),
    "Inventory": (
        "TwoFlag.Chain.cell_mem",
        "TwoFlag.Chain.front_mem",
        "TwoFlag.Chain.other_mem",
    ),
    "Ports": ("TwoFlag.Chain.port_parity", "TwoFlag.Chain.universe_list"),
    "Moves": ("TwoFlag.Chain.move_support", "TwoFlag.Chain.cost_sum"),
    "Wiring": ("TwoFlag.Chain.spare_zero",),
    "BuildPaths": ("TwoFlag.Chain.path_builder",),
    "Join": ("TwoFlag.Chain.joinPaths",),
    "Partition": ("TwoFlag.Chain.partition",),
    "AllDistances": chain(
        "regroup_physical",
        "local_iff",
        "attained",
        "exact_iff",
        "violation",
        "nested_physical",
        "all_odd",
    ),
    "Three": chain("covered", "distance_three"),
    "Stabilizers": chain("check_size", "check_closed"),
    "Toggle": chain("flip_bit", "flip_logical"),
    "Effect": chain("inverse_effect"),
    "Four": chain("Four.neutral"),
    "Absorb": chain("absorb_four"),
    "Gadget": chain(
        "Gadget.scan_suffix",
        "Gadget.choices_nodup",
        "Gadget.sixteen",
        "Gadget.mem_choices",
        "LocalFault.data_columns",
        "LocalFault.flag_columns",
        "kappa_attained",
        "kappa_lower",
        "kappa_zero",
        "realize_moves",
        "preserves_kappa",
    ),
    "Columns": chain("column_budget", "columns_exact", "columns_all_odd", "all_sizes"),
    "Examples": examples("allExact", "strict", "failAfterFive", "failAfterSeven"),
    "AuditComplete": examples("test_iff_exact", "test_stable"),
    "Active": chain("Active.data_at"),
    "Normalize": chain("normalize_active"),
    "Realize": chain("realize_active"),
    "Difference": chain("Diff.correct"),
    "Six": chain("six_four", "four_six"),
    "Eight": chain("eight_mismatch", "eight_move"),
    "Traces": chain("short_reduce", "long_reduce", "short_realize", "long_realize"),
    "Gates": chain("gate_budget", "gates_all_odd", "concrete", "gate_profiles"),
    "Locations": (),
    "Charge": chain("half_active", "half_passive", "start_bound"),
    "Passive": chain("passive_realize"),
    "Round": chain(
        "project_round",
        "realize_round",
        "round_budget",
        "round_iff",
        "all_distances_round",
        "concrete_profiles",
    ),
    "CompactCases": examples("shortlist_size", "covers"),
    "Compact": examples("compact_iff_exact"),
    "CompactParity": examples("split21", "final21_size", "final21_nodup"),
    "CompactPositions": examples("mem_final21_iff"),
    "Parity": examples("scoreParity", "exactSlack"),
    "Compact21": examples(
        "compact21_iff_criterion", "compact21_iff_exact", "compact21_counterexample"
    ),
    "Minimal": examples("indispensable21", "minimal21", "minimum21"),
    "Adaptive": examples("AcceptTree.accepting_path", "AcceptTree.optimal"),
    "FrameCheck": (),
    "Decision": chain(
        "decide_21",
        "stable_from_nine",
        "universal_21",
        "explicit_schedules",
        "rejected",
    ),
    "CensusCore": census("vertex_number", "number_vertex"),
    "PlacementData": census("data_perm"),
    "Placements": census("placements_nodup", "mem_placements", "placements_length"),
    "Rename": census("rename_data", "admissible_rename", "rename_mask", "rename_toll"),
    "Bijection": census("rename_inj", "rename_surj"),
    "Weight": census("weight_relabel"),
    "Orders": census("unrank_inj", "unrank_surj"),
    "Digit": census("digitWord_bit", "digitWord_high"),
    "WordOrder": census("timeMap_bit", "timeMap_high"),
    "Lane": census("laneGroup_bit", "fees_bit"),
    "Population": census("population_eq"),
    "Enumeration": census(
        "gadgets_nodup",
        "mem_gadgets",
        "gadgets_length",
        "good_nodup",
        "mem_good_at",
        "mem_good",
        "mem_good_size",
        "good_stable",
        "tally_eq",
    ),
    "Transpose": census("traces_bit"),
    "Screen": census("sample_pack", "rule_bit", "query_eq", "screen_bit", "screen_tally"),
    "Census": census("profiles", "universal_count", "count_from_nine"),
    "Reverse": census("data_backward", "backward_twice", "backward_ne"),
    "ReverseTest": census("backward_test"),
    "CanonicalReverse": census("rev_admissible", "rev_rev"),
    "Orbits": census(
        "rev_free", "rev_perm", "representatives_nodup", "representatives_stable",
        "unique_representative", "representatives_partition", "orbit_mem", "representatives_length",
    ),
    "TimeCount": census("profile_orbits", "universal_orbits"),
    "PauliModel": (),
    "PauliStep": clifford(
        "step_active", "step_passive", "propagate_active", "propagate_passive",
        "quiet_iff", "quiet_at", "emitted", "emitted_passive",
    ),
    "PauliInterleave": clifford("push_commute", "interleave", "interleave_readout"),
    "PauliLift": clifford("lift_active", "lift_weight", "lift_hits"),
    "PauliRows": (),
    "PauliCost": clifford("charge_le"),
    "PauliCharge": clifford("rows_le"),
    "Addresses": clifford("wide_addresses", "small_addresses"),
    "PauliIncidence": clifford("hits_physical"),
    "PauliSolo": clifford("solo_spec"),
    "PauliCover": clifford("small_passive"),
    "PauliPassive": clifford("opposite"),
    "PauliLink": clifford("project_result", "project_valid", "embed_valid", "embed_result"),
    "PauliRound": clifford("reduce_faults", "realize_faults", "full_budget", "full_iff"),
    "Universal": clifford(
        "test_21", "stabilizes", "profiles_at", "all_iff", "counterexample",
        "universal_schedules", "universal_classes",
    ),
    "CSSParity": chain("stabilizer_iff"),
    "CSSPair": chain("logical_iff_nontrivial", "css_failure_iff"),
    "Circuit": (),
    "WireStep": clifford("wire_active", "wire_miss", "anc_miss"),
    "WireGeometry": clifford("wide_primary", "small_primary", "circuit_layout"),
    "WireFlags": clifford("prepare", "other_ready", "script_dark"),
    "WireData": clifford("piece_data"),
    "WireParity": clifford("parity_append", "data_parity"),
    "ReplayRows": clifford("final_data", "valid_iff", "final_flags"),
    "QuietRows": clifford("idle_list", "restore_idle"),
    "Output": clifford("read_state", "output_iff"),
    "CircuitDistance": clifford(
        "replay_iff", "retains_iff", "all_circuits", "explicit_circuit", "circuit_stability",
        "all_circuit_count", "circuit_budget", "circuit_test", "mem_circuit",
        "strict_inclusions", "all_circuit_classes",
    ),
    "ListCheck": census("Export.fastScreen_eq"),
}
STANDARD = {"propext", "Classical.choice", "Quot.sound"}


def record_source(filename):
    source = (HERE / filename).read_bytes()
    print(sha256(source).hexdigest(), filename, flush=True)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frames",
        action="store_true",
        help="also compare the two-sector projection with an independent CNOT simulator",
    )
    parser.add_argument(
        "--lists",
        action="store_true",
        help="also match every decision against the independent certified lists at 5, 7, 9",
    )
    parser.add_argument(
        "--replay",
        action="store_true",
        help="also replay project declarations in a fresh kernel environment over Init and Std",
    )
    args = parser.parse_args()
    sources = {p.stem for p in HERE.glob("*.lean")}
    if sources != PROOFS.keys():
        raise ValueError(
            f"Mismatch between proof files and manifest: {sources ^ PROOFS.keys()}"
        )
    lean = shutil.which(os.environ.get("LEAN", "lean"))
    if not lean:
        raise SystemExit("Set LEAN to the path of the Lean 4.24.0 executable.")
    lean = os.path.abspath(lean)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        env = dict(os.environ, LEAN_PATH=tmp)
        shutil.copyfile(HERE / "lean-toolchain", folder / "lean-toolchain")

        def run(*args):
            result = subprocess.run(
                [lean, *args],
                check=False,
                cwd=folder,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            if result.returncode:
                print(result.stdout)
                result.check_returncode()
            return result.stdout

        print(run("--version").strip())
        for filename in ("lean-toolchain", "verify.py"):
            record_source(filename)
        for module in PROOFS:
            source = (HERE / f"{module}.lean").read_bytes()
            (folder / f"{module}.lean").write_bytes(source)
            run(
                "-j",
                "1",
                "-DwarningAsError=true",
                "-o",
                f"{module}.olean",
                f"{module}.lean",
            )
            print(sha256(source).hexdigest(), f"{module}.lean", flush=True)
        declarations = [name for names in PROOFS.values() for name in names]
        imports = [f"import {mod}" for mod in PROOFS]
        audit = [f"#print axioms {name}" for name in declarations]
        (folder / "Audit.lean").write_text("\n".join(imports + audit) + "\n")
        out = " ".join(run("-DwarningAsError=true", "Audit.lean").split())
        for name in declarations:
            pat = (
                re.escape(f"'{name}'")
                + r" (?:does not depend on any axioms|depends on axioms: \[(.*?)\])"
            )
            match = re.search(pat, out)
            if not match:
                raise ValueError(f"Missing theorem report for {name} in {out}")
            deps = set(match[1].split(", ")) if match[1] else set()
            if deps - STANDARD:
                raise ValueError(f"Unexpected dependencies of {name} {deps - STANDARD}")
            print(match[0])
        print(
            f"Checked {len(declarations)} declarations in {len(PROOFS)} modules.",
            flush=True,
        )
        if args.replay:
            (folder / "Recheck.lean").write_bytes(record_source("tools/Recheck.lean"))
            result = run(
                "-j", "1", "-DwarningAsError=true", "--run", "Recheck.lean", *PROOFS
            )
            # Some interpreter panics produce diagnostics without a nonzero status.
            if not re.fullmatch(
                r"Replayed [1-9]\d* declarations including [1-9]\d* theorem proofs "
                rf"in {len(PROOFS)} modules over Init and Std\.\n"
                r"Rechecked \d+ repeated theorem proofs\. "
                r"Excluded \d+ compiler-generated _unsafe_rec helpers\.\n",
                result,
            ):
                raise ValueError(f"Unexpected kernel replay output: {result}")
            print(result, end="", flush=True)
        if args.frames:
            record_source("frame_fixtures.py")
            subprocess.run(
                [sys.executable, "-B", HERE / "frame_fixtures.py"],
                cwd=folder,
                env=dict(env, PYTHONPATH=str(HERE.parents[2])),
                check=True,
            )
            actual = run("-DwarningAsError=true", "--run", "FrameCheck.lean")
            wanted = (folder / "frame_reference.txt").read_text()
            if actual != wanted or not wanted.strip():
                raise ValueError(
                    "Mismatch between the projected frame and full CNOT propagation"
                )
            print(
                "Matched",
                len(actual.splitlines()),
                "projected frames and weights.",
                sha256(actual.encode()).hexdigest(),
            )
        if args.lists:
            import list_fixtures

            record_source("list_fixtures.py")
            (folder / "Export.lean").write_text(
                "import ListCheck\ndef main : IO Unit := TwoFlag.Chain.Census.Export.emit\n"
            )
            packed = run("-DwarningAsError=true", "--run", "Export.lean").encode()
            list_fixtures.check(packed, HERE.parents[2] / "certify/results")
            print("Decision words SHA-256", sha256(packed).hexdigest())


if __name__ == "__main__":
    main()
