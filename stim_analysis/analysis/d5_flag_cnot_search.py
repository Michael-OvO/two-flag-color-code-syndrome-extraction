import stim
from typing import List, Dict, Tuple, Optional
import itertools
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from circuits.d5_circuits import *
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing
import signal
import argparse
import shutil
import hashlib
from dataclasses import dataclass
from collections import deque

# Configuration constants
DEFAULT_CHUNK_SIZE = 500000
DEFAULT_CHECKPOINT_FILE = "d5_checkpoint.json"
DEFAULT_OUTPUT_FILE = "d5_results.json"
MIN_CHUNK_SIZE = 100
MAX_CHUNK_SIZE = 1000000
CHECKPOINT_BACKUP_COUNT = 3
PROGRESS_UPDATE_INTERVAL = 10000
AUTO_SAVE_INTERVAL = 300  # seconds

# Global state for signal handling
INTERRUPT_RECEIVED = False
LAST_AUTO_SAVE = time.time()


@dataclass
class Configuration:
    """Test configuration with flag positions and CNOT ordering."""
    flag_positions: Tuple[int, ...]
    cnot_ordering: Tuple[int, ...]
    
    def to_string(self) -> str:
        return f"flags{list(self.flag_positions)}_cnot{list(self.cnot_ordering)}"
    
    @classmethod
    def from_string(cls, config_str: str) -> 'Configuration':
        flag_part = config_str.split('_cnot')[0].replace('flags', '')
        cnot_part = config_str.split('_cnot')[1]
        return cls(
            flag_positions=tuple(eval(flag_part)),
            cnot_ordering=tuple(eval(cnot_part))
        )


@dataclass
class TestResult:
    """Result from testing a configuration."""
    config_str: str
    distance: int
    execution_time: float
    error_message: Optional[str] = None


class ProgressTracker:
    """Tracks progress with rolling average for ETA calculation."""
    
    def __init__(self, total_configs: int, initial_completed: int = 0):
        self.total_configs = total_configs
        self.completed = initial_completed
        self.start_time = time.time()
        self.recent_rates = deque(maxlen=100)
        self.last_update_time = time.time()
        self.last_update_count = initial_completed
    
    def update(self, new_completed: int) -> Dict[str, any]:
        """Update progress and calculate statistics."""
        current_time = time.time()
        
        time_delta = current_time - self.last_update_time
        count_delta = new_completed - self.last_update_count
        
        if time_delta > 0:
            instant_rate = count_delta / time_delta
            self.recent_rates.append(instant_rate)
        
        self.completed = new_completed
        self.last_update_time = current_time
        self.last_update_count = new_completed
        
        elapsed = current_time - self.start_time
        overall_rate = (self.completed - self.last_update_count) / elapsed if elapsed > 0 else 0
        
        if self.recent_rates:
            avg_rate = sum(self.recent_rates) / len(self.recent_rates)
        else:
            avg_rate = overall_rate
        
        remaining = self.total_configs - self.completed
        eta_seconds = remaining / avg_rate if avg_rate > 0 else 0
        
        return {
            'completed': self.completed,
            'total': self.total_configs,
            'percentage': 100 * self.completed / self.total_configs,
            'elapsed_seconds': elapsed,
            'eta_seconds': eta_seconds,
            'rate': avg_rate,
            'remaining': remaining
        }


def validate_configuration(flag_positions: List[int], cnot_ordering: List[int]) -> bool:
    """
    Validate configuration parameters.
    
    Args:
        flag_positions: Exactly 4 gap indices for flag placements (duplicates allowed).
            Gaps are numbered 0..8 for an 8-CNOT sequence:
              - 0..7: before CNOT i
              - 8: after the last CNOT
        cnot_ordering: Permutation of [0,1,2,3,4,5,6,7]
    
    Returns:
        True if valid, False otherwise
    """
    if len(flag_positions) != 4:
        return False
    # Allow duplicate gaps and allow the trailing gap 8
    if not all(0 <= pos <= 8 for pos in flag_positions):
        return False
    
    if len(cnot_ordering) != 8:
        return False
    if set(cnot_ordering) != set(range(8)):
        return False
    
    return True


def calculate_checkpoint_hash(data: Dict) -> str:
    """Calculate SHA256 hash for checkpoint verification."""
    data_copy = data.copy()
    if 'checkpoint_info' in data_copy:
        info_copy = data_copy['checkpoint_info'].copy()
        info_copy.pop('created_at', None)
        info_copy.pop('last_updated', None)
        data_copy['checkpoint_info'] = info_copy
    
    data_str = json.dumps(data_copy, sort_keys=True)
    return hashlib.sha256(data_str.encode()).hexdigest()


