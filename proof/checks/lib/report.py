"""How a check script reports its outcome.

A script creates one :class:`Report`, calls ``check`` once per sub-check and
returns ``finish()`` as its exit status.  The output is one ``PASS``/``FAIL``
line per sub-check, a line ``RESULT <name> PASS|FAIL`` and a line
``JSON {...}`` that ``proof/run_all.py`` collects.
"""
from __future__ import annotations

import json
import time

import numpy as np


class Report:
    """The sub-check outcomes of one script."""

    def __init__(self, name: str):
        self.name = name
        self.started = time.time()
        self.items: list[dict] = []
        self.info: dict = {}

    def check(self, label: str, ok, detail="") -> bool:
        """Record one sub-check; ``detail`` is the evidence shown next to the verdict."""
        ok = bool(ok)
        self.items.append({"label": label, "pass": ok, "detail": str(detail)})
        print(f"{'PASS' if ok else 'FAIL'} [{label}] {detail}", flush=True)
        return ok

    def note(self, key: str, value) -> None:
        """Record a reported quantity that is not itself a pass/fail statement."""
        self.info[key] = value
        print(f"INFO {key} = {value}", flush=True)

    def finish(self) -> int:
        """Print the summary lines; exit status 0 iff there is at least one sub-check and all pass."""
        ok = bool(self.items) and all(item["pass"] for item in self.items)
        record = {"name": self.name, "pass": ok, "n_checks": len(self.items),
                  "checks": self.items, "info": self.info,
                  "elapsed_s": round(time.time() - self.started, 2)}
        print(f"RESULT {self.name} {'PASS' if ok else 'FAIL'}", flush=True)
        print("JSON " + json.dumps(record, default=str), flush=True)
        return 0 if ok else 1


def rng(seed: int) -> np.random.Generator:
    """The random generator of a script; a fixed seed makes every sampled check reproducible."""
    return np.random.default_rng(seed)
