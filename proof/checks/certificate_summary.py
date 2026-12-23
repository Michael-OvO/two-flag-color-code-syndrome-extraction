"""Theorem (counts): the certification summary, re-checked, and the values the report cites.

Reads certify/results/certificate_summary.json (written by
certify/run_certification.py) and checks it without relying on its own
status flags:
  (a) for d = 5, 7, 9: space = 954 * 8! = 38,465,280; stream lines = space,
      0 missing, 0 duplicated, 0 malformed; valid + invalid = space; explicit
      bad sets verified = invalid; valid claims proved by the checker's block
      method = valid = valid claims confirmed by its plain search; valid =
      794,880 / 17,664 / 14,592; every witness has fewer than d faults and the
      witness-size histogram sums to the number of invalid schedules;
  (b) the valid-list file decompresses to `valid` sorted distinct lines with
      the recorded SHA-256, and it is the twoflag result list that the other
      checks load;
  (c) the SHA-256 of certify/certcheck.cpp and of twoflag/cpp/twoflag.cpp on
      disk equal the values recorded in the summary, i.e. the certificate was
      produced by the sources on disk (the file hashes are the provenance; the
      recorded git head is only a note, since a certificate can be produced
      from an uncommitted tree);
  (d) the lists are nested, D9-valid <= D7-valid <= D5-valid, and the
      numbers of invalid schedules at d = 9 and d = 7 differ by 3,072 =
      |D7-valid minus D9-valid|;
  (e) report/proof/certvalues.tex is exactly what proof/make_certvalues.py
      generates from the current summary, so no value cited by the report
      is stale, and every \\certref path cited in report/proof/*.tex is
      defined there;
  (f) if the twoflag_stim exact-distance results are present (an
      independent Stim/DEM computation, not part of the certificate): all
      17,664 D7-valid schedules have circuit distance 7 at d = 7, and 14,592
      of them distance 9 and 3,072 distance 8 at d = 9, in every experiment
      run; and the 3,072 coincide in number with D7-valid minus D9-valid;
  (g) the problem statement hard-coded in the checker is the one of the
      text: the supports in certify/certcheck.cpp (parsed read-only) equal
      the SUPPORTS of common.py (= twoflag/codes.py, whose properties
      code_properties.py verifies: Lemma code, exact distance d, uniform
      labelling), the weight-4 gadget is d0 F d1 d2 F d3 and the g-th data
      event of a weight-8 gadget targets local index pi[g];
  (h) the gap statement (Fact nest97: the 3,072 schedules valid at d = 7 but
      not at d = 9 have minimum bad-set weight exactly 8): the summary entry
      records 3,072 schedules, each confirmed to have no bad set of at most 7
      faults by the block method and by the plain search; and the two stage
      files, read here directly, are runs of the two methods at d = 9 with
      the bound 7, on the sources on disk, on the list D7-valid minus
      D9-valid as recomputed here from the valid lists, with VALID on every
      line;
  (i) the difference statement (Fact nest75: of the 777,216 schedules valid
      at d = 5 but not at d = 7, 269,760 have minimum bad-set weight 5 and
      507,456 have 6): the summary entry records these numbers for the block
      method and for the plain search; and the two stage files, read here
      directly, are runs of the two methods at d = 7, on the sources on disk,
      on the list D5-valid minus D7-valid as recomputed here, with VALID on
      every line at the bound 4, with 507,456 VALID and 269,760 BAD at the
      bound 5, every printed bad set of exactly 5 faults, and the same
      verdict from both methods on every line (equal verdict hashes).

In (h) and (i) the upper bound is not re-run here: it is the verified bad set
of fewer than d faults that item (a) counts for every schedule outside the
valid list of d."""
import gzip
import hashlib
import json
import re
import sys

from common import REPO, SUPPORTS, Report, canonical_placements, load_valid

sys.path.insert(0, str(REPO / "proof"))
import make_certvalues  # noqa: E402

