"""Import paths for the tests of proof/: the check scripts and their helpers
are plain modules of proof/checks (they are run from that directory), and
run_all.py / make_certvalues.py are modules of proof/."""
import sys
from pathlib import Path

PROOF = Path(__file__).resolve().parents[1]
for directory in (PROOF, PROOF / "checks"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
