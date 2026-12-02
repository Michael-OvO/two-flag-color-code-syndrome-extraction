"""T.npy: the four savings profiles T0..T3 from their closed forms (README, Sec. 3)."""
import itertools
import numpy as np
full = set(range(8))
Y0 = [set(c) for c in itertools.combinations([0, 1, 2, 4, 6], 4)]
Y0 += [full - y for y in Y0]
tau = {6: 7, 7: 6}; rho = [1, 0, 3, 2, 5, 4, 7, 6]
Y1 = Y0 + [{tau.get(i, i) for i in y} for y in Y0]
Y = [Y0, Y1, [{rho[i] for i in y} for y in Y0], [{rho[i] for i in y} for y in Y1]]
pc = lambda x: bin(x).count("1")
np.save("T.npy", np.array([[max(2 * pc(E & sum(1 << i for i in y)) - pc(E) for y in ys) for E in range(256)] for ys in Y]))
