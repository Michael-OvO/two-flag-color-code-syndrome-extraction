"""Every frontier sweep is cheap enough to check the full lists in CI."""
import gzip
import json
import subprocess
import sys
from pathlib import Path

import pytest

from twoflag import cppcore, family
from twoflag.__main__ import main
from twoflag.schedule import all_placements, canonical_to_legacy

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "twoflag/results"
CERT = ROOT / "certify/results"
DISTANCES = (5, 7, 9, 11)
pytestmark = pytest.mark.skipif(cppcore.compiler() is None, reason="no C++ compiler")


@pytest.mark.parametrize("d", (*DISTANCES, 13, 35, 101))
def test_patch_matches_family(d):
    run = subprocess.run([cppcore.ensure_built(frontier=True), "--distance", str(d), "--dump-code"],
                         text=True, capture_output=True, check=True)
    head, *rows = run.stdout.splitlines()
    n, r = map(int, head.split())
    assert len(rows) == r
    patch = family.build(d)
    assert n == patch.n
    # Row order can differ. Local qubit order within each row must agree.
    assert sorted(tuple(map(int, row.split())) for row in rows) == sorted(patch.faces.values())


@pytest.mark.parametrize("d", DISTANCES)
@pytest.mark.parametrize("placements", ("all", "legacy714"))
@pytest.mark.parametrize("engine", ("frontier", "chain", "compact"))
def test_all_verdicts(tmp_path, d, placements, engine, monkeypatch):
    # d=11 has a separate certificate proving equality to the d=9 list.
    source = min(d, 9)
    if d == 11:
        assert json.loads((CERT / "d11/merged.json").read_text())["v11_equals_v9_certified"]
    legacy = placements == "legacy714"
    valid = tmp_path / "valid.csv"
    counts = tmp_path / "counts.csv"
    monkeypatch.setenv("TWOFLAG_THREADS", "2")
    result = cppcore.sweep(d, placements, out=valid, counts=counts, engine=engine)
    assert result["threads"] == 2
    assert result["engine"] == engine and result["lower_bound"] == d
    if engine == "compact":
        assert result["switch_sets"] == 21 and 1 <= result["safe_masks"] <= 33
    if engine in ("chain", "compact"):
        assert result["chain_cases"] == 6144 and result["chain_states"] == 6
    else:
        assert result["bound_method"] == "diagram" and result["peak_nodes"] > 0
    assert result["placements"] == placements and result["distance"] == d
    expected = json.loads((RESULTS / f"d{source}_summary.json").read_text())["legacy714" if legacy else "all954"]
    for key in ("n_placements", "n_schedules", "n_valid", "n_valid_legacy714", "distinct_base_tables",
                "orbits", "distinct_capped_tables", "distinct_valid_tables"):
        assert result[key] == expected[key]
    csv = gzip.decompress((RESULTS / f"d{source}_valid.csv.gz").read_bytes())
    if legacy:
        csv = b"".join(line for line in csv.splitlines(keepends=True) if b",," not in line)
        rows = counts.read_text().splitlines()[1:]
        assert [int(row.split(",")[0]) for row in rows] == sorted(canonical_to_legacy())
        assert sum(int(row.split(",")[-1]) for row in rows) == expected["n_valid"]
    else:
        assert counts.read_bytes() == (RESULTS / f"d{source}_counts.csv").read_bytes()
    assert valid.read_bytes() == csv

    # Compare the native text mode, including sort order and leading zeroes,
    # directly to the independently checked placement strings.
    out = tmp_path / "list.txt"
    flags = ["--chain"] if engine == "chain" else []
    binary = cppcore.ensure_built(frontier=engine != "compact", compact=engine == "compact")
    subprocess.run([binary, *flags, "--text", "--distance", str(d),
                    "--placements", placements, "--threads", "1", "--out", out], check=True)
    certified = gzip.decompress((CERT / f"d{source}_valid.txt.gz").read_bytes())
    if legacy:
        allowed = {all_placements()[i].encode() for i in canonical_to_legacy()}
        certified = b"".join(line for line in certified.splitlines(keepends=True) if line[:12] in allowed)
    assert out.read_bytes() == certified


