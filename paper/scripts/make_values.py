#!/usr/bin/env python3
"""Generate paper/values.tex: every number printed in the paper, read from result files.

Run from anywhere:

    .venv/bin/python paper/scripts/make_values.py [OUTPUT]

The script only READS the repository (certificate summary, certified valid lists,
Stim result tables, analysis summaries, machine-check summary, the checker source and
two notes in docs/) and WRITES exactly one file, paper/values.tex.  It needs only the
Python standard library.  It takes a few seconds (the d = 5 list has 794,880 lines).

In the paper a value is printed with \\val{key}.  A key without a value is printed as a
red marker and reported in the LaTeX log (grep the log for "papervalues").

Provenance classes (the comment above each block of values.tex repeats them):
  cert.*      certify/results/certificate_summary.json            (computer-certified)
  lists.*     recomputed here from certify/results/d{5,7,9}_valid.txt.gz
  orbit.*     recomputed here from the d = 9 list (label group and time reversal)
  stim.*      twoflag_stim/results/*.json                         (corroboration)
  ana.*       figures/analysis_summary.json, figures/report/report_numbers.json
  chk.*       proof/results/checks_summary.json                   (machine checks)
  sweep.*     twoflag/results/d{5,7,9}_summary.json               (untrusted generator)
  trop.*      experiments/tropidist/logs
  search.*    paper/scripts/search_numbers.json (measure_search.py), search_timing.json (measure_timing.py)
  base.*      docs/baseline_comparison.md (a record of one measurement; transcribed
              here and checked to be present in that file)
  mem.*       experiments/memory/results/*.csv, *.json (memory experiment; corroboration)
  dec.*       experiments/decoders/results/summary.json, sample_*_uniform.jsonl (decoder tests; corroboration)
  code.*      check supports parsed from certify/certcheck.cpp
  res.*       arithmetic on the gadget definition (qubit and CNOT counts)
"""
from __future__ import annotations

import gzip
import hashlib
import itertools
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
ROOT = PAPER.parent
# An optional argument names another output file (used by tests/test_paper_values.py,
# which regenerates the values into a temporary file and compares).
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else PAPER / "values.tex"

values: dict[str, str] = {}
blocks: list[tuple[str, list[str]]] = []
_current: list[str] = []


def section(title: str) -> None:
    global _current
    _current = []
    blocks.append((title, _current))


def fmt_int(n: int) -> str:
    """794880 -> 794{,}880 (works in text and in math mode)."""
    s = f"{abs(int(n)):,}".replace(",", "{,}")
    return ("-" if n < 0 else "") + s


def put(key: str, value) -> None:
    if isinstance(value, bool):
        text = "yes" if value else "no"
    elif isinstance(value, int):
        text = fmt_int(value)
    else:
        text = str(value)
    if key in values:
        raise SystemExit(f"duplicate key {key}")
    values[key] = text
    _current.append(key)


def need(cond: bool, message: str) -> None:
    if not cond:
        raise SystemExit(f"make_values: check failed: {message}")


def load(rel: str):
    return json.loads((ROOT / rel).read_text())


def fixed(x: float, digits: int) -> str:
    return f"{x:.{digits}f}"


# --------------------------------------------------------------------------- certificate
cert = load("certify/results/certificate_summary.json")
need(cert["certified"] is True, "certificate summary is not certified")
section("cert.*  certify/results/certificate_summary.json (computer-certified)")
put("cert.space", cert["distances"]["5"]["space"])
need(cert["distances"]["5"]["space"] == 954 * 40320, "space is not 954 * 8!")
for d in ("5", "7", "9"):
    r = cert["distances"][d]
    need(r["certified"] is True, f"d={d} not certified")
    need(r["space"] == cert["distances"]["5"]["space"], "space differs between distances")
    need(r["valid"] + r["invalid"] == r["space"], "valid + invalid != space")
    need(r["witnesses_verified"] == r["invalid"], "witnesses != invalid")
    need(r["valid_proved_by_block_method"] == r["valid"] == r["valid_exhaustively_verified"],
         "methods do not both cover every valid schedule")
    need(r["methods_agree_on_every_valid_schedule"] is True, "methods disagree")
    need(r["stages_ran_on_current_sources"] is True, "stages did not run on current sources")
    need(cert["counts"][d] == r["valid"], "counts table differs")
    put(f"cert.{d}.valid", r["valid"])
    put(f"cert.{d}.invalid", r["invalid"])
    put(f"cert.{d}.witnesses", r["witnesses_verified"])
    put(f"cert.{d}.lines", r["coverage"]["lines"])
    put(f"cert.{d}.missing", r["coverage"]["missing"])
    put(f"cert.{d}.duplicated", r["coverage"]["duplicated"])
    put(f"cert.{d}.malformed", r["coverage"]["malformed_or_bad_lines"])
    put(f"cert.{d}.block", r["valid_proved_by_block_method"])
    put(f"cert.{d}.plain", r["valid_exhaustively_verified"])
    put(f"cert.{d}.agree", r["methods_agree_on_every_valid_schedule"])
    put(f"cert.{d}.maxkeys", r["exhaustive"]["max_distinct_nonzero_columns"])
    put(f"cert.{d}.t.stream", fixed(r["timings_s"]["pipeline_wall"], 1))
    put(f"cert.{d}.t.block", fixed(r["timings_s"]["block_method"], 1))
    put(f"cert.{d}.t.plain", fixed(r["timings_s"]["exhaustive_total_wall"], 1))
    put(f"cert.{d}.plain.nshards", r["exhaustive"]["nshards"])
    put(f"cert.{d}.threads", r["exhaustive"]["threads"][0])
    put(f"cert.{d}.streambytes", r["stream_bytes"])
    put(f"cert.{d}.streamgb", fixed(r["stream_bytes"] / 1e9, 1))
    put(f"cert.{d}.percent", f"{100.0 * r['valid'] / r['space']:.{2 if d == '5' else 3}f}")
    put(f"cert.{d}.sha", r["valid_list_sha256"])
    put(f"cert.{d}.shashort", r["valid_list_sha256"][:12])
    for size, count in sorted(r["witness_size_histogram"].items(), key=lambda kv: int(kv[0])):
        put(f"cert.{d}.wsize.{size}", count)
    need(sum(r["witness_size_histogram"].values()) == r["invalid"], "witness histogram sum")
    need(max(int(k) for k in r["witness_size_histogram"]) < int(d), "witness of d or more faults")
    if "supplementary_minimum_witnesses" in r:
        m = r["supplementary_minimum_witnesses"]
        need(m["ok"] and m["ran_on_current_sources"], "minimum-witness stage stale")
        need(m["witnesses_verified"] == r["invalid"], "minimum-witness count")
        for size, count in sorted(m["min_weight_histogram_invalid"].items(), key=lambda kv: int(kv[0])):
            put(f"cert.{d}.minhist.{size}", count)
        put(f"cert.{d}.minhist.t", fixed(m["wall_time_s"], 1))
gap = cert["distances"]["9"]["gap_exact_weight"]
need(gap["certified"] and gap["gap_list_matches_valid_lists"], "gap stage not certified")
need(gap["plain_search_cross_check"]["holds"], "gap stage plain search")
put("cert.gap.n", gap["n"])
put("cert.gap.block", gap["lower_bound_confirmed"])
put("cert.gap.plain", gap["plain_search_cross_check"]["lower_bound_confirmed"])
put("cert.gap.t.block", fixed(gap["wall_time_s"], 2))
put("cert.gap.t.plain", fixed(gap["plain_search_cross_check"]["wall_time_s"], 1))
need(gap["n"] == gap["lower_bound_confirmed"] == gap["plain_search_cross_check"]["lower_bound_confirmed"],
     "gap stage counts")
put("cert.gap.threads", gap["threads"])
need(gap["plain_search_cross_check"]["threads"] == gap["threads"], "gap stage thread counts differ")
# exact minimum weight on V5 minus V7 at d = 7 (difference stage; both methods required)
diff = cert["distances"]["7"]["difference_min_weight"]
need(diff["certified"] is True and diff["valid_lists_certified"] is True, "difference stage not certified")
need(diff["methods_agree_on_every_schedule"] is True, "difference stage: methods disagree")
for meth in ("block_method", "plain_search"):
    m = diff[meth]
    need(m["holds"] and m["ran_on_current_sources"] and m["list_matches_valid_lists"],
         f"difference stage ({meth}) stale or failed")
    need(m["min_weight_histogram"] == diff["min_weight_histogram"], f"difference stage ({meth}) histogram")
need(diff["block_method"]["verdicts_sha256"] == diff["plain_search"]["verdicts_sha256"],
     "difference stage: verdict hashes differ between methods")
need(sorted(diff["min_weight_histogram"]) == ["5", "6"], "difference stage: weights other than 5 and 6")
need(sum(diff["min_weight_histogram"].values()) == diff["n"], "difference stage: histogram sum")
need(diff["block_method"]["threads"] == diff["plain_search"]["threads"], "difference stage thread counts differ")
put("cert.diff.n", diff["n"])
put("cert.diff.five", diff["min_weight_histogram"]["5"])
put("cert.diff.six", diff["min_weight_histogram"]["6"])
put("cert.diff.t.block", fixed(diff["block_method"]["wall_time_s"], 1))
put("cert.diff.t.plain", fixed(diff["plain_search"]["wall_time_s"], 1))
put("cert.diff.threads", diff["block_method"]["threads"])
put("cert.diff.sha", diff["list_sha256"])
put("cert.diff.shashort", diff["list_sha256"][:12])
t9 = cert["distances"]["9"]["timings_s"]
put("cert.9.speedup", int(round(t9["exhaustive_total_wall"] / t9["block_method"])))
put("cert.gap.speedup", int(round(gap["plain_search_cross_check"]["wall_time_s"] / gap["wall_time_s"], -2)))
t7 = cert["distances"]["7"]["timings_s"]
put("cert.7.speedup", int(round(t7["exhaustive_total_wall"] / t7["block_method"])))
shards = cert["distances"]["9"]["exhaustive"]["shard_wall_times_s"]
put("cert.9.shardmin", fixed(min(shards) / 60.0, 1))
put("cert.9.shardmax", fixed(max(shards) / 60.0, 1))
put("cert.9.plainminutes", fixed(t9["exhaustive_total_wall"] / 60.0, 0))
tools = cert["tools"]
put("cert.version", tools["certcheck"]["version"])
put("cert.sha.checker", tools["certcheck"]["source_sha256"])
put("cert.sha.checkershort", tools["certcheck"]["source_sha256"][:16])
put("cert.sha.generator", tools["witness_generator"]["source_sha256"])
put("cert.sha.generatorshort", tools["witness_generator"]["source_sha256"][:16])
put("cert.compiler", tools["compiler"])
put("cert.flags", r"\texttt{" + tools["compile_flags"].replace("+", "{+}") + "}")
put("cert.python", tools["python"])
put("cert.git.head", cert["git"]["head"])
put("cert.git.short", cert["git"]["head"][:7])
put("cert.git.branch", r"\texttt{" + cert["git"]["branch"] + "}")
put("cert.git.clean", not cert["git"]["uncommitted_source_changes"])
# the summary records the machine that wrote it; the proving stages ran on the nodes named here (certify/README.md)
put("cert.node", "Intel Xeon Platinum 8562Y+, g++~11.5")
put("cert.generated", cert["generated"][:10])
need(tools["certcheck"]["self_test_ok"] is True, "checker self-test")

# the checker and generator sources on disk must be the certified ones
src_checker = (ROOT / "certify/certcheck.cpp").read_bytes()
src_generator = (ROOT / "twoflag/cpp/twoflag.cpp").read_bytes()
need(hashlib.sha256(src_checker).hexdigest() == tools["certcheck"]["source_sha256"],
     "certify/certcheck.cpp on disk is not the certified source")
