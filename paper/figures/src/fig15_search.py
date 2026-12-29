"""F15: the fast search (TikZ, compiled with pdflatex).

The numbers are those of d = 9: ``twoflag/results/d9_summary.json`` (tables,
state updates), ``paper/scripts/search_numbers.json`` (patterns left after
pruning) and ``certify/results/certificate_summary.json`` (counts).
"""
from __future__ import annotations

import json

import certdata
import pubstyle as ps
import texbuild

NAME = "fig15_search"

TEMPLATE = r"""\pdfobjcompresslevel=0 % keeps the MediaBox readable for the width check
\documentclass[10pt,border=0.5pt]{standalone}
\usepackage{amsmath,amssymb}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,calc}
\definecolor{onefill}{HTML}{DCE9F5}
\definecolor{oneline}{HTML}{0072B2}
\definecolor{allfill}{HTML}{FBE9DC}
\definecolor{allline}{HTML}{D55E00}
\begin{document}
\hyphenpenalty=10000 \exhyphenpenalty=10000
\begin{tikzpicture}[x=1cm,y=1cm,
  box/.style={draw,rounded corners=1.5pt,align=center,line width=0.6pt,text width=2.6cm,minimum height=1.75cm,inner sep=3pt,font=\scriptsize},
  one/.style={box,fill=onefill,draw=oneline},
  all/.style={box,fill=allfill,draw=allline},
  data/.style={-{Stealth[length=1.8mm,width=1.5mm]},line width=0.6pt},
  lab/.style={font=\scriptsize,align=center,inner sep=2pt}]
\path[use as bounding box] (0,-3.75) rectangle (17.73,1.75);
\node[anchor=west,font=\footnotesize] at (0,1.5) {(a) one schedule};
\node[one] (a1) at (1.45,0) {\textbf{Octagon gadget}\\[2pt] $2^{12}$ subsets of the ancilla faults};
\node[one] (a2) at (6.36,0) {\textbf{Toll table}\\[2pt] 256 entries, one for each error pattern $E$};
\node[one] (a3) at (11.37,0) {\textbf{Patterns left}\\[2pt] @KMIN@ to @KMAX@ for each octagon};
\node[one] (a4) at (16.28,0) {\textbf{Smallest bad set}\\[2pt] is $w^{*}(S)\ge d$?};
\draw[data] (a1) -- node[lab,above] {fewest faults\\ for each $E$} (a2);
\draw[data] (a2) -- node[lab,above] {drop patterns\\ that data errors\\ can replace} (a3);
\draw[data] (a3) -- node[lab,above] {combine the\\ @OCT@ octagons} node[lab,below] {about @OPS@\\ additions} (a4);
\node[anchor=west,font=\footnotesize] at (0,-1.35) {(b) all schedules};
\node[all] (b1) at (1.45,-2.8) {\textbf{@SPACE@}\\ schedules\\[2pt] $954\times8!$};
\node[all] (b2) at (6.36,-2.8) {\textbf{@TABLES@}\\ different toll tables};
\node[all] (b3) at (11.37,-2.8) {\textbf{@VTAB@}\\ tables left};
\node[all] (b4) at (16.28,-2.8) {\textbf{@VALID@}\\ valid schedules\\[2pt] (all @VTAB@ tables pass)};
\draw[data] (b1) -- node[lab,above] {data order\\ permutes\\ the entries} (b2);
\draw[data] (b2) -- node[lab,above] {test each\\ octagon alone} (b3);
\draw[data] (b3) -- node[lab,above] {combine\\ octagons} (b4);
\end{tikzpicture}
\end{document}
"""


def tex_number(value: int) -> str:
    return f"{value:,}".replace(",", "{,}")


def main() -> dict:
    sweep = json.loads((ps.ROOT / "twoflag/results/d9_summary.json").read_text())["all954"]
    pruned = json.loads((ps.ROOT / "paper/scripts/search_numbers.json").read_text())
    valid = certdata.summary()["counts"]["9"]
    assert sweep["n_schedules"] == 954 * 40320 and sweep["n_valid"] == valid == pruned["valid_schedules"]
    assert sweep["distinct_valid_tables"] == pruned["distinct_tables"]
    updates = int(round(sweep["dp_ops"] / sweep["distinct_valid_tables"], -3))
    source = TEMPLATE
    for key, value in {
        "@SPACE@": tex_number(sweep["n_schedules"]), "@TABLES@": tex_number(sweep["distinct_capped_tables"]),
        "@VTAB@": tex_number(sweep["distinct_valid_tables"]), "@VALID@": tex_number(valid),
        "@KMIN@": str(pruned["keys_min"]), "@KMAX@": str(pruned["keys_max"]), "@OCT@": "six", "@OPS@": tex_number(updates),
    }.items():
        source = source.replace(key, value)
    assert pruned["octagons"] == 6
    pdf = texbuild.compile_tex(NAME, source)
    width, height = texbuild.page_size_inches(pdf)
    assert abs(width - ps.DBL) < 0.02, f"figure width {width:.3f} in, expected {ps.DBL}"
    numbers = {"figure": NAME, "width_in": round(width, 3), "height_in": round(height, 3),
               "schedules": sweep["n_schedules"], "tables": sweep["distinct_capped_tables"],
               "valid_tables": sweep["distinct_valid_tables"], "valid": valid, "additions_per_valid_table": updates,
               "patterns_left": [pruned["keys_min"], pruned["keys_max"]],
               "sources": ["twoflag/results/d9_summary.json", "paper/scripts/search_numbers.json",
                           "certify/results/certificate_summary.json"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
