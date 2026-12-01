"""F7: the verification architecture (TikZ, compiled with pdflatex).

The numbers in the boxes are read from
``certify/results/certificate_summary.json`` (counts, size of the space, the
gap set, checker version) and from the summaries of the Stim campaign
``twoflag_stim/results/d7valid_at{7,9}__*.json`` (number of schedules, the
experiments, zero mismatches); the script asserts what the boxes say.
The structure follows ``certify/README.md`` and
``report/sections/05_verification.tex``.
"""
from __future__ import annotations

import json

import certdata
import pubstyle as ps
import texbuild

NAME = "fig07_architecture"

TEMPLATE = r"""\pdfobjcompresslevel=0 % keeps the MediaBox readable for the width check
\documentclass[10pt,border=0.5pt]{standalone}
\usepackage{amsmath,amssymb}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,fit,calc,backgrounds}
\definecolor{trustfill}{HTML}{DCE9F5}
\definecolor{trustline}{HTML}{0072B2}
\definecolor{indepfill}{HTML}{FBE9DC}
\definecolor{indepline}{HTML}{D55E00}
\definecolor{plainfill}{HTML}{F0F0F0}
\begin{document}
\hyphenpenalty=10000 \exhyphenpenalty=10000
\begin{tikzpicture}[x=1cm,y=1cm,
  every node/.style={font=\footnotesize,inner sep=3pt},
  box/.style={draw,rounded corners=1.5pt,align=center,line width=0.5pt},
  plain/.style={box,fill=white},
  untrusted/.style={box,fill=plainfill,dashed},
  trusted/.style={box,fill=trustfill,draw=trustline,line width=1.1pt},
  indep/.style={box,fill=indepfill,draw=indepline},
  item/.style={draw=trustline,fill=white,rounded corners=1pt,align=left,line width=0.4pt,text width=4.75cm,inner sep=2.5pt,font=\scriptsize},
  data/.style={-{Stealth[length=1.8mm,width=1.5mm]},line width=0.6pt},
  cmp/.style={{Stealth[length=1.8mm,width=1.5mm]}-{Stealth[length=1.8mm,width=1.5mm]},line width=0.6pt,dashed},
  lab/.style={font=\scriptsize,align=center,inner sep=2pt}]
% frame that fixes the width of the figure to 7 in = 17.78 cm
\path[use as bounding box] (0,-3.15) rectangle (17.73,3.65);
% ---- certificate pipeline
\node[plain,text width=2.45cm] (stmt) at (1.45,1.55)
  {\textbf{Problem statement}\\[2pt]{\scriptsize check supports of the $d=5,7,9$ codes; the gadgets; $@PLACEMENTS@\times 8!$ schedules; single-fault model\par}};
\node[untrusted,text width=3.1cm] (gen) at (5.4,2.42)
  {\textbf{Generator} (untrusted)\\[2pt]{\scriptsize decides every schedule by the toll-table reduction; writes one line per schedule: \texttt{V}, or \texttt{W} and a fault set\par}};
\node[font=\footnotesize,align=center,anchor=north] (cctitle) at (10.95,3.45)
  {\textbf{Checker} \texttt{@CHECKER@} (trusted, own code)};
\node[item,anchor=north] (w) at ($(cctitle.south)+(0,-0.02)$)
  {\texttt{W} line: the listed faults, fewer than $d$, are propagated and added; their sum must be $(1,0,0)$\par};
\node[item,anchor=north] (v) at ($(w.south)+(0,-0.09)$)
  {\texttt{V} line: no bad set of fewer than $d$ faults; proved by the \emph{block method} and by a \emph{plain search}, which are both required and must agree\par};
\node[item,anchor=north] (cov) at ($(v.south)+(0,-0.09)$)
  {coverage: each of the @SPACE@ schedules occurs exactly once\par};
\begin{scope}[on background layer]
\node[trusted,fit=(cctitle)(w)(v)(cov),inner sep=4pt] (cc) {};
\end{scope}
\node[trusted,text width=2.95cm] (out) at (16.02,0 |- cc.center)
  {\textbf{Certified}\\[2pt]{\scriptsize $|V_5|=@V5@$\\ $|V_7|=@V7@$\\ $|V_9|=@V9@$\\[2pt] $w^{*}=8$ on all @GAP@ schedules of $V_7\setminus V_9$\\ $w^{*}\in\{5,6\}$ on all @DIFF@ of $V_5\setminus V_7$\par}};
\draw[data] (stmt.east |- gen.west) -- (gen.west);
\coordinate (s1) at ($(stmt.east)+(0,-0.8)$);
\draw[data] (s1) -- node[lab,below,pos=0.5] {rebuilt independently by the checker} (s1 -| cc.west);
\draw[data] (gen.east) -- (gen.east -| cc.west);
\draw[data] (cc.east) -- (out.west);
% ---- circuit-level corroboration
\node[indep,text width=3.1cm] (circ) at (5.4,-2.2)
  {\textbf{Stim circuits}\\[2pt]{\scriptsize circuit-level noise; one noisy round in both sectors, two and three noisy rounds in the $X$ sector\par}};
\node[indep,text width=4.75cm] (dem) at (10.95,-2.2)
  {\textbf{Exact minimum-weight search}\\[2pt]{\scriptsize on the detector error model, with our own search (the heuristic search of Stim is not used)\par}};
\node[indep,text width=2.95cm] (dist) at (16.02,-2.2)
  {\textbf{Circuit distances}\\[2pt]{\scriptsize all @STIMN@ schedules of $V_7$ at $d=7$ and $d=9$; experiments @EXPS@\par}};
\draw[data] (stmt.south) |- (circ.west);
\draw[data] (circ.east) -- (dem.west);
\draw[data] (dem.east) -- (dist.west);
\coordinate (c1) at ($(dist.north)+(-0.95,0)$);
\draw[cmp] (c1) -- node[lab,right,align=left] {equal on\\ every schedule\\ (corroboration\\ only)} (c1 |- out.south);
\end{tikzpicture}
\end{document}
"""