def save_checkpoint(
    checkpoint_data: Dict,
    checkpoint_file: str = DEFAULT_CHECKPOINT_FILE,
    with_verification: bool = True
) -> None:
    """Save checkpoint with atomic write and optional verification."""
    temp_file = f"{checkpoint_file}.tmp"
    
    if with_verification:
        checkpoint_data['checksum'] = calculate_checkpoint_hash(checkpoint_data)
    
    try:
        with open(temp_file, 'w') as f:
            json.dump(checkpoint_data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
    except Exception as e:
        print(f"Error writing checkpoint: {e}")
        return
    
    # Rotate backups
    if os.path.exists(checkpoint_file):
        for i in range(CHECKPOINT_BACKUP_COUNT - 1, 0, -1):
            old_backup = f"{checkpoint_file}.bak{i}"
            new_backup = f"{checkpoint_file}.bak{i+1}"
            if os.path.exists(old_backup):
                shutil.move(old_backup, new_backup)
        shutil.copy2(checkpoint_file, f"{checkpoint_file}.bak1")
    
    os.rename(temp_file, checkpoint_file)
    print(f"Checkpoint saved: {checkpoint_file}")


def load_checkpoint(
    checkpoint_file: str = DEFAULT_CHECKPOINT_FILE,
    verify: bool = True
) -> Optional[Dict]:
    """Load checkpoint with optional verification."""
    if not os.path.exists(checkpoint_file):
        return None
    
    def try_load(filename: str) -> Optional[Dict]:
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            if verify and 'checksum' in data:
                expected_checksum = data.pop('checksum')
                actual_checksum = calculate_checkpoint_hash(data)
                if expected_checksum != actual_checksum:
                    print(f"Checksum mismatch in {filename}")
                    return None
                data['checksum'] = expected_checksum
            
            required_keys = ['checkpoint_info', 'completed_configs']
            if all(key in data for key in required_keys):
                return data
            else:
                print(f"Invalid checkpoint structure in {filename}")
                return None
                
        except Exception as e:
            print(f"Error loading {filename}: {e}")
            return None
    
    checkpoint_data = try_load(checkpoint_file)
    if checkpoint_data:
        print(f"Loaded checkpoint from {checkpoint_file}")
        return checkpoint_data
    
    for i in range(1, CHECKPOINT_BACKUP_COUNT + 1):
        backup_file = f"{checkpoint_file}.bak{i}"
        if os.path.exists(backup_file):
            print(f"Attempting backup {i}...")
            checkpoint_data = try_load(backup_file)
            if checkpoint_data:
                print(f"Loaded from backup: {backup_file}")
                return checkpoint_data
    
    return None


def show_checkpoint_status(checkpoint_file: str = DEFAULT_CHECKPOINT_FILE) -> None:
    """Display checkpoint status."""
    checkpoint = load_checkpoint(checkpoint_file)
    
    if checkpoint is None:
        print("No checkpoint found.")
        return
    
    info = checkpoint['checkpoint_info']
    completed_count = len(checkpoint['completed_configs'])
    
    print("\nCHECKPOINT STATUS")
    print("-" * 60)
    print(f"Configurations completed: {info['total_completed']:,}")
    print(f"Unique configurations: {completed_count:,}")
    print(f"Last chunk: {info.get('chunk_num', 'N/A')}")
    
    elapsed = info.get('elapsed_time', 0)
    print(f"Elapsed time: {elapsed/3600:.1f} hours")
    
    if 'parameters' in info:
        params = info['parameters']
        print(f"\nParameters:")
        print(f"  CNOT orderings: {params.get('max_cnot_orderings', 'ALL')}")
        print(f"  Chunk size: {params.get('chunk_size', 'N/A'):,}")
        print(f"  Workers: {params.get('max_workers', 'N/A')}")
    
    if 'total_configurations' in info:
        total = info['total_configurations']
        completed = info['total_completed']
        if completed > 0 and elapsed > 0:
            rate = completed / elapsed
            remaining = total - completed
            eta = remaining / rate
            print(f"\nProgress: {completed:,}/{total:,} ({100*completed/total:.2f}%)")
            print(f"Rate: {rate:.1f} configs/second")
            print(f"ETA: {eta/3600:.1f} hours")
    
    print(f"\nCreated: {time.ctime(info.get('created_at', 0))}")
    print(f"Updated: {time.ctime(info.get('last_updated', 0))}")
    
    if 'checksum' in checkpoint:
        print(f"Checksum verified: {checkpoint['checksum'][:16]}...")


def signal_handler(_signum: int, _frame) -> None:
    """Handle interrupt signal."""
    global INTERRUPT_RECEIVED
    if INTERRUPT_RECEIVED:
        print("\nForce quit.")
        sys.exit(1)
    
    INTERRUPT_RECEIVED = True
    print("\nInterrupt received. Saving checkpoint...")
    print("Press Ctrl+C again to force quit")


def measure_weight8_stabilizer_comprehensive(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag1: int,
    flag2: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = 'X',
    flag_positions: List[int] = [1, 5, 3, 7],
    cnot_ordering: List[int] = [0, 1, 2, 3, 4, 5, 6, 7],
    twist_at_gap: Optional[int] = None
) -> None:
    """
    Measure weight-8 stabilizer with configurable flag placement and CNOT ordering.

    Args:
        circuit: Quantum circuit
        data_qubits: List of 8 data qubits
        ancilla: Ancilla qubit for syndrome
        flag1, flag2: Flag qubits
        gate_error_rate: Gate error probability
        measurement_error_rate: Measurement error probability
        stabilizer_type: 'X' or 'Z'
        flag_positions: [d1, d2, d3, d4] where flags follow data qubits d1,d2 (flag1) and d3,d4 (flag2)
        cnot_ordering: Permutation specifying data qubit access order
        twist_at_gap: If specified, swap flag order at this gap (for intersecting pairs)
    """
    if not validate_configuration(flag_positions, cnot_ordering):
        raise ValueError("Invalid configuration")
    
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)
    
    # Preserve duplicate gaps: apply both toggles if a flag has the same gap twice
    # Gaps are 0..8 (0..7 before CNOT i, 8 after last CNOT)
    f1a = flag_positions[0] if len(flag_positions) >= 1 else None
    f1b = flag_positions[1] if len(flag_positions) >= 2 else None
    f2a = flag_positions[2] if len(flag_positions) >= 3 else None
    f2b = flag_positions[3] if len(flag_positions) >= 4 else None

    if stabilizer_type == 'X':
        # X stabilizer: H on ancilla; CNOTs ancilla -> (flags/data)
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        for i in range(8):
            # Insert flag toggles before the i-th data CNOT
            # Standard order: f1a, f1b, f2a, f2b
            # Twisted order at twist_at_gap: f1a, f2a, f2b, f1b (swap middle two)
            if twist_at_gap is not None and i == twist_at_gap:
                # Twisted order: apply f2 before f1 at the intersection
                if f1a is not None and i == f1a:
                    cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
                if f2a is not None and i == f2a:
                    cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
                if f2b is not None and i == f2b:
                    cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
                if f1b is not None and i == f1b:
                    cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
            else:
                # Standard order
                if f1a is not None and i == f1a:
                    cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
                if f1b is not None and i == f1b:
                    cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
                if f2a is not None and i == f2a:
                    cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
                if f2b is not None and i == f2b:
                    cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)

            # Apply ancilla -> data CNOT in specified order
            k = cnot_ordering[i]
            cnot_with_noise(circuit, ancilla, data_qubits[k], gate_error_rate)

        # Flags after the final CNOT (gap 8), duplicates applied
        if twist_at_gap == 8:
            # Twisted order at gap 8
            if f1a == 8:
                cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
            if f2a == 8:
                cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
            if f2b == 8:
                cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
            if f1b == 8:
                cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
        else:
            # Standard order at gap 8
            if f1a == 8:
                cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
            if f1b == 8:
                cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
            if f2a == 8:
                cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
            if f2b == 8:
                cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)

        hadamard_with_noise(circuit, ancilla, gate_error_rate)

    else:
        # Z stabilizer: H on flags; CNOTs (flags/data) -> ancilla
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

        for i in range(8):
            # Insert flag toggles before the i-th data CNOT
            # Standard order: f1a, f1b, f2a, f2b
            # Twisted order at twist_at_gap: f1a, f2a, f2b, f1b (swap middle two)
            if twist_at_gap is not None and i == twist_at_gap:
                # Twisted order: apply f2 before f1 at the intersection
                if f1a is not None and i == f1a:
                    cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
                if f2a is not None and i == f2a:
                    cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
                if f2b is not None and i == f2b:
                    cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
                if f1b is not None and i == f1b:
                    cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
            else:
                # Standard order
                if f1a is not None and i == f1a:
                    cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
                if f1b is not None and i == f1b:
                    cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
                if f2a is not None and i == f2a:
                    cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
                if f2b is not None and i == f2b:
                    cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

            # Apply data -> ancilla CNOT in specified order
            k = cnot_ordering[i]
            cnot_with_noise(circuit, data_qubits[k], ancilla, gate_error_rate)

        # Flags after the final CNOT (gap 8), duplicates applied
        if twist_at_gap == 8:
            # Twisted order at gap 8
            if f1a == 8:
                cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
            if f2a == 8:
                cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
            if f2b == 8:
                cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
            if f1b == 8:
                cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        else:
            # Standard order at gap 8
            if f1a == 8:
                cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
            if f1b == 8:
                cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
            if f2a == 8:
                cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
            if f2b == 8:
                cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def _measure_weight4_consistent(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = 'X'
) -> None:
    """Weight-4 check with correct CNOT directions for X vs Z, and a single flag toggle pair."""
    # use the same helpers imported from circuits.d5_circuits:
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag, gate_error_rate)

    if stabilizer_type == 'X':
        # ancilla as control (correct for X); no H on flag
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        # Example sequence ancilla→(d0,flag,d1,d2,flag,d3).
        cnot_with_noise(circuit, ancilla, data_qubits[0], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[1], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[2], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[3], gate_error_rate)

        hadamard_with_noise(circuit, ancilla, gate_error_rate)

    else:  # 'Z'
        # flags in X-basis; couplings flow into ancilla
        hadamard_with_noise(circuit, flag, gate_error_rate)

        cnot_with_noise(circuit, data_qubits[0], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[1], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[2], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[3], ancilla, gate_error_rate)

        hadamard_with_noise(circuit, flag, gate_error_rate)

    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag, measurement_error_rate)


