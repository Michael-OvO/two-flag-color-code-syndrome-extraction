import fcntl
import os
import subprocess
import tempfile
import numpy as np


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


def repro_codecap_data():
    ps = np.logspace(-2.4, -0.3, 8)

    for (
        code,
        noise_model,
        time_decoder,
        bit_rates,
        mim,
        data_folder,
    ) in [
        ("color_code_d9", "cc", "codecap", "-b 61 -r 1", True, "ccd9_mim_codecap_01"),
        ("steane_l2", "cc", "codecap", "-b 49 -r 1", True, "stl2_mim_codecap_01"),
    ]:
        os.makedirs(f"data/repro/{data_folder}", exist_ok=True)
        tmp_csv = f"data/repro/{data_folder}/samples.csv"
        print(f"SAPMLING to {tmp_csv}")
        for p in ps:

            _, tmp_dat = tempfile.mkstemp()
            _, tmp_circuit = tempfile.mkstemp()
            n_shots = 20_000

            cmd(
                f'python -m "concatenated_steane.main" -code {code} -ancilla bare -job_type offline -prob {p} -noise_model {noise_model} > {tmp_circuit}'
            )
            cmd(
                f"stim detect --in {tmp_circuit} --shots {n_shots} --out {tmp_dat}  --out_format r8"
            )
            cmd(
                f"hack/run offline_decode -n {n_shots} -p  {p} {bit_rates} -o {tmp_csv} -i {tmp_dat} -c {code} {'--mim' if mim else ''} -a {time_decoder}"
            )


def repro_circuit_level_data(n_threads=1):
    ps = np.logspace(-4.2, 0, 15)

    for (
        code,
        time_decoder,
        data_folder,
    ) in [
        (
            "color_code_d9",
            "twotail_twopart.zx.delta_no_flags.exit_early",
            "ccd9_mim_twotail_twopart.zx.delta_no_flags.exit_early_01",
        ),
        (
            "steane_l2",
            "twotail_twopart.zx.delta_no_flags.exit_early",
            "stl2_mim_twotail_twopart.zx.delta_no_flags.exit_early_01",
        ),
    ]:
        data_dir = f"data/repro/{data_folder}"
        os.makedirs(data_dir, exist_ok=True)
        tmp_csv_prefix = "samples_part"
        print("--------")
        print(f"SAPMLING to {data_dir}/{tmp_csv_prefix}")
        print("--------")

        samples_exists = os.path.isfile(f"{data_dir}/samples.csv")

        for p in ps:

            _, tmp_circuit = tempfile.mkstemp()
            n_shots = 10_000

            cmd(
                f'python -m "concatenated_steane.main" -code {code} -ancilla single_flag -job_type online -prob {p} -noise_model iti -separate_measure_reset true > {tmp_circuit}'
            )

            cmd(
                f"hack/run online_decode --in {tmp_circuit} -p {p} -o {data_dir}/{tmp_csv_prefix} -n {n_shots} -c {code} -a {time_decoder} --mim -j  {n_threads} --max_errors 100"
            )

            for entry in os.listdir(data_dir):
                if entry.startswith(tmp_csv_prefix) and entry.endswith(".csv"):
                    with open(f"{data_dir}/{entry}") as part:
                        with open(f"{data_dir}/samples.csv", "+a") as samples:
                            # the if is for the header, the first time, after that we skip it
                            samples.writelines(
                                part.readlines()[(1 if samples_exists else 0) :]
                            )
                            samples_exists = True
                    os.remove(f"{data_dir}/{entry}")
                elif entry.startswith(tmp_csv_prefix) and entry.endswith(".csv.dist"):
                    with open(f"{data_dir}/{entry}") as part:
                        with open(f"{data_dir}/samples.csv.dist", "+a") as samples:
                            samples.writelines(part.readlines())
                    os.remove(f"{data_dir}/{entry}")


if __name__ == "__main__":
    repro_codecap_data()
    repro_circuit_level_data(n_threads=10)
