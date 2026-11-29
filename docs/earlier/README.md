# Earlier report: boundary-kernel explanation (April 2026)

`two_flag_boundary_toll_report.tex` (and the compiled `.pdf`) is Michael Wang's
earlier write-up of the two-flag work, from commit `56e6cd8`. It predates the
clean rebuild (`twoflag/`, `twoflag_stim/`, `certify/`, `proof/`, `report/`) and
is kept only for the record. Its D5 danger-shell / boundary-plus-kernel-toll
picture and the min-plus lift to several weight-8 blocks agree with the
rebuild: they correspond to the toll tables of `RESEARCH_LOG.md` C14
(verified by proof) and the per-block criterion of C21 (verified with
computer assistance, by two implementations).
`RESEARCH_LOG.md` supersedes these claims:

- **Schedule space.** The report uses 714 x 8! = 28,788,480 schedules. That
  space is incomplete: there are 954 flag placements (C8 refuted, C20).
- **Counts.** The report's D5 count 679,680 and D7 count 16,128 are correct only
  inside the legacy 714 space (C4, C5). Over the full 954 x 8! space the
  certified counts are D5 794,880, D7 17,664 and D9 14,592 (C11).
- **D9.** The report has only sampled evidence for D9 and calls the
  classification unfinished. D9 is now settled by a certificate: 14,592
  schedules, and D9-valid is a subset of D7-valid (C12, C19).
- **Benchmarks.** The timings (speedups of about 1.3x to 5x) are for the
  deleted `fingerprint_config_check.cpp`. The `twoflag` C++ sweep takes about
  2 s per distance.

The deleted legacy code that the report describes can still be found at the
git tag `archive/pre-cleanup`.
