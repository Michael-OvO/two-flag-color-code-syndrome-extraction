"""
D5 JSON Schema Generator for Online Monte Carlo Simulation

Generates JSON schema files consumed by the C++ d5_simulate executable.
Each schema contains Stim circuit strings for measuring all 8 D5 stabilizers
(7 weight-4 with single flags, 1 weight-8 with configurable double flags).

The schema format matches SyndromeMeasurerWithSchema in src/schema/schema.h:
    checks:            ordered parity check matrix (list of qubit lists)
    noisy_measure_x:   Stim circuit string for noisy X syndrome extraction
    noisy_measure_z:   Stim circuit string for noisy Z syndrome extraction
    ideal_measure_x:   noiseless X syndrome extraction
    ideal_measure_z:   noiseless Z syndrome extraction
    input_noise:       depolarizing noise on data qubits
"""

import json
import stim
from typing import List, Optional

# ============================================================================
# D5 Code Constants
# ============================================================================

D5_DATA_QUBITS = list(range(17))
D5_ANCILLA_QUBITS = list(range(17, 25))       # 8 ancillas (one per stabilizer)
D5_FLAG_QUBITS_W4 = list(range(25, 32))        # 7 flags for weight-4 stabilizers
D5_FLAG1_W8 = 32                                # first flag for weight-8
D5_FLAG2_W8 = 33                                # second flag for weight-8
D5_DUMMY_QUBIT = 34                             # dummy qubit for measurement padding

D5_W4_STABILIZERS = [
    [0, 1, 2, 3],
    [0, 2, 4, 5],
    [4, 5, 8, 9],
    [8, 9, 12, 13],
    [7, 11, 15, 16],
    [6, 7, 10, 11],
    [10, 11, 14, 15],
]

D5_W8_SUPPORT = [2, 3, 5, 6, 9, 10, 13, 14]


# ============================================================================
# Circuit Building Primitives (matching stim_analysis/circuits/base.py)
# ============================================================================

def _reset(circuit, qubit, error_rate):
    circuit.append("R", [qubit])
    if error_rate > 0:
        circuit.append("X_ERROR", [qubit], error_rate)


def _hadamard(circuit, qubit, error_rate):
    circuit.append("H", [qubit])
    if error_rate > 0:
        circuit.append("DEPOLARIZE1", [qubit], error_rate)


def _cnot(circuit, control, target, error_rate):
    circuit.append("CX", [control, target])
    if error_rate > 0:
        circuit.append("DEPOLARIZE2", [control, target], error_rate)


def _measure(circuit, qubit, error_rate):
    if error_rate > 0:
        circuit.append("X_ERROR", [qubit], error_rate)
    circuit.append("M", [qubit])


# ============================================================================
# Weight-4 Stabilizer Measurement (Fixed Single-Flag Protocol)
# ============================================================================

def _measure_weight4(circuit, data_qubits, ancilla, flag,
                     gate_err, meas_err, stabilizer_type):
    """Measure one weight-4 stabilizer with single-flag protocol.

    Produces 2 measurements: [ancilla, flag].
    """
    _reset(circuit, ancilla, gate_err)
    _reset(circuit, flag, gate_err)

    if stabilizer_type == "X":
        _hadamard(circuit, ancilla, gate_err)
        _cnot(circuit, ancilla, data_qubits[0], gate_err)
        _cnot(circuit, ancilla, flag, gate_err)
        _cnot(circuit, ancilla, data_qubits[1], gate_err)
        _cnot(circuit, ancilla, data_qubits[2], gate_err)
        _cnot(circuit, ancilla, flag, gate_err)
        _cnot(circuit, ancilla, data_qubits[3], gate_err)
        _hadamard(circuit, ancilla, gate_err)
    else:
        _hadamard(circuit, flag, gate_err)
        _cnot(circuit, data_qubits[0], ancilla, gate_err)
        _cnot(circuit, flag, ancilla, gate_err)
        _cnot(circuit, data_qubits[1], ancilla, gate_err)
        _cnot(circuit, data_qubits[2], ancilla, gate_err)
        _cnot(circuit, flag, ancilla, gate_err)
        _cnot(circuit, data_qubits[3], ancilla, gate_err)
        _hadamard(circuit, flag, gate_err)

    _measure(circuit, ancilla, meas_err)
    _measure(circuit, flag, meas_err)


# ============================================================================
# Weight-8 Stabilizer Measurement (Configurable Double-Flag Protocol)
# ============================================================================

