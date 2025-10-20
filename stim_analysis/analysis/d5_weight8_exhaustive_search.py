#!/usr/bin/env python3
"""
D5 Weight-8 Exhaustive Flag + CNOT Permutation Search

This script performs an exhaustive search over all possible flag placements and CNOT
orderings for the weight-8 stabilizer in the distance-5 [[488]] code.

Combinatorics:
- Single flag placements: C(9,2) = 36 (each flag has 2 endpoints from 9 gaps)
- Standard flag pairs: C(36,2) = 630 (unordered pairs of distinct flags)
- Intersecting pairs: C(9,3) = 84 (overlapping flags sharing an endpoint)
- Total flag pairs: 630 + 84 = 714
- CNOT orderings: 8! = 40,320 permutations
- Total configurations: 714 × 40,320 = 28,788,480

Intersecting flag pairs:
  For flag1=(a,b) and flag2=(b,c) where they overlap at gap b, we create
  an intersecting configuration (a, b, b, c) where the two middle positions
  represent the crossed/interleaved insertions at gap b.

Output: CSV file with columns:
  flag1_gaps, flag2_gaps, cnot_order, distance, execution_time_ms, error_message

Usage examples:
  # Validation (100 configs)
  python d5_weight8_exhaustive_search.py --validate

  # Quick test (1000 CNOT perms)
  python d5_weight8_exhaustive_search.py --quick --workers 16

  # Full exhaustive search
  python d5_weight8_exhaustive_search.py --output results.csv --workers 32

  # Resume interrupted run
  python d5_weight8_exhaustive_search.py --resume --output results.csv
"""

import argparse
import csv
import itertools
import json
import multiprocessing
import os
import signal
import sys
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Set

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d5_flag_cnot_search import (
    create_circuit_with_comprehensive_config,
    test_single_configuration,
)
from circuits.base import compute_distance

# ============================================================================
# CONFIGURATION AND CONSTANTS
# ============================================================================

# Ken's known-good configuration for validation
KEN_FLAGS = (0, 1, 1, 2)  # Flag positions as gaps
KEN_CNOT = (0, 2, 4, 6, 1, 3, 5, 7)  # CNOT ordering

DEFAULT_CHUNK_SIZE = 100000
DEFAULT_CHECKPOINT_FILE = "d5_weight8_checkpoint.json"
DEFAULT_OUTPUT_FILE = "d5_weight8_results.csv"
PROGRESS_UPDATE_INTERVAL = 1000
AUTO_SAVE_INTERVAL = 300  # seconds

# Global state for signal handling
INTERRUPT_RECEIVED = False


# ============================================================================
# FLAG GAP PLACEMENT GENERATION
# ============================================================================

def generate_single_flag_placements(num_gaps: int = 9) -> List[Tuple[int, int]]:
    """
    Generate all possible gap placements for a single flag.

    Each flag has a start and end point, chosen from num_gaps positions.
    This gives C(num_gaps, 2) = num_gaps × (num_gaps-1) / 2 configurations.

    For num_gaps=9:
    - C(9,2) = 36 choices: (0,1), (0,2), ..., (7,8)

    Args:
        num_gaps: Number of available gaps (0..8 for weight-8, so 9 total)

    Returns:
        List of tuples (start, end) representing flag placements where start < end
    """
    placements = []

    # Each flag has 2 distinct endpoints (start, end)
    for start, end in itertools.combinations(range(num_gaps), 2):
        placements.append((start, end))

    return placements


def generate_flag_pairs(
    single_placements: List[Tuple[int, int]]
) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """
    Generate all unordered pairs of distinct flag placements.

    For N single flag placements, this generates C(N, 2) = N×(N-1)/2 pairs.
    For N=36: C(36, 2) = 630 pairs.

    Args:
        single_placements: List of single flag placements

    Returns:
        List of (flag1, flag2) tuples where flag1 < flag2 (unordered pairs)
    """
    pairs = []

    # Generate all 2-combinations (unordered pairs)
    for flag1, flag2 in itertools.combinations(single_placements, 2):
        pairs.append((flag1, flag2))

    return pairs


