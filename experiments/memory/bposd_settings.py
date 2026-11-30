"""BP+OSD settings scan on one D9-valid schedule (d = 5, three rounds, with idle errors):
exact f_1 and f_2 (all single faults and all pairs of faults) for several decoder
settings and priors.  A decoder that realises the circuit distance 5 has f_1 = f_2 = 0.

Usage:  python bposd_settings.py      (about 3 minutes, 1 thread; writes results/bposd_settings.json)
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import memlib as ml
from census import build
from twoflag_stim.placements import pi_from_string

PLACEMENT, PI = "f1s f2s d d d f1e d d d d f2e d", "06723145"
SETTINGS = [
    dict(p_prior=1e-3), dict(p_prior=1e-4), dict(p_prior=1e-5),
    dict(p_prior=1e-3, osd_method="OSD_0", osd_order=0), dict(p_prior=1e-5, osd_method="OSD_0", osd_order=0),
    dict(p_prior=1e-3, bp_method="product_sum"), dict(p_prior=1e-3, max_iter=30),
    dict(p_prior=1e-5, max_iter=1000), dict(p_prior=1e-3, osd_method="OSD_E", osd_order=8),
    dict(p_prior=1e-3, osd_order=40), dict(p_prior=1e-5, osd_order=40),
]


def main():
    model = ml.fault_model(build(pi_from_string(PI), PLACEMENT, 1e-3))
    reference = ml.exact_f(model, ml.MinWeightDecoder(model).decode, max_weight=2)
    rows = []
    for setting in SETTINGS:
        start = time.time()
        decoder = ml.BpOsd(model, **setting)
        f = ml.exact_f(model, decoder.decode, max_weight=2)
        rows.append(dict(parameters=decoder.parameters, f1=f[1], f2=f[2], seconds=round(time.time() - start, 1)))
        print(rows[-1], flush=True)
    out = dict(placement=PLACEMENT, pi=PI, n_locations=model.n_locations, minimum_weight_decoder=reference, bposd=rows)
    (Path(__file__).resolve().parent / "results" / "bposd_settings.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