DISTANCES = (5, 7, 9)
EXPECTED_VALID = {5: 794880, 7: 17664, 9: 14592}
N_D7_NOT_D9 = 3072                              # |D7-valid minus D9-valid|
N_D5_NOT_D7 = 777216                            # |D5-valid minus D7-valid|
D7_DIFFERENCE_MIN_WEIGHTS = {5: 269760, 6: 507456}   # minimum bad-set weight at d = 7 -> schedules of D5 minus D7
METHODS = ("block", "mitm")                     # certcheck's block method and plain search
SPACE = 954 * 40320
SUMMARY = REPO / "certify" / "results" / "certificate_summary.json"
REPORT_PROOF = REPO / "report" / "proof"
CERTVALUES_TEX = REPORT_PROOF / "certvalues.tex"
STIM_RESULTS = REPO / "twoflag_stim" / "results"
# The twoflag_stim campaigns over the 17,664 D7-valid schedules:
# name -> (expected {circuit distance: number of schedules}, result files).
STIM_CAMPAIGNS = {
    "d7valid_at7": ({7: 17664}, ["d7valid_at7__A+AX+B2+B3.json"]),
    "d7valid_at9": ({9: 14592, 8: 3072}, ["d7valid_at9__A+AX+B2.json", "d7valid_at9__B3.json"]),
}
# The two lines of certcheck.cpp that fix the gadget semantics (item (g)).
CERTCHECK_W4_GADGET = "{false, s[0]}, {true, 0}, {false, s[1]}, {false, s[2]}, {true, 0}, {false, s[3]}"
CERTCHECK_DATA_EVENT = "model.support[row][pi[g++]]"


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def int_keys(histogram: dict) -> dict:
    """A histogram read from JSON, with its keys as integers again."""
    return {int(key): count for key, count in histogram.items()}


def certcheck_supports(source: str):
    """Rows of D5, D7, D9, D11 from the supports() function of certcheck.cpp.

    The function lists 58 brace groups: the 15 rows of D7, the 8 rows of D5,
    and the 12 and 23 rows that D9 and D11 append to the first 12 rows of D7."""
    body = source[source.index("supports(int d, int& n)"):]
    body = body[:body.index("die(")]
    groups = [tuple(int(x) for x in group.split(","))
              for group in re.findall(r"\{\s*(\d+(?:\s*,\s*\d+)*)\s*\}", body)]
    d7, d5, d9_tail, d11_tail = groups[:15], groups[15:23], groups[23:35], groups[35:]
    if len(groups) != 58 or body.count("d7.begin(), d7.begin() + 12") != 2:
        raise ValueError(f"unexpected supports() layout ({len(groups)} groups)")
    return {5: tuple(d5), 7: tuple(d7), 9: tuple(d7[:12]) + tuple(d9_tail),
            11: tuple(d7[:12]) + tuple(d11_tail)}


