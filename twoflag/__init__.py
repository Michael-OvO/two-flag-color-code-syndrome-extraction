"""Exact verifier for two-flag syndrome extraction on 4.8.8 color codes.

Modules, in dependency order
  codes         check supports of D3/D5/D7/D9/D11 and code validation
  placements    the 954 canonical flag placements of the weight-8 gadget
  permutations  data-CNOT orders pi and their lexicographic rank
  legacy714     the 714-placement encoding of the earlier search
  schedule      a schedule (pi, placement) and the gadget events it defines
  columns       fault columns of the one-noisy-round model
  tables        local toll tables kappa_S and the fixed-part table M_d
  verify        exact verdicts through the reduction to toll tables
  bruteforce    independent meet-in-the-middle checker (cross-validation only)
  cppcore       builds and runs the C++ sweeps and reference generator
  linear_witness   one-block witnesses for arbitrary odd distance
  sparse_check     independent replay without a dense check matrix
  reproduce     regenerates twoflag/results/
  analysis      subpackage: why a schedule is valid, symmetries, literature checks, figures

Command line: ``python -m twoflag {codes,count,check,sweep}``, ``python -m
twoflag.reproduce``, ``python -m twoflag.analysis.make_figures``.  The thread
count of the generator is ``--threads``, else ``$TWOFLAG_THREADS``, else one for
the fast sweeps and all available cores for the reference generator.
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .codes import ColorCode, get_code, validate_code
    from .schedule import Schedule, all_placements
    from .verify import Verifier

__all__ = ["ColorCode", "Schedule", "Verifier", "all_placements", "get_code", "validate_code"]
DENSE_DISTANCES = (3, 5, 7, 9)


def __getattr__(name: str):
    """Keep the native sweep independent of NumPy startup."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    if name == "Verifier":
        module = "verify"
    elif name in {"Schedule", "all_placements"}:
        module = "schedule"
    else:
        module = "codes"
    value = getattr(import_module(f".{module}", __name__), name)
    globals()[name] = value
    return value
