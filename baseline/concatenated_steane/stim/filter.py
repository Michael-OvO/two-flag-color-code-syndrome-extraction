###############################################################################
# Created by Balint Pato on 02/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import stim


def filter_ticks(circuit: stim.Circuit) -> stim.Circuit:
    """Filters ticks out of a stim.Circuit."""
    result = stim.Circuit()
    for op in circuit:
        if isinstance(op, stim.CircuitRepeatBlock):
            result += handle_repeat_block(op)
        elif op.name == "TICK":
            continue
        # elif op.name == "R":
        #     continue
        # elif op.name == "M":
        #     result += stim.Circuit(
        #         str(stim.CircuitInstruction("MR", op.targets_copy()))
        #     )
        else:
            result += stim.Circuit(str(op))

    return result


def handle_repeat_block(block) -> stim.Circuit:
    return filter_ticks(block.body_copy()) * block.repeat_count
