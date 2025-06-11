import stim
from typing import List

# Data qubits of the [[7,1,3]] Steane code.
DATA = list(range(7))
# Ancilla qubits used to measure stabilizers.
ANCILLAS = [7, 8, 9]
# Optional flag qubits for single-flag circuits.
FLAGS = [10, 11, 12]

# The qubit indices participating in each stabilizer measurement.
# These sets were extracted from the C++ unit tests in src/schema/schema_test.cpp.
X_STABS = [
    [0, 1, 2, 6],
    [2, 3, 4, 6],
    [4, 5, 0, 6],
]
Z_STABS = [
    [0, 1, 2, 6],
    [2, 3, 4, 6],
    [4, 5, 0, 6],
]

def _reset(c: stim.Circuit, q: int, p: float):
    c.append("R", [q])
    if p:
        c.append("X_ERROR", [q], p)

def _h_with_noise(c: stim.Circuit, q: int, p: float):
    c.append("H", [q])
    if p:
        c.append("DEPOLARIZE1", [q], p)

def _cx_with_noise(c: stim.Circuit, ctrl: int, tgt: int, p: float):
    c.append("CX", [ctrl, tgt])
    if p:
        c.append("DEPOLARIZE2", [ctrl, tgt], p)

def _measure_with_noise(c: stim.Circuit, q: int, p: float):
    if p:
        c.append("X_ERROR", [q], p)
    c.append("M", [q])

def _add_detector(c: stim.Circuit, offset: int = -1):
    c.append("DETECTOR", [stim.target_rec(offset)])

def measure_x_bare(c: stim.Circuit, qubits: List[int], anc: int, p: float):
    _reset(c, anc, p)
    _h_with_noise(c, anc, p)
    for q in qubits:
        _cx_with_noise(c, anc, q, p)
    _h_with_noise(c, anc, p)
    _measure_with_noise(c, anc, p)
    _add_detector(c)

def measure_z_bare(c: stim.Circuit, qubits: List[int], anc: int, p: float):
    _reset(c, anc, p)
    for q in qubits:
        _cx_with_noise(c, q, anc, p)
    _measure_with_noise(c, anc, p)
    _add_detector(c)

def measure_x_flag(c: stim.Circuit, qubits: List[int], anc: int, flag: int, p: float):
    _reset(c, flag, p)
    _reset(c, anc, p)
    _h_with_noise(c, anc, p)
    seq = [qubits[0], flag, qubits[1], qubits[2], flag, qubits[3]]
    for t in seq:
        _cx_with_noise(c, anc, t, p)
    _h_with_noise(c, anc, p)
    _measure_with_noise(c, anc, p)
    _measure_with_noise(c, flag, p)
    _add_detector(c, -2)
    _add_detector(c, -1)

def measure_z_flag(c: stim.Circuit, qubits: List[int], anc: int, flag: int, p: float):
    _reset(c, flag, p)
    _h_with_noise(c, flag, p)
    _reset(c, anc, p)
    seq = [(qubits[0], anc), (flag, anc), (qubits[1], anc), (qubits[2], anc), (flag, anc), (qubits[3], anc)]
    for ctrl, tgt in seq:
        _cx_with_noise(c, ctrl, tgt, p)
    _measure_with_noise(c, anc, p)
    _h_with_noise(c, flag, p)
    _measure_with_noise(c, flag, p)
    _add_detector(c, -2)
    _add_detector(c, -1)

def steane_bare_ancilla_circuit(p: float = 0.001) -> stim.Circuit:
    c = stim.Circuit()
    # Ensure all data qubits start in a known state so that the stabilizer
    # measurements are deterministic when deriving the detector error model.
    for q in DATA:
        _reset(c, q, p)
    for anc, qubits in zip(ANCILLAS, X_STABS):
        measure_x_bare(c, qubits, anc, p)
    for anc, qubits in zip(ANCILLAS, Z_STABS):
        measure_z_bare(c, qubits, anc, p)
    return c

def steane_single_flag_circuit(p: float = 0.001) -> stim.Circuit:
    c = stim.Circuit()
    # As with the bare-ancilla case, prepare the data qubits so that
    # subsequent measurements have well-defined outcomes in the absence of
    # noise.  Without this initialization ``detector_error_model`` complains
    # about non-deterministic detectors.
    for q in DATA:
        _reset(c, q, p)
    for anc, flag, qubits in zip(ANCILLAS, FLAGS, X_STABS):
        measure_x_flag(c, qubits, anc, flag, p)
    for anc, flag, qubits in zip(ANCILLAS, FLAGS, Z_STABS):
        measure_z_flag(c, qubits, anc, flag, p)
    return c

if __name__ == "__main__":
    print("-- Bare ancilla error model --")
    print(steane_bare_ancilla_circuit().detector_error_model())
    print("-- Single-flag error model --")
    print(steane_single_flag_circuit().detector_error_model())
