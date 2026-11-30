"""Patch geometry and smoke tests of every plotting function."""
import math

import numpy as np
import pytest

from twoflag.analysis import plots
from twoflag.analysis.common import OCTAGON_CYCLE, danger_profiles, min_weight_data_error, schedule_toll_table
from twoflag.analysis.geometry import H, patch_layout
from twoflag.schedule import Schedule


@pytest.mark.parametrize("d", (3, 5, 7, 9))
def test_patch_layout_is_a_4_8_8_embedding(d):
    lay = patch_layout(d)
    pts = {tuple(round(c, 4) for c in p) for p in lay.xy}
    assert len(pts) == lay.code.n  # distinct vertices
    for c in lay.code.weight8:
        sup = lay.code.checks[c]
        cyc = [lay.xy[sup[i]] for i in OCTAGON_CYCLE]
        sides = [math.dist(cyc[k], cyc[(k + 1) % 8]) for k in range(8)]
        assert np.allclose(sides, 2 * H, atol=1e-3)  # listed order runs around a regular octagon


def test_plots_smoke(tmp_path):
    s = Schedule((0, 6, 7, 2, 3, 1, 4, 5), "12DDD1DDDD2D")
    kap = schedule_toll_table(s)
    mu = danger_profiles(5)[0]
    figs = [plots.plot_gadget_timeline(s, fault_at=5), plots.plot_patch(7, hook_qubits=[2], data_errors=[3]),
            plots.plot_toll_vs_danger(kap, mu), plots.plot_danger_profiles(),
            plots.plot_toll_table(kap), plots.plot_min_weight_histograms({5: {3: 2, 4: 5, 5: 1}}),
            plots.plot_patches_with_witness((5, 7, 9), hook_qubits=[2], data_errors=[3], witness_title="witness"),
            plots.plot_toll_vs_danger_grid([[(kap, mu, f"panel {row}{col}") for col in range(3)] for row in range(2)])]
    for i, f in enumerate(figs):
        paths = plots.save(f, tmp_path, f"f{i}")
        assert all((tmp_path / p).exists() for p in paths)


def test_min_weight_data_error():
    from twoflag.codes import get_code
    code = get_code(5)
    qs = min_weight_data_error(5, 0, 1, 5)
    assert len(qs) == 5 and code.syndrome(sum(1 << q for q in qs)) == 0