def check_distance(report: Report, d: int, record: dict, count_in_summary: int) -> set:
    """Items (a) and (b) for one distance; returns the certified valid list as {(placement, pi)}."""
    coverage = record["coverage"]
    witness_sizes = int_keys(record["witness_size_histogram"])
    # absent if the block method did not run: then not certified
    proved_by_block = record.get("valid_proved_by_block_method")
    counts_add_up = (
        record["space"] == SPACE and coverage["lines"] == SPACE and coverage["missing"] == 0
        and coverage["duplicated"] == 0 and coverage["malformed_or_bad_lines"] == 0
        and record["valid"] + record["invalid"] == SPACE
        and record["witnesses_verified"] == record["invalid"]
        and proved_by_block == record["valid"] == record["valid_exhaustively_verified"]
        and record["valid"] == EXPECTED_VALID[d] == count_in_summary)
    report.check(f"D{d}: coverage, verified witnesses, valid claims proved by both methods, "
                 f"count {EXPECTED_VALID[d]:,}", counts_add_up,
                 f"valid {record['valid']}, invalid {record['invalid']}, witnesses {record['witnesses_verified']}, "
                 f"block method {proved_by_block}, plain search {record['valid_exhaustively_verified']}")
    report.check(f"D{d}: witnesses have < {d} faults; histogram sums to the invalid count",
                 max(witness_sizes) < d and sum(witness_sizes.values()) == record["invalid"],
                 str(dict(sorted(witness_sizes.items()))))

    with gzip.open(REPO / record["valid_list_file"], "rb") as f:
        raw = f.read()
    lines = raw.decode().splitlines()
    report.check(f"D{d}: valid list has {EXPECTED_VALID[d]:,} sorted distinct lines with the recorded SHA-256",
                 len(lines) == len(set(lines)) == record["valid"] and lines == sorted(lines)
                 and hashlib.sha256(raw).hexdigest() == record["valid_list_sha256"])
    certified = set()
    for line in lines:
        placement, pi_text = line.split()
        certified.add((placement, tuple(int(ch) for ch in pi_text)))
    sweep_list = load_valid(d)
    if sweep_list is not None:
        placements = canonical_placements()
        report.check(f"D{d}: certified list == twoflag result list used by the other checks",
                     certified == {(placements[placement_id], pi) for placement_id, pi in sweep_list})
    return certified


def check_sources(report: Report, certificate: dict) -> dict:
    """Items (c) and (g): the sources on disk produced the certificate and state the problem of the text.

    Returns the SHA-256 of the two sources on disk, in the form the stage files record them."""
    tools = certificate["tools"]
    checker, generator = tools["certcheck"], tools["witness_generator"]
    checker_sha256 = sha256_file(REPO / checker["source"])
    generator_sha256 = sha256_file(REPO / generator["source"])
    report.note("certcheck.cpp SHA-256 (disk)", checker_sha256)
    report.note("twoflag.cpp SHA-256 (disk)", generator_sha256)
    report.check("certificate produced by the checker source on disk (SHA-256 of certify/certcheck.cpp)",
                 checker_sha256 == checker["source_sha256"],
                 f"summary {checker['source_sha256'][:12]}..., disk {checker_sha256[:12]}...")
    report.check("certificate produced by the generator source on disk (SHA-256 of twoflag/cpp/twoflag.cpp)",
                 generator_sha256 == generator["source_sha256"])

    source = (REPO / checker["source"]).read_text()
    label = "checker supports (certify/certcheck.cpp) == SUPPORTS of the text (D5, D7, D9)"
    try:
        in_checker = certcheck_supports(source)
        report.check(label, all(in_checker[d] == tuple(tuple(row) for row in SUPPORTS[d][1]) for d in DISTANCES))
    except ValueError as error:
        report.check(label, False, str(error))
    report.check("checker gadget semantics: weight-4 = d0 F d1 d2 F d3; g-th D -> local index pi[g]",
                 CERTCHECK_W4_GADGET in source and CERTCHECK_DATA_EVENT in source)
    report.check("all stages ran on the current sources (summary flags)",
                 all(certificate["distances"][str(d)].get("stages_ran_on_current_sources") for d in DISTANCES))
    driver = tools.get("driver")
    if driver:      # a note, not a check: the summary names the driver that wrote it; the stage files do not
        report.note("summary written by the driver on disk (SHA-256 of certify/run_certification.py)",
                    sha256_file(REPO / driver["source"]) == driver["source_sha256"])
    git = certificate["git"]
    report.note("recorded git head / uncommitted certify or twoflag source changes",
                (git["head"], git.get("uncommitted_source_changes",
                                      git.get("certify_or_twoflag_uncommitted_changes"))))    # the key's former name
    return {"certcheck_sha256": checker_sha256, "generator_sha256": generator_sha256}