def create_circuit_with_comprehensive_config(
    flag_positions: List[int],
    cnot_ordering: List[int],
    error_rate: float = 0.001,
    twist_at_gap: Optional[int] = None
) -> stim.Circuit:
    """
    Build a full D5 round with:
      - X rounds: ancilla→data/flag
      - Z rounds: data/flag→ancilla
      - weight-8 measured by the configurable builder you already have

    Args:
        flag_positions: List of 4 gap positions for flag insertions
        cnot_ordering: CNOT permutation (0-7)
        error_rate: Physical error rate
        twist_at_gap: If specified, swap flag order at this gap (for intersecting pairs)
    """
    import circuits.d5_circuits as d5_circuits

    # Save originals
    orig_w8 = d5_circuits.measure_weight8_stabilizer_2flag
    # Your d5_circuits likely exposes one of these names; adjust the attribute to your actual file:
    orig_w4 = getattr(d5_circuits, 'measure_weight4_stabilizer_single_flag', None)

    def custom_weight8(circuit, data_qubits, ancilla, flag1, flag2,
                       gate_error_rate, measurement_error_rate, stabilizer_type):
        return measure_weight8_stabilizer_comprehensive(
            circuit, data_qubits, ancilla, flag1, flag2,
            gate_error_rate, measurement_error_rate, stabilizer_type,
            flag_positions=flag_positions,
            cnot_ordering=cnot_ordering,
            twist_at_gap=twist_at_gap
        )

    # Monkey-patch both builders consistently
    d5_circuits.measure_weight8_stabilizer_2flag = custom_weight8
    if orig_w4 is not None:
        d5_circuits.measure_weight4_stabilizer_single_flag = _measure_weight4_consistent

    try:
        circuit = create_d5_circuit_level_2flag(error_rate, measurement_error=True, initial_observable=False)
    finally:
        # Restore originals
        d5_circuits.measure_weight8_stabilizer_2flag = orig_w8
        if orig_w4 is not None:
            d5_circuits.measure_weight4_stabilizer_single_flag = orig_w4

    return circuit


