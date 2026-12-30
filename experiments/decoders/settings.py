"""Settings used for all circuits.  They were chosen with tune.py on the schedule of Eq. (1) only
(d = 5, three rounds, with idle errors) and then kept fixed.

priors: the values of p in the priors rate * p of the exact enumeration; None = the same prior for
every class of faults, which makes "most likely" the same as "fewest faults".  In sample.py the
prior is always the actual p.
variants: circuit variants (enumerate_sets.VARIANTS) in which the decoder runs by default."""

SECTOR, EVERY = ("own", "XZ", "XZ_X"), ("own", "XZ", "XZ_X", "XZall")
WIDE = dict(screen=None, deltas=(22.0, 40.0))       # Frontier: no BP stage before the search, wide window

CHOSEN = {
    "BP+OSD": dict(decoder="bposd", options=dict(), priors=(1e-3, 1e-4, 1e-5, None), variants=EVERY),
    "Tesseract": dict(decoder="tesseract", options=dict(), priors=(1e-3, 1e-4, 1e-5, None), variants=EVERY),
    "Relay-BP, package default": dict(decoder="relay", options=dict(), priors=(1e-4, 1e-5, None), variants=SECTOR),
    "Relay-BP": dict(decoder="relay", options=dict(num_sets=300, stop_nconv=100), priors=(1e-4, 1e-5, None), variants=SECTOR),
    "Guided Frontier, package default": dict(decoder="frontier", options=dict(), priors=(1e-4, 1e-5, None), variants=EVERY),
    "Guided Frontier": dict(decoder="frontier", options=WIDE, priors=(1e-4, 1e-5, None), variants=EVERY),
    "Frontier": dict(decoder="frontier", options=dict(beta=0.0, **WIDE), priors=(1e-4, 1e-5, None), variants=EVERY),
    # added after the first enumerations, which showed failures of the settings above on other circuits:
    # Tesseract with the "long beam" of the package (d = 7), Frontier with a wider window (d = 7, unguided also d = 5)
    "Tesseract, long beam": dict(decoder="tesseract", options=dict(beam=20, climbing=True, orders=21, pqlimit=1_000_000),
                                 priors=(1e-5, None), variants=()),
    "Frontier, wider window": dict(decoder="frontier", options=dict(beta=0.0, screen=None, deltas=(40.0, 80.0)), priors=(1e-5,), variants=()),
    "Guided Frontier, wider window": dict(decoder="frontier", options=dict(screen=None, deltas=(40.0, 80.0)), priors=(1e-5,), variants=()),
    "Guided Frontier, two sectors": dict(decoder="frontier", options=dict(two_sector=True, **WIDE), priors=(1e-5,), variants=("XZall",)),
}
