from collections import Counter

import stim


def count_ops(circuit: stim.Circuit):
    flat = circuit.flattened()
    counter = Counter()
    for op in flat:
        n_targets = len(op.targets_copy())
        if "2" in op.name or op.name.startswith("C"):
            n_targets //= 2
        counter[op.name] += n_targets
    return counter