def test_single_configuration(config: Tuple[Tuple[int, ...], Tuple[int, ...]]) -> TestResult:
    """Test a single configuration."""
    flag_positions, cnot_ordering = config
    config_str = f"flags{list(flag_positions)}_cnot{list(cnot_ordering)}"
    
    try:
        start_time = time.time()
        
        if not validate_configuration(list(flag_positions), list(cnot_ordering)):
            return TestResult(
                config_str=config_str,
                distance=-1,
                execution_time=0.0,
                error_message="Invalid configuration"
            )
        
        circuit = create_circuit_with_comprehensive_config(
            list(flag_positions), 
            list(cnot_ordering)
        )
        distance = compute_distance(circuit)
        execution_time = time.time() - start_time
        
        return TestResult(
            config_str=config_str,
            distance=distance,
            execution_time=execution_time
        )
        
    except Exception as e:
        return TestResult(
            config_str=config_str,
            distance=-1,
            execution_time=0.0,
            error_message=str(e)
        )


def generate_flag_position_combinations() -> List[Tuple[int, ...]]:
    """Generate all flag position combinations (C(8,4) * C(4,2) = 420 total)."""
    flag_combinations = []
    
    for positions in itertools.combinations(range(8), 4):
        for flag1_pair in itertools.combinations(positions, 2):
            flag2_pair = tuple(p for p in positions if p not in flag1_pair)
            flag_positions = tuple(list(flag1_pair) + list(flag2_pair))
            flag_combinations.append(flag_positions)
    
    return flag_combinations


