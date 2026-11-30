"""Setup shared by every test suite.

Makes the packages (repository root) and ``known_schedules`` (this
directory) importable, and limits the compiled tools to 4 threads unless
``TWOFLAG_THREADS`` says otherwise, so a test run does not take every core.
"""
import os
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(TESTS) not in sys.path:
    sys.path.append(str(TESTS))

os.environ.setdefault("TWOFLAG_THREADS", "4")