def tex_number(value: int) -> str:
    return f"{value:,}".replace(",", "{,}")


def main() -> dict:
    summary = certdata.summary()
    counts = summary["counts"]
    space = summary["distances"]["9"]["space"]
    gap = summary["distances"]["9"]["gap_exact_weight"]
    assert gap["certified"] and gap["lower_bound_confirmed"] == gap["n"]
    diff = summary["distances"]["7"]["difference_min_weight"]
    assert sorted(diff["min_weight_histogram"]) == ["5", "6"] and sum(diff["min_weight_histogram"].values()) == diff["n"]
    checker = summary["tools"]["certcheck"]["version"]
    assert summary["tools"]["witness_generator"]["trusted"] is False
    # Stim campaign: every experiment on every schedule equals the predicted value
    stim_dir = ps.ROOT / "twoflag_stim" / "results"
    experiments: dict[int, list[str]] = {}
    stim_n = None
    for d, files in {7: ["d7valid_at7__A+AX+B2+B3.json"], 9: ["d7valid_at9__A+AX+B2.json", "d7valid_at9__B3.json"]}.items():
        for file in files:
            data = json.loads((stim_dir / file).read_text())
            assert data["d"] == d and data["n"] == counts["7"]
            stim_n = data["n"]
            for name, result in data["per_experiment"].items():
                assert result["n_mismatch"] == 0 and result["n_match"] == data["n"]
                experiments.setdefault(d, []).append(name)
            if d == 9:
                assert data["expected_hist"] == {"8": gap["n"], "9": counts["9"]}
    assert sorted(experiments[7]) == sorted(experiments[9]) == ["A", "AX", "B2", "B3"]
    source = TEMPLATE
    for key, value in {
        "@PLACEMENTS@": "954", "@CHECKER@": checker.replace("certcheck ", "certcheck~"), "@SPACE@": tex_number(space),
        "@V5@": tex_number(counts["5"]), "@V7@": tex_number(counts["7"]), "@V9@": tex_number(counts["9"]),
        "@GAP@": tex_number(gap["n"]), "@DIFF@": tex_number(diff["n"]), "@STIMN@": tex_number(stim_n), "@EXPS@": "A, AX, B2, B3",
    }.items():
        source = source.replace(key, value)
    assert space == 954 * 40320
    pdf = texbuild.compile_tex(NAME, source)
    width, height = texbuild.page_size_inches(pdf)
    assert abs(width - ps.DBL) < 0.02, f"figure width {width:.3f} in, expected {ps.DBL}"
    numbers = {"figure": NAME, "width_in": round(width, 3), "height_in": round(height, 3), "checker": checker,
               "space": space, "counts": counts, "gap": gap["n"], "diff": diff["n"], "diff_hist": diff["min_weight_histogram"], "stim_schedules": stim_n,
               "stim_experiments": experiments,
               "sources": ["certify/results/certificate_summary.json",
                           "twoflag_stim/results/d7valid_at7__A+AX+B2+B3.json",
                           "twoflag_stim/results/d7valid_at9__A+AX+B2.json",
                           "twoflag_stim/results/d7valid_at9__B3.json"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
