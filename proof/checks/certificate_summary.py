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
      event of a weight-8 gadget targets local index pi[g]."""
import gzip
import hashlib
import json
import re
import sys

from common import REPO, SUPPORTS, Report, canonical_placements, load_valid

sys.path.insert(0, str(REPO / "proof"))
import make_certvalues  # noqa: E402

EXPECTED = {5: 794880, 7: 17664, 9: 14592}
SPACE = 954 * 40320


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def certcheck_supports(src: str):
    """Rows of D5, D7, D9 from the supports() function of certcheck.cpp."""
    body = src[src.index("supports(int d, int& n)"):]
    body = body[:body.index("die(")]
    groups = [tuple(int(x) for x in g.split(",")) for g in re.findall(r"\{\s*(\d+(?:\s*,\s*\d+)*)\s*\}", body)]
    d7, d5, rest = groups[:15], groups[15:23], groups[23:35]
    if len(groups) != 35 or "d7.begin() + 12" not in body:
        raise ValueError(f"unexpected supports() layout ({len(groups)} groups)")
    return {5: tuple(d5), 7: tuple(d7), 9: tuple(d7[:12]) + tuple(rest)}


def main() -> int:
    rep = Report("certificate_summary")
    summ = REPO / "certify" / "results" / "certificate_summary.json"
    if not summ.exists():
        rep.check("certificate summary present", False, str(summ))
        return rep.finish()
    cert = json.loads(summ.read_text())
    rep.note("summary generated", cert.get("generated"))
    P = canonical_placements()
    lists = {}
    for d in (5, 7, 9):
        D = cert["distances"][str(d)]
        cov = D["coverage"]
        hist = {int(k): v for k, v in D["witness_size_histogram"].items()}
        by_block = D.get("valid_proved_by_block_method")  # absent if the block method did not run: then not certified
        ok = (D["space"] == SPACE and cov["lines"] == SPACE and cov["missing"] == 0 and cov["duplicated"] == 0
              and cov["malformed_or_bad_lines"] == 0 and D["valid"] + D["invalid"] == SPACE
              and D["witnesses_verified"] == D["invalid"]
              and by_block == D["valid"] == D["valid_exhaustively_verified"]
              and D["valid"] == EXPECTED[d] == cert["counts"][str(d)])
        rep.check(f"D{d}: coverage, verified witnesses, valid claims proved by both methods, count {EXPECTED[d]:,}",
                  ok, f"valid {D['valid']}, invalid {D['invalid']}, witnesses {D['witnesses_verified']}, "
                  f"block method {by_block}, plain search {D['valid_exhaustively_verified']}")
        rep.check(f"D{d}: witnesses have < {d} faults; histogram sums to the invalid count",
                  max(hist) < d and sum(hist.values()) == D["invalid"], str(dict(sorted(hist.items()))))
        path = REPO / D["valid_list_file"]
        with gzip.open(path, "rb") as f:
            raw = f.read()
        lines = raw.decode().splitlines()
        rep.check(f"D{d}: valid list has {EXPECTED[d]:,} sorted distinct lines with the recorded SHA-256",
                  len(lines) == len(set(lines)) == D["valid"] and lines == sorted(lines)
                  and hashlib.sha256(raw).hexdigest() == D["valid_list_sha256"])
        S = set()
        for ln in lines:
            s, pi = ln.split()
            S.add((s, tuple(int(c) for c in pi)))
        lists[d] = S
        tf = load_valid(d)
        if tf is not None:
            rep.check(f"D{d}: certified list == twoflag result list used by the other checks",
                      S == {(P[pid], pi) for pid, pi in tf})
    tools = cert["tools"]
    disk_cc = sha256_file(REPO / tools["certcheck"]["source"])
    disk_gen = sha256_file(REPO / tools["witness_generator"]["source"])
    rep.note("certcheck.cpp SHA-256 (disk)", disk_cc)
    rep.note("twoflag.cpp SHA-256 (disk)", disk_gen)
    rep.check("certificate produced by the checker source on disk (SHA-256 of certify/certcheck.cpp)",
              disk_cc == tools["certcheck"]["source_sha256"],
              f"summary {tools['certcheck']['source_sha256'][:12]}..., disk {disk_cc[:12]}...")
    rep.check("certificate produced by the generator source on disk (SHA-256 of twoflag/cpp/twoflag.cpp)",
              disk_gen == tools["witness_generator"]["source_sha256"])
    src = (REPO / tools["certcheck"]["source"]).read_text()
    try:
        cs = certcheck_supports(src)
        same = all(cs[d] == tuple(tuple(r) for r in SUPPORTS[d][1]) for d in (5, 7, 9))
        rep.check("checker supports (certify/certcheck.cpp) == SUPPORTS of the text (D5, D7, D9)", same)
    except ValueError as e:
        rep.check("checker supports (certify/certcheck.cpp) == SUPPORTS of the text (D5, D7, D9)", False, str(e))
    sem = ("{false, s[0]}, {true, 0}, {false, s[1]}, {false, s[2]}, {true, 0}, {false, s[3]}" in src
           and "model.support[row][pi[g++]]" in src)
    rep.check("checker gadget semantics: weight-4 = d0 F d1 d2 F d3; g-th D -> local index pi[g]", sem)
    rep.check("all stages ran on the current sources (summary flags)",
              all(cert["distances"][str(d)].get("stages_ran_on_current_sources") for d in (5, 7, 9)))
    rep.note("recorded git head / uncommitted certify or twoflag source changes",
             (cert["git"]["head"], cert["git"].get("uncommitted_source_changes",
                                                   cert["git"].get("certify_or_twoflag_uncommitted_changes"))))
    rep.check("certified lists nested: D9-valid <= D7-valid <= D5-valid", lists[9] <= lists[7] <= lists[5])
    inv7, inv9 = cert["distances"]["7"]["invalid"], cert["distances"]["9"]["invalid"]
    rep.check("invalid(D9) - invalid(D7) = |D7-valid minus D9-valid| = 3,072",
              inv9 - inv7 == len(lists[7] - lists[9]) == 3072)
    h7 = {int(k): v for k, v in cert["distances"]["7"]["witness_size_histogram"].items()}
    h9 = {int(k): v for k, v in cert["distances"]["9"]["witness_size_histogram"].items()}
    rep.note("D9 witness histogram minus the D7 histogram shifted by 2",
             {k: h9.get(k, 0) - h7.get(k - 2, 0) for k in sorted(set(h9) | {k + 2 for k in h7})})
    for d in (5, 7):
        sm = cert["distances"][str(d)].get("supplementary_minimum_witnesses")
        if sm:
            rep.note(f"D{d}: supplementary minimum witnesses verified by the current checker source",
                     sm.get("ran_on_current_sources"))
            mh = {int(k): v for k, v in sm["min_weight_histogram_invalid"].items()}
            rep.check(f"D{d}: minimum-witness histogram covers the invalid schedules, all of size < {d}",
                      sm["ok"] and sm["witnesses_verified"] == cert["distances"][str(d)]["invalid"]
                      and sum(mh.values()) == cert["distances"][str(d)]["invalid"] and max(mh) < d,
                      str(dict(sorted(mh.items()))))
    tex = REPO / "report" / "proof" / "certvalues.tex"
    defined = set(re.findall(r"\\certdef\{([^}]*)\}", tex.read_text())) if tex.exists() else set()
    cited = set()
    for f in sorted((REPO / "report" / "proof").glob("*.tex")):
        if f.name != "certvalues.tex":
            cited |= set(re.findall(r"\\certref\{([^}]*)\}", f.read_text()))
    cited.discard("json.path")
    rep.check("every \\certref path cited in report/proof/*.tex has a generated value",
              cited <= defined, f"{len(cited)} cited; undefined: {sorted(cited - defined)}")
    rep.check("report/proof/certvalues.tex is up to date (== proof/make_certvalues.py output)",
              tex.exists() and tex.read_text() == make_certvalues.render(summ),
              "re-run .venv/bin/python proof/make_certvalues.py" if not tex.exists()
              or tex.read_text() != make_certvalues.render(summ) else "")
    stim = REPO / "twoflag_stim" / "results"
    runs = {"d7valid_at7": ({7: 17664}, ["d7valid_at7__A+AX+B2+B3.json"]),
            "d7valid_at9": ({9: 14592, 8: 3072}, ["d7valid_at9__A+AX+B2.json", "d7valid_at9__B3.json"])}
    for tag, (expect, files) in runs.items():
        present = [stim / f for f in files if (stim / f).exists()]
        if not present:
            rep.note(f"twoflag_stim {tag}", "absent")
            continue
        ok = True
        exps = []
        for f in present:
            j = json.loads(f.read_text())
            for name, e in j["per_experiment"].items():
                exps.append(name)
                ok &= {int(k): v for k, v in e["hist"].items()} == expect and e["n_mismatch"] == 0
            ok &= j["n"] == 17664 and j["mapping_check"]["n_mismatches"] == 0
        rep.check(f"twoflag_stim exact circuit distances, {tag}: {expect} in experiments {'+'.join(exps)}", ok)
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