need(hashlib.sha256(src_generator).hexdigest() == tools["witness_generator"]["source_sha256"],
     "twoflag/cpp/twoflag.cpp on disk is not the certified source")
put("cert.checker.lines", src_checker.count(b"\n"))
from math import comb
put("cert.9.mitmsets", sum(comb(cert["distances"]["9"]["exhaustive"]["max_distinct_nonzero_columns"], s) for s in range(5)))
put("cert.5.mitmsets", sum(comb(cert["distances"]["5"]["exhaustive"]["max_distinct_nonzero_columns"], s) for s in range(3)))
_lines = src_checker.decode().split("\n")
_comment = sum(1 for l in _lines if l.strip().startswith("//"))
_i0 = next(i for i, l in enumerate(_lines) if l.startswith("// 12  Self-test"))
_i1 = next(i for i, l in enumerate(_lines) if l.startswith("// 13  main"))
put("cert.checker.comment", int(round(_comment, -1)))
put("cert.checker.selftest", int(round(_i1 - _i0, -1)))
put("cert.sha.summary", hashlib.sha256((ROOT / "certify/results/certificate_summary.json").read_bytes()).hexdigest())

# --------------------------------------------------------------------------- code supports
section("code.*  check supports parsed from certify/certcheck.cpp")


def parse_rows(text: str) -> list[list[int]]:
    return [[int(x) for x in grp.split(",")] for grp in re.findall(r"\{([0-9, ]+)\}", text)]


