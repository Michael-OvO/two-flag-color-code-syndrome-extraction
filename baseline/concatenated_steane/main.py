###############################################################################
# Created by Balint Pato on 06/01/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################

import argparse
from concatenated_steane import color_code
from concatenated_steane.args import NOISE_MAP
from concatenated_steane import steane_l2

from concatenated_steane.color_code import (
    generate_online_color_code_single_flag,
)

from concatenated_steane.params import AncillaType, JobType, Params


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Stim circuits from codes.")
    parser.add_argument(
        "-code",
        required=True,
        choices=[
            "steane_l2",
            "color_code_d9",
        ],
    )

    parser.add_argument(
        "-ancilla",
        required=True,
        choices=["single_flag", "bare"],
    )
    parser.add_argument(
        "-prob",
        required=True,
    )
    parser.add_argument(
        "-separate_measure_reset",
        required=False,
        default="true",
    )
    parser.add_argument(
        "-noise_model",
        required=True,
        choices=list(NOISE_MAP.keys()),
    )

    parser.add_argument(
        "-job_type",
        required=True,
        choices=["online", "offline"],
    )

    parser.add_argument(
        "-debug",
        required=False,
    )

    args = parser.parse_args()

    noise_model = NOISE_MAP[args.noise_model](args)

    params = Params(
        ancilla_type=AncillaType.from_arg(args.ancilla),
        job_type=JobType.from_arg(args.job_type),
        noise_model=noise_model,
        separate_measure_reset=args.separate_measure_reset == "true",
        debug=args.debug == "true",
        p=float(args.prob),
    )

    if args.code == "steane_l2":
        steane_l2.generate(params)
    elif args.code == "color_code_d9":
        color_code.generate(params, d=9)
