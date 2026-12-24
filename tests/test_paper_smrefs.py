"""Every statement of the Supplemental Material that the article cites exists there."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

PAPER = Path(__file__).resolve().parents[1] / "paper"
sys.path.insert(0, str(PAPER / "scripts"))
import make_smrefs  # noqa: E402

# the proofs (shared with report/) and the data and details that only the supplement prints
SUPPLEMENT = [*(PAPER.parent / "report" / "proof").glob("0*.tex"), *(PAPER / "supplement").glob("1*.tex")]


def test_cited_labels_exist():
    article = "".join(p.read_text() for p in (PAPER / "sections").glob("*.tex"))
    cited = set(re.findall(r"\\smref\{([^}]+)\}", article))
    recorded = set(re.findall(r"\\smdef\{([^}]+)\}", (PAPER / "smrefs.tex").read_text()))
    sources = "".join(p.read_text() for p in SUPPLEMENT)
    defined = set(re.findall(r"\\label\{([^}]+)\}", sources))
    assert cited and cited <= recorded and recorded == defined


@pytest.mark.skipif(not make_smrefs.AUX.exists(), reason="the supplement has not been built here")
def test_numbers_are_those_of_the_built_supplement():
    assert make_smrefs.OUT.read_text() == make_smrefs.render(make_smrefs.AUX.read_text())


def test_references_of_the_supplement_are_references_of_the_article():
    """An APS rule; both use refs.bib, and every entry cited in the supplement is cited in the article."""
    def cited(paths):
        keys = re.findall(r"\\cite(?:\[[^]]*\])?\{([^}]+)\}", "".join(p.read_text() for p in paths))
        return {key.strip() for group in keys for key in group.split(",")}
    article = cited([PAPER / "main.tex", *(PAPER / "sections").glob("*.tex")])
    assert cited(SUPPLEMENT) <= article
