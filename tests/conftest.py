"""Setup shared by the test suites under tests/.

The import path (repository root and this directory, for ``known_schedules``)
is set by ``pythonpath`` in pyproject.toml.  ``TWOFLAG_THREADS`` defaults to 4
here, so a test run does not take every core: the Python wrappers read it and
pass ``--threads`` to the compiled tools (which do not read the variable
themselves).  certify/tests and proof/tests do the same in their own
conftest.py.
"""
import os

os.environ.setdefault("TWOFLAG_THREADS", "4")