def generate_intersecting_flag_pairs(num_gaps: int = 9) -> List[Tuple[Tuple[int, ...], Tuple[int, ...], int]]:
    """
    Generate intersecting/overlapping flag pairs where two 2-gap flags share an endpoint.

    For flag1=(a,b) and flag2=(b,c) where they overlap at gap b, we create an
    intersecting configuration with TWISTED order at the shared gap.

    The twist means at gap b, we apply flag2 BEFORE flag1, creating a different
    circuit topology than the standard configuration (which is already in the 630 pairs).

    Standard (already in 630): flag order at gap b is f1, then f2
    Twisted (NEW 84 configs): flag order at gap b is f2, then f1

    Combinatorics:
    - Choose 3 distinct gaps a < b < c from {0, 1, ..., num_gaps-1}
    - C(num_gaps, 3) combinations
    - For num_gaps=9: C(9,3) = 84 cases

    Args:
        num_gaps: Number of available gaps (default: 9 for weight-8)

    Returns:
        List of (flag1, flag2, twist_gap) tuples representing intersecting configurations
        Each tuple has the form ((a, b), (b, c), b) where b is the gap to twist at
    """
    pairs = []

    # Generate all 3-combinations of gaps
    for a, b, c in itertools.combinations(range(num_gaps), 3):
        # a < b < c by construction from combinations
        # Create intersecting pair: flag1=(a,b), flag2=(b,c) with twist at gap b
        # The twist marker indicates we should apply flag2 before flag1 at gap b
        pairs.append(((a, b), (b, c), b))

    return pairs


# ============================================================================
# CNOT PERMUTATION GENERATION
# ============================================================================

def generate_all_cnot_permutations() -> List[Tuple[int, ...]]:
    """
    Generate all 8! = 40,320 permutations of [0,1,2,3,4,5,6,7].

    Returns:
        List of tuples representing CNOT orderings
    """
    return list(itertools.permutations(range(8)))


def sample_cnot_permutations(
    count: int,
    seed: Optional[int] = None
) -> List[Tuple[int, ...]]:
    """
    Sample a subset of CNOT permutations for testing.

    Args:
        count: Number of permutations to sample
        seed: Random seed for reproducibility

    Returns:
        List of sampled CNOT orderings
    """
    import random
    if seed is not None:
        random.seed(seed)

    all_perms = generate_all_cnot_permutations()
    return random.sample(all_perms, min(count, len(all_perms)))


# ============================================================================
# CONFIGURATION MANAGEMENT
# ============================================================================

@dataclass
class SearchConfig:
    """Configuration for the exhaustive search."""
    flag_placements: List[Tuple[int, ...]]
    flag_pairs: List  # Can be 2-tuple (flag1, flag2) or 3-tuple (flag1, flag2, twist_gap)
    cnot_permutations: List[Tuple[int, ...]]
    total_configs: int

    @property
    def num_flag_choices(self) -> int:
        return len(self.flag_placements)

    @property
    def num_flag_pairs(self) -> int:
        return len(self.flag_pairs)

    @property
    def num_cnot_perms(self) -> int:
        return len(self.cnot_permutations)

    def get_config(self, index: int) -> Tuple[Tuple[int, int, int, int], Tuple[int, ...], Optional[int]]:
        """
        Get the (flag_positions, cnot_ordering, twist_gap) tuple for a given linear index.

        Args:
            index: Linear index into the configuration space

        Returns:
            Tuple of (flag_positions_4tuple, cnot_ordering, twist_gap)
            twist_gap is None for standard pairs, or the gap number for twisted pairs
        """
        pair_idx = index // self.num_cnot_perms
        cnot_idx = index % self.num_cnot_perms

        pair_data = self.flag_pairs[pair_idx]

        # Check if this is a twisted pair (3-tuple) or standard pair (2-tuple)
        if len(pair_data) == 3:
            flag1, flag2, twist_gap = pair_data
        else:
            flag1, flag2 = pair_data
            twist_gap = None

        cnot_order = self.cnot_permutations[cnot_idx]

        # Convert to 4-tuple format expected by circuit builder
        flag_positions = self._to_4tuple(flag1, flag2)

        return flag_positions, cnot_order, twist_gap

    @staticmethod
    def _to_4tuple(
        flag1: Tuple[int, ...],
        flag2: Tuple[int, ...]
    ) -> Tuple[int, int, int, int]:
        """
        Convert two flag placement tuples to a 4-tuple format.
        Pads with the last element if needed.
        """
        f1_list = list(flag1)
        f2_list = list(flag2)

        # Pad to length 2 if needed (repeat last element)
        while len(f1_list) < 2:
            f1_list.append(f1_list[-1] if f1_list else 0)
        while len(f2_list) < 2:
            f2_list.append(f2_list[-1] if f2_list else 0)

        return tuple(f1_list[:2] + f2_list[:2])