def generate_cnot_orderings(sample_size: Optional[int] = None, seed: Optional[int] = None) -> List[Tuple[int, ...]]:
    """
    Generate CNOT orderings (permutations of 0-7).
    
    Args:
        sample_size: Number to sample (None for all 40,320)
        seed: Random seed for reproducible sampling
    
    Returns:
        List of CNOT ordering tuples
    """
    if sample_size is None:
        return list(itertools.permutations(range(8)))
    else:
        import random
        if seed is not None:
            random.seed(seed)
        
        all_perms = list(itertools.permutations(range(8)))
        sample_count = min(sample_size, len(all_perms))
        return random.sample(all_perms, sample_count)


def should_auto_save(last_save_time: float) -> bool:
    """Check if auto-save interval has elapsed."""
    return time.time() - last_save_time >= AUTO_SAVE_INTERVAL


def run_comprehensive_analysis(
    max_cnot_orderings: Optional[int] = 1000,
    max_workers: Optional[int] = None,
    output_file: str = DEFAULT_OUTPUT_FILE,
    save_best_circuits: bool = True,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    resume: bool = False,
    checkpoint_interval: int = 1,
    random_seed: Optional[int] = None,
    validate_only: bool = False
):
    """
    Run analysis of distance 5 code with varying flag positions and CNOT orderings.
    
    Args:
        max_cnot_orderings: Maximum CNOT orderings to test (None for all 40,320)
        max_workers: Number of parallel workers
        output_file: Output file for results
        save_best_circuits: Whether to save circuit diagrams
        chunk_size: Configurations per chunk
        resume: Resume from checkpoint
        checkpoint_interval: Save checkpoint every N chunks
        random_seed: Seed for CNOT ordering sampling
        validate_only: Run minimal validation test
    
    Returns:
        Dictionary of results
    """
    global INTERRUPT_RECEIVED, LAST_AUTO_SAVE
    
    signal.signal(signal.SIGINT, signal_handler)
    
    print("\nDISTANCE 5 ANALYSIS")
    print("-" * 60)
    
    print("Generating configuration space...")
    flag_combinations = generate_flag_position_combinations()
    cnot_orderings = generate_cnot_orderings(sample_size=max_cnot_orderings, seed=random_seed)
    
    print(f"Flag combinations: {len(flag_combinations)}")
    print(f"CNOT orderings: {len(cnot_orderings)}")
    
    total_configs = len(flag_combinations) * len(cnot_orderings)
    print(f"Total configurations: {total_configs:,}")
    
    if validate_only:
        print("\nValidation mode - testing small subset")
        flag_combinations = flag_combinations[:2]
        cnot_orderings = cnot_orderings[:3]
        total_configs = len(flag_combinations) * len(cnot_orderings)
        chunk_size = 2
        print(f"Reduced to {total_configs} configurations")
    
    chunk_size = min(max(chunk_size, MIN_CHUNK_SIZE), MAX_CHUNK_SIZE)
    total_chunks = (total_configs + chunk_size - 1) // chunk_size
    print(f"Processing in {total_chunks} chunks of {chunk_size:,} configurations")
    
    if max_workers is None:
        max_workers = min(multiprocessing.cpu_count() - 1, 32)
    print(f"Using {max_workers} workers")
    
    completed_configs = set()
    checkpoint_data = None
    initial_elapsed = 0
    resume_chunk = 0
    
    if resume and not validate_only:
        checkpoint_data = load_checkpoint()
        if checkpoint_data:
            completed_configs = set(checkpoint_data['completed_configs'].keys())
            info = checkpoint_data['checkpoint_info']
            initial_elapsed = info.get('elapsed_time', 0)
            resume_chunk = info.get('chunk_num', 0)
            
            print(f"\nResuming from checkpoint:")
            print(f"  Completed: {len(completed_configs):,}")
            print(f"  Starting chunk: {resume_chunk + 1}/{total_chunks}")
            print(f"  Previous runtime: {initial_elapsed/3600:.1f} hours")
    
    all_results = {}
    all_distances = []
    start_time = time.time()
    LAST_AUTO_SAVE = time.time()
    total_completed = len(completed_configs) if resume else 0
    
    progress = ProgressTracker(total_configs, total_completed)
    
    all_configs = [(flag_pos, cnot_ord) 
                   for flag_pos in flag_combinations 
                   for cnot_ord in cnot_orderings]
    
    print("\nPress Ctrl+C to interrupt and save checkpoint")
    print("-" * 60)
    
    chunk_num = resume_chunk
    config_index = resume_chunk * chunk_size
    
    while config_index < len(all_configs) and not INTERRUPT_RECEIVED:
        chunk_num += 1
        chunk_start_time = time.time()
        
        print(f"\nChunk {chunk_num}/{total_chunks}")
        
        current_chunk = []
        chunk_end = min(config_index + chunk_size, len(all_configs))
        
        for i in range(config_index, chunk_end):
            config = all_configs[i]
            flag_pos, cnot_ord = config
            config_str = f"flags{list(flag_pos)}_cnot{list(cnot_ord)}"
            
            if config_str not in completed_configs:
                current_chunk.append(config)
        
        config_index = chunk_end
        
        if not current_chunk:
            print(f"  Chunk {chunk_num}: Already completed")
            continue
        
        print(f"  Testing {len(current_chunk)} configurations...")
        
        chunk_results = {}
        chunk_distances = []
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            future_to_config = {
                executor.submit(test_single_configuration, config): config 
                for config in current_chunk
            }
            
            chunk_completed = 0
            for future in as_completed(future_to_config):
                result = future.result()
                
                chunk_results[result.config_str] = {
                    'distance': result.distance,
                    'execution_time': result.execution_time
                }
                
                if result.error_message:
                    chunk_results[result.config_str]['error'] = result.error_message
                
                if result.distance > 0:
                    chunk_distances.append(result.distance)
                
                chunk_completed += 1
                total_completed += 1
                completed_configs.add(result.config_str)
                
                if total_completed % 100 == 0:
                    stats = progress.update(total_completed)
                    if total_completed % PROGRESS_UPDATE_INTERVAL == 0:
                        print(f"  Progress: {stats['completed']:,}/{stats['total']:,} "
                              f"({stats['percentage']:.1f}%) "
                              f"Rate: {stats['rate']:.0f}/s "
                              f"ETA: {stats['eta_seconds']/60:.0f} min")
                
                if should_auto_save(LAST_AUTO_SAVE):
                    print("  Auto-saving checkpoint...")
                    checkpoint_data = {
                        'checkpoint_info': {
                            'total_completed': total_completed,
                            'total_configurations': total_configs,
                            'chunk_num': chunk_num,
                            'elapsed_time': time.time() - start_time + initial_elapsed,
                            'created_at': checkpoint_data['checkpoint_info']['created_at'] if checkpoint_data else time.time(),
                            'last_updated': time.time(),
                            'parameters': {
                                'max_cnot_orderings': max_cnot_orderings,
                                'chunk_size': chunk_size,
                                'max_workers': max_workers,
                                'random_seed': random_seed
                            }
                        },
                        'completed_configs': {config: True for config in completed_configs}
                    }
                    save_checkpoint(checkpoint_data)
                    LAST_AUTO_SAVE = time.time()
        
        all_results.update(chunk_results)
        all_distances.extend(chunk_distances)
        
        chunk_time = time.time() - chunk_start_time
        if chunk_distances:
            print(f"  Chunk {chunk_num} completed in {chunk_time:.1f}s")
            print(f"  Max distance: {max(chunk_distances)}")
            print(f"  Mean distance: {sum(chunk_distances)/len(chunk_distances):.2f}")
        
        if chunk_num % checkpoint_interval == 0 or INTERRUPT_RECEIVED:
            checkpoint_data = {
                'checkpoint_info': {
                    'total_completed': total_completed,
                    'total_configurations': total_configs,
                    'chunk_num': chunk_num,
                    'elapsed_time': time.time() - start_time + initial_elapsed,
                    'created_at': checkpoint_data['checkpoint_info']['created_at'] if checkpoint_data else time.time(),
                    'last_updated': time.time(),
                    'parameters': {
                        'max_cnot_orderings': max_cnot_orderings,
                        'chunk_size': chunk_size,
                        'max_workers': max_workers,
                        'random_seed': random_seed
                    }
                },
                'completed_configs': {config: True for config in completed_configs}
            }
            save_checkpoint(checkpoint_data)
        
        save_results_to_file(all_results, output_file, {
            'total_configurations': total_configs,
            'completed_configurations': total_completed,
            'chunk_size': chunk_size,
            'max_workers': max_workers,
            'random_seed': random_seed,
            'last_updated': time.time()
        })
        
        if INTERRUPT_RECEIVED:
            print("\nProcessing interrupted. Checkpoint saved.")
            print(f"Resume with: python {sys.argv[0]} --resume")
            sys.exit(0)
    
    print("\n" + "-" * 60)
    print("ANALYSIS COMPLETE")
    print("-" * 60)
    
    print_analysis_summary(all_results, all_distances, time.time() - start_time)
    
    if save_best_circuits and all_distances:
        save_best_circuit_diagrams(all_results, all_distances)
    
    return all_results