def _measure_weight8(circuit, data_qubits, ancilla, flag1, flag2,
                     gate_err, meas_err, stabilizer_type,
                     flag_positions, cnot_ordering, twist_at_gap,
                     dummy_qubit: Optional[int] = None):
    """Measure one weight-8 stabilizer with configurable 2-flag protocol.

    Matches measure_weight8_stabilizer_comprehensive() from d5_flag_cnot_search.py.
    Produces 3 measurements by default: [ancilla, flag1, flag2].
    If dummy_qubit is provided, inserts a noiseless [R, M] on that qubit
    between flag1 and flag2 measurements.

    Args:
        flag_positions: [f1a, f1b, f2a, f2b] gap positions for the two flags
        cnot_ordering:  permutation of [0..7] for data qubit access order
        twist_at_gap:   gap index where flag order is swapped (None for standard)
    """
    f1a, f1b, f2a, f2b = flag_positions

    _reset(circuit, ancilla, gate_err)
    _reset(circuit, flag1, gate_err)
    _reset(circuit, flag2, gate_err)

    if stabilizer_type == "X":
        _hadamard(circuit, ancilla, gate_err)
        cx = lambda ctrl, tgt: _cnot(circuit, ctrl, tgt, gate_err)

        for i in range(8):
            _insert_flags_at_gap(cx, ancilla, flag1, flag2,
                                 f1a, f1b, f2a, f2b, i, twist_at_gap,
                                 flag_is_target=True)
            cx(ancilla, data_qubits[cnot_ordering[i]])

        # Gap 8 (after last CNOT)
        _insert_flags_at_gap(cx, ancilla, flag1, flag2,
                             f1a, f1b, f2a, f2b, 8, twist_at_gap,
                             flag_is_target=True)

        _hadamard(circuit, ancilla, gate_err)

    else:  # Z
        _hadamard(circuit, flag1, gate_err)
        _hadamard(circuit, flag2, gate_err)
        cx = lambda ctrl, tgt: _cnot(circuit, ctrl, tgt, gate_err)

        for i in range(8):
            _insert_flags_at_gap(cx, ancilla, flag1, flag2,
                                 f1a, f1b, f2a, f2b, i, twist_at_gap,
                                 flag_is_target=False)
            cx(data_qubits[cnot_ordering[i]], ancilla)

        _insert_flags_at_gap(cx, ancilla, flag1, flag2,
                             f1a, f1b, f2a, f2b, 8, twist_at_gap,
                             flag_is_target=False)

        _hadamard(circuit, flag1, gate_err)
        _hadamard(circuit, flag2, gate_err)

    _measure(circuit, ancilla, meas_err)
    _measure(circuit, flag1, meas_err)
    if dummy_qubit is not None:
        # Keep dummy noiseless so it never carries syndrome information.
        circuit.append("R", [dummy_qubit])
        circuit.append("M", [dummy_qubit])
    _measure(circuit, flag2, meas_err)


def _insert_flags_at_gap(cx, ancilla, flag1, flag2,
                         f1a, f1b, f2a, f2b, gap, twist_at_gap,
                         flag_is_target):
    """Insert flag CNOTs at a given gap position.

    For X stabilizers: ancilla is control, flag is target (flag_is_target=True)
    For Z stabilizers: flag is control, ancilla is target (flag_is_target=False)

    Standard order at gap: f1a, f1b, f2a, f2b
    Twisted order at gap:  f1a, f2a, f2b, f1b
    """
    def apply_flag(flag):
        if flag_is_target:
            cx(ancilla, flag)
        else:
            cx(flag, ancilla)

    twisted = (twist_at_gap is not None and gap == twist_at_gap)

    if twisted:
        if f1a == gap:
            apply_flag(flag1)
        if f2a == gap:
            apply_flag(flag2)
        if f2b == gap:
            apply_flag(flag2)
        if f1b == gap:
            apply_flag(flag1)
    else:
        if f1a == gap:
            apply_flag(flag1)
        if f1b == gap:
            apply_flag(flag1)
        if f2a == gap:
            apply_flag(flag2)
        if f2b == gap:
            apply_flag(flag2)


# ============================================================================
# Full Measurement Circuit Builder
# ============================================================================

