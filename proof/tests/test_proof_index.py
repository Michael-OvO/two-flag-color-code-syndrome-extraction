"""proof/INDEX.md stays in step with the scripts and with report/proof."""
import re
from pathlib import Path

import pytest

import run_all

PROOF = Path(__file__).resolve().parents[1]
INDEX = (PROOF / "INDEX.md").read_text()
REPORT = PROOF.parent / "report" / "proof"
LABEL = re.compile(r"`((?:lem|thm|prop|cor|fact|rem|as|sec):[A-Za-z0-9]+)`")
CITATION = re.compile(r"\\mc{1,3}((?:\{[a-z0-9_]+\})+)|\\mcfile\{([a-z0-9_]+)\}")


def statement_rows() -> list[tuple[set, set]]:
    """(labels, scripts) of every row of the statement table."""
    table = INDEX.split("## From statement to script")[1].split("## From script to what it compares")[0]
    rows = []
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 3 and LABEL.search(cells[1]):
            rows.append((set(LABEL.findall(cells[1])), set(re.findall(r"`([a-z0-9_]+)`", cells[2]))))
    return rows


def test_script_table_lists_every_script_once():
    table = INDEX.split("## From script to what it compares")[1].split("## Helpers")[0]
    listed = re.findall(r"^\| `([a-z0-9_]+)` \|", table, flags=re.MULTILINE)
    assert sorted(listed) == run_all.check_names()


def test_statement_table_names_only_existing_scripts_and_all_of_them():
    scripts = set().union(*(scripts for _, scripts in statement_rows()))
    assert scripts == set(run_all.check_names())


def test_helper_modules_are_listed():
    modules = {path.name for path in (PROOF / "checks" / "lib").glob("*.py")} - {"__init__.py"}
    helpers_section = INDEX.split("## Helpers")[1].split("What is independent")[0]
    assert modules == set(re.findall(r"`lib/([a-z_]+\.py)`", helpers_section))


def test_test_files_are_listed():
    files = {path.name for path in (PROOF / "tests").glob("test_*.py")}
    assert files == set(re.findall(r"`(test_[a-z_]+\.py)`", INDEX.split("## Tests")[1]))


@pytest.mark.skipif(not REPORT.exists(), reason="report/proof absent")
def test_labels_exist_in_the_report():
    tex = "".join(path.read_text() for path in REPORT.glob("*.tex"))
    defined = set(re.findall(r"\\label\{([^}]+)\}", tex))
    labels = set().union(*(labels for labels, _ in statement_rows()))
    assert labels and labels <= defined, sorted(labels - defined)


@pytest.mark.skipif(not REPORT.exists(), reason="report/proof absent")
def test_every_script_cited_by_the_report_exists():
    cited = set()
    for path in REPORT.glob("*.tex"):
        for braces, single in CITATION.findall(path.read_text()):
            cited |= set(re.findall(r"\{([a-z0-9_]+)\}", braces)) | ({single} if single else set())
    assert cited and cited <= set(run_all.check_names()), sorted(cited - set(run_all.check_names()))
