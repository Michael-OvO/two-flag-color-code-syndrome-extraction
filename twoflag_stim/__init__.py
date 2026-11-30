"""Physical Stim circuits of the two-flag schedules and their exact fault distances.

This package corroborates the counts; no certified statement rests on it (the
trusted side is the checker in ``certify/``).  The circuits, the placement ids
and the code supports are written out here from the physical description and
not imported from ``twoflag``, which appears only as the thing being checked:
``schedule_sets`` reads its valid lists and asks its C++ verifier for the
predicted weight of random schedules.

Modules, in dependency order
  placements     the 954 placements, their ids and the legacy-714 encoding
  circuits       Stim memory experiments built from the gadget description
  distance       exact fault distance of a circuit: the C++ search
                 dem_mindist.cpp, and two reference solvers used to cross-check it
  schedule_sets  the schedule sets of the campaigns and the distance predicted
                 for each schedule
  campaign       ``python -m twoflag_stim.campaign``: a whole set, compared with
                 the prediction
  solver_check   ``python -m twoflag_stim.solver_check``: dem_mindist against
                 the reference solvers

Both command lines take ``--threads`` (default ``$TWOFLAG_THREADS``, else all
cores but one) and ``--results-dir`` (default ``twoflag_stim/results``).
"""