def build_measurement_circuit(
    cnot_order: List[int],
    flag1_gaps: List[int],
    flag2_gaps: List[int],
    twist_gap: Optional[int],
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str,
) -> stim.Circuit:
    """Build one-axis measurement circuit for all 8 D5 stabilizers.

    Measures stabilizers 0-6 (weight-4, single-flag, 2 measurements each)
    then stabilizer 7 (weight-8, 2-flag, 4 measurements including dummy).

    Total: 18 measurements per call (must be even for time decoder compatibility).

    The TwoTailedSFA time decoder processes syndrome vectors by pairs,
    assuming alternating syndrome/flag bits. The per-axis order used here is:
      [syn0,f0, syn1,f1, ..., syn6,f6, syn7,f7a, dummy, f7b]
    so even positions are generator bits and odd positions are flag bits.
    The dummy measurement (always 0) prevents odd-length alignment issues.
    """
    circuit = stim.Circuit()

    # Weight-4 stabilizers (indices 0-6)
    for i in range(7):
        _measure_weight4(
            circuit,
            data_qubits=D5_W4_STABILIZERS[i],
            ancilla=D5_ANCILLA_QUBITS[i],
            flag=D5_FLAG_QUBITS_W4[i],
            gate_err=gate_error_rate,
            meas_err=measurement_error_rate,
            stabilizer_type=stabilizer_type,
        )

    # Weight-8 stabilizer (index 7)
    flag_positions = flag1_gaps + flag2_gaps
    _measure_weight8(
        circuit,
        data_qubits=D5_W8_SUPPORT,
        ancilla=D5_ANCILLA_QUBITS[7],
        flag1=D5_FLAG1_W8,
        flag2=D5_FLAG2_W8,
        gate_err=gate_error_rate,
        meas_err=measurement_error_rate,
        stabilizer_type=stabilizer_type,
        flag_positions=flag_positions,
        cnot_ordering=cnot_order,
        twist_at_gap=twist_gap,
        dummy_qubit=D5_DUMMY_QUBIT,
    )

    return circuit


# ============================================================================
# Schema Generation
# ============================================================================

def _filter_ticks(circuit_str: str) -> str:
    """Remove TICK instructions from a Stim circuit string."""
    return "\n".join(
        line for line in circuit_str.strip().split("\n")
        if "TICK" not in line
    )


def generate_d5_schema(
    cnot_order: List[int],
    flag1_gaps: List[int],
    flag2_gaps: List[int],
    twist_gap: Optional[int],
    error_rate: float,
) -> dict:
    """Generate a JSON schema dict for one D5 config at one error rate.

    The schema is consumed by SyndromeMeasurerWithSchema in the C++ engine.
    """
    # Noisy circuits (used during repeated syndrome extraction)
    noisy_x = build_measurement_circuit(
        cnot_order, flag1_gaps, flag2_gaps, twist_gap,
        gate_error_rate=error_rate,
        measurement_error_rate=error_rate,
        stabilizer_type="X",
    )
    noisy_z = build_measurement_circuit(
        cnot_order, flag1_gaps, flag2_gaps, twist_gap,
        gate_error_rate=error_rate,
        measurement_error_rate=error_rate,
        stabilizer_type="Z",
    )

    # Ideal circuits (used for final noiseless measurement)
    ideal_x = build_measurement_circuit(
        cnot_order, flag1_gaps, flag2_gaps, twist_gap,
        gate_error_rate=0.0,
        measurement_error_rate=0.0,
        stabilizer_type="X",
    )
    ideal_z = build_measurement_circuit(
        cnot_order, flag1_gaps, flag2_gaps, twist_gap,
        gate_error_rate=0.0,
        measurement_error_rate=0.0,
        stabilizer_type="Z",
    )

    # Input noise: depolarize all data qubits
    input_noise = stim.Circuit()
    if error_rate > 0:
        input_noise.append("DEPOLARIZE1", D5_DATA_QUBITS, error_rate)

    # Build checks field: ordered parity check matrix
    # Weight-8 data qubits reordered by cnot_order
    w8_ordering = [D5_W8_SUPPORT[cnot_order[i]] for i in range(8)]
    checks = list(D5_W4_STABILIZERS) + [w8_ordering]

    return {
        "checks": checks,
        "noisy_measure_x": _filter_ticks(str(noisy_x)),
        "noisy_measure_z": _filter_ticks(str(noisy_z)),
        "ideal_measure_x": _filter_ticks(str(ideal_x)),
        "ideal_measure_z": _filter_ticks(str(ideal_z)),
        "input_noise": _filter_ticks(str(input_noise)),
    }


