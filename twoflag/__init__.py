"""Canonical verifier for two-flag syndrome extraction on 4.8.8 color codes.

Modules
  codes       supports of D3/D5/D7/D9 and code validation
  schedule    placements (954 canonical), legacy 714 encoding, reversal
  columns     fault columns of the one-noisy-round model
  tables      local toll tables kappa_S and fixed-part table M_d
  verify      exact verdicts via the block toll decomposition (see its docstring)
  bruteforce  independent meet-in-the-middle checker (cross-validation only)
  cppcore     build/run the C++ fast path (twoflag/cpp/twoflag.cpp)
"""
from .codes import ColorCode, get_code, validate_code
from .schedule import Schedule, all_placements
from .verify import Verifier

__all__ = ["ColorCode", "get_code", "validate_code", "Schedule", "all_placements", "Verifier"]
