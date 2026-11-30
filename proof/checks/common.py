"""Shared, self-contained helpers for the machine checks in ``proof/checks``.

Every statement of ``report/proof`` that has a machine check names one script
in this folder (``proof/INDEX.md`` lists them); the statements about the two
exact methods of the checker are tested by ``certcheck --self-test`` and
certify/tests instead.  The scripts import their
helpers from this module, which only re-exports the modules of
``proof/checks/lib`` (numpy only), one concept each:

    lib/report.py       Report: the PASS/FAIL lines and the JSON record of a script
    lib/codes.py        the code supports, Code, state keys, GF(2) linear algebra
    lib/placements.py   event strings, admissibility, the 954 placements, the legacy 714
    lib/columns.py      location columns of a gadget, the toll table kappa
    lib/tables.py       the code table mu_d and two constructions of M_d
    lib/dp.py           w*(S) by the min-plus DP of the reduction theorem
    lib/bruteforce.py   w*(S) by meet in the middle over independently built columns
    lib/witness.py      an explicit minimum bad set
    lib/frames.py       an explicit round circuit and Pauli-frame propagation
    lib/results.py      the valid lists of the twoflag sweep, random schedules

The helpers do not import the ``twoflag`` package.  They were written for the
proof and several follow the same algorithm as their ``twoflag`` counterpart
(the GF(2) routines, the subset enumeration behind kappa, the code distance,
the legacy 714 encoding), so they are a second copy, not an independent
derivation; the independent sides of the checks are the brute-force column
search (lib/bruteforce.py), the Pauli-frame simulator (lib/frames.py) and
the Stim circuits (stimlib.py, which also has its own exact search over
detector error models and takes only the code supports from here).  A few
scripts additionally compare with ``twoflag`` or read its result files,
read-only.
"""
from lib.bruteforce import column_keys, column_list, mitm_min_bad, subset_xor_levels
from lib.codes import (LOGICAL_KEY, SUPPORTS, Code, exact_code_distance, gf2_in_span, gf2_nullspace, gf2_rank,
                       span_array)
from lib.columns import (IDENTITY, REVERSAL, UNREACHABLE, W4_EVENTS, all_perms, base_kappa, events, kappa,
                         kappa_direct, kappa_from_columns, per_key_min, perm_pattern_matrix, suffix_columns,
                         time_index, time_index_matrix, w4_kappa)
from lib.dp import BlockDP, min_bad_weight
from lib.frames import Circuit, build_round
from lib.placements import (admissible, canonical, canonical_placements, delete_flag, flag_chars, labelled_strings,
                            legacy_pairs, legacy_sequence, reverse_string, single_flag_strings, swap_flags, window)
from lib.report import Report, rng
from lib.results import REPO, load_valid, random_schedules
from lib.tables import m_table_explicit, m_table_w4, mu_table
from lib.witness import dp_witness

__all__ = [
    "BlockDP", "Circuit", "Code", "IDENTITY", "LOGICAL_KEY", "REPO", "REVERSAL", "Report", "SUPPORTS",
    "UNREACHABLE", "W4_EVENTS", "admissible", "all_perms", "base_kappa", "build_round", "canonical",
    "canonical_placements", "column_keys", "column_list", "delete_flag", "dp_witness", "events",
    "exact_code_distance", "flag_chars", "gf2_in_span", "gf2_nullspace", "gf2_rank", "kappa", "kappa_direct",
    "kappa_from_columns", "labelled_strings", "legacy_pairs", "legacy_sequence", "load_valid", "m_table_explicit",
    "m_table_w4", "min_bad_weight", "mitm_min_bad", "mu_table", "per_key_min", "perm_pattern_matrix",
    "random_schedules", "reverse_string", "rng", "single_flag_strings", "span_array", "subset_xor_levels",
    "suffix_columns", "swap_flags", "time_index", "time_index_matrix", "w4_kappa", "window",
]