def check_nesting(report: Report, certificate: dict, certified: dict[int, set]) -> None:
    """Item (d): the lists are nested and the invalid counts at d = 7 and 9 differ by the 3,072."""
    at7, at9 = certificate["distances"]["7"], certificate["distances"]["9"]
    report.check("certified lists nested: D9-valid <= D7-valid <= D5-valid",
                 certified[9] <= certified[7] <= certified[5])
    report.check("invalid(D9) - invalid(D7) = |D7-valid minus D9-valid| = 3,072",
                 at9["invalid"] - at7["invalid"] == len(certified[7] - certified[9]) == N_D7_NOT_D9)
    sizes7, sizes9 = int_keys(at7["witness_size_histogram"]), int_keys(at9["witness_size_histogram"])
    report.note("D9 witness histogram minus the D7 histogram shifted by 2",
                {size: sizes9.get(size, 0) - sizes7.get(size - 2, 0)
                 for size in sorted(set(sizes9) | {size + 2 for size in sizes7})})


def difference_lines(larger: set, smaller: set) -> list[str]:
    """The sorted lines "<placement> <pi>" of the schedules in ``larger`` but not in ``smaller``."""
    return sorted(f"{placement} {''.join(str(q) for q in pi)}" for placement, pi in larger - smaller)


def sha256_lines(lines: list[str]) -> str:
    return hashlib.sha256("".join(line + "\n" for line in lines).encode()).hexdigest()


def load_stage(relative_path) -> dict | None:
    """A stage file named in the summary, or None if it is not named or not there."""
    if not relative_path or not (REPO / relative_path).exists():
        return None
    return json.loads((REPO / relative_path).read_text())


def run_is(run: dict | None, method: str, d: int, bound: int, n: int) -> bool:
    """certcheck's own summary of a check-list run says: this method, distance, bound and number of lines."""
    return bool(run) and (run.get("method"), run.get("distance"), run.get("max_weight"), run.get("n")) == (
        method, d, bound, n)


def check_gap(report: Report, certificate: dict, certified: dict[int, set], sources_on_disk: dict) -> None:
    """Item (h): minimum bad-set weight exactly 8 on D7-valid minus D9-valid, by both methods."""
    entry = certificate["distances"]["9"].get("gap_exact_weight") or {}
    plain = entry.get("plain_search_cross_check") or {}
    gap = difference_lines(certified[7], certified[9])
    report.check("gap statement in the summary: 3,072 schedules, no bad set of <= 7 faults on each by the "
                 "block method and by the plain search, flagged certified",
                 len(gap) == N_D7_NOT_D9 == entry.get("n") == entry.get("lower_bound_confirmed")
                 == plain.get("lower_bound_confirmed") and entry.get("max_weight") == 7
                 and entry.get("holds") is True and plain.get("holds") is True and entry.get("certified") is True,
                 f"n {entry.get('n')}, block method {entry.get('lower_bound_confirmed')}, "
                 f"plain search {plain.get('lower_bound_confirmed')}, certified {entry.get('certified')}")
    stages = {"block": load_stage(entry.get("stage_file")), "mitm": load_stage(plain.get("stage_file"))}
    holds = {}
    for method, stage in stages.items():
        holds[method] = bool(
            stage and stage.get("method") == method and stage.get("distance") == 9 and stage.get("max_weight") == 7
            and run_is(stage.get("certcheck"), method, 9, 7, N_D7_NOT_D9)
            and stage.get("n_gap") == N_D7_NOT_D9 == stage.get("n_lower_bound_confirmed")
            and stage.get("all_lower_bounds_hold") is True and stage.get("certcheck_rc") == 0
            and stage.get("gap_sha256") == sha256_lines(gap) and stage.get("sources") == sources_on_disk)
    report.check("gap stage files: block method and plain search, d = 9, bound 7, sources on disk, list == "
                 "D7-valid minus D9-valid recomputed here, 3,072 of 3,072 VALID", all(holds.values()),
                 f"holds: {holds}; files: {entry.get('stage_file')}, {plain.get('stage_file')}")


