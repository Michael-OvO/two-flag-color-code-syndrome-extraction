###############################################################################
# Created by Balint Pato on 23/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import stimcirq


class MeasureReset(stimcirq.MeasureAndOrResetGate):
    def __init__(self) -> None:
        super().__init__(
            measure=True, reset=True, basis="Z", invert_measure=False, key="m"
        )


MR = MeasureReset()