def create_search_config(
    num_cnot_perms: Optional[int] = None,
    include_intersecting: bool = True,
    random_seed: Optional[int] = None
) -> SearchConfig:
    """
    Create the search configuration space.

    Args:
        num_cnot_perms: Number of CNOT permutations (None for all 40,320)
        include_intersecting: Whether to include intersecting flag pairs (C(9,3) = 84 cases)
        random_seed: Random seed for sampling

    Returns:
        SearchConfig object
    """
    # Generate flag placements (C(9,2) = 36 configurations per flag)
    flag_placements = generate_single_flag_placements(num_gaps=9)

    # Generate flag pairs (C(36,2) = 630 unordered pairs)
    flag_pairs = generate_flag_pairs(flag_placements)

    # Add intersecting pairs if requested (C(9,3) = 84 additional pairs)
    if include_intersecting:
        intersecting_pairs = generate_intersecting_flag_pairs(num_gaps=9)
        flag_pairs.extend(intersecting_pairs)

    # Generate CNOT permutations (8! = 40,320)
    if num_cnot_perms is None:
        cnot_permutations = generate_all_cnot_permutations()
    else:
        cnot_permutations = sample_cnot_permutations(num_cnot_perms, seed=random_seed)

    total_configs = len(flag_pairs) * len(cnot_permutations)

    return SearchConfig(
        flag_placements=flag_placements,
        flag_pairs=flag_pairs,
        cnot_permutations=cnot_permutations,
        total_configs=total_configs
    )


# ============================================================================
# PROGRESS TRACKING
# ============================================================================

class ProgressTracker:
    """Tracks search progress with rolling average for ETA calculation."""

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

        if time_delta > 0 and count_delta > 0:
            instant_rate = count_delta / time_delta
            self.recent_rates.append(instant_rate)

        self.completed = new_completed
        self.last_update_time = current_time
        self.last_update_count = new_completed

        elapsed = current_time - self.start_time

        if self.recent_rates:
            avg_rate = sum(self.recent_rates) / len(self.recent_rates)
        else:
            avg_rate = self.completed / elapsed if elapsed > 0 else 0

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


# ============================================================================
# CHECKPOINT SYSTEM
# ============================================================================

def save_checkpoint(
    checkpoint_file: str,
    config_params: Dict,
    completed_count: int,
    last_index: int
) -> None:
    """Save checkpoint to resume interrupted runs."""
    checkpoint_data = {
        'config_params': config_params,
        'completed_count': completed_count,
        'last_index': last_index,
        'timestamp': time.time()
    }

    temp_file = f"{checkpoint_file}.tmp"
    with open(temp_file, 'w') as f:
        json.dump(checkpoint_data, f, indent=2)

    os.rename(temp_file, checkpoint_file)