def check_difference(report: Report, certificate: dict, certified: dict[int, set], sources_on_disk: dict) -> None:
    """Item (i): minimum bad-set weights 5 and 6 on D5-valid minus D7-valid, by both methods."""
    entry = certificate["distances"]["7"].get("difference_min_weight") or {}
    by_method = {"block": entry.get("block_method") or {}, "mitm": entry.get("plain_search") or {}}
    schedules = difference_lines(certified[5], certified[7])
    expected = {str(weight): count for weight, count in D7_DIFFERENCE_MIN_WEIGHTS.items()}
    in_summary = (
        len(schedules) == N_D5_NOT_D7 == EXPECTED_VALID[5] - EXPECTED_VALID[7] == entry.get("n")
        and sum(D7_DIFFERENCE_MIN_WEIGHTS.values()) == N_D5_NOT_D7
        and entry.get("min_weight_histogram") == expected
        and all(record.get("min_weight_histogram") == expected and record.get("holds") is True
                and record.get("valid_at_max_weight_4") == N_D5_NOT_D7 and record.get("bad_at_max_weight_4") == 0
                and record.get("valid_at_max_weight_5") == D7_DIFFERENCE_MIN_WEIGHTS[6]
                and record.get("bad_at_max_weight_5") == D7_DIFFERENCE_MIN_WEIGHTS[5]
                for record in by_method.values())
        and entry.get("methods_agree_on_every_schedule") is True and entry.get("certified") is True)
    report.check("difference statement in the summary: 777,216 schedules, minimum weight 5 on 269,760 and 6 on "
                 "507,456, by the block method and by the plain search, flagged certified", in_summary,
                 f"n {entry.get('n')}, histogram {entry.get('min_weight_histogram')}, "
                 f"block method {by_method['block'].get('min_weight_histogram')}, "
                 f"plain search {by_method['mitm'].get('min_weight_histogram')}, certified {entry.get('certified')}")

    stages = {method: load_stage(record.get("stage_file")) for method, record in by_method.items()}
    holds = {}
    for method, stage in stages.items():
        runs = (stage or {}).get("runs", {})
        at_4, at_5 = runs.get("4") or {}, runs.get("5") or {}
        holds[method] = bool(
            stage and stage.get("method") == method and stage.get("distance") == 7
            and stage.get("n_difference") == N_D5_NOT_D7
            and stage.get("difference_sha256") == sha256_lines(schedules) and stage.get("sources") == sources_on_disk
            and run_is(at_4.get("certcheck"), method, 7, 4, N_D5_NOT_D7)
            and run_is(at_5.get("certcheck"), method, 7, 5, N_D5_NOT_D7)
            and all(run.get("answered_in_order") is True and run.get("certcheck_rc") == 0 for run in (at_4, at_5))
            and (at_4.get("n_valid"), at_4.get("n_bad")) == (N_D5_NOT_D7, 0)
            and (at_5.get("n_valid"), at_5.get("n_bad")) == (D7_DIFFERENCE_MIN_WEIGHTS[6], D7_DIFFERENCE_MIN_WEIGHTS[5])
            and int_keys(at_5.get("bad_set_size_histogram", {})) == {5: D7_DIFFERENCE_MIN_WEIGHTS[5]})
    report.check("difference stage files: block method and plain search, d = 7, sources on disk, list == D5-valid "
                 "minus D7-valid recomputed here; bound 4: 777,216 VALID; bound 5: 507,456 VALID, 269,760 BAD, "
                 "each with a bad set of exactly 5 faults", all(holds.values()),
                 f"holds: {holds}; files: {[record.get('stage_file') for record in by_method.values()]}")
    verdict_hashes = {method: [((stage or {}).get("runs", {}).get(bound) or {}).get("verdicts_sha256")
                               for bound in ("4", "5")] for method, stage in stages.items()}
    report.check("difference stage files: the two methods gave the same verdict on every schedule at both bounds "
                 "(equal verdict hashes)",
                 verdict_hashes["block"] == verdict_hashes["mitm"] and None not in verdict_hashes["block"],
                 str({method: [h and h[:12] + "..." for h in hashes] for method, hashes in verdict_hashes.items()}))