def write_schema(schema: dict, path: str) -> None:
    """Write a schema dict to a JSON file."""
    with open(path, "w") as f:
        json.dump(schema, f, sort_keys=True)


# ============================================================================
# Multi-Config Batch Schema Generation
# ============================================================================

def generate_single_config_entry(
    cnot_order: List[int],
    flag1_gaps: List[int],
    flag2_gaps: List[int],
    twist_gap: Optional[int],
    config_index: int,
    error_rates: List[float],
) -> dict:
    """Generate one config entry for a multi-config batch schema.

    Builds ideal circuits once (error-rate-independent), then generates
    noisy circuits for each error rate. Returns a dict matching the
    multi-config JSON schema.
    """
    # Ideal circuits (built once, shared across all error rates)
    ideal_x = build_measurement_circuit(
        cnot_order, flag1_gaps, flag2_gaps, twist_gap,
        gate_error_rate=0.0, measurement_error_rate=0.0,
        stabilizer_type="X",
    )
    ideal_z = build_measurement_circuit(
        cnot_order, flag1_gaps, flag2_gaps, twist_gap,
        gate_error_rate=0.0, measurement_error_rate=0.0,
        stabilizer_type="Z",
    )

    # Parity check matrix (reordered by cnot_order for weight-8)
    w8_ordering = [D5_W8_SUPPORT[cnot_order[i]] for i in range(8)]
    checks = list(D5_W4_STABILIZERS) + [w8_ordering]

    # Noisy circuits per error rate
    noisy_circuits = {}
    for p in error_rates:
        noisy_x = build_measurement_circuit(
            cnot_order, flag1_gaps, flag2_gaps, twist_gap,
            gate_error_rate=p, measurement_error_rate=p,
            stabilizer_type="X",
        )
        noisy_z = build_measurement_circuit(
            cnot_order, flag1_gaps, flag2_gaps, twist_gap,
            gate_error_rate=p, measurement_error_rate=p,
            stabilizer_type="Z",
        )
        input_noise = stim.Circuit()
        if p > 0:
            input_noise.append("DEPOLARIZE1", D5_DATA_QUBITS, p)

        noisy_circuits[str(p)] = {
            "noisy_measure_x": _filter_ticks(str(noisy_x)),
            "noisy_measure_z": _filter_ticks(str(noisy_z)),
            "input_noise": _filter_ticks(str(input_noise)),
        }

    return {
        "config_index": config_index,
        "cnot_order": list(cnot_order),
        "flag1_gaps": list(flag1_gaps),
        "flag2_gaps": list(flag2_gaps),
        "twist_gap": twist_gap if twist_gap is not None else -1,
        "checks": checks,
        "ideal_measure_x": _filter_ticks(str(ideal_x)),
        "ideal_measure_z": _filter_ticks(str(ideal_z)),
        "noisy_circuits": noisy_circuits,
    }


def generate_batch_schema(
    configs,
    error_rates: List[float],
    start_index: int = 0,
    count: Optional[int] = None,
    source_csv: str = "",
) -> dict:
    """Generate a multi-config batch schema from a list of config dicts.

    Args:
        configs: List of config dicts with keys: cnot_order, flag1_gaps,
                 flag2_gaps, twist_gap, and optionally config_index.
        error_rates: List of physical error rates to include.
        start_index: Starting index in configs list.
        count: Number of configs to process (None = all remaining).
        source_csv: Source CSV filename for metadata.

    Returns:
        Batch schema dict with metadata and configs array.
    """
    end_index = start_index + count if count is not None else len(configs)
    end_index = min(end_index, len(configs))
    configs_slice = configs[start_index:end_index]

    entries = []
    for i, cfg in enumerate(configs_slice):
        config_index = cfg.get("config_index", start_index + i)
        entry = generate_single_config_entry(
            cnot_order=list(cfg["cnot_order"]),
            flag1_gaps=list(cfg["flag1_gaps"]),
            flag2_gaps=list(cfg["flag2_gaps"]),
            twist_gap=cfg.get("twist_gap", None),
            config_index=config_index,
            error_rates=error_rates,
        )
        entries.append(entry)

    return {
        "metadata": {
            "source_csv": source_csv,
            "start_index": start_index,
            "count": len(entries),
            "error_rates": error_rates,
        },
        "configs": entries,
    }


def write_batch_schema(schema: dict, path: str) -> None:
    """Write a batch schema dict to a JSON file."""
    with open(path, "w") as f:
        json.dump(schema, f)
