#!/usr/bin/env python
###############################################################################
# Created by Balint Pato on 28/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

"""End-to-end tests.

These are pretty fragile, as they depend on the random seed passed in to Stim. 
This can change due to
 - small (functionally equivalent) changes in the circuits 
 - new version of Stim 

However, they are useful for "golden standard" type of testing when doing larger refactorings on decoders, etc. 
Also, even if they break, the magnitude of a change in numbers shouldn't be too big, one can eyeball 
whether the change was reasonable or not. They also catch all sorts of misconfiguration / compilation errors. 
They are also useful in documenting the end-to-end flow of different experiments in the project.
"""

import subprocess
import tempfile
from typing import Tuple
import pytest
import os

import fcntl
import os


# output streaming based on https://stackoverflow.com/a/68873031/19621


def non_block_read(output):
    fd = output.fileno()
    fl = fcntl.fcntl(fd, fcntl.F_GETFL)
    fcntl.fcntl(fd, fcntl.F_SETFL, fl | os.O_NONBLOCK)
    try:
        return output.readline()
    except:
        return ""


def cmd(cmd_string):
    print(f"=== Running: {cmd_string} ==== ")
    stdout = ""
    with subprocess.Popen(
        cmd_string,
        shell=True,
        universal_newlines=True,
        encoding="utf-8",
        bufsize=1,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as p:
        while True:
            out = non_block_read(p.stdout)
            err = non_block_read(p.stderr)
            if out:
                print(out, end="")
                stdout += out
            if err:
                print("E: " + err, end="")
            if p.poll() is not None:
                break

    assert (
        p.returncode == 0
    ), f"Executing command failed with {p.returncode}: {cmd_string}"
    return stdout


@pytest.mark.parametrize(
    ["code", "p", "time_decoder", "mim", "expected_errors", "overcount_protection"],
    [
        (
            "steane_l2",
            0.001,
            "twotail_twopart.zx.delta_no_flags.exit_early",
            False,
            9,
            False,
        ),
        (
            "steane_l2",
            0.001,
            "twotail_twopart.zx.delta_no_flags.exit_early",
            True,
            2,
            False,
        ),
        (
            "color_code_d9",
            0.001,
            "twotail_twopart.zx.delta_no_flags.exit_early",
            False,
            30,
            False,
        ),
        (
            "color_code_d9",
            0.001,
            "twotail_twopart.zx.delta_no_flags.exit_early",
            True,
            3,
            False,
        ),
        (
            "color_code_d9",
            0.001,
            "twotail.sfa.delta_no_flags.exit_early",
            False,
            255,
            False,
        ),
        (
            "color_code_d9",
            0.001,
            "twotail_twopart.xz.delta_no_flags.exit_early",
            True,
            33,
            True,
        ),
        (
            "color_code_d9",
            0.001,
            "twotail_twopart.zx.delta_no_flags.exit_early",
            True,
            3,
            True,
        ),
        (
            "steane_l2",
            0.001,
            "twotail_twopart.xz.delta_no_flags.exit_early",
            True,
            17,
            True,
        ),
        (
            "steane_l2",
            0.001,
            "twotail_twopart.zx.delta_no_flags.exit_early",
            True,
            2,
            True,
        ),
    ],
)
def test_online_decoding(
    code: str,
    mim: bool,
    time_decoder: str,
    p: float,
    expected_errors: int,
    overcount_protection: bool,
):
    _, tmp_csv = tempfile.mkstemp()
    _, tmp_circuit = tempfile.mkstemp()

    cmd(
        f'python -m "concatenated_steane.main" -code {code} -ancilla single_flag -job_type online -prob {p} -noise_model iti -separate_measure_reset true > {tmp_circuit}'
    )

    cmd(
        f"hack/run online_decode --seed 1235 --in {tmp_circuit} -p {p} -o {tmp_csv} -n 10000 -c {code} -a {time_decoder} {'-v' if overcount_protection else ''}  {'--mim' if mim else ''}"
    )

    lines = open(tmp_csv + "0.csv").readlines()
    print(lines)
    assert len(lines) == 2
    num_errors = int(lines[-1].split(";")[0])
    print(num_errors, "errors")
    assert num_errors == expected_errors


@pytest.mark.parametrize(
    ["code", "noise_model", "time_decoder", "bit_rates", "p", "mim", "expected_errors"],
    [
        (
            "steane_l2",
            "cc",
            "codecap",
            "-b 49 -r 1",
            0.05,
            False,
            97,
        ),
        (
            "steane_l2",
            "cc",
            "codecap",
            "-b 49 -r 1",
            0.05,
            True,
            26,
        ),
        (
            "color_code_d9",
            "cc",
            "codecap",
            "-b 61 -r 1",
            0.05,
            False,
            244,
        ),
        (
            "color_code_d9",
            "cc",
            "codecap",
            "-b 61 -r 1",
            0.05,
            True,
            10,
        ),
    ],
)
def test_offline_bare_ancilla(
    code: str,
    noise_model: str,
    time_decoder: str,
    bit_rates: str,
    p: float,
    mim: bool,
    expected_errors: int,
):
    _, tmp_dat = tempfile.mkstemp()
    _, tmp_csv = tempfile.mkstemp()
    _, tmp_circuit = tempfile.mkstemp()

    n_shots = 10000
    cmd(
        f'python -m "concatenated_steane.main" -code {code} -ancilla bare -job_type offline -prob {p} -noise_model {noise_model} > {tmp_circuit}'
    )

    cmd(
        f"stim detect --in {tmp_circuit} --shots {n_shots} --out {tmp_dat}  --out_format r8  --seed 12235"
    )

    cmd(
        f"hack/run offline_decode -n {n_shots} -p  {p} {bit_rates} -o {tmp_csv} -i {tmp_dat} -c {code} {'--mim' if mim else ''} -a {time_decoder}"
    )

    lines = open(tmp_csv).readlines()
    print(lines)
    assert len(lines) == 1
    num_errors = int(lines[-1].split(";")[0])
    print(num_errors, "errors")
    assert num_errors == expected_errors


if __name__ == "__main__":
    pytest.main([__file__])
