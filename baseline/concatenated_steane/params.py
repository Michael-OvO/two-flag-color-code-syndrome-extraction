###############################################################################
# Created by Balint Pato on 10/01/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################


import dataclasses
from enum import Enum
import sys
from typing import TextIO


from concatenated_steane.noise import Noise


class JobType(Enum):
    ONLINE = 1
    OFFLINE = 2

    def from_arg(job_type):
        if job_type == "online":
            return JobType.ONLINE
        elif job_type == "offline":
            return JobType.OFFLINE
        else:
            raise ValueError(f"Unrecognized job type {job_type}.")


class AncillaType(Enum):
    SINGLE_FLAG = 1
    BARE = 2

    def from_arg(anc):
        if anc == "single_flag":
            return AncillaType.SINGLE_FLAG
        elif anc == "bare":
            return AncillaType.BARE
        else:
            raise ValueError(f"Unrecognized ancilla type {anc}.")


@dataclasses.dataclass
class Params:
    job_type: JobType
    ancilla_type: AncillaType
    noise_model: Noise
    p: float
    separate_measure_reset: bool = False
    debug: bool = dataclasses.field(default=False, repr=False)
    stdout: TextIO = dataclasses.field(default=sys.stdout, repr=False)

    def num_rounds_for_offline(self, t):
        if self.noise_model.can_cause_measurement_errors():
            return (t + 1) ** 2
        else:
            return 1
