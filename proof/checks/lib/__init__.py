"""Implementation modules behind ``proof/checks/common.py``.

The check scripts import from ``common``; this package holds the code, one
concept per module, in dependency order:

    report       how a script reports its sub-checks
    codes        the four colour codes, GF(2) linear algebra
    placements   event strings of the two-flag gadget, the legacy 714 placements
    columns      fault columns of a gadget and its toll table kappa
    tables       code tables mu_d and the fixed-part tables M_d
    dp           w*(S) by the min-plus DP of the reduction theorem
    bruteforce   w*(S) by exhaustive meet in the middle over all columns
    witness      an explicit minimum bad set from the DP
    frames       Pauli-frame propagation through an explicit one-round circuit
    results      sweep result files, sampled schedules

Nothing here imports the ``twoflag`` package.
"""