src = src_checker.decode()
m_d7 = re.search(r"d7 = \{(.*?)\};", src, re.S)
m_d5 = re.search(r"if \(d == 5\) \{\s*n = 17;\s*return \{(.*?)\};", src, re.S)
src9, src11 = src.split("if (d == 9) {", 1)[-1].split("if (d == 11) {", 1)
m_rest, m_rest11 = (re.search(r"rest = \{(.*?)\};", part, re.S) for part in (src9, src11))
need(bool(m_d7 and m_d5 and m_rest and m_rest11), "could not parse the supports of certcheck.cpp")
SUP = {5: parse_rows(m_d5.group(1)), 7: parse_rows(m_d7.group(1))}
SUP[9] = SUP[7][:12] + parse_rows(m_rest.group(1))
SUP[11] = SUP[7][:12] + parse_rows(m_rest11.group(1))
NQ = {5: 17, 7: 31, 9: 49, 11: 71}
for d, rows in SUP.items():
    n = NQ[d]
    need(max(max(r) for r in rows) == n - 1, f"D{d}: qubit range")
    need(len(rows) == (n - 1) // 2, f"D{d}: number of checks")
    need(all(len(r) in (4, 8) for r in rows), f"D{d}: weights")
    for a, b in itertools.combinations(rows, 2):
        need(len(set(a) & set(b)) % 2 == 0, f"D{d}: odd overlap")
    blocks_d = [i for i, r in enumerate(rows) if len(r) == 8]
    put(f"code.{d}.n", n)
    put(f"code.{d}.r", len(rows))
    put(f"code.{d}.B", len(blocks_d))
    put(f"code.{d}.W", len(rows) - len(blocks_d))
    put(f"code.{d}.blockrows", ", ".join(str(i) for i in blocks_d))
    need(n == (d * d + 2 * d - 1) // 2, f"D{d}: n != (d^2+2d-1)/2")
    need(len(blocks_d) == (d - 1) * (d - 3) // 8, f"D{d}: number of octagons")
    body = []
    for i, r in enumerate(rows):
        sup = r"\,".join(str(q) for q in r) if False else " ".join(str(q) for q in r)
        mark = r"$^{\ast}$" if len(r) == 8 else ""
        body.append(f"{i}{mark} & {sup}")
    # four (row, support) pairs per line of the paper, filled column by column
    PAIRS = 4
    nlines = -(-len(body) // PAIRS)
    lines = []
    for k in range(nlines):
        cells = [body[k + j * nlines] if k + j * nlines < len(body) else " & " for j in range(PAIRS)]
        lines.append(" & ".join(cells) + " \\\\")
    put(f"code.{d}.table", "%\n" + "\n".join(lines) + "\n")
put("block.9.datasets", sum(comb(NQ[9], s) for s in range(6)))
put("block.9.subsets", sum(2 ** (14 if len(r) == 8 else 7) for r in SUP[9]))
put("block.5.subsets", sum(2 ** (14 if len(r) == 8 else 7) for r in SUP[5]))
# D3 is not in the checker (it has no weight-8 check); the numbers are those of the machine check
chk = load("proof/results/checks_summary.json")
need(chk["all_pass"] is True, "machine checks do not all pass")
details = {c["label"]: str(c["detail"]) for c in chk["checks"]["code_properties"]["checks"]}
need(details["D3 sizes"] == "n=7 r=3 #w8=0", "D3 sizes")
for d in (5, 7, 9):
    need(details[f"D{d} sizes"] == f"n={NQ[d]} r={len(SUP[d])} #w8={values[f'code.{d}.B']}", f"D{d} sizes vs machine check")
    need(details[f"D{d} exact distance"] == f"distance={d}", f"D{d} distance")
put("code.3.n", 7)
put("code.3.r", 3)
put("code.3.B", 0)

# --------------------------------------------------------------------------- resources
section("res.*  arithmetic on the gadget definition")
for d in (5, 7, 9):
    B = sum(1 for r in SUP[d] if len(r) == 8)
    W = len(SUP[d]) - B
    put(f"res.{d}.anc.sector", 3 * B + 2 * W)          # ancillas + flags for the checks of one type
    put(f"res.{d}.anc.both", 2 * (3 * B + 2 * W))
    put(f"res.{d}.cnot.sector", 12 * B + 6 * W)
    put(f"res.{d}.cnot.both", 2 * (12 * B + 6 * W))
    put(f"res.{d}.total", NQ[d] + 2 * (3 * B + 2 * W))
    # Resource comparison (Table tab:resources).  Model: all checks of one type measured in
    # parallel, every ancilla and flag private to its check, no reuse within a round.
    put(f"res.{d}.data", NQ[d])
    put(f"res.{d}.oct", B)
    # three flags per octagon (the flag count of Chamberland-Beverland Fig. 7b and of
    # Liou-Lai), each coupled by two CNOTs; weight-4 checks unchanged
    put(f"res.{d}.anc3.sector", 4 * B + 2 * W)
    put(f"res.{d}.cnot3.sector", 14 * B + 6 * W)
    # triangular 6.6.6 code of the same distance, one ancilla and one flag (two CNOTs) per
    # face: n = (3d^2+1)/4, (n-1)/2 faces, 3(d-1)/2 of them of weight 4 on the boundary
    n6 = (3 * d * d + 1) // 4
    f6 = (n6 - 1) // 2
    w4_6 = 3 * (d - 1) // 2
    w6_6 = f6 - w4_6
    # degree count: 3 corners of degree 1, 3(d-1)-3 other boundary qubits of degree 2,
    # the rest of degree 3; the face weights must add up to the same number
    need(4 * w4_6 + 6 * w6_6 == 3 + 2 * (3 * (d - 1) - 3) + 3 * (n6 - 3 * (d - 1)), "6.6.6 face count")
    put(f"res.{d}.data666", n6)
    put(f"res.{d}.anc666.sector", 2 * f6)
    put(f"res.{d}.cnot666.sector", 4 * w4_6 + 6 * w6_6 + 2 * f6)
need(values["res.9.data666"] == "61" and values["res.5.data666"] == "19", "6.6.6 qubit numbers")

# --------------------------------------------------------------------------- certified lists
section("lists.*  recomputed from certify/results/d{5,7,9}_valid.txt.gz")


def read_list(d: int) -> list[str]:
    raw = gzip.open(ROOT / f"certify/results/d{d}_valid.txt.gz", "rb").read()
    need(hashlib.sha256(raw).hexdigest() == cert["distances"][str(d)]["valid_list_sha256"],
         f"d={d} valid list does not have the certified SHA-256")
    lines = [l for l in raw.decode().split("\n") if l]
    need(lines == sorted(set(lines)), f"d={d} list not sorted/distinct")
    need(len(lines) == cert["counts"][str(d)], f"d={d} list length")
    return lines


def canon(p: str) -> str:
    first = next(ch for ch in p if ch != "D")
    return p if first == "1" else p.translate(str.maketrans("12", "21"))


def reverse(line: str) -> str:
    p, pi = line.split()
    return canon(p[::-1]) + " " + pi[::-1]


def gap_pairs(p: str) -> dict[str, list[int]]:
    g, res = 0, {"1": [], "2": []}
    for ch in p:
        if ch == "D":
            g += 1
        else:
            res[ch].append(g)
    return res


def window_property(p: str) -> bool:
    g = gap_pairs(p)
    return min(g["1"][0], g["2"][0]) <= 1 and max(g["1"][1], g["2"][1]) >= 7


# all labelled placements, the admissible ones and the canonical ones
labelled = []
for pos in itertools.combinations(range(12), 4):
    for a in itertools.combinations(pos, 2):
        b = [q for q in pos if q not in a]
        s = ["D"] * 12
        s[a[0]] = s[a[1]] = "1"
        s[b[0]] = s[b[1]] = "2"
        labelled.append("".join(s))
admissible = [s for s in labelled if all("D" in s[s.index(c) + 1:s.rindex(c)] for c in "12")]
canonical = sorted(s for s in admissible if canon(s) == s)
put("lists.placements.labelled", len(labelled))
put("lists.placements.admissible", len(admissible))
put("lists.placements.canonical", len(canonical))
need((len(labelled), len(admissible), len(canonical)) == (2970, 1908, 954), "placement census")
put("lists.placements.window", sum(window_property(p) for p in canonical))

V = {d: read_list(d) for d in (5, 7, 9)}
Vset = {d: set(V[d]) for d in V}
need(Vset[9] <= Vset[7] <= Vset[5], "certified lists are not nested")
put("lists.gap97", len(Vset[7] - Vset[9]))
put("lists.gap75", len(Vset[5] - Vset[7]))
need(len(Vset[7] - Vset[9]) == gap["n"], "gap size")
for d in (5, 7, 9):
    pls = {l.split()[0] for l in V[d]}
    pis = {l.split()[1] for l in V[d]}
    need(all(p in set(canonical) for p in pls), "non-canonical placement in a list")
    need(all(reverse(l) in Vset[d] and reverse(l) != l for l in V[d]), f"d={d}: reversal closure")
    need(all(window_property(p) for p in pls), f"d={d}: flag-window property fails")
    put(f"lists.{d}.placements", len(pls))
    put(f"lists.{d}.orders", len(pis))
    put(f"lists.{d}.pairs", len(V[d]) // 2)
    put(f"lists.{d}.cofactor", len(V[d]) // 256)
    need(len(V[d]) % 256 == 0, "count not divisible by 256")
need({l.split()[0] for l in V[7]} == {l.split()[0] for l in V[9]}, "d=7 and d=9 use different placements")

EXAMPLE = ("12DDD1DDDD2D", "06723145")
need(" ".join(EXAMPLE) in Vset[9], "example schedule is not in the certified d = 9 list")
put("lists.example.placement", r"\texttt{" + EXAMPLE[0] + "}")
put("lists.example.pi", "(" + ",".join(EXAMPLE[1]) + ")")
put("lists.example.id", canonical.index(EXAMPLE[0]))
GAPEX = ("1D2DDD1DDD2D", "20673415")
need(" ".join(GAPEX) in Vset[7] and " ".join(GAPEX) not in Vset[9], "gap example")
put("lists.gapexample.placement", r"\texttt{" + GAPEX[0] + "}")
put("lists.gapexample.pi", "(" + ",".join(GAPEX[1]) + ")")

# placement classes of V9: placements with identical sets of valid orders
orders_of: dict[str, frozenset] = {}
tmp: dict[str, set] = {}
for l in V[9]:
    p, pi = l.split()
    tmp.setdefault(p, set()).add(pi)
classes: dict[frozenset, list[str]] = {}
for p, s in tmp.items():
    classes.setdefault(frozenset(s), []).append(p)
put("lists.9.classes", len(classes))
by_orders = Counter(len(k) for k in classes)
for n_orders, n_classes in sorted(by_orders.items()):
    put(f"lists.9.classes.orders{n_orders}", n_classes)
by_size = Counter(len(v) for v in classes.values())
for size, n_classes in sorted(by_size.items()):
    put(f"lists.9.classes.size{size}", n_classes)

# --------------------------------------------------------------------------- distance 11
section("cert.11.*  certify/results/d11 (computer-certified; same checker source)")
m11 = load("certify/results/d11/merged.json")
need(m11["v11_equals_v9_certified"] is True and all(m11["equality_preconditions"].values()), "d = 11 not certified")
need(m11["run_info"]["certcheck_source_sha256"] == m11["stream"]["certcheck_source_sha256"]
     == tools["certcheck"]["source_sha256"], "d = 11 used another checker source")
need(m11["run_info"]["list_sha256"] == m11["stream"]["valid_list_sha256_hashlib"]
     == cert["distances"]["9"]["valid_list_sha256"], "d = 11 list is not V9")
for meth in ("block", "mitm"):
    m = m11["methods"][meth]
    need(m["complete"] and m["n_valid"] == cert["counts"]["9"] and m["n_bad"] == 0 and not m["problems"], f"d = 11 {meth}")
    put(f"cert.11.{meth}.nshards", m["nshards"])
    put(f"cert.11.{meth}.corehours", int(round(m["core_hours"], -1)) if meth == "mitm" else fixed(m["core_hours"], 0))
need(m11["methods"]["block"]["verdicts_sha256"] == m11["methods"]["mitm"]["verdicts_sha256"], "d = 11 methods disagree")
w11 = m11["stream"]["witness_size_histogram"]
need(sorted(w11, key=int) == ["8", "9", "10"] and sum(w11.values()) == m11["stream"]["witnesses_verified"]
     == cert["distances"]["9"]["space"] - cert["counts"]["9"], "d = 11 witnesses")
put("cert.11.invalid", m11["stream"]["witnesses_verified"])
for k_, v_ in w11.items():
    put(f"cert.11.wsize.{k_}", v_)
for name, want in (("block_w10", ("BAD", 10)), ("mitm_w10", ("BAD", 10)), ("block_w9", ("VALID", 0))):
    rows = [ln.split() for ln in (ROOT / f"certify/results/d11/negctl/{name}.txt").read_text().splitlines()]
    need(len(rows) == gap["n"] and all((r[2], len(r) - 3) == want for r in rows)
         and {" ".join(r[:2]) for r in rows} == set(V[7]) - set(V[9]), f"d = 11 negative control {name}")

# --------------------------------------------------------------------------- orbits of V9
section("orbit.*  label symmetries of the d = 9 list, recomputed here")
ana = load("figures/analysis_summary.json")
GENS = [tuple(g) for g in ana["symmetry"]["9"]["generators"]]


def act(lam, line: str) -> str:
    p, pi = line.split()
    return p + " " + "".join(str(lam[int(c)]) for c in pi)


for lam in GENS:
    need(all(act(lam, l) in Vset[9] for l in V[9]), f"label permutation {lam} does not preserve the d = 9 list")
# group generated by GENS
group = {tuple(range(8))}
frontier = list(group)
while frontier:
    g = frontier.pop()
    for lam in GENS:
        h = tuple(lam[g[i]] for i in range(8))
        if h not in group:
            group.add(h)
            frontier.append(h)
put("orbit.9.grouporder", len(group))
need(len(group) == ana["symmetry"]["9"]["validity_stabilizer_order"] == 32, "order of the d = 9 label group")
put("orbit.9.generators", "; ".join("(" + ",".join(str(x) for x in g) + ")" for g in GENS))
seen: set[str] = set()
reps: list[str] = []
sizes = Counter()
for l in V[9]:
    if l in seen:
        continue
    orb = {l}
    stack = [l]
    while stack:
        x = stack.pop()
        for y in [reverse(x)] + [act(lam, x) for lam in GENS]:
            if y not in orb:
                orb.add(y)
                stack.append(y)
    seen |= orb
    reps.append(min(orb))
    sizes[len(orb)] += 1
need(len(seen) == len(V[9]), "orbits do not cover the list")
put("orbit.9.n", len(reps))
for size, count in sorted(sizes.items()):
    put(f"orbit.9.size{size}", count)
need(dict(sizes) == {64: 224, 32: 8}, "orbit sizes of the d = 9 list")
COLS = 6
cells = [r"\texttt{" + r.replace(" ", r"\,") + "}" for r in reps]
nrows = -(-len(cells) // COLS)
table_lines = []
for i in range(nrows):
    row = [cells[i + j * nrows] if i + j * nrows < len(cells) else "" for j in range(COLS)]
    table_lines.append(" & ".join(row) + r" \\")
put("orbit.9.table", "%\n" + "\n".join(table_lines) + "\n")
need(COLS == 6, "the table of appendix F is typeset with six columns")
need(reps[0] == " ".join(EXAMPLE), "the first orbit representative is not the example schedule")

# --------------------------------------------------------------------------- exact weights on V5 minus V7
need(cert["distances"]["7"]["difference_min_weight"]["n"] == len(Vset[5] - Vset[7]),
     "difference stage size differs from |V5 - V7| recomputed from the lists")
_diffblob = "".join(l + "\n" for l in sorted(Vset[5] - Vset[7])).encode()
need(hashlib.sha256(_diffblob).hexdigest() == cert["distances"]["7"]["difference_min_weight"]["list_sha256"],
     "difference stage list hash differs from V5 - V7 recomputed from the lists")

# --------------------------------------------------------------------------- Stim
section("stim.*  twoflag_stim/results/*.json (corroboration; no claim rests on it)")


def stim(rel: str):
    r = load("twoflag_stim/results/" + rel)
    for exp, rec in r["per_experiment"].items():
        need(rec["n_mismatch"] == 0 and rec["n_match"] == r["n"], f"{rel}: mismatch in {exp}")
    return r


s77 = stim("d7valid_at7__A+AX+B2+B3.json")
s79 = stim("d7valid_at9__A+AX+B2.json")
s79b = stim("d7valid_at9__B3.json")
need(s77["experiments"] == ["A", "AX", "B2", "B3"] and s79["experiments"] == ["A", "AX", "B2"]
     and s79b["experiments"] == ["B3"], "Stim experiment lists changed")
need(s77["n"] == s79["n"] == s79b["n"] == cert["counts"]["7"], "Stim runs do not cover all of V7")
need(s77["expected_hist"] == {"7": cert["counts"]["7"]}, "Stim d=7 expected histogram")
need(s79["expected_hist"] == {"8": gap["n"], "9": cert["counts"]["9"]} == s79b["expected_hist"], "Stim d=9 expected")
for exp in ("A", "AX", "B2"):
    need(s79["per_experiment"][exp]["hist"] == s79["expected_hist"], f"Stim d=9 {exp}")
need(s79b["per_experiment"]["B3"]["hist"] == s79["expected_hist"], "Stim d=9 B3")
put("stim.v7.n", s77["n"])
put("stim.v7at7.wall", int(round(s77["wall_seconds"])))
put("stim.v7at9.wall", int(round(s79["wall_seconds"])))
put("stim.v7at9.wallB", int(round(s79b["wall_seconds"])))
put("stim.workers", int(round(s79["cpu_seconds"] / s79["wall_seconds"])))
put("stim.v7at9.cpuhours", fixed((s79["cpu_seconds"] + s79b["cpu_seconds"]) / 3600.0, 1))
for name, r in (("v7at7", s77), ("v7at9", s79), ("v7at9", s79b)):
    for exp, t in r["cpu_seconds_per_schedule"].items():
        put(f"stim.{name}.cpu.{exp}", f"{t:.3f}" if t < 0.1 else f"{t:.2f}")
s5v = stim("d5valid_at5__A+AX+B2+B2X.json")
s5r = stim("d5rand_at5__A+AX+B2+B2X.json")
need(s5v["experiments"] == s5r["experiments"] == ["A", "AX", "B2", "B2X"], "Stim d=5 experiments")
put("stim.v5.n", s5v["n"])
put("stim.v5.placements", s5v["placements"])
put("stim.v5.perplacement", s5v["n"] // s5v["placements"])
put("stim.r5.n", s5r["n"])
for k, v in sorted(s5r["expected_hist"].items()):
    put(f"stim.r5.hist.{k}", v)
s7r = stim("d7rand_at7__A+AX+B2X+Both.json")
need(s7r["experiments"] == ["A", "AX", "B2X", "Both"], "Stim d=7 random experiments")
put("stim.r7.n", s7r["n"])
for k, v in sorted(s7r["expected_hist"].items()):
    put(f"stim.r7.hist.{k}", v)
b5v = stim("d5valid_at5__Both+Adep__dep.json")
b5r = stim("d5rand_at5__Both+Adep__dep.json")
b7v = stim("d7valid_at7__Both__dep.json")
b9 = stim("d7valid_at9__Both__dep.json")
put("stim.both.v5.n", b5v["n"])
put("stim.both.r5.n", b5r["n"])
put("stim.both.v7.n", b7v["n"])
put("stim.both.r7.n", s7r["n"])
put("stim.both.v9.n", b9["n"])
put("stim.both.v9.nine", b9["expected_hist"]["9"])
put("stim.both.v9.eight", b9["expected_hist"]["8"])
put("stim.both.v9.cpumin", fixed(b9["cpu_seconds_per_schedule"]["Both"] / 60.0, 0))
put("stim.both.v7.cpu", fixed(b7v["cpu_seconds_per_schedule"]["Both"], 2))
put("stim.z2.n5", s5v["n"] + s5r["n"])   # Z-sector two-round runs (B2X) exist only on these
sv = load("twoflag_stim/results/solver_validation.json")
for exp in ("A", "AX", "B2"):
    need(sv["d5"][exp]["n_mismatch"] == 0, "solver validation d5")
put("stim.solver.d5.n", sv["d5"]["A"]["n"])
put("stim.solver.d5.models", 3 * sv["d5"]["A"]["n"])
put("stim.solver.milp.d5", sv["d5"]["Both_vs_milp_per_observable"]["n_circuits"])
put("stim.solver.milp.d5values", 2 * sv["d5"]["Both_vs_milp_per_observable"]["n_circuits"])
need(sv["d5"]["Both_vs_milp_per_observable"]["n_mismatch"] == 0, "MILP d5")
need(sv["d7"]["A"]["n_mismatch"] == 0 and sv["d7"]["AX"]["n_mismatch"] == 0, "MILP d7")
put("stim.solver.milp.d7", sv["d7"]["A"]["n"])
put("stim.solver.milp.d7values", sv["d7"]["A"]["n"] + sv["d7"]["AX"]["n"])
readme = (ROOT / "twoflag_stim/README.md").read_text()
need("Stim 1.16.0" in readme, "Stim version in twoflag_stim/README.md")
put("stim.version", "1.16.0")
need("340 small random hypergraph DEMs" in readme, "brute-force comparison count in twoflag_stim/README.md")
put("stim.solver.brute", 340)

# --------------------------------------------------------------------------- analysis
section("ana.*  figures/analysis_summary.json and figures/report/report_numbers.json (computer-assisted analysis)")
sf = ana["pato_single_flag_no_go"]
put("ana.sf.n", sf["5"]["n_schedules"])
need(sf["5"]["n_schedules"] == 36 * 40320 and sf["5"]["exact"] is True, "single-flag d=5")
for d in ("5", "7", "9"):
    need(sf[d]["no_go_holds"] is True and sf[d]["max_min_weight"] == int(d) - 1, f"single-flag no-go d={d}")
    put(f"ana.sf.{d}.max", sf[d]["max_min_weight"])
for k, v in sorted(sf["5"]["min_weight_hist"].items()):
    put(f"ana.sf.5.hist.{k}", v)
st = ana["structure"]
types = Counter((b["d"], b["type"]) for b in st["block_types"])
for (d, t), c in sorted(types.items()):
    put(f"ana.types.{d}.{t}", c)
bh = st["danger_histograms"]["5"][0]
ih = st["danger_histograms"]["7"][0]
need(st["block_types"][1]["type"] == "interior" and st["block_types"][0]["type"] == "boundary", "block type order")
for k in sorted(bh):
    put(f"ana.danger.boundary.{k}", bh[k])
for k in sorted(ih):
    put(f"ana.danger.interior.{int(k) - 2}", ih[k])
need(all(st["local_rule_exact"][d] for d in ("5", "7", "9")), "local rule")
put("ana.pass.interior", st["block_pass_counts"]["7"][0])
put("ana.pass.boundary", st["block_pass_counts"]["5"][0])
need(st["block_pass_counts"]["9"] == [st["block_pass_counts"]["7"][0]] * 3 + [cert["counts"]["5"]] * 3, "block pass counts d=9")
put("ana.aut.boundary", st["aut_boundary"]["order"])
put("ana.aut.interior", st["aut_interior"]["order"])
sym = ana["symmetry"]
for d in ("5", "7", "9"):
    put(f"ana.sym.{d}.order", sym[d]["validity_stabilizer_order"])
    put(f"ana.sym.{d}.orbits", sym[d]["orbits_under_L_and_reversal"]["n_orbits"])
    put(f"ana.sym.{d}.labelorbits", r"\,|\,".join(r"\{" + ",".join(str(x) for x in o) + r"\}" for o in sym[d]["label_orbits"]))
    put(f"ana.sym.{d}.closed", sym[d]["toll_classes"]["n_classes"])
    put(f"ana.sym.{d}.rawtables", sym[d]["toll_classes"]["n_raw_tables"])
    put(f"ana.sym.{d}.mult", ", ".join(str(k) for k in sorted(int(x) for x in sym[d]["toll_classes"]["multiplicity_hist"])))
    put(f"ana.sym.{d}.gcd", sym[d]["toll_classes"]["gcd_multiplicity"])
need(sym["5"]["orbits_under_L_and_reversal"]["orbit_size_hist"] == {"1440": 552}, "d=5 orbits")
need(sym["7"]["orbits_under_L_and_reversal"]["orbit_size_hist"] == {"16": 1104}, "d=7 orbits")
need(sym["9"]["orbits_under_L_and_reversal"]["orbit_size_hist"] == {"32": 8, "64": 224}, "d=9 orbits")
need(sym["9"]["orbits_under_L_and_reversal"]["n_orbits"] == len(reps), "d=9 orbit count vs recomputation")
mh = ana["min_weight_histograms"]
need(mh["notes"]["9"] == "uniform sample of 100,000", "d=9 sample note")
put("ana.sample9.n", sum(mh["hists"]["9"].values()))
for k, v in sorted(mh["hists"]["9"].items()):
    put(f"ana.sample9.{k}", v)
put("ana.sample9.percent8", fixed(100.0 * mh["hists"]["9"]["8"] / sum(mh["hists"]["9"].values()), 2))
for k, v in sorted(mh["hists"]["5"].items()):
    need(v == (cert["distances"]["5"]["supplementary_minimum_witnesses"]["min_weight_histogram_invalid"].get(k)
               or cert["counts"]["5"]), "d=5 histogram: analysis vs certificate")
ex = ana["example_witness_d9"]
need("".join(str(x) for x in ex["schedule"]["pi"]) == GAPEX[1] and ex["schedule"]["placement"] == GAPEX[0], "gap example")
put("ana.gapexample.kappa", ex["kappa"])
put("ana.gapexample.data", len(ex["data_errors"]))
put("ana.gapexample.weight", ex["weight"])
put("ana.gapexample.block", ex["block"])
rn = load("figures/report/report_numbers.json")
for d in ("5", "7", "9"):
    need(rn[d]["valid"] == cert["counts"][d], "report_numbers valid")
    need(rn[d]["reversal_pairs"] == cert["counts"][d] // 2, "report_numbers pairs")
    need(fmt_int(rn[d]["distinct_pi"]) == values[f"lists.{d}.orders"], "report_numbers orders")
    need(fmt_int(rn[d]["valid_placements"]) == values[f"lists.{d}.placements"], "report_numbers placements")
    put(f"ana.legacy.{d}.valid", rn[d]["valid_legacy714"])
    put(f"ana.legacy.{d}.extra", rn[d]["valid_extra240"])
    put(f"ana.legacy.{d}.placements", rn[d]["valid_placements_legacy714"])
    need(rn[d]["distinct_pi_legacy714"] == rn[d]["distinct_pi"], "new data orders outside the 714 placements")

# --------------------------------------------------------------------------- machine checks
section("chk.*  proof/results/checks_summary.json (machine checks of the proofs)")
C = chk["checks"]


def detail(script: str, starts: str) -> str:
    for c in C[script]["checks"]:
        if c["label"].startswith(starts):
            need(c["pass"] is True, f"{script}: {starts}")
            return str(c["detail"])
    raise SystemExit(f"make_values: no check '{starts}' in {script}")


put("chk.scripts", chk["n_scripts"])
put("chk.subchecks", chk["n_subchecks"])
put("chk.wall", fixed(chk["wall_s"], 0))
need(chk["n_pass"] == chk["n_scripts"], "machine checks")
need(detail("orbit_expansion", "547 distinct base tables") == "547, 471", "base tables")
need(detail("orbit_expansion", "470 orbits") == "470, 409", "orbits")
need(detail("orbit_expansion", "distinct schedule tables") == "16944480, 14908320", "distinct tables")
need(detail("orbit_expansion", "588 distinct base tables") == "588, 508", "symmetrised tables")
put("chk.tables.base", 547)
put("chk.tables.orbits", 470)
put("chk.tables.all", 16944480)
put("chk.tables.sym", 508)
for d, n in ((5, 524520), (7, 12336), (9, 10048)):
    need(str(n) in detail("orbit_expansion", f"D{d}: {n:,} distinct tables"), f"distinct valid tables d={d}")
    need(sym[str(d)]["toll_classes"]["n_raw_tables"] == n, "distinct valid tables: analysis vs check")
    need(load(f"twoflag/results/d{d}_summary.json")["all954"]["distinct_valid_tables"] == n, "distinct valid tables: sweep")
    put(f"chk.tables.valid.{d}", n)
need(detail("multiround_stim", "noiseless detectors") ==
     "714 circuits (D3, D5; R = 1, 2), 282 nondeterministic, 0 disagreements", "crossing check")
need(detail("multiround_stim", "T6(a)") == "160 circuits, 0 failures", "T6(a)")
need(detail("multiround_stim", "T6(b)") == "80 circuits, 0 failures", "T6(b)")
need(C["multiround_stim"]["info"]["equality d_circ = w* for whole-gadget orders and valid CNOT-level interleavings"] == "80 of 80", "equality")
put("chk.cross.circuits", 714)
put("chk.cross.nondet", 282)
put("chk.mr.lower", 160)
put("chk.mr.sub", 80)
put("chk.mr.nonsub", 80)
need(detail("stim_columns", "D5:").startswith("45 schedules, 180 circuits, 0 mismatches"), "stim_columns D5")
need(detail("stim_columns", "D7:").startswith("6 schedules, 24 circuits, 0 mismatches"), "stim_columns D7")
need(len(json.loads(detail("stim_columns", "D3:"))) == 10, "stim_columns D3")
put("chk.cols.d3", 10)
put("chk.cols.d5", 45)
put("chk.cols.d5c", 180)
put("chk.cols.d7", 6)
put("chk.cols.d7c", 24)
need(detail("reduction", "D5: reduction theorem == brute force over the Stim DEM").startswith("500 schedules, 0 mismatches"), "reduction D5")
need(detail("reduction", "D7: reduction theorem == brute force over the Stim DEM").startswith("85 schedules, 0 mismatches"), "reduction D7")
put("chk.red.d5", 500)
put("chk.red.d7", 85)
put("chk.red.d9", C["reduction_d9"]["n_checks"])
need(C["reduction_d9"]["n_checks"] == 5 and C["reduction_d9"]["pass"], "reduction_d9")
nogo = C["single_flag_nogo"]["info"]["D5 exact w* histogram over 46 x 8! single/zero-flag schedules"]
for k, v in sorted(nogo.items()):
    put(f"chk.nogo.5.hist.{k}", v)
need(sum(nogo.values()) == 46 * 40320, "single-flag histogram total")
for d, b in ((5, 4), (7, 6), (9, 8)):
    need(detail("single_flag_nogo", f"D{d}:") == f"46 gadgets x 40320 orders, {(d - 3) * (d - 1) // 8} octagons, max single-octagon bound {b}", f"no-go D{d}")
need(detail("cb_contrast", "no two-flag gadget") ==
     "2970 labelled strings: 2358 fail with one fault, 612 with two, 0 satisfy CB Def. 6", "CB contrast")
put("chk.cb.one", 2358)
put("chk.cb.two", 612)
need(ana["cb_def6"][0]["n_gadgets"] == 2970 and ana["cb_def6"][0]["n_t_flag"] == 0, "CB contrast (analysis)")
cf = C["coarse_flags"]["info"]
put("chk.coarse.d5", cf["D5_with_coarse_collision"])
put("chk.coarse.d5n", cf["D5_sampled_valid"])
put("chk.coarse.d7", cf["D7_with_coarse_collision"])
put("chk.coarse.d7n", cf["D7_sampled_valid"])
sb = C["single_block"]["info"]
need(detail("single_block", "D7: schedules passing") == "17664 pass, 17664 valid, 0 pass but invalid", "single block D7")
need(detail("single_block", "D9: schedules passing") == "14592 pass, 14592 valid, 0 pass but invalid", "single block D9")
for k, v in sorted(sb["D7: histogram of the single-block minimum over S (capped at 7)"].items()):
    put(f"chk.sb.7.{k}", v)
for k, v in sorted(sb["D9: histogram of the single-block minimum over S (capped at 9)"].items()):
    put(f"chk.sb.9.{k}", v)
bk = C["boundary_kernel"]["info"]["distribution of max_E tau_S over the 954 placements"]
for k, v in sorted(bk.items()):
    put(f"chk.tau.{k}", v)
need(detail("reversal", "kappa_{omega,P^R} != kappa_{id,P}") == "915 differ, 0 equal to kappa o c", "reversal")
put("chk.rev.differ", 915)
need(detail("lifting", "eta_7(E; D7 row 2)") == "max slack 2, equality on 220 patterns", "lifting")
mb = C["lifting"]["info"]["multi-block D7 -> D9 lifting: violating pattern tuples"]
put("chk.lift.fail26", mb["2+6"])
put("chk.lift.fail46", mb["4+6"])
put("chk.lift.fail246", mb["2+4+6"])
need(mb["2+4"] == 0, "lifting 2+4")
d5l = C["d5_local"]["info"]
tight = d5l["tight patterns per D5-valid schedule, all 794,880 (min, mean, max)"]
put("chk.tight.min", tight[0])
put("chk.tight.mean", fixed(tight[1], 1))
put("chk.tight.max", tight[2])
cover = d5l["exact mean % of shell {eta_5 = v} covered by the bare toll (over all 8! orders)"]
for k, v in sorted(cover.items()):
    put(f"chk.cover.{k}", fixed(v, 1) if v < 100 else "100")
need(detail("placement_census", "240 missing classes") == "{2: 72, 1: 168}", "census")
need(C["counts_crosscheck"]["info"]["D5 histogram of w* over 954 x 8!"] ==
     {**{k: v for k, v in cert["distances"]["5"]["supplementary_minimum_witnesses"]["min_weight_histogram_invalid"].items()},
      "5": cert["counts"]["5"]}, "independent d=5 recount differs from the certified upper bounds")
need(detail("counts_d9", "D9: the 3,072") == "{8: 3072}", "counts_d9")
need(detail("tl_equivalence", "D5:").startswith("160 schedules") and detail("tl_equivalence", "D7:").startswith("42 schedules"), "tl_equivalence")

# --------------------------------------------------------------------------- sweep
section("sweep.*  twoflag/results/d{5,7,9}_summary.json (untrusted generator; timings on 18 threads)")
for d in (5, 7, 9):
    s = load(f"twoflag/results/d{d}_summary.json")["all954"]
    need(s["n_valid"] == cert["counts"][str(d)], "sweep count")
    need(s["distinct_base_tables"] == 547 and s["orbits"] == 470, "sweep tables")
    put(f"sweep.{d}.t", fixed(s["time_total_s"], 1))
    put(f"sweep.{d}.ops", fixed(s["dp_ops"] / 1e6, 1) if s["dp_ops"] < 1e8 else int(round(s["dp_ops"] / 1e6)))
    put(f"sweep.{d}.threads", s["threads"])
_sweep_t = [load(f"twoflag/results/d{d}_summary.json")["all954"]["time_total_s"] for d in (5, 7, 9)]
_s11 = [r for r in load("certify/results/d11/stream.json")["generator"]["reports"] if r.get("mode") == "sweep"][0]
need(_s11["n_valid"] == 14592 and _s11["threads"] == 16, "d = 11 generator run")
put("sweep.11.minutes", int(round((_s11["time_single_block_s"] + _s11["time_dfs_s"]) / 60)))
put("sweep.11.threads", _s11["threads"])
put("sweep.tmin", fixed(min(_sweep_t), 1))
put("sweep.tmax", fixed(max(_sweep_t), 1))

# --------------------------------------------------------------------------- cost of the search
section("search.*  cost of the fast search (search_numbers.json; times: search_timing.json, one machine, one thread)")
_search = json.loads((Path(__file__).with_name("search_numbers.json")).read_text())
_s9 = load("twoflag/results/d9_summary.json")["all954"]
need(_search["valid_schedules"] == cert["counts"]["9"] and _search["distinct_tables"] == _s9["distinct_valid_tables"], "search numbers")


def power_of_ten(x: float, digits: int = 0) -> str:
    exponent = int(math.floor(math.log10(x)))
    return rf"{x / 10**exponent:.{digits}f}\times10^{{{exponent}}}"


_c9 = cert["distances"]["9"]
# speed factors compare times of the same machine, one thread each
_time = json.loads((Path(__file__).with_name("search_timing.json")).read_text())
need(_time["distance"] == 9 and _time["threads"] == 1 and _time["cpu"] == "Apple M5 Pro", "search timing")
_all_s = _time["sweep_d9_s"]
put("search.keys.min", _search["keys_min"])
put("search.keys.max", _search["keys_max"])
put("search.direct", power_of_ten(sum(math.comb(_c9["exhaustive"]["max_distinct_nonzero_columns"], k) for k in range(1, 9))))
put("search.tuples", power_of_ten(256**6, 1))
put("search.updates", int(round(_s9["dp_ops"] / _s9["distinct_valid_tables"], -3)))
for d in (5, 7, 9):
    put(f"search.{d}.t", int(round(_time[f"sweep_d{d}_s"])))
need(0.7 < 1e6 * _all_s / _s9["distinct_capped_tables"] < 1.3, "about one microsecond for each table")
_plain_days = _time["mitm_per_valid_schedule_s"] * _s9["n_schedules"] / 86400
need(80 < _plain_days < 100, "about three months for the meet-in-the-middle search")
put("search.plain.s", fixed(_time["mitm_per_valid_schedule_s"], 1))
put("search.block.ms", fixed(_time["block_per_valid_schedule_ms"], 1))

# --------------------------------------------------------------------------- critical patterns
section("crit.*, pat.*  critical patterns (checks_summary.json, data/fig16_critical.numbers.json, pattern_timing.json)")
_crit = json.loads((ROOT / "paper/figures/data/fig16_critical.numbers.json").read_text())
_first = [v["critical_from_d"] for v in _crit["patterns"].values()]
_pattern_checks = {c["label"]: c for c in chk["checks"]["critical_patterns"]["checks"]}
for d in (5, 7, 9):
    n = sum(f is not None and f <= d for f in _first)
    need(_pattern_checks[f"D{d}: critical patterns up to complement"]["detail"] == str(n), f"critical patterns d={d}")
    put(f"crit.{d}", n)
need(len(_first) == 35, "35 divisions into two sets of four")
put("crit.other", _first.count(None))
put("crit.ex.below", _crit["other_patterns_below_four"][0])
_pt = json.loads((Path(__file__).with_name("pattern_timing.json")).read_text())
need(_pt["threads"] == 1 and _pt["cpu"] == _time["cpu"], "pattern timing: same machine, one thread")
for d in (5, 7, 9):
    row = _pt["distances"][str(d)]
    need(row["valid"] == cert["counts"][str(d)] and row["evaluation_s"] < 0.01, "pattern timing")
    need(_pattern_checks[f"D{d}: schedules that pass the critical patterns == valid schedules"]["detail"]
         == f"{row['valid']} pass, {row['data_order_words']} words of data orders", "words of data orders")
    put(f"pat.{d}.t", fixed(row["schedules_s"], 1))
    put(f"pat.{d}.compiled", round(1000 * row["compiled_list_s"]))
put("pat.9.words", _pt["distances"]["9"]["data_order_words"])
put("pat.9.comparisons", power_of_ten(_pt["distances"]["9"]["comparisons"], 1))

need(abs(_pt["distances"]["9"]["compiled_list_s"] - _pt["distances"]["11"]["compiled_list_s"]) < 0.001, "the time does not grow with d")
_subsets = chk["checks"]["ancilla_subsets"]
need(_subsets["checks"][0]["detail"] == "21 subsets", "subsets of the ancilla faults")
need(_subsets["info"]["schedules_boundary_octagon"] == cert["counts"]["5"], "schedules of a boundary octagon")
put("crit.subsets", 21)
put("crit.interior.schedules", fmt_int(_subsets["info"]["schedules_interior_octagon"]))

# --------------------------------------------------------------------------- formal verification
section("lean.*  experiments/formal_spec (Spec.lean, recorded_run.txt)")
_lean = (ROOT / "experiments/formal_spec/recorded_run.txt").read_text()
_modules, _theorems = re.search(r"^ok     (\d+) modules compiled; (\d+) theorems; axioms: propext, Classical.choice, Quot.sound$", _lean, re.M).groups()
_faults = re.search(r"^ok     all ([\d,]+) single faults of a circuit with two rounds spread as in Stim$", _lean, re.M)[1]
need(_lean.rstrip().endswith("ALL PASSED") and "FAILED" not in _lean, "Lean: recorded run")
for d in (5, 7, 9):
    need(f"the {cert['counts'][str(d)]:,} schedules are the certified list for d = {d}" in _lean, "Lean: number of schedules")
put("lean.spec.lines", len((ROOT / "experiments/formal_spec/Spec.lean").read_text().splitlines()))
put("lean.mutants", {22: "twenty-two"}[_lean.count("ok     wrong definition rejected")])
_sm = (ROOT / "report/proof/09_sufficiency.tex").read_text()
for text in (f"all ${_modules}$ modules", "All $" + _faults.replace(",", "{,}") + "$ single faults", "in twenty-two ways"):
    need(text in _sm, f"report/proof/09_sufficiency.tex: '{text}'")
for name in re.findall(r"^theorem (\w+)", (ROOT / "experiments/formal_spec/Theorems.lean").read_text(), re.M):
    need(name in (ROOT / "experiments/formal_spec/README.md").read_text(), f"experiments/formal_spec/README.md: {name}")

# --------------------------------------------------------------------------- baseline comparison
section("base.*  docs/baseline_comparison.md (record of one measurement; not regenerated by any test)")
basedoc = (ROOT / "docs/baseline_comparison.md").read_text()


def base(key: str, text: str, probe: str) -> None:
    need(probe in basedoc, f"docs/baseline_comparison.md no longer contains '{probe}'")
    put(key, text)


base("base.n5", fmt_int(4500), "4,500 distinct schedules at d = 5")
base("base.n7", fmt_int(2200), "2,200 at d = 7")
put("base.n", 6700)
base("base.small5", "500", "| 500 | 0 | 200 | 0 |")
base("base.small7", "200", "| 500 | 0 | 200 | 0 |")
base("base.big5", fmt_int(4000), "| 4,000 | 0 | 2,000 | 0 |")
base("base.big7", fmt_int(2000), "| 4,000 | 0 | 2,000 | 0 |")
base("base.spark.miss", "10", "| 500 / 490 / 10 (3 for 2) / 0 | 200 / 200 / 0 / 0 |")
base("base.bit.larger5", "42", "| 293 / 251 / 42 (4 for 3) / 0 | 120 / 95 / 25 (6 for 5) / 0 |")
base("base.bit.reported5", "293", "293 / 251 / 42")
base("base.bit.larger7", "25", "120 / 95 / 25")
base("base.bit.reported7", "120", "120 / 95 / 25")
base("base.sf.windows", "7", "only in 7 of the 36 possible ways")
base("base.sf.n", fmt_int(21000), "| 21,000 | 21,000 agree")
base("base.sf.orders", fmt_int(3000), "3,000")
base("base.sf.equal", fmt_int(19313), "19,313 equal; 1,687 differ")
base("base.sf.differ", fmt_int(1687), "19,313 equal; 1,687 differ")
# times in milliseconds per schedule, single thread (section 5 of the note, seconds there)
base("base.t.spark.v5", "0.98", "| 9.8e-4 | 7.6e-5 | 1.14 | 1.6e-2 |")
base("base.t.spark.v7", fmt_int(1140), "| 9.8e-4 | 7.6e-5 | 1.14 | 1.6e-2 |")
base("base.t.spark.r7", "16", "| 9.8e-4 | 7.6e-5 | 1.14 | 1.6e-2 |")
base("base.t.classic.v5", "0.061", "| 6.1e-5 | 4.1e-5 | 2.30e-2 | 1.48e-3 |")
base("base.t.classic.v7", "23", "| 6.1e-5 | 4.1e-5 | 2.30e-2 | 1.48e-3 |")
base("base.t.classic.r7", "1.5", "| 6.1e-5 | 4.1e-5 | 2.30e-2 | 1.48e-3 |")
base("base.t.bit.v5", "0.036", "| 3.6e-5 | 1.3e-5 | 1.33e-2 | 2.2e-4 |")
base("base.t.bit.v7", "13", "| 3.6e-5 | 1.3e-5 | 1.33e-2 | 2.2e-4 |")
base("base.t.bit.r7", "0.22", "| 3.6e-5 | 1.3e-5 | 1.33e-2 | 2.2e-4 |")
base("base.t.plain.v5", "0.014", "| 1.35e-5 | 3.3e-5 | 1.45e-3 | 4.5e-3 |")
base("base.t.plain.v7", "1.5", "| 1.35e-5 | 3.3e-5 | 1.45e-3 | 4.5e-3 |")
base("base.t.plain.r7", "4.5", "| 1.35e-5 | 3.3e-5 | 1.45e-3 | 4.5e-3 |")
base("base.t.block.v5", "0.020", "| 2.0e-5 | 2.0e-5 | 7.0e-5 | 7.3e-5 |")
base("base.t.block.v7", "0.070", "| 2.0e-5 | 2.0e-5 | 7.0e-5 | 7.3e-5 |")
base("base.t.block.r7", "0.073", "| 2.0e-5 | 2.0e-5 | 7.0e-5 | 7.3e-5 |")
base("base.t.cc2.block.v7", "0.06", "block method 0.06 ms at")
base("base.t.cc2.plain.v7", "0.82", "plain search 0.82 ms at d = 7")
base("base.t.cc2.block.v5", "0.017", "0.017 ms at d = 5")
base("base.t.cc2.plain.v5", "0.009", "0.009 ms at")
# order-of-magnitude ratios at d = 7 on valid schedules, relative to the block method (one significant figure)
base("base.ratio.spark", r"2\times10^{4}", "| 49 (27) | 16,000 (10,000) |")
base("base.ratio.bit", r"2\times10^{2}", "| 1.8 (1.0) | 190 (118) |")
base("base.ratio.plain", "20", "| 0.7 (0.4) | 21 (13) |")

section("mut.*  mutation test of the checker's self-test, recorded in the message of commit c4b7ef2")
import subprocess
try:
    msg = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%B", "c4b7ef2"],
                         capture_output=True, text=True, timeout=20).stdout
except Exception:
    msg = ""
if msg:
    need("95 one-line mutants" in msg and "93 fail the self-test" in msg, "commit c4b7ef2 no longer records the mutation test")
put("mut.n", 95)
put("mut.caught", 93)

# --------------------------------------------------------------------------- memory experiment
section("mem.*  experiments/memory/results (logical error rates; corroboration, no claim rests on it)")
import csv
from math import ceil
TWO_FLAG = {"V9", "V7minusV9", "V5minusV7", "random"}


def mem_rows(name: str) -> list[dict]:
    with open(ROOT / "experiments/memory/results" / name, newline="") as f:
        return list(csv.DictReader(f))


def first_order(row: dict) -> int | None:
    for w in (1, 2, 3):
        if float(row[f"mw_f{w}"]) > 0:
            return w
    if "mw_f4_failures" in row and int(row["mw_f4_failures"]) > 0:
        return 4
    return None


for d, name in ((5, "census.csv"), (7, "census_d7.csv")):
    meta = load(f"experiments/memory/results/{name.replace('.csv', '.meta.json')}")
    rows = mem_rows(name)
    need(meta["d"] == d and len(rows) == 2 * meta["n_schedules"], f"memory census d={d}: rows")
    need({r["noise"] for r in rows} == {"standard", "noidle"}, f"memory census d={d}: noise models")
    need(all(first_order(r) == ceil(int(r["circuit_distance"]) / 2) for r in rows),
         f"memory census d={d}: leading order differs from ceil(D/2)")
    full = [r for r in rows if r["family"] in TWO_FLAG and int(r["circuit_distance"]) == d]
    need(len(full) % 2 == 0, f"memory census d={d}: full-distance rows not paired")
    full_idle = [r for r in full if r["noise"] == "standard"]
    need(all(r["bposd_f2"] != "" and float(r["bposd_f2"]) > 0 for r in full_idle),
         f"memory census d={d}: BP+OSD has f2 = 0 (or was not run) on a full-distance schedule with idle errors")
    # every valid-list schedule at its own distance has full circuit distance
    own = {5: {"V9", "V7minusV9", "V5minusV7"}, 7: {"V9", "V7minusV9"}}[d]
    need(all(int(r["circuit_distance"]) == d for r in rows if r["family"] in own), f"memory d={d}: valid list D")
    put(f"mem.{d}.n", meta["n_schedules"])
    put(f"mem.{d}.rounds", meta["rounds"])
    put(f"mem.{d}.rows", len(rows))
    put(f"mem.{d}.full", len(full) // 2)
    put(f"mem.{d}.order", ceil(d / 2))
    put(f"mem.{d}.orderbelow", ceil(d / 2) - 1)
summ = load("experiments/memory/results/summary.json")
units = {(u["label"], u["noise"]): u for u in summ["units"]}


def direct_rate(label: str, noise: str, p: float) -> float:
    (pt,) = [x for x in units[(label, noise)]["mw"]["direct"] if abs(x["p"] - p) < 1e-12]
    return pt["failures"] / pt["shots"]


ref = units[("2F-V9", "standard")]
need(ref["circuit_distance"] == 5, "memory: 2F-V9 does not have D = 5")
low = [u["label"] for (lab, noise), u in units.items() if noise == "standard" and 3 <= u["circuit_distance"] <= 4]
need(len(low) >= 4, "memory: representatives with D = 3, 4")
r3 = [direct_rate(l, "standard", 1e-3) / direct_rate("2F-V9", "standard", 1e-3) for l in low]
need(max(r3) < 1, "memory: some D = 3, 4 representative is worse than 2F-V9 at p = 1e-3 with idle errors")
put("mem.idle.ratio.lo", fixed(min(r3), 1))
put("mem.idle.ratio.hi", fixed(max(r3), 1))
r4 = [units[(l, "noidle")]["mw"]["subset_ler"]["0.0001"]["value"] / units[("2F-V9", "noidle")]["mw"]["subset_ler"]["0.0001"]["value"]
      for l in low]
put("mem.noidle.ratio.lo", int(round(min(r4))))
put("mem.noidle.ratio.hi", int(round(max(r4))))
need(summ["direct_vs_subset"]["n_abs_z_above_3"] == 0, "memory: direct sampling disagrees with the expansion")
put("mem.5.zpoints", summ["direct_vs_subset"]["points_compared"])


def giveups(x):
    """Fractions of samples with a syndrome that the minimum-weight decoder does not decode."""
    if isinstance(x, dict):
        if "give_up" in x and "shots" in x:
            yield x["give_up"] / x["shots"]
        for v in x.values():
            yield from giveups(v)
    elif isinstance(x, list):
        for v in x:
            yield from giveups(v)


need(max([*giveups(summ), *giveups(load("experiments/memory/results/summary_d7.json"))]) <= 2e-4, "memory: give-ups")
put("mem.giveup", r"2\times10^{-4}")
# the valid representative is worse by the inverse factors
put("mem.idle.worse.lo", fixed(1.0 / max(r3), 1))
put("mem.idle.worse.hi", fixed(1.0 / min(r3), 1))


def sci(x: float) -> str:
    """One significant digit, for math mode: 3.6e-5 -> 4\\times10^{-5}."""
    from math import floor, log10
    e = floor(log10(x))
    m = round(x / 10 ** e)
    if m == 10:
        m, e = 1, e + 1
    return f"{m}\\times10^{{{e}}}"


def expansion(u: dict, p: float) -> tuple[float, float]:
    """p_L from the fault-count expansion (truncated at w = 6) and the probability of > 6 faults."""
    from math import comb
    N = u["n_locations"]
    val = sum(comb(N, int(w)) * p ** int(w) * (1 - p) ** (N - int(w)) * float(f) for w, f in u["mw"]["f"].items())
    tail = 1.0 - sum(comb(N, w) * p ** w * (1 - p) ** (N - w) for w in range(7))
    return val, tail


def crossover(u: dict, ref: dict) -> float | None:
    """Smallest p (log grid, 1e-6 .. 1e-3) at which u is no longer worse than ref."""
    grid = [10 ** (-6 + 3 * i / 600) for i in range(601)]
    for p in grid:
        a, ta = expansion(u, p)
        b, tb = expansion(ref, p)
        if a <= b:
            need(ta < 0.25 * a and tb < 0.25 * b, "memory: crossover where the expansion is not tight")
            return p
    return None


for d, fname in ((5, "summary.json"), (7, "summary_d7.json")):
    sm = load(f"experiments/memory/results/{fname}")
    U = {(u["label"], u["noise"]): u for u in sm["units"]}
    ref_u = U[("2F-V9", "standard")]
    need(ref_u["circuit_distance"] == d, f"memory d={d}: 2F-V9 representative")
    lowreps = [u for (lab, noise), u in U.items() if noise == "standard" and 3 <= u["circuit_distance"] < d]
    cross = {u["label"]: crossover(u, ref_u) for u in lowreps}
    crossing = [c for c in cross.values() if c is not None]
    nocross = [lab for lab, c in cross.items() if c is None]
    put(f"mem.{d}.cross.lo", sci(min(crossing)))
    put(f"mem.{d}.cross.hi", sci(max(crossing)))
    if d == 5:
        need(not nocross, "memory d=5: a D = 3, 4 representative never crosses 2F-V9 below p = 1e-3")
    else:
        # at d = 7 the only representative that stays worse up to p = 1e-3 has D = 3
        need([U[(lab, "standard")]["circuit_distance"] for lab in nocross] == [3], "memory d=7: non-crossing set")
        U7 = U
    # sampling uncertainty of the expansion (f_4 .. f_6) wherever the curve is drawn (tail < 10%)
    rel = []
    for (lab, noise), u in U.items():
        for p, s in u["mw"]["subset_ler"].items():
            if s["value"] > 0 and s["tail"] < 0.1 * s["value"]:
                rel.append(s["sigma"] / s["value"])
    put(f"mem.{d}.relsigma", fixed(100 * max(rel), 1))
    # numbers of fault locations N by gadget class (census)
    rows = mem_rows("census.csv" if d == 5 else "census_d7.csv")
    for noise in ("standard", "noidle"):
        for kind, fams in (("two", TWO_FLAG), ("one", {"single"}), ("none", {"bare"})):
            Ns = [int(r["n_locations"]) for r in rows if r["noise"] == noise and r["family"] in fams]
            need(len(Ns) > 0, f"memory d={d}: no rows for {kind}")
            tag = "idle" if noise == "standard" else "noidle"
            put(f"mem.{d}.N.{tag}.{kind}.lo", min(Ns))
            put(f"mem.{d}.N.{tag}.{kind}.hi", max(Ns))
    # BP+OSD: failure probability given two faults on the schedules with D = d (with idle errors)
    f2 = [float(r["bposd_f2"]) for r in rows
          if r["noise"] == "standard" and r["family"] in TWO_FLAG and int(r["circuit_distance"]) == d]
    need(min(f2) > 0, f"memory d={d}: BP+OSD f2 = 0")
    put(f"mem.{d}.bpf2.lo", sci(min(f2)))
    put(f"mem.{d}.bpf2.hi", sci(max(f2)))
# d = 7, with idle errors, direct sampling at p = 1e-3: representatives with 4 <= D <= 6
# against 2F-V9, and the other D = 7 representative (fewer locations) against 2F-V9


def direct7(label: str, p: float) -> float:
    (pt,) = [x for x in U7[(label, "standard")]["mw"]["direct"] if abs(x["p"] - p) < 1e-12]
    return pt["failures"] / pt["shots"]


mid7 = [lab for (lab, noise), u in U7.items() if noise == "standard" and 4 <= u["circuit_distance"] <= 6]
r7 = [direct7(l, 1e-3) / direct7("2F-V9", 1e-3) for l in mid7]
need(max(r7) < 1, "memory d=7: some 4 <= D <= 6 representative worse than 2F-V9 at 1e-3")
put("mem.7.idle.ratio.lo", fixed(min(r7), 1))
put("mem.7.idle.ratio.hi", fixed(max(r7), 1))
need(U7[("2F-V7", "standard")]["circuit_distance"] == 7, "memory d=7: 2F-V7 representative")
put("mem.7.v7.ratio", fixed(direct7("2F-V7", 1e-3) / direct7("2F-V9", 1e-3), 1))
put("mem.7.N.V9", U7[("2F-V9", "standard")]["n_locations"])
need(units[("2F-V9", "standard")]["n_locations"] == max(int(r["n_locations"]) for r in mem_rows("census.csv")),
     "memory: the d = 5 V9 representative does not have the largest number of fault locations")
put("mem.5.N.V9", units[("2F-V9", "standard")]["n_locations"])
put("mem.7.N.V7", U7[("2F-V7", "standard")]["n_locations"])
# BP+OSD settings scan on one schedule (experiments/memory/results/bposd_settings.json)
bps = load("experiments/memory/results/bposd_settings.json")
need(all(r["f2"] > 0 for r in bps["bposd"]), "BP+OSD settings scan: some setting has f2 = 0")
need(bps["minimum_weight_decoder"]["2"] == 0.0, "BP+OSD settings scan: MW decoder fails on a pair")
put("mem.bp.settings", len(bps["bposd"]))
mainset = [r for r in bps["bposd"] if r["parameters"]["osd_order"] == 10 and r["parameters"]["max_iter"] == 100
           and r["parameters"]["bp_method"] == "minimum_sum" and r["parameters"]["p_prior"] == 1e-4]
need(len(mainset) == 1 and mainset[0]["parameters"]["ms_scaling_factor"] == 0.625
     and mainset[0]["parameters"]["osd_method"] == "OSD_CS", "BP+OSD settings: main setting")
# sparsity of the decoding matrix (experiments/memory/matrix_weights.py)
mat = load("experiments/memory/results/matrix_weights.json")["table"]
need({r["d"] for r in mat} == set(range(5, 18, 2)) and max(r["rounds"] for r in mat) == 5, "matrix weights: range")
need(len({r["max_row_weight"] for r in mat if r["d"] >= 11 and r["rounds"] >= 3}) == 1, "matrix weights: not saturated")
put("mem.matrix.dmax", max(r["d"] for r in mat))
put("mem.matrix.row9", max(r["max_row_weight"] for r in mat if r["d"] == 9))
put("mem.matrix.col", max(r["max_column_weight"] for r in mat))
put("mem.matrix.row", max(r["max_row_weight"] for r in mat))
put("mem.matrix.rounds", max(r["rounds"] for r in mat))
# the experiment draws its schedules from twoflag/results/*_valid.csv.gz; the certificate
# records that these lists equal the certified ones
need(all(cert["distances"][d]["matches_twoflag_results"] is True for d in ("5", "7", "9")),
     "twoflag/results valid lists differ from the certified lists")

# --------------------------------------------------------------------------- 4.8.8 vs concatenated Steane
section("s8.*  experiments/488_vs_steane (circuit-level Monte Carlo in the parent paper's pipeline; supported, C33)")
from math import log, exp
S8 = ROOT / "experiments/488_vs_steane"


def curve_from_log(text: str) -> dict[str, list[tuple[float, int, float]]]:
    out, sched, rows = {}, None, None
    for line in text.splitlines():
        if line.startswith("== ") and " on " in line and "threads" in line:
            sched = line.split(", ")[1]
            rows = out.setdefault(sched, [])
        elif rows is not None and line[:1].isdigit() and len(line.split()) == 5:
            p, errs, shots, pl, _ = line.split()
            rows.append((float(p), int(errs), float(pl)))
    return out


curves = curve_from_log((S8 / "results/s8_curves.log").read_text())
steane = []
for line in (S8 / "baseline_repro.md").read_text().splitlines():
    c = [x.strip().replace(",", "") for x in line.strip("|").split("|")]
    if len(c) == 5 and c[0][:1].isdigit() and "e-" in c[0] and "e-" in c[3]:
        steane.append((float(c[0]), int(c[1]), float(c[3])))
need(len(steane) == 7, "baseline_repro.md: Steane data table")
rank = load("experiments/488_vs_steane/results/s8_ranking.json")
ROLES = {"best": rank["best"], "median": rank["median"], "worst": rank["worst"]}
ROLES = {k: f"{v['placement']}_{v['pi']}" for k, v in ROLES.items()}
ROLES["control"] = "D1D2DDDD1DD2_47312506"
need(set(ROLES.values()) <= set(curves), "s8_curves.log lacks a ranked schedule")


def pstar(rows):
    for (p0, _, y0), (p1, _, y1) in zip(rows, rows[1:]):
        f0, f1 = log(y0) - log(2 * p0 / 3), log(y1) - log(2 * p1 / 3)
        if f0 < 0 <= f1:
            return exp(log(p0) + (log(p1) - log(p0)) * (-f0) / (f1 - f0))
    raise SystemExit("no pseudothreshold crossing")


def pl_at(rows, p):
    (y,) = [r[2] for r in rows if abs(r[0] - p) < 1e-12]
    return y


put("s8.steane.pstar", fixed(pstar(steane) * 1e3, 2))
need(abs(pstar(steane) - 1.619e-3) < 2e-6, "Steane pseudothreshold differs from baseline_repro.md")
# the S8 4.8.8 curves used a time decoder that overcounted two-flag faults (S10); the paper
# prints the 4.8.8 curves of S10 (section s10.* below), and S8 supplies the ranking, the
# Steane curve and the location counts
all_err = [r[1] for rows in curves.values() for r in rows] + [r[1] for r in steane]
need(min(all_err) >= 1000, "S8: a point has fewer than 1,000 logical errors")
put("s8.minerrors", fmt_int(min(all_err)))
put("s8.sample", len(rank["ranked"]))
need(len(rank["ranked"]) == 200, "S8 ranking sample size")
put("s8.pmax", fixed(max(r[0] for r in steane) * 1e3, 0))
# fault locations per round (gates; prep + measurement), counted by check_schema488.py, whose
# counting convention is calibrated to give 216 / 96 on the baseline's concatenated Steane schema
import re
_loc = re.search(r'"locations_488":\s*\{\s*"x":\s*\[\s*(\d+),\s*(\d+)\s*\],\s*"z":\s*\[\s*(\d+),\s*(\d+)\s*\]',
                 (S8 / "results/schema_gates.jsonl").read_text())
need(_loc is not None, "schema_gates.jsonl: locations_488 record")
need("must give 216 / 96" in (S8 / "check_schema488.py").read_text(), "check_schema488.py calibration note")
lx, mx, lz, mz = map(int, _loc.groups())
need(mx == mz, "4.8.8 prep+meas counts differ between X and Z")
put("s8.loc.z", lz)
put("s8.loc.x", lx)
put("s8.loc.pm", mx)
put("s8.loc.steane", 216)
put("s8.loc.steane.pm", 96)

# --------------------------------------------------------------------------- S10: fixed decoder
section("s10.*  experiments/488_vs_steane S10 (4.8.8 curves with the corrected time decoder, 7cb9ad6; Steane tail from S9; supported, C33)")
from collections import defaultdict
from math import sqrt
s10_md = (S8 / "s10_results.md").read_text()
need("Fix (commit 7cb9ad6)" in s10_md, "s10_results.md: decoder fix commit")
# Steane tail (unaffected by the fix) from S9
stail = defaultdict(lambda: [0, 0])
for line in (S8 / "results/s9_raw.log").read_text().splitlines():
    m = re.match(r"\s*/work/\S+/tail/steane \S+ p=([\d.]+) .*\| errors (\d+) shots (\d+)", line)
    if m:
        stail[float(m[1])][0] += int(m[2]); stail[float(m[1])][1] += int(m[3])
need(stail[5e-4] == [446, 80_000_000] and stail[7e-4][0] == 1150, "S9 Steane tail totals")
# 4.8.8 best and control from S10
s10 = {}
role = None
for line in (S8 / "results/s10_raw.log").read_text().splitlines():
    m = re.match(r"# (best|control) (\S+) ", line)
    if m:
        role = m[1]; s10[role] = {"sched": m[2], "curve": [], "tail": defaultdict(lambda: [0, 0])}
        continue
    if role is None:
        continue
    m = re.match(r"p=([\d.]+) \| errors (\d+) shots (\d+)", line)
    if m:
        t = s10[role]["tail"][float(m[1])]; t[0] += int(m[2]); t[1] += int(m[3])
    elif len(line.split()) == 5 and line[:2] == "0.":
        p_, e_, n_, pl_, _ = line.split()
        s10[role]["curve"].append((float(p_), int(e_), float(pl_)))
need(set(s10) == {"best", "control"}, "s10_raw.log: best and control sections")
need(s10["best"]["sched"] == ROLES["best"] and s10["control"]["sched"] == ROLES["control"], "S10 schedules")
need([r[0] for r in s10["best"]["curve"]] == [r[0] for r in steane], "S10 curve grid differs from the Steane grid")
need(s10["best"]["tail"][5e-4] == [484, 80_000_000], "S10 best tail total differs from s10_results.md")
T = {"steane": stail, "best": s10["best"]["tail"], "control": s10["control"]["tail"]}
pl10 = lambda k, p: T[k][p][0] / T[k][p][1]
for k in ("best", "control"):
    rows = s10[k]["curve"]
    put(f"s10.{k}.pstar", fixed(pstar(rows) * 1e3, 2))
    put(f"s10.{k}.ratio", fixed(pl_at(rows, 1e-3) / pl_at(steane, 1e-3), 2))
    put(f"s10.{k}.pl5", fixed(pl10(k, 5e-4) * 1e6, 1))
rat = [pl_at(s10["best"]["curve"], p) / pl_at(steane, p) for p, _, _ in steane]
put("s10.best.ratio.min", fixed(min(rat), 2))
put("s10.best.ratio.max", fixed(max(rat), 2))
put("s10.steane.pl5", fixed(pl10("steane", 5e-4) * 1e6, 1))
r5 = pl10("best", 5e-4) / pl10("steane", 5e-4)
put("s10.ratio5", fixed(r5, 2))
put("s10.ratio5.err", fixed(r5 * sqrt(1 / T["best"][5e-4][0] + 1 / T["steane"][5e-4][0]), 2))
put("s10.ratio7", fixed(pl10("best", 7e-4) / pl10("steane", 7e-4), 2))
put("s10.control.over.best5", fixed(pl10("control", 5e-4) / pl10("best", 5e-4), 2))
for k in T:
    sl = log(pl10(k, 7e-4) / pl10(k, 5e-4)) / log(7 / 5)
    err = sqrt(1 / T[k][5e-4][0] + 1 / T[k][7e-4][0]) / log(7 / 5)
    put(f"s10.{k}.slope", fixed(sl, 1))
    put(f"s10.{k}.slope.err", fixed(err, 1))
put("s10.tail.minerrors", min(v[0] for d in T.values() for p, v in d.items() if p in (5e-4, 7e-4)))
need(min(r[1] for k in s10 for r in s10[k]["curve"]) >= 1000, "S10: a curve point has fewer than 1,000 errors")

# --------------------------------------------------------------------------- S11: idle noise
section("s11.*  experiments/488_vs_steane S11 (wi100 idle noise; 4.8.8 best with the fixed decoder, Steane from S9 job 63044731)")


def idle_summary(path, tag):
    txt = (S8 / path).read_text()
    need(tag in txt.splitlines()[0], f"{path}: header names {tag}")
    rows = []
    for line in txt.split("== summary")[1].splitlines()[1:]:
        f = line.split()
        if len(f) == 5 and f[0][:2] == "0.":
            rows.append((float(f[0]), int(f[1]), int(f[1]) / int(f[2])))
    return rows


idle_b = idle_summary("results/s11_idle_raw.log", "wi100_1DDD2DD1DDD2_25043167")
idle_s = idle_summary("results/s9_idle_steane_raw.log", "wi100_steane")
need([r[0] for r in idle_b] == [r[0] for r in idle_s] and len(idle_b) == 7, "S11 idle grids differ")
need("S11: idle noise" in s10_md, "s10_results.md: S11 section")
put("s11.best.pstar", fixed(pstar(idle_b) * 1e4, 2))
put("s11.steane.pstar", fixed(pstar(idle_s) * 1e4, 2))
eb, es = [[r for r in rows if abs(r[0] - 3.2e-4) < 1e-12][0] for rows in (idle_b, idle_s)]
r32 = eb[2] / es[2]
put("s11.ratio32", fixed(r32, 2))
put("s11.ratio32.err", fixed(r32 * sqrt(1 / eb[1] + 1 / es[1]), 2))

# --------------------------------------------------------------------------- larger distances
section("dp.*  experiments/beyond_d9 (frontier DP and octagon profiles, d = 11..33; unrefereed, C31; not certified)")
BD = ROOT / "experiments/beyond_d9/logs"
dp_all = (BD / "sub_ft1_all.log").read_text()
dp_res, dp_ctrl, dp_states = {}, {}, {}
for m in re.finditer(r"d=(\d+) (sub|ctrl): items \d+ max_states (\d+) result (\d+)", dp_all):
    (dp_res if m[2] == "sub" else dp_ctrl)[int(m[1])] = int(m[4])
m15 = re.findall(r"result (\d+)", (BD / "sub_ft1_15.log").read_text())
need(m15 == ["15", "14"], "sub_ft1_15.log")
dp_res[15], dp_ctrl[15] = 15, 14
dp19 = re.findall(r"== plan_(\d+)_(sub|ctrl) [^\n]*\nitems \d+ max_states (\d+) result (\d+)", (BD / "sub_ft1_19.log").read_text())
need(len(dp19) == 3, "sub_ft1_19.log: three runs")
for d_, mode, st, r in dp19:
    (dp_res if mode == "sub" else dp_ctrl)[int(d_)] = int(r)
    dp_states[int(d_)] = int(st)
need(all(dp_res[d_] == d_ for d_ in (11, 13, 15, 17, 19)), "frontier DP result differs from d")
need({d_: dp_ctrl.get(d_) for d_ in (11, 13, 15, 17, 19)} == {11: 10, 13: 12, 15: 14, 17: None, 19: 18}, "frontier DP controls")
# hypotenuse item order: d = 17, 19 again, then d = 21..33, each with a control
hyp = "".join((BD.parent / "r5/logs" / f).read_text() for f in ("hypdp-small-63387225.log", "hypdp-33-63387226.log"))
hyp_runs = {(int(m[1]), m[2]): (int(m[3]), int(m[4])) for m in
            re.finditer(r"== d=(\d+) (sub|ctrl) [^\n]*\nitems \d+ max_states (\d+) result (\d+)", hyp)}
DMAX = 33
need(set(hyp_runs) == {(d_, m) for d_ in range(17, DMAX + 1, 2) for m in ("sub", "ctrl")}, "hypdp logs: set of runs")
for (d_, mode), (st, r) in hyp_runs.items():
    need(st == 2 ** (d_ + 3) and r == d_ - (mode == "ctrl"), f"hypdp logs: d = {d_} {mode}")
prof = {17: "profiles_check_17_19.log", 19: "profiles_check_17_19.log"}
for d_, f in [*prof.items(), *((d_, "profiles-hyp-63398445.log") for d_ in range(17, DMAX + 1, 2))]:
    nb = (d_ - 3) // 2 * ((d_ - 1) // 2) // 2  # octagons of D_d
    need(re.search(rf"d={d_} n=\d+ checks=\d+ blocks={nb}[^\n]*\n(block [^\n]* equal\n){{{nb}}}blocks {nb} mismatches 0 ",
                   (BD / f).read_text()) is not None, f"{f}: d = {d_}")
p15 = (BD / "profiles_15.log").read_text()
for d_ in (11, 13, 15):  # the profile table of profiles.py: one of the four oriented types on every octagon
    row = re.search(rf"^d={d_}: (.*)$", p15, re.M)
    need(row is not None and len(re.findall(r"\(-?\d+, -?\d+\):T[0-3]\b", row[1])) == (d_ - 3) * (d_ - 1) // 8,
         f"profiles_15.log: d = {d_}")
need("[exited with code 0]" in p15, "profiles_15.log: complete")
put("dp.dmax", DMAX)
put("dp.dmax.bits", hyp_runs[DMAX, "sub"][0].bit_length() - 1)

# --------------------------------------------------------------------------- tropidist
section("trop.*  experiments/tropidist/logs (check with foreign software)")
TR = ROOT / "experiments/tropidist/logs"
_tr = [json.loads(x) for f in sorted(TR.glob("*.log")) for x in f.read_text().splitlines() if x.startswith("{")]
_worst = {x["d"]: x["minimum"] for x in _tr if x.get("kind") == "worst"}
_eq1 = {x["d"]: x["minimum"] for x in _tr if x.get("kind") == "example"}
need(all(d_ == m for w in (_worst, _eq1) for d_, m in w.items()), "tropidist: a minimum differs from d")
need(sorted(_worst) == list(range(5, max(_worst) + 1, 2)) and sorted(_eq1) == list(range(5, max(_eq1) + 1, 2)), "tropidist: gaps in d")
_sets = {(x["d"], x["set"]): x for x in _tr if "set" in x}
need(all(x["disagreements"] == 0 for x in _sets.values()), "tropidist: verdicts differ")
need(_sets[7, "V5"]["schedules"] == cert["counts"]["5"] and _sets[9, "V7"]["schedules"] == cert["counts"]["7"]
     and _sets[11, "V7"]["valid"] == cert["counts"]["9"], "tropidist: sets not complete")
put("trop.dmax", max(_worst))
_sweeps = {}
for f in TR.glob("trop-s*.log"):
    x = json.loads(f.read_text().splitlines()[-1])
    need(x["schedules"] == _s9["n_schedules"] and x["placements"] == 954 and x["disagreements"] == 0
         and x["valid"] == cert["counts"][str(x["d"])], f"tropidist sweep {f.name}")
    _sweeps[x["d"]] = x
need(set(_sweeps) == {5, 7, 9}, "tropidist sweeps")
for d_, top in ((5, 4), (7, 6)):
    for w in range(2, top + 1):
        have = values.get(f"cert.{d_}.minhist.{w}")
        n_w = _sweeps[d_]["minimum"].get(str(w), 0)
        need(have is None or int(re.sub(r"\D", "", str(have))) == n_w, f"tropidist histogram d = {d_}, weight {w}")
put("trop.near9", _sweeps[9]["minimum"]["8"])
put("trop.near9.percent", fixed(100 * _sweeps[9]["minimum"]["8"] / _s9["n_schedules"], 1))
put("trop.sweep.corehours", int(round(sum(x["seconds"] * x["processes"] for x in _sweeps.values()) / 3600)))
put("trop.ms", fixed(_time["tropidist_total_ms"], 1))
put("trop.kernel.ms", fixed(_time["tropidist_kernel_ms"], 2))
put("trop.kernel.hours", fixed(_time["tropidist_kernel_ms"] * _s9["n_schedules"] / 3.6e6, 1))
put("trop.hours", int(round(_time["tropidist_total_ms"] * _s9["n_schedules"] / 3.6e6)))

# --------------------------------------------------------------------------- decoder tests
section("dec.*  experiments/decoders/results (Tesseract, Frontier, Relay-BP, BP+OSD; corroboration)")
DEC = ROOT / "experiments/decoders/results"
_dec = {(e["d"], e["variant"], e["decoder"], e["prior"], e["max_weight"]): e
        for e in json.loads((DEC / "summary.json").read_text())["enumeration"]}
need(all(e["minimum_weight_failures"] == 0 for e in _dec.values()), "decoders: the minimum-weight decoder fails")


def dec_zero(d_, variant, name, prior, circuits):
    """Number of circuits on which the decoder corrects every set of at most (d - 1)/2 faults."""
    e = _dec[d_, variant, name, prior, (d_ - 1) // 2]
    need(e["circuits"] == circuits, f"decoders: {name}, d = {d_}, {variant}: {e['circuits']} circuits")
    return e["circuits_with_zero_failures"]


for d_ in (5, 7):
    e = _dec[d_, "own", "Tesseract, long beam", "uniform", (d_ - 1) // 2]
    put(f"dec.{d_}.schedules", e["schedules"])
    put(f"dec.{d_}.circuits", e["circuits"])
    for name in ("Tesseract, long beam", "Guided Frontier"):
        need(all(dec_zero(d_, v, name, "uniform", e["circuits"]) == e["circuits"] for v in ("own", "XZ"))
             and dec_zero(d_, "XZall", name, "uniform", 2) == 2, f"decoders: {name} fails at d = {d_}")
    need(all(dec_zero(d_, v, "BP+OSD", "uniform", e["circuits"]) == 0 for v in ("own", "XZ")), "decoders: BP+OSD")
    for v in ("own", "XZ"):
        put(f"dec.{d_}.{v}.tess.default", dec_zero(d_, v, "Tesseract", "uniform", e["circuits"]))
        put(f"dec.{d_}.{v}.front.default", dec_zero(d_, v, "Guided Frontier, package default", "uniform", e["circuits"]))
        put(f"dec.{d_}.{v}.tess.small", dec_zero(d_, v, "Tesseract, long beam", "1e-05", e["circuits"]))
for v in ("own", "XZ"):
    put(f"dec.5.{v}.relay", dec_zero(5, v, "Relay-BP", "1e-05", 100))
    put(f"dec.5.{v}.relay.default", dec_zero(5, v, "Relay-BP, package default", "1e-05", 100))
    need(dec_zero(7, v, "Relay-BP", "1e-05", 2) == 0 and dec_zero(7, v, "Relay-BP, package default", "1e-05", 2) == 0,
         "decoders: Relay-BP at d = 7")
    need(dec_zero(5, v, "Guided Frontier", "1e-05", 100) == 100 and dec_zero(7, v, "Guided Frontier", "1e-05", 2) == 0,
         "decoders: Guided Frontier, prior 1e-5")
    need(60 < dec_zero(5, v, "Relay-BP", "1e-05", 100) < 72, "decoders: Relay-BP fails on about a third of the circuits at d = 5")
_cost = {}
for f in DEC.glob("sample_d*_own_*_uniform.jsonl"):
    rows = [json.loads(x) for x in f.read_text().splitlines()]
    base = {r["p"]: r["failures"] for r in rows if r["decoder"] == "minimum weight"}
    for r in rows:
        if r["decoder"] != "minimum weight":
            _cost.setdefault(r["decoder"].split(",")[0], []).append(r["failures"] / base[r["p"]])
need(set(_cost) == {"Tesseract", "Guided Frontier"} and all(len(x) == 15 for x in _cost.values()), "decoders: samples")
_actual = []
for f in DEC.glob("sample_d*_own_*.jsonl"):
    rows = [json.loads(x) for x in f.read_text().splitlines()]
    base = {r["p"]: r["failures"] for r in rows if r["decoder"] == "minimum weight"}
    _actual += [r["failures"] / base[r["p"]] for r in rows if r["decoder"] in ("Tesseract", "Guided Frontier")]
need(len(_actual) == 30, "decoders: samples with the actual priors")
put("dec.actual.lo", fixed(min(_actual), 1))
put("dec.actual.hi", fixed(max(_actual), 1))
for short, name in (("tess", "Tesseract"), ("front", "Guided Frontier")):
    put(f"dec.cost.{short}.lo", fixed(min(_cost[name]), 1))
    put(f"dec.cost.{short}.hi", fixed(max(_cost[name]), 1))
put("dec.cost.lo", fixed(min(map(min, _cost.values())), 1))
put("dec.cost.hi", fixed(max(map(max, _cost.values())), 1))

# --------------------------------------------------------------------------- write
lines = [
    "% values.tex -- GENERATED by paper/scripts/make_values.py; do not edit by hand.",
    "% Every number of the paper is printed from this file with \\val{key}.",
    f"% Certificate summary generated {cert['generated']}; git head recorded there: {cert['git']['head']}.",
    "",
]
for title, keys in blocks:
    lines.append("% " + "-" * 76)
    lines.append("% " + title)
    for k in keys:
        lines.append(f"\\valdef{{{k}}}{{{values[k]}}}")
    lines.append("")
OUT.write_text("\n".join(lines))
print(f"wrote {OUT.relative_to(ROOT) if OUT.is_relative_to(ROOT) else OUT} with {len(values)} values")
