"""Analysis layer on top of the ``twoflag`` verifier.

The verifier answers "does schedule S preserve distance d?".  This subpackage
explains *why*, makes the answer visual, and pins literature results as
regression checks.  It reads the sweep results in ``twoflag/results``.

Modules, in reading order
  common       the vocabulary (toll, danger profile, type profile, closed toll
               table) and shared helpers: permutation ranks, valid-set loading,
               pattern actions, toll tables, danger profiles
  structure    validity as a conjunction of per-block conditions, the two block
               types, the boundary-kernel certificate, a description of the
               valid sets
  symmetry     relabellings that preserve validity, code automorphisms, orbits
               and toll classes
  literature   the Pato-Tansuwannont-Brown single-flag no-go (2403.09978
               App. B) and the Chamberland-Beverland Def. 6 "t-flag circuit"
               test
  geometry     planar coordinates of the 4.8.8 patches
  plots        matplotlib figures (circuit timeline, patches, toll heatmaps,
               histograms)
  make_figures ``python -m twoflag.analysis.make_figures`` writes the figures
               and ``analysis_summary.json``, which holds every number quoted
               in the analysis
"""