def check_minimum_witnesses(report: Report, certificate: dict) -> None:
    """The optional minimum-witness stage at d = 5 and 7: one verified witness per invalid schedule."""
    for d in (5, 7):
        record = certificate["distances"][str(d)]
        stage = record.get("supplementary_minimum_witnesses")
        if not stage:
            continue
        report.note(f"D{d}: supplementary minimum witnesses verified by the current checker source",
                    stage.get("ran_on_current_sources"))
        minimum_sizes = int_keys(stage["min_weight_histogram_invalid"])
        report.check(f"D{d}: minimum-witness histogram covers the invalid schedules, all of size < {d}",
                     stage["ok"] and stage["witnesses_verified"] == record["invalid"]
                     and sum(minimum_sizes.values()) == record["invalid"] and max(minimum_sizes) < d,
                     str(dict(sorted(minimum_sizes.items()))))


def check_certvalues(report: Report) -> None:
    """Item (e): certvalues.tex is the generator's output and defines every cited path."""
    tex = CERTVALUES_TEX.read_text() if CERTVALUES_TEX.exists() else None
    defined = set(re.findall(r"\\certdef\{([^}]*)\}", tex)) if tex is not None else set()
    cited = set()
    for path in sorted(REPORT_PROOF.glob("*.tex")):
        if path != CERTVALUES_TEX:
            cited |= set(re.findall(r"\\certref\{([^}]*)\}", path.read_text()))
    cited.discard("json.path")                  # the placeholder in the explanation of \certref
    report.check("every \\certref path cited in report/proof/*.tex has a generated value",
                 cited <= defined, f"{len(cited)} cited; undefined: {sorted(cited - defined)}")
    up_to_date = tex is not None and tex == make_certvalues.render(SUMMARY)
    report.check("report/proof/certvalues.tex is up to date (== proof/make_certvalues.py output)",
                 up_to_date, "" if up_to_date else "re-run .venv/bin/python proof/make_certvalues.py")


def check_stim_campaigns(report: Report) -> None:
    """Item (f): the stored twoflag_stim campaigns, if present, found the same numbers in every experiment."""
    for name, (expected_histogram, file_names) in STIM_CAMPAIGNS.items():
        present = [STIM_RESULTS / file_name for file_name in file_names if (STIM_RESULTS / file_name).exists()]
        if not present:
            report.note(f"twoflag_stim {name}", "absent")
            continue
        agrees = True
        experiments = []
        for path in present:
            campaign = json.loads(path.read_text())
            for experiment, result in campaign["per_experiment"].items():
                experiments.append(experiment)
                agrees &= int_keys(result["hist"]) == expected_histogram and result["n_mismatch"] == 0
            agrees &= campaign["n"] == EXPECTED_VALID[7] and campaign["mapping_check"]["n_mismatches"] == 0
        report.check(f"twoflag_stim exact circuit distances, {name}: {expected_histogram} "
                     f"in experiments {'+'.join(experiments)}", agrees)


def main() -> int:
    report = Report("certificate_summary")
    if not SUMMARY.exists():
        report.check("certificate summary present", False, str(SUMMARY))
        return report.finish()
    certificate = json.loads(SUMMARY.read_text())
    report.note("summary generated", certificate.get("generated"))
    certified = {d: check_distance(report, d, certificate["distances"][str(d)], certificate["counts"][str(d)])
                 for d in DISTANCES}
    sources_on_disk = check_sources(report, certificate)
    check_nesting(report, certificate, certified)
    check_gap(report, certificate, certified, sources_on_disk)
    check_difference(report, certificate, certified, sources_on_disk)
    check_minimum_witnesses(report, certificate)
    check_certvalues(report)
    check_stim_campaigns(report)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
