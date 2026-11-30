"""Import paths for the tests of proof/: the check scripts and their helpers
are plain modules of proof/checks (they are run from that directory), and
run_all.py / make_certvalues.py are modules of proof/.

``TWOFLAG_THREADS`` (scripts that run_all.py runs at the same time) is 4
unless it is set, as in tests/conftest.py."""
import os
import sys
from pathlib import Path

os.environ.setdefault("TWOFLAG_THREADS", "4")

PROOF = Path(__file__).resolve().parents[1]
for directory in (PROOF, PROOF / "checks"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
