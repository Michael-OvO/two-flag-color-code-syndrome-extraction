"""Analysis layer on top of the canonical ``twoflag`` verifier.

The verifier answers "does schedule S preserve distance d?".  This subpackage
explains *why*, makes the answer visual, and pins literature results as
regression checks.

Modules
  common       shared helpers: S_8 indexing, valid-set loading, pattern actions,
               danger profiles m_d and data-closed toll tables
  literature   Pato-Tansuwannont-Brown single-flag no-go (2403.09978 App. B) and
               the Chamberland-Beverland Def. 6 "t-flag circuit" test
  symmetry     code automorphisms, validity-preserving relabellings, orbits,
               toll-table equivalence classes and the 2^8 factorisation
  structure    per-block decomposition of validity, block types, danger-profile
               tables, the boundary-kernel certificate and a description of the
               D9-valid set
  plots        matplotlib figures (circuit timeline, 4.8.8 patches, toll heatmaps,
               histograms)
  make_figures ``python -m twoflag.analysis.make_figures`` writes figures/ and a
               JSON summary of every number quoted in the analysis
"""
