"""Regenerate every figure of the paper.

    .venv/bin/python paper/figures/src/make_all.py [--only fig04_counts ...] [--list]

Each figure is made by its own script ``figNN_name.py`` (run it alone to
remake one figure).  Every script reads its data from tracked files of the
repository (``certify/results``, ``twoflag_stim/results``,
``figures/*.json``, ``paper/figures/data``) or computes it with the
repository's packages, asserts the facts the figure shows, writes
``paper/figures/<name>.pdf`` and records every number shown in
``paper/figures/data/<name>.numbers.json``.

Requirements: the project virtual environment (matplotlib, numpy, the
``twoflag`` package of this repository) and a LaTeX installation with
``pdflatex`` (text of the figures; TikZ for F7).  Run time: about one minute
on a laptop, single thread (longer the first time, while matplotlib fills its
TeX cache).

After drawing, the script checks that every PDF has the width of one column
(3.375 in) or of the page (7.0 in).
"""
from __future__ import annotations

import argparse
import importlib
import time

import pubstyle as ps
import texbuild

#: (module, width in inches, short description), in the order of the paper.
FIGURES = [
    ("fig01_lattice", ps.DBL, "4.8.8 patches of distance 5, 7, 9"),
    ("fig02_gadget", ps.DBL, "two-flag gadget and single-flag gadget"),
    ("fig03_columns", ps.COL, "fault-column model and a bad set"),
    ("fig04_counts", ps.COL, "counts of valid schedules and nesting"),
    ("fig05_minweight", ps.DBL, "minimum bad weight over the space"),
    ("fig06_toll", ps.COL, "toll table against the requirement"),
    ("fig07_architecture", ps.DBL, "verification architecture (TikZ)"),
    ("fig08_stim", ps.COL, "circuit-level corroboration"),
    ("fig09_types", ps.DBL, "two octagon types"),
    ("fig10_windows", ps.COL, "flag windows of valid placements"),
    ("fig11_oneflag", ps.COL, "one flag against two at d = 5"),
    ("fig15_search", ps.DBL, "the generator (TikZ)"),
    ("fig16_critical", ps.DBL, "critical patterns"),
    ("fig17_chains", ps.COL, "chains of octagons in the sufficiency proof"),
    # fig12_timing (time per schedule of six checkers) is no longer built: the article does
    # not use it (see FIGURES.md, F12); run `python fig12_timing.py` to draw it anyway.
]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--only", nargs="+", metavar="NAME", help="make only these figures")
    parser.add_argument("--list", action="store_true", help="list the figures and exit")
    args = parser.parse_args(argv)
    if args.list:
        for name, width, description in FIGURES:
            print(f"{name:20s} {width:5.3f} in  {description}")
        return 0
    known = {name for name, _, _ in FIGURES}
    for name in args.only or ():
        if name not in known:
            parser.error(f"unknown figure {name!r}; see --list")
    # durable copy of the scratch numbers used by fig12 (a no-op when the scratch directory is gone)
    importlib.import_module("collect_scratch_data").main([])
    failures = []
    for name, width, description in FIGURES:
        if args.only and name not in args.only:
            continue
        started = time.time()
        try:
            importlib.import_module(name).main()
            found, height = texbuild.page_size_inches(ps.FIGDIR / f"{name}.pdf")
            if abs(found - width) > 0.02:
                raise AssertionError(f"width {found:.3f} in, expected {width:.3f} in")
            print(f"ok    {name:20s} {found:5.3f} x {height:5.3f} in  {time.time() - started:5.1f} s  {description}",
                  flush=True)
        except Exception as error:  # report every figure, then fail
            failures.append(name)
            print(f"FAIL  {name:20s} {type(error).__name__}: {error}", flush=True)
    if failures:
        print("failed: " + ", ".join(failures))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
