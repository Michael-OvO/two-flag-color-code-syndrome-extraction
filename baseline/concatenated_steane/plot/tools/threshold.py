###############################################################################
# Created by Balint Pato on 05/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


import numpy as np


def log_intersect(nlxs, nlys, f):
    xs = np.log10(nlxs)
    nlys[nlys == 0.0] = np.nan
    ys = np.log10(nlys)
    fl = lambda x: np.log10(f(10**x))
    assert len(xs) == len(
        ys
    ), f"different sized xs ({len(xs)}) and ys {len(ys)}:\nxs:{nlxs}\nys:{nlys}"
    crosspoint = xs[np.argmin(np.abs(ys - fl(xs)))]
    for i in range(min(len(xs), len(ys)) - 1):
        if ys[i + 1] > fl(xs[i + 1]) and ys[i] < fl(xs[i]):
            isect = find_intersection(
                xs[i + 1],
                ys[i + 1],
                xs[i],
                ys[i],
                xs[i + 1],
                fl(xs[i + 1]),
                xs[i - 1],
                fl(xs[i - 1]),
            )[0]
            crosspoint = isect

            break
    return 10**crosspoint


def find_intersection(x1, y1, x2, y2, x3, y3, x4, y4):
    t = (x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)
    t /= (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)

    u = (x1 - x3) * (y1 - y2) - (y1 - y3) * (x1 - x2)
    u /= (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)

    l1 = [x1 + t * (x2 - x1), y1 + t * (y2 - y1)]
    l2 = [x3 + u * (x4 - x3), y3 + u * (y4 - y3)]

    return l2
