"""
Code Configuration Definitions

Centralized distance-specific constants for concatenated Steane codes.
Mirrors the C++ code_definitions.h for consistency.
"""

from dataclasses import dataclass
from typing import Dict

# Configuration space constants (same for all weight-8 stabilizers)
NUM_GAPS = 9                    # Gaps 0-8 for weight-8 stabilizer
NUM_FLAG_PLACEMENTS = 36        # C(9,2) = 36
NUM_STANDARD_PAIRS = 630        # C(36,2) = 630
NUM_INTERSECTING_PAIRS = 84     # C(9,3) = 84
NUM_FLAG_PAIRS = 714            # 630 + 84
NUM_CNOT_PERMS = 40320          # 8!
TOTAL_CONFIGS = 28788480        # 714 * 40320


@dataclass(frozen=True)
class CodeConfig:
    """Configuration for a specific code distance."""

    # Code identifier
    distance: int
    name: str
    output_prefix: str

    # Matrix dimensions
    n_qubits: int
    n_stabs: int
    n_flags: int
    h_eff_rows: int
    h_eff_cols: int

    # Search parameters
    target_distance: int
    max_distance: int

    # Configuration space (same for all, but included for completeness)
    num_gaps: int = NUM_GAPS
    num_flag_placements: int = NUM_FLAG_PLACEMENTS
    num_flag_pairs: int = NUM_FLAG_PAIRS
    num_cnot_perms: int = NUM_CNOT_PERMS
    total_configs: int = TOTAL_CONFIGS


# Distance-5 Code Configuration (4.8.8 code)
D5_CONFIG = CodeConfig(
    distance=5,
    name="D5",
    output_prefix="d5",
    n_qubits=17,
    n_stabs=8,
    n_flags=9,
    h_eff_rows=18,   # N_STABS + N_FLAGS + 1 (logical)
    h_eff_cols=80,   # N_QUBITS + N_FLAGS + N_LOCATIONS
    target_distance=5,
    max_distance=6,
)

# Distance-7 Code Configuration (4.8.8.8 code)
D7_CONFIG = CodeConfig(
    distance=7,
    name="D7",
    output_prefix="d7",
    n_qubits=31,
    n_stabs=15,
    n_flags=18,
    h_eff_rows=34,   # N_STABS + N_FLAGS + 1 (logical)
    h_eff_cols=157,  # N_QUBITS + N_FLAGS + N_LOCATIONS
    target_distance=7,
    max_distance=8,
)

# Distance-9 Code Configuration (4.8.8.8.8 code)
D9_CONFIG = CodeConfig(
    distance=9,
    name="D9",
    output_prefix="d9",
    n_qubits=49,
    n_stabs=24,
    n_flags=30,
    h_eff_rows=55,   # N_STABS + N_FLAGS + 1 (logical)
    h_eff_cols=259,  # N_QUBITS + N_FLAGS + N_LOCATIONS
    target_distance=9,
    max_distance=10,
)

# Registry of all configurations
_CONFIGS: Dict[int, CodeConfig] = {
    5: D5_CONFIG,
    7: D7_CONFIG,
    9: D9_CONFIG,
}


def get_config(distance: int) -> CodeConfig:
    """Get configuration for a specific code distance.

    Args:
        distance: Code distance (5, 7, or 9)

    Returns:
        CodeConfig for the specified distance

    Raises:
        ValueError: If distance is not supported
    """
    if distance not in _CONFIGS:
        supported = ", ".join(str(d) for d in sorted(_CONFIGS.keys()))
        raise ValueError(f"Unsupported distance {distance}. Supported: {supported}")
    return _CONFIGS[distance]


def list_supported_distances() -> list:
    """Return list of supported code distances."""
    return sorted(_CONFIGS.keys())
