###############################################################################
# Created by Balint Pato on 15/05/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################


import numpy as np


def float_latex(th):
    th_exp = np.floor(np.log10(np.abs(th)))
    th_fraction = th * 10 ** (-th_exp)
    return f"{th_fraction:0.02f}\\times 10^" + "{" + f"{int(th_exp)}" + "}"


def poly_latex(poly: np.poly1d):
    res = []
    for d in range(poly.order, -1, -1):
        if not np.isclose(poly.coef[-d - 1], 0):
            res.append(f"{float_latex(poly.coef[-d-1])}x^{d}")

    return "+".join(res)