def save_results_to_file(results: Dict, output_file: str, metadata: Dict) -> None:
    """Save results to JSON file."""
    output_data = {
        'analysis_info': metadata,
        'results': results
    }
    
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)


def print_analysis_summary(results: Dict, distances: List[int], elapsed_time: float) -> None:
    """Print analysis summary."""
    successful = {k: v for k, v in results.items() if v['distance'] > 0}
    failed = {k: v for k, v in results.items() if v['distance'] <= 0}
    
    print(f"Configurations tested: {len(results):,}")
    print(f"Successful: {len(successful):,}")
    print(f"Failed: {len(failed):,}")
    print(f"Total time: {elapsed_time/3600:.1f} hours")
    
    if distances:
        distance_counts = {}
        for d in distances:
            distance_counts[d] = distance_counts.get(d, 0) + 1
        
        print(f"\nDistance distribution:")
        for dist in sorted(distance_counts.keys()):
            count = distance_counts[dist]
            percentage = 100 * count / len(distances)
            print(f"  Distance {dist}: {count:,} ({percentage:.1f}%)")
        
        best_distance = max(distances)
        best_configs = [k for k, v in successful.items() if v['distance'] == best_distance]
        
        print(f"\nBest distance: {best_distance}")
        print(f"Configurations achieving best: {len(best_configs)}")
        
        print("\nTop configurations:")
        sorted_configs = sorted(successful.items(), key=lambda x: x[1]['distance'], reverse=True)
        for i, (config, data) in enumerate(sorted_configs[:5]):
            print(f"  {i+1}. {config}")
            print(f"     Distance: {data['distance']}, Time: {data['execution_time']:.2f}s")


