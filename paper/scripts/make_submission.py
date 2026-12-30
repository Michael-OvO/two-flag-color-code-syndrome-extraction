"""Pack the sources of the article for a journal or for arXiv.

    .venv/bin/python paper/scripts/make_submission.py

Build the article and the supplement first (`latexmk` in paper/ and paper/supplement/). The script reads the list of
files that TeX opened (paper/build/two_flag_paper.fls), copies those that belong to the repository into
paper/build/submission/ without the comment lines, adds the bibliography as main.bbl and the supplement as anc/two_flag_supplement.pdf (the
place arXiv expects for ancillary files), compiles the copy with plain pdflatex and no search paths, compares its
number of pages with the article, checks the rule of APS that every reference of the supplement is also cited in the
article, and writes paper/build/two_flag_submission.tar.gz. Nothing is uploaded.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
BUILD = PAPER / "build"
OUT = BUILD / "submission"
AUX_SUFFIXES = {".aux", ".out", ".bbl", ".fls", ".log", ".toc"}


def inputs() -> list[Path]:
    """The files under paper/ that TeX read, relative to paper/."""
    found = set()
    for line in (BUILD / "two_flag_paper.fls").read_text().splitlines():
        kind, _, name = line.partition(" ")
        if kind != "INPUT":
            continue
        path = Path(name) if os.path.isabs(name) else (BUILD / name)
        path = path.resolve()
        if path.is_relative_to(PAPER) and path.suffix not in AUX_SUFFIXES and path.is_file():
            found.add(path.relative_to(PAPER))
    return sorted(found)


def cited(aux: Path) -> set[str]:
    keys = re.findall(r"\\citation\{([^}]*)\}", aux.read_text())
    return {k.strip() for group in keys for k in group.split(",")}


def pages(log: Path) -> int:
    return int(re.search(r"Output written on .*?\((\d+)\s+pages?", log.read_text().replace("\n", "")).group(1))


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    files = inputs()
    for name in files:
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PAPER / name, OUT / name)
        if name.suffix == ".tex":  # notes to ourselves stay out of the published source
            lines = (PAPER / name).read_text().splitlines(keepends=True)
            (OUT / name).write_text("".join(line for line in lines if not line.lstrip().startswith("%")))
    shutil.copy2(BUILD / "two_flag_paper.bbl", OUT / "main.bbl")

    env = {k: v for k, v in os.environ.items() if k not in ("TEXINPUTS", "BIBINPUTS", "BSTINPUTS")}
    for _ in range(3):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], cwd=OUT, env=env,
                       check=True, stdout=subprocess.DEVNULL)
    log = (OUT / "main.log").read_text()
    bad = [line for line in log.splitlines() if "undefined" in line or "papervalues" in line]
    same = pages(OUT / "main.log") == pages(BUILD / "two_flag_paper.log")
    extra = cited(PAPER / "supplement/build/two_flag_supplement.aux") - cited(BUILD / "two_flag_paper.aux")
    for name in OUT.glob("main.*"):
        if name.suffix not in (".tex", ".bbl"):
            name.unlink()
    (OUT / "mainNotes.bib").unlink(missing_ok=True)

    (OUT / "anc").mkdir()
    shutil.copy2(PAPER / "two_flag_supplement.pdf", OUT / "anc")
    archive = BUILD / "two_flag_submission.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for path in sorted(p for p in OUT.rglob("*") if p.is_file()):
            tar.add(path, arcname=path.relative_to(OUT))

    print(f"{len(files)} source files, {archive.stat().st_size / 1e6:.1f} MB: {archive}")
    print("compiles alone, same number of pages:", same)
    print("warnings:", bad or "none")
    print("cited in the supplement but not in the article:", sorted(extra) or "none")
    todo = [f"{n}: {line.strip()[:100]}" for n in files if n.suffix == ".tex"
            for line in (OUT / n).read_text().splitlines() if "TODO" in line]
    print("open items in the text:", todo or "none")
    if bad or not same or extra:
        sys.exit(1)


if __name__ == "__main__":
    main()