def load_checkpoint(checkpoint_file: str) -> Optional[Dict]:
    """Load checkpoint if it exists."""
    if not os.path.exists(checkpoint_file):
        return None

    try:
        with open(checkpoint_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Warning: Failed to load checkpoint: {e}")
        return None


# ============================================================================
# WORKER FUNCTION
# ============================================================================

def evaluate_configuration(
    args: Tuple[Tuple[int, int, int, int], Tuple[int, ...], float, Optional[int]]
) -> Dict:
    """
    Evaluate a single configuration (runs in worker process).

    Args:
        args: Tuple of (flag_positions, cnot_ordering, error_rate, twist_gap)

    Returns:
        Dictionary with results
    """
    flag_positions, cnot_ordering, error_rate, twist_gap = args

    start_time = time.time()

    try:
        # Build circuit
        circuit = create_circuit_with_comprehensive_config(
            list(flag_positions),
            list(cnot_ordering),
            error_rate=error_rate,
            twist_at_gap=twist_gap
        )

        # Calculate distance
        distance = compute_distance(circuit)

        execution_time = (time.time() - start_time) * 1000  # ms

        return {
            'flag1_gaps': list(flag_positions[:2]),
            'flag2_gaps': list(flag_positions[2:]),
            'cnot_order': list(cnot_ordering),
            'twist_gap': twist_gap,
            'distance': distance,
            'execution_time_ms': execution_time,
            'error_message': None
        }

    except Exception as e:
        execution_time = (time.time() - start_time) * 1000  # ms

        return {
            'flag1_gaps': list(flag_positions[:2]),
            'flag2_gaps': list(flag_positions[2:]),
            'cnot_order': list(cnot_ordering),
            'twist_gap': twist_gap,
            'distance': -1,
            'execution_time_ms': execution_time,
            'error_message': str(e)
        }


# ============================================================================
# CSV OUTPUT
# ============================================================================

def write_csv_header(output_file: str) -> None:
    """Write CSV header."""
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            'flag1_gaps',
            'flag2_gaps',
            'cnot_order',
            'twist_gap',
            'distance',
            'execution_time_ms',
            'error_message'
        ])


def append_results_to_csv(output_file: str, results: List[Dict]) -> None:
    """Append results to CSV file."""
    with open(output_file, 'a', newline='') as f:
        writer = csv.writer(f)
        for result in results:
            writer.writerow([
                json.dumps(result['flag1_gaps']),
                json.dumps(result['flag2_gaps']),
                json.dumps(result['cnot_order']),
                result['twist_gap'] if result['twist_gap'] is not None else '',
                result['distance'],
                f"{result['execution_time_ms']:.2f}",
                result['error_message'] or ''
            ])


# ============================================================================
# SIGNAL HANDLING
# ============================================================================

def signal_handler(_signum: int, _frame) -> None:
    """Handle interrupt signal."""
    global INTERRUPT_RECEIVED
    if INTERRUPT_RECEIVED:
        print("\nForce quit.")
        sys.exit(1)

    INTERRUPT_RECEIVED = True
    print("\nInterrupt received. Saving checkpoint...")
    print("Press Ctrl+C again to force quit")


# ============================================================================
# MAIN SEARCH FUNCTION
# ============================================================================