def save_best_circuit_diagrams(results: Dict, distances: List[int], max_diagrams: int = 5) -> None:
    """Generate circuit diagrams for best configurations."""
    print("\nGenerating circuit diagrams...")
    
    best_distance = max(distances)
    best_configs = [(k, v) for k, v in results.items() if v['distance'] == best_distance]
    best_configs = best_configs[:max_diagrams]
    
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "circuit_diagrams", "d5_flag_cnot_search")
    os.makedirs(output_dir, exist_ok=True)
    
    for i, (config_str, _) in enumerate(best_configs):
        try:
            config = Configuration.from_string(config_str)
            circuit = create_circuit_with_comprehensive_config(
                list(config.flag_positions),
                list(config.cnot_ordering)
            )
            
            diagram = circuit.diagram("timeline-svg")
            filename = os.path.join(output_dir, f"d5_best_{i+1}_dist{best_distance}_{config_str}.svg")
            
            with open(filename, "w") as f:
                f.write(str(diagram))
            
            print(f"  Saved: {filename}")
            
        except Exception as e:
            print(f"  Failed: {config_str} - {e}")


def test_specific_config(flag_positions: List[int], cnot_ordering: List[int]) -> Dict:
    """
    Test a specific configuration and return detailed results.
    
    Args:
        flag_positions: List of 4 flag positions
        cnot_ordering: CNOT ordering permutation
    
    Returns:
        Dictionary with distance, time, and configuration details
    """
    config = (tuple(flag_positions), tuple(cnot_ordering))
    result = test_single_configuration(config)
    
    return {
        'flag_positions': flag_positions,
        'cnot_ordering': cnot_ordering,
        'distance': result.distance,
        'execution_time': result.execution_time,
        'error_message': result.error_message,
        'config_string': result.config_str
    }