def test_cli_engine_selection(capsys):
    assert main(["sweep", "--distance", "11", "--threads", "1"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["engine"] == "frontier" and result["n_valid"] == 14592
    assert main(["sweep", "--distance", "11", "--engine", "reference"]) == 2
    assert "frontier" in capsys.readouterr().err
    with pytest.raises(ValueError, match="engine"):
        cppcore.sweep(5, engine="typo")
    assert cppcore.sweep(3) == {"distance": 3, "min_weight": 3, "preserves": True}


@pytest.mark.parametrize("d", (13, 29, 31, 35, 101, 1_000_000_001, 2**31 - 1))
def test_all_distance_prediction(tmp_path, d):
    # Above d=11 this is a regression against the predicted fixed point.
    for engine in (["chain", "frontier"] if d <= 101 else ["chain"]):
        out = tmp_path / f"{engine}.csv"
        stats = cppcore.sweep(d, threads=1, out=out, engine=engine)
        assert stats["lower_bound"] == stats["distance"] == d
        assert out.read_bytes() == gzip.decompress((RESULTS / "d9_valid.csv.gz").read_bytes())
        if engine == "chain":
            assert stats["chain_cases"] == 6144 and stats["chain_states"] == 6
            assert stats["dp_ops"] == stats["frontier_bits"] == 0
        else:
            assert stats["bound_method"] == ("rows" if d >= 31 else "diagram")
            assert stats["dp_ops"] > 0


@pytest.mark.parametrize("engine,d", (("frontier", 1), ("frontier", 12), ("frontier", 32769),
                                       ("chain", -3), ("chain", 100), ("chain", 2**31 + 1),
                                       ("compact", -3), ("compact", 4), ("compact", 2**31 + 1)))
def test_bad_distance(engine, d):
    with pytest.raises(ValueError, match="distance"):
        cppcore.sweep(d, engine=engine)


def test_native_cli_without_site_packages(monkeypatch):
    monkeypatch.delenv("TWOFLAG_THREADS", raising=False)
    monkeypatch.delenv("PYTHONPATH", raising=False)
    run = subprocess.run([sys.executable, "-S", "-m", "twoflag", "sweep", "--distance", "101",
                          "--engine", "chain"], cwd=ROOT, capture_output=True, check=True)
    stats = json.loads(run.stdout)
    assert stats["engine"] == "chain" and stats["threads"] == 1 and stats["n_valid"] == 14592


def test_lazy_exports():
    import twoflag
    from twoflag import codes, schedule, verify

    for module, names in ((codes, ("ColorCode", "get_code", "validate_code")),
                          (schedule, ("Schedule", "all_placements")), (verify, ("Verifier",))):
        for name in names:
            assert getattr(twoflag, name) is getattr(module, name)
    with pytest.raises(AttributeError):
        _ = twoflag.no_such_export


@pytest.mark.parametrize("name", ("audit_tables", "check_random", "audit_bound", "audit_rows"))
def test_independent_checks(tmp_path, name):
    binary = tmp_path / name
    source = ROOT / "experiments/sweep" / f"{name}.cpp"
    subprocess.run([cppcore.compiler(), *cppcore.COMPILE_FLAGS, source, "-o", binary], check=True)
    if name == "audit_rows":
        for group in ("normal", "ctrl"):
            row = json.loads(subprocess.check_output([binary, "35", "all", group, "audit"]))
            assert row["distance"] == 35 - (group == "ctrl")
            assert row["audited_masks"] > row["items"] and row["branches"] > row["audited_masks"]
            subprocess.run([binary, "5", "all", group, "fallback"], check=True)
        return
    if name != "audit_bound":
        subprocess.run([binary], check=True)
        return
    for mode in ("minimal", "sub", "all"):
        for test in ("normal", "ctrl"):
            result = json.loads(subprocess.check_output([binary, "13", mode, test, "audit"]))
            assert result["distance"] == 13 - (test == "ctrl")
            assert result["inequalities"] > result["items"]


def test_write_error_is_reported(tmp_path):
    with pytest.raises(subprocess.CalledProcessError) as error:
        cppcore.sweep(9, out=tmp_path)
    assert "cannot write" in error.value.stderr


@pytest.mark.parametrize("d", DISTANCES)
def test_single_and_multi_block_minima(d):
    from known_schedules import (
        D5_INVALID,
        D7_INVALID_D5_VALID,
        D9_INVALID_D7_VALID,
        D9_VALID,
        D9_VALID_ID34,
    )

    items = (D5_INVALID, D7_INVALID_D5_VALID, D9_INVALID_D7_VALID, D9_VALID, D9_VALID_ID34, D5_INVALID)
    schedules = [(x.placement_id, x.pi) for x in items]
    actual, stats = cppcore.min_weights(d, schedules, threads=2, engine="frontier")
    expected = [x.min_bad_weight[d] for x in items] if d < 11 else [7, 7, 10, 11, 11, 7]
    assert stats["exact_minimum"] and stats["distinct_tables"] == len(items)-1
    assert stats["fallbacks"] == 0 and actual == expected
    single, info = cppcore.min_weights(d, schedules, verdict_only=True, engine="frontier")
    assert not info["exact_minimum"]
    assert single == cppcore.min_weights(d, schedules, verdict_only=True, engine="chain")[0]
    for a, b in zip(actual, single, strict=True):
        assert a <= b and (a == d) == (b == d)
    if d >= 9:
        assert actual[0] < single[0]
    with pytest.raises(ValueError, match="verdict_only"):
        cppcore.min_weights(d, schedules, engine="chain")


@pytest.mark.parametrize(("d", "expected"), [
    (35, [19, 19, 34, 35, 35, 18]),
    (51, [27, 27, 50, 51, 51, 26]),
])
def test_mirrored_schedule_pass_and_failure(d, expected):
    schedules = [(0, "01234567"), (21, "03152476"), (264, "31254067"),
                 (306, "51436720"), (34, "06723145"), (723, "24567103")]
    values, info = cppcore.min_weights(d, schedules, threads=2)
    assert values == expected
    assert info["engine"] == "frontier" and info["exact_minimum"]
    # All three additional proofs fire. The price for 264 still needs a full DP.
    assert [info[k] for k in ("by_chain_bound", "by_label_bound", "by_slack", "by_threshold")] == [1, 1, 1, 2]
    assert info["bounded_tables"] == 5 and info["fallbacks"] == 0
    assert cppcore.min_weights(d, [], engine="frontier")[0] == []


@pytest.mark.parametrize("args", (["--placement-id", "-1", "--pi", "01234567"],
                                  ["--placement-id", "954", "--pi", "01234567"],
                                  ["--legacy-index", "-1"], ["--legacy-index", str(714*40320)]))
def test_check_rejects_invalid_indices(args, capsys):
    assert main(["check", "--distance", "35", "--engine", "chain", *args]) == 2
    assert "out of range" in capsys.readouterr().err


def test_check_cli_reports_a_bound_separately(capsys):
    flags = ["check", "--distance", "35", "--placement-id", "0", "--pi", "01234567"]
    assert main(flags) == 0
    assert json.loads(capsys.readouterr().out)["min_bad_weight_capped"] == 19
    assert main([*flags, "--engine", "chain"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert not info["preserves"] and info["witness_weight"] == 33
    assert "min_bad_weight_capped" not in info
    assert main([*flags, "--bruteforce"]) == 2
    assert "bruteforce" in capsys.readouterr().err
    assert main([*flags, "--engine", "python"]) == 2
    assert "frontier" in capsys.readouterr().err


@pytest.mark.parametrize("d", [5, 7, 9, 11, 2**31-1])
def test_compact_list_and_witnesses(d):
    from random import Random

    from twoflag.linear_witness import find_witness

    rng = Random(2773)
    placements = all_placements()
    items = [(i, "".join(rng.sample("01234567", 8))) for i in range(954)]
    items.extend([(34, "06723145"), (34, "01325467"), (136, "20673415")])
    expected = []
    for i, pi in items:
        first = find_witness(d, placements[i], pi, compact=True)
        best = find_witness(d, placements[i], pi)
        assert (first is None) == (best is None)
        if first is not None:
            assert best.weight <= first.weight < d
        expected.append(first.weight if first else d)
    # Exercise chunked execution and preserve order with duplicate inputs.
    vals, info = cppcore.min_weights(d, items * 5, threads=2, verdict_only=True, engine="compact")
    assert vals == expected * 5 and not info["exact_minimum"]
    assert info["switch_sets"] == 21 and info["threads"] == 2
    assert info["n_valid"] == vals.count(d)
    assert cppcore.min_weights(d, [], verdict_only=True, engine="compact")[0] == []
    with pytest.raises(ValueError, match="verdict_only"):
        cppcore.min_weights(d, items, engine="compact")


def test_compact_count_cli_and_errors(tmp_path, capsys):
    flags = ["--distance", "1000000001", "--engine", "compact"]
    assert main(["sweep", *flags]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["switch_sets"] == 21 and info["safe_masks"] == 33
    assert info["n_valid"] == 14592 and "orbits" not in info
    assert main(["check", *flags, "--placement-id", "0", "--pi", "01234567"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["witness_weight"] < info["distance"] and "min_bad_weight_capped" not in info
    for option in ("counts", "out"):
        with pytest.raises(subprocess.CalledProcessError) as err:
            cppcore.sweep(7, engine="compact", **{option: tmp_path})
        assert "cannot write" in err.value.stderr
