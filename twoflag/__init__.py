"""Exact verifier for two-flag syndrome extraction on 4.8.8 color codes.

Modules, in dependency order
  codes         check supports of D3/D5/D7/D9 and code validation
  placements    the 954 canonical flag placements of the weight-8 gadget
  permutations  data-CNOT orders pi and their lexicographic rank
  legacy714     the 714-placement encoding of the earlier search
  schedule      a schedule (pi, placement) and the gadget events it defines
  columns       fault columns of the one-noisy-round model
  tables        local toll tables kappa_S and the fixed-part table M_d
  verify        exact verdicts through the reduction to toll tables
  bruteforce    independent meet-in-the-middle checker (cross-validation only)
  cppcore       builds and runs the C++ generator (twoflag/cpp/twoflag.cpp)
  reproduce     regenerates twoflag/results/
  analysis      subpackage: why a schedule is valid, symmetries, literature checks, figures

Command line: ``python -m twoflag {codes,count,check,sweep}``, ``python -m
twoflag.reproduce``, ``python -m twoflag.analysis.make_figures``.  The thread
count of the generator is ``--threads``, else ``$TWOFLAG_THREADS``, else every core.
"""
from .codes import ColorCode, get_code, validate_code
from .schedule import Schedule, all_placements
from .verify import Verifier

__all__ = ["ColorCode", "get_code", "validate_code", "Schedule", "all_placements", "Verifier"]