def verify_configuration_in_enumeration(flag_positions: List[int]) -> bool:
    """Check if a flag position configuration is in our enumeration."""
    all_combos = generate_flag_position_combinations()
    return tuple(flag_positions) in all_combos


def main():
    parser = argparse.ArgumentParser(
        description="Distance 5 Flag/CNOT Search",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--resume', action='store_true',
                       help='Resume from checkpoint')
    parser.add_argument('--status', action='store_true',
                       help='Show checkpoint status')
    parser.add_argument('--validate', action='store_true',
                       help='Run validation test')
    parser.add_argument('--quick', action='store_true',
                       help='Quick test (100 CNOT orderings)')
    parser.add_argument('--medium', action='store_true',
                       help='Medium test (5000 CNOT orderings)')
    parser.add_argument('--test-config', nargs=12, type=int, metavar='N',
                       help='Test specific config: 4 flag positions then 8 CNOT ordering')
    parser.add_argument('--cnot-orderings', type=int, default=None,
                       help='Number of CNOT orderings')
    parser.add_argument('--chunk-size', type=int, default=DEFAULT_CHUNK_SIZE,
                       help=f'Chunk size (default: {DEFAULT_CHUNK_SIZE})')
    parser.add_argument('--workers', type=int, default=None,
                       help='Number of parallel workers')
    parser.add_argument('--output', type=str, default=None,
                       help='Output file')
    parser.add_argument('--seed', type=int, default=None,
                       help='Random seed')
    parser.add_argument('--no-diagrams', action='store_true',
                       help='Skip circuit diagrams')
    
    args = parser.parse_args()
    
    if args.status:
        show_checkpoint_status()
        return
    
    if args.test_config:
        # Test specific configuration
        if len(args.test_config) != 12:
            print("Error: --test-config requires exactly 12 integers")
            print("Format: 4 flag positions followed by 8 CNOT ordering")
            return
        
        flag_positions = args.test_config[:4]
        cnot_ordering = args.test_config[4:]
        
        print("\nTesting specific configuration:")
        print(f"Flag positions: {flag_positions}")
        print(f"CNOT ordering: {cnot_ordering}")
        
        # Verify in enumeration
        in_enum = verify_configuration_in_enumeration(flag_positions)
        print(f"Flag configuration in enumeration: {in_enum}")
        
        # Test configuration
        result = test_specific_config(flag_positions, cnot_ordering)
        
        print(f"\nResult:")
        print(f"  Distance: {result['distance']}")
        print(f"  Execution time: {result['execution_time']:.3f}s")
        if result['error_message']:
            print(f"  Error: {result['error_message']}")
        
        if result['distance'] < 5 and result['distance'] > 0:
            print(f"\nWARNING: Distance {result['distance']} < 5")
        
        return
    
    if args.validate:
        print("Running validation...")
        run_comprehensive_analysis(
            max_cnot_orderings=3,
            chunk_size=2,
            output_file="d5_validation.json",
            save_best_circuits=True,
            validate_only=True,
            random_seed=42
        )
        return
    
    if args.quick:
        max_cnot = 100
        output_file = args.output or "d5_quick.json"
        chunk_size = 100
    elif args.medium:
        max_cnot = 5000
        output_file = args.output or "d5_medium.json"
        chunk_size = 10000
    elif args.cnot_orderings:
        max_cnot = args.cnot_orderings
        output_file = args.output or f"d5_custom_{max_cnot}.json"
        chunk_size = args.chunk_size
    else:
        max_cnot = None
        output_file = args.output or "d5_exhaustive.json"
        chunk_size = args.chunk_size
    
    run_comprehensive_analysis(
        max_cnot_orderings=max_cnot,
        max_workers=args.workers,
        output_file=output_file,
        save_best_circuits=not args.no_diagrams,
        chunk_size=chunk_size,
        resume=args.resume,
        random_seed=args.seed
    )


if __name__ == "__main__":
    main()