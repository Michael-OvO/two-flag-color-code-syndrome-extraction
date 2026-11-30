"""Setup of the certify tests.

The import path (repository root) is set by ``pythonpath`` in pyproject.toml.
The programs are run with ``TWOFLAG_THREADS`` threads, 4 unless the variable
is set, as in tests/conftest.py.
"""
import os

os.environ.setdefault("TWOFLAG_THREADS", "4")