def run_exhaustive_search(
    output_file: str = DEFAULT_OUTPUT_FILE,
    checkpoint_file: str = DEFAULT_CHECKPOINT_FILE,
    num_cnot_perms: Optional[int] = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    max_workers: Optional[int] = None,
    error_rate: float = 0.001,
    resume: bool = False,
    validate_ken: bool = True,
    random_seed: Optional[int] = None
) -> None:
    """
    Run the exhaustive search over all flag+CNOT configurations.

    Args:
        output_file: Output CSV file path
        checkpoint_file: Checkpoint file for resuming
        num_cnot_perms: Number of CNOT permutations (None for all 40,320)
        chunk_size: Number of configs to process per checkpoint
        max_workers: Number of worker processes
        error_rate: Physical error rate for circuits
        resume: Whether to resume from checkpoint
        validate_ken: Test Ken's configuration first
        random_seed: Random seed for sampling
    """
    global INTERRUPT_RECEIVED

    signal.signal(signal.SIGINT, signal_handler)

    print("\n" + "=" * 80)
    if num_cnot_perms is None:
        print("D5 WEIGHT-8 EXHAUSTIVE FLAG + CNOT PERMUTATION SEARCH")
        print("MODE: FULL EXHAUSTIVE (All 40,320 CNOT permutations)")
    elif num_cnot_perms <= 1000:
        print("D5 WEIGHT-8 FLAG + CNOT PERMUTATION SEARCH")
        print(f"MODE: VALIDATION/TEST ({num_cnot_perms} CNOT permutations)")
    else:
        print("D5 WEIGHT-8 FLAG + CNOT PERMUTATION SEARCH")
        print(f"MODE: PARTIAL SEARCH ({num_cnot_perms:,} CNOT permutations)")
    print("=" * 80)

    # Create search configuration
    print("\nGenerating configuration space...")
    config = create_search_config(
        num_cnot_perms=num_cnot_perms,
        include_intersecting=True,
        random_seed=random_seed
    )

    print(f"Flag placements per flag: {config.num_flag_choices}")
    print(f"Distinct flag pairs: {config.num_flag_pairs}")
    print(f"CNOT permutations: {config.num_cnot_perms:,}")
    print(f"Total configurations: {config.total_configs:,}")

    # Set up workers
    if max_workers is None:
        max_workers = min(multiprocessing.cpu_count() - 1, 32)
    print(f"Using {max_workers} worker processes")

    # Handle resume
    start_index = 0
    completed_count = 0

    if resume:
        checkpoint = load_checkpoint(checkpoint_file)
        if checkpoint:
            start_index = checkpoint['last_index'] + 1
            completed_count = checkpoint['completed_count']
            print(f"\nResuming from checkpoint:")
            print(f"  Starting at index: {start_index:,}")
            print(f"  Completed so far: {completed_count:,}")

    # Initialize CSV if needed
    if not resume or not os.path.exists(output_file):
        write_csv_header(output_file)
        print(f"\nCreated output file: {output_file}")

    # Validate Ken's configuration first
    if validate_ken and start_index == 0:
        print("\nValidating Ken's configuration...")
        ken_result = evaluate_configuration((KEN_FLAGS, KEN_CNOT, error_rate, None))
        print(f"  Ken distance: {ken_result['distance']}")
        print(f"  Ken time: {ken_result['execution_time_ms']:.2f} ms")
        if ken_result['distance'] != 5:
            print(f"  WARNING: Expected distance 5, got {ken_result['distance']}")
        append_results_to_csv(output_file, [ken_result])

    # Progress tracking
    progress = ProgressTracker(config.total_configs, completed_count)

    print("\n" + "-" * 80)
    print("Starting search...")
    print("Press Ctrl+C to interrupt and save checkpoint")
    print("-" * 80 + "\n")

    # Main search loop
    last_save_time = time.time()
    chunk_results = []
    distance_counts = {}

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        futures = {}
        for idx in range(start_index, config.total_configs):
            if INTERRUPT_RECEIVED:
                break

            flag_pos, cnot_ord, twist_gap = config.get_config(idx)
            future = executor.submit(evaluate_configuration, (flag_pos, cnot_ord, error_rate, twist_gap))
            futures[future] = idx

        # Process results as they complete
        for future in as_completed(futures):
            if INTERRUPT_RECEIVED:
                break

            idx = futures[future]
            result = future.result()
            chunk_results.append(result)

            # Track distance distribution
            dist = result['distance']
            if dist > 0:
                distance_counts[dist] = distance_counts.get(dist, 0) + 1

            completed_count += 1

            # Progress update
            if completed_count % PROGRESS_UPDATE_INTERVAL == 0:
                stats = progress.update(completed_count)
                print(f"Progress: {stats['completed']:,}/{stats['total']:,} "
                      f"({stats['percentage']:.2f}%) | "
                      f"Rate: {stats['rate']:.1f}/s | "
                      f"ETA: {stats['eta_seconds']/3600:.1f}h | "
                      f"Best dist: {max(distance_counts.keys()) if distance_counts else 0}")

            # Auto-save checkpoint and flush results
            if time.time() - last_save_time >= AUTO_SAVE_INTERVAL:
                append_results_to_csv(output_file, chunk_results)
                chunk_results.clear()

                save_checkpoint(
                    checkpoint_file,
                    {'num_cnot_perms': num_cnot_perms, 'error_rate': error_rate},
                    completed_count,
                    idx
                )
                last_save_time = time.time()

    # Final save
    if chunk_results:
        append_results_to_csv(output_file, chunk_results)

    save_checkpoint(
        checkpoint_file,
        {'num_cnot_perms': num_cnot_perms, 'error_rate': error_rate},
        completed_count,
        config.total_configs - 1
    )

    # Summary
    print("\n" + "=" * 80)
    if INTERRUPT_RECEIVED:
        print("SEARCH INTERRUPTED")
    else:
        print("SEARCH COMPLETE")
    print("=" * 80)

    print(f"\nConfigurations tested: {completed_count:,}")
    print(f"Output file: {output_file}")

    if distance_counts:
        print("\nDistance distribution:")
        for dist in sorted(distance_counts.keys()):
            count = distance_counts[dist]
            percentage = 100 * count / completed_count
            print(f"  Distance {dist}: {count:,} ({percentage:.2f}%)")

        best_dist = max(distance_counts.keys())
        print(f"\nBest distance found: {best_dist}")
        print(f"Configurations achieving best: {distance_counts[best_dist]:,}")


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="D5 Weight-8 Exhaustive Flag + CNOT Permutation Search",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Validation (100 configs)
  python %(prog)s --validate

  # Quick test (1000 CNOT perms)
  python %(prog)s --quick --workers 16

  # Full exhaustive search (115M configs)
  python %(prog)s --output results.csv --workers 32

  # Resume interrupted run
  python %(prog)s --resume --output results.csv
        """
    )

    parser.add_argument('--output', type=str, default=DEFAULT_OUTPUT_FILE,
                       help='Output CSV file (default: %(default)s)')
    parser.add_argument('--checkpoint', type=str, default=DEFAULT_CHECKPOINT_FILE,
                       help='Checkpoint file (default: %(default)s)')
    parser.add_argument('--validate', action='store_true',
                       help='Run validation with 100 configs')
    parser.add_argument('--quick', action='store_true',
                       help='Quick test with 1000 CNOT permutations')
    parser.add_argument('--cnot-perms', type=int, default=None,
                       help='Number of CNOT permutations (default: all 40,320)')
    parser.add_argument('--chunk-size', type=int, default=DEFAULT_CHUNK_SIZE,
                       help='Configs per checkpoint (default: %(default)s)')
    parser.add_argument('--workers', type=int, default=None,
                       help='Number of worker processes (default: CPU-1, max 32)')
    parser.add_argument('--error-rate', type=float, default=0.001,
                       help='Physical error rate (default: %(default)s)')
    parser.add_argument('--resume', action='store_true',
                       help='Resume from checkpoint')
    parser.add_argument('--no-validate-ken', action='store_true',
                       help='Skip Ken configuration validation')
    parser.add_argument('--seed', type=int, default=None,
                       help='Random seed for sampling')

    args = parser.parse_args()

    # Handle special modes
    if args.validate:
        print("Running validation mode (100 configs)...")
        run_exhaustive_search(
            output_file="d5_validation.csv",
            num_cnot_perms=100,
            chunk_size=50,
            max_workers=args.workers,
            error_rate=args.error_rate,
            validate_ken=True,
            random_seed=42
        )
        return

    if args.quick:
        print("Running quick test mode (1000 CNOT perms)...")
        cnot_perms = 1000
        output = args.output if args.output != DEFAULT_OUTPUT_FILE else "d5_quick.csv"
    else:
        cnot_perms = args.cnot_perms
        output = args.output

    run_exhaustive_search(
        output_file=output,
        checkpoint_file=args.checkpoint,
        num_cnot_perms=cnot_perms,
        chunk_size=args.chunk_size,
        max_workers=args.workers,
        error_rate=args.error_rate,
        resume=args.resume,
        validate_ken=not args.no_validate_ken,
        random_seed=args.seed
    )


if __name__ == "__main__":
    main()
