import stim
from typing import List, Dict, Tuple, Optional
import itertools
from d5_2_flag_3_flag_exp import *
import json
import time
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing


def measure_weight8_stabilizer_comprehensive(
    circuit: stim.Circuit, 
    data_qubits: List[int], 
    ancilla: int, 
    flag1: int, 
    flag2: int,
    gate_error_rate: float, 
    measurement_error_rate: float,
    stabilizer_type: str = 'X',
    flag_positions: List[int] = [1, 5, 3, 7],  # [flag1_after_pos1, flag1_after_pos2, flag2_after_pos3, flag2_after_pos4]
    cnot_ordering: List[int] = [0, 1, 2, 3, 4, 5, 6, 7]  # Ordering of data qubits in CNOT sequence
) -> None:
    """
    Measure weight-8 stabilizer with flexible flag placement and CNOT ordering.
    
    Args:
        circuit: Quantum circuit to append operations to
        data_qubits: List of 8 data qubits participating in this stabilizer
        ancilla: Ancilla qubit for syndrome measurement
        flag1: First flag qubit for error detection
        flag2: Second flag qubit for error detection
        gate_error_rate: Probability of gate errors during CNOTs
        measurement_error_rate: Probability of measurement readout errors
        stabilizer_type: 'X' for X-type stabilizer, 'Z' for Z-type stabilizer
        flag_positions: [pos1, pos2, pos3, pos4] where flag1 appears after pos1,pos2 and flag2 after pos3,pos4
        cnot_ordering: Permutation of [0,1,2,3,4,5,6,7] specifying the order of data qubits in CNOT sequence
    """
    # Reset qubits
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)
    
    # Setup for X or Z stabilizer
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Apply CNOTs with flags at specified positions, using custom ordering
    flag1_positions = set(flag_positions[:2])
    flag2_positions = set(flag_positions[2:])
    
    # Apply CNOTs according to the specified ordering
    for i in range(8):
        # Get the data qubit index according to the ordering
        data_qubit_idx = cnot_ordering[i]
        
        # Data qubit CNOT
        cnot_with_noise(circuit, data_qubits[data_qubit_idx], ancilla, gate_error_rate)
        
        # Check if we need to insert flags after this position in the sequence
        if i in flag1_positions:
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        if i in flag2_positions:
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
    
    # Finish X or Z stabilizer
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Measure all qubits
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def create_circuit_with_comprehensive_config(
    flag_positions: List[int], 
    cnot_ordering: List[int],
    error_rate: float = 0.001
) -> stim.Circuit:
    """Create a D5 circuit with custom flag positions and CNOT ordering."""
    import d5_2_flag_3_flag_exp
    
    # Patch the function in the SOURCE module where it's actually used
    original_func = d5_2_flag_3_flag_exp.measure_weight8_stabilizer_2flag
    
    def custom_measure(circuit, data_qubits, ancilla, flag1, flag2, 
                      gate_error_rate, measurement_error_rate, stabilizer_type):
        return measure_weight8_stabilizer_comprehensive(
            circuit, data_qubits, ancilla, flag1, flag2,
            gate_error_rate, measurement_error_rate, stabilizer_type,
            flag_positions=flag_positions,
            cnot_ordering=cnot_ordering
        )
    
    d5_2_flag_3_flag_exp.measure_weight8_stabilizer_2flag = custom_measure
    
    try:
        circuit = create_d5_circuit_level_2flag(error_rate, measurement_error=True, initial_observable=False)
    finally:
        d5_2_flag_3_flag_exp.measure_weight8_stabilizer_2flag = original_func
    
    return circuit


def test_single_configuration(config: Tuple[Tuple[int, ...], Tuple[int, ...]]) -> Tuple[str, int, float]:
    """Test a single configuration of flag positions and CNOT ordering."""
    flag_positions, cnot_ordering = config
    
    try:
        start_time = time.time()
        circuit = create_circuit_with_comprehensive_config(
            list(flag_positions), 
            list(cnot_ordering)
        )
        distance = compute_distance(circuit)
        end_time = time.time()
        
        config_str = f"flags{list(flag_positions)}_cnot{list(cnot_ordering)}"
        return config_str, distance, end_time - start_time
        
    except Exception as e:
        config_str = f"flags{list(flag_positions)}_cnot{list(cnot_ordering)}"
        return config_str, -1, 0.0  # -1 indicates error


def generate_flag_position_combinations():
    """Generate all possible flag position combinations."""
    flag_combinations = []
    
    # Generate all ways to choose 4 positions from 8 for flags
    for positions in itertools.combinations(range(8), 4):
        # Try all ways to split these 4 positions between flag1 (2) and flag2 (2)
        for flag1_pair in itertools.combinations(positions, 2):
            flag2_pair = [p for p in positions if p not in flag1_pair]
            flag_positions = tuple(list(flag1_pair) + flag2_pair)
            flag_combinations.append(flag_positions)
    
    return flag_combinations


def generate_cnot_orderings(sample_size: Optional[int] = None):
    """Generate CNOT orderings. If sample_size is provided, randomly sample that many."""
    if sample_size is None:
        # Generate all permutations (8! = 40,320)
        return list(itertools.permutations(range(8)))
    else:
        # Randomly sample permutations
        import random
        all_perms = list(itertools.permutations(range(8)))
        sample_count = min(sample_size, len(all_perms))
        return random.sample(all_perms, sample_count)


def run_comprehensive_analysis(
    max_cnot_orderings: Optional[int] = 1000,  # Limit CNOT orderings to make computation feasible, None = all
    max_workers: Optional[int] = None,
    output_file: str = "d5_comprehensive_results.json",
    save_best_circuits: bool = True,
    chunk_size: int = 1000  # Process configurations in chunks to avoid memory issues
):
    """
    Run comprehensive analysis of distance 5 with all flag positions and CNOT orderings.
    
    Args:
        max_cnot_orderings: Maximum number of CNOT orderings to test (default: 1000)
        max_workers: Number of parallel workers (default: CPU count)
        output_file: File to save results to
        save_best_circuits: Whether to save circuit diagrams for best results
        chunk_size: Number of configurations to process per chunk (default: 1000)
    """
    print("=" * 80)
    print("COMPREHENSIVE DISTANCE 5 ANALYSIS")
    print("Testing all flag positions and CNOT gate orderings")
    print("=" * 80)
    
    # Generate combinations metadata
    print("Generating flag position combinations...")
    flag_combinations = generate_flag_position_combinations()
    print(f"Found {len(flag_combinations)} flag position combinations")
    
    print("Generating CNOT ordering combinations...")
    cnot_orderings = generate_cnot_orderings(sample_size=max_cnot_orderings)
    print(f"Testing {len(cnot_orderings)} CNOT orderings")
    
    total_configs = len(flag_combinations) * len(cnot_orderings)
    total_chunks = (total_configs + chunk_size - 1) // chunk_size
    print(f"Total configurations to test: {total_configs:,}")
    print(f"Processing in {total_chunks} chunks of {chunk_size:,} configurations each")
    
    # Set up multiprocessing
    if max_workers is None:
        max_workers = multiprocessing.cpu_count()
    
    print(f"Using {max_workers} parallel workers")
    
    # Initialize results tracking
    all_results = {}
    all_distances = []
    start_time = time.time()
    total_completed = 0
    
    # Process in chunks
    chunk_num = 0
    config_generator = ((flag_pos, cnot_ord) 
                       for flag_pos in flag_combinations 
                       for cnot_ord in cnot_orderings)
    
    while total_completed < total_configs:
        chunk_num += 1
        print(f"\nProcessing chunk {chunk_num}/{total_chunks}...")
        
        # Generate current chunk
        current_chunk = []
        for _ in range(min(chunk_size, total_configs - total_completed)):
            try:
                config = next(config_generator)
                current_chunk.append(config)
            except StopIteration:
                break
        
        if not current_chunk:
            break
            
        chunk_results = {}
        chunk_distances = []
        
        # Process current chunk
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # Submit tasks for current chunk
            future_to_config = {executor.submit(test_single_configuration, config): config 
                               for config in current_chunk}
            
            # Process results as they complete
            chunk_completed = 0
            for future in as_completed(future_to_config):
                config_str, distance, exec_time = future.result()
                chunk_results[config_str] = {
                    'distance': distance,
                    'execution_time': exec_time
                }
                
                if distance > 0:
                    chunk_distances.append(distance)
                
                chunk_completed += 1
                total_completed += 1
                
                if total_completed % 100 == 0:
                    elapsed = time.time() - start_time
                    rate = total_completed / elapsed
                    eta = (total_configs - total_completed) / rate
                    print(f"Progress: {total_completed:,}/{total_configs:,} "
                          f"({100*total_completed/total_configs:.1f}%) "
                          f"ETA: {eta/60:.1f} minutes")
        
        # Merge chunk results
        all_results.update(chunk_results)
        all_distances.extend(chunk_distances)
        
        # Append results to main file incrementally
        if chunk_num == 1:
            # Initialize file with header
            progress_data = {
                'analysis_info': {
                    'total_configurations': total_configs,
                    'completed_configurations': total_completed,
                    'chunk_size': chunk_size,
                    'max_workers': max_workers,
                    'last_updated': time.time(),
                    'in_progress': True
                },
                'results': chunk_results
            }
            with open(output_file, 'w') as f:
                json.dump(progress_data, f, indent=2)
        else:
            # Append new results to existing file
            try:
                with open(output_file, 'r') as f:
                    existing_data = json.load(f)
                
                # Update progress info
                existing_data['analysis_info']['completed_configurations'] = total_completed
                existing_data['analysis_info']['last_updated'] = time.time()
                
                # Add new results
                existing_data['results'].update(chunk_results)
                
                # Write back to file
                with open(output_file, 'w') as f:
                    json.dump(existing_data, f, indent=2)
            except Exception as e:
                print(f"Warning: Could not update main file: {e}")
        
        print(f"Chunk {chunk_num} completed. Results appended to {output_file}")
        print(f"Chunk best distance: {max(chunk_distances) if chunk_distances else 'N/A'}")
        print(f"Total completed: {total_completed:,}/{total_configs:,}")
        
        # Clear chunk data to free memory
        del chunk_results
        del chunk_distances
        del current_chunk
    
    # Use all_results and all_distances for final analysis
    results = all_results
    distances = all_distances
    
    # Analysis of results
    print("\n" + "=" * 80)
    print("ANALYSIS RESULTS")
    print("=" * 80)
    
    successful_results = {k: v for k, v in results.items() if v['distance'] > 0}
    failed_results = {k: v for k, v in results.items() if v['distance'] <= 0}
    
    print(f"Total configurations tested: {total_configs:,}")
    print(f"Successful configurations: {len(successful_results):,}")
    print(f"Failed configurations: {len(failed_results):,}")
    
    if distances:
        print(f"Distance distribution:")
        distance_counts = {}
        for d in distances:
            distance_counts[d] = distance_counts.get(d, 0) + 1
        
        for dist in sorted(distance_counts.keys()):
            count = distance_counts[dist]
            percentage = 100 * count / len(distances)
            print(f"  Distance {dist}: {count:,} configurations ({percentage:.1f}%)")
        
        # Find best configurations
        best_distance = max(distances)
        best_configs = [k for k, v in successful_results.items() if v['distance'] == best_distance]
        
        print(f"\nBest distance achieved: {best_distance}")
        print(f"Number of configurations achieving best distance: {len(best_configs)}")
        
        print("\nTop 10 best configurations:")
        sorted_configs = sorted(successful_results.items(), key=lambda x: x[1]['distance'], reverse=True)
        for i, (config, data) in enumerate(sorted_configs[:10]):
            print(f"  {i+1}. {config}: distance = {data['distance']}")
            
            # Parse configuration for better display
            if 'flags' in config and 'cnot' in config:
                try:
                    flag_part = config.split('_cnot')[0].replace('flags', '')
                    cnot_part = config.split('_cnot')[1]
                    print(f"      Flag positions: {flag_part}")
                    print(f"      CNOT ordering: {cnot_part}")
                except:
                    pass
    
    # Save final results
    total_time = time.time() - start_time
    
    # Update the existing file to mark completion
    try:
        with open(output_file, 'r') as f:
            final_data = json.load(f)
        
        # Update analysis info with final statistics
        final_data['analysis_info'].update({
            'successful_configurations': len(successful_results),
            'failed_configurations': len(failed_results),
            'total_time_seconds': total_time,
            'max_cnot_orderings': max_cnot_orderings,
            'max_workers': max_workers,
            'completed_at': time.time(),
            'in_progress': False,
            'analysis_complete': True
        })
        
        with open(output_file, 'w') as f:
            json.dump(final_data, f, indent=2)
            
    except Exception as e:
        # Fallback: create new file if something went wrong
        print(f"Warning: Could not update existing file, creating new one: {e}")
        output_data = {
            'analysis_info': {
                'total_configurations': total_configs,
                'successful_configurations': len(successful_results),
                'failed_configurations': len(failed_results),
                'total_time_seconds': total_time,
                'max_cnot_orderings': max_cnot_orderings,
                'max_workers': max_workers,
                'analysis_complete': True
            },
            'results': results
        }
        
        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
    
    print(f"\nResults saved to {output_file}")
    print(f"Total analysis time: {total_time/60:.1f} minutes")
    
    # Generate circuit diagrams for best configurations
    if save_best_circuits and distances:
        print("\nGenerating circuit diagrams for best configurations...")
        best_distance = max(distances)
        best_configs = [k for k, v in successful_results.items() if v['distance'] == best_distance]
        
        # Save diagrams for top 5 best configurations
        os.makedirs("circuit_diagrams", exist_ok=True)
        for i, config in enumerate(best_configs[:5]):
            try:
                # Parse configuration
                flag_part = config.split('_cnot')[0].replace('flags', '')
                cnot_part = config.split('_cnot')[1]
                
                # Convert string representations back to lists
                flag_positions = eval(flag_part)
                cnot_ordering = eval(cnot_part)
                
                # Generate circuit
                circuit = create_circuit_with_comprehensive_config(flag_positions, cnot_ordering)
                diagram = circuit.diagram("timeline-svg")
                
                filename = f"circuit_diagrams/d5_best_{i+1}_dist{best_distance}_flags{flag_positions}_cnot{cnot_ordering}.svg"
                with open(filename, "w") as f:
                    f.write(str(diagram))
                
                print(f"  Saved: {filename}")
                
            except Exception as e:
                print(f"  Failed to generate diagram for {config}: {e}")
    
    return output_data



def analyze_results_file(results_file: str = "d5_comprehensive_results.json"):
    """Analyze and display results from a previously saved results file."""
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    results = data['results']
    analysis_info = data['analysis_info']
    
    print("=" * 80)
    print("ANALYSIS OF SAVED RESULTS")
    print("=" * 80)
    
    print(f"Total configurations: {analysis_info['total_configurations']:,}")
    print(f"Successful: {analysis_info['successful_configurations']:,}")
    print(f"Failed: {analysis_info['failed_configurations']:,}")
    print(f"Analysis time: {analysis_info['total_time_seconds']/60:.1f} minutes")
    
    # Extract distances
    distances = [v['distance'] for v in results.values() if v['distance'] > 0]
    
    if distances:
        print(f"\nDistance distribution:")
        distance_counts = {}
        for d in distances:
            distance_counts[d] = distance_counts.get(d, 0) + 1
        
        for dist in sorted(distance_counts.keys()):
            count = distance_counts[dist]
            percentage = 100 * count / len(distances)
            print(f"  Distance {dist}: {count:,} configurations ({percentage:.1f}%)")
        
        # Find patterns in best configurations
        best_distance = max(distances)
        best_configs = [k for k, v in results.items() if v['distance'] == best_distance]
        
        print(f"\nBest distance: {best_distance}")
        print(f"Configurations achieving best distance: {len(best_configs)}")
        
        # Analyze patterns in best configurations
        print("\nAnalyzing patterns in best configurations...")
        flag_patterns = {}
        cnot_patterns = {}
        
        for config in best_configs:
            try:
                flag_part = config.split('_cnot')[0].replace('flags', '')
                cnot_part = config.split('_cnot')[1]
                
                flag_positions = eval(flag_part)
                cnot_ordering = eval(cnot_part)
                
                flag_key = tuple(sorted(flag_positions))
                cnot_key = tuple(cnot_ordering)
                
                flag_patterns[flag_key] = flag_patterns.get(flag_key, 0) + 1
                cnot_patterns[cnot_key] = cnot_patterns.get(cnot_key, 0) + 1
                
            except:
                continue
        
        print(f"\nTop flag position patterns:")
        for flag_pos, count in sorted(flag_patterns.items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {flag_pos}: {count} occurrences")
        
        print(f"\nTop CNOT ordering patterns:")
        for cnot_ord, count in sorted(cnot_patterns.items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {cnot_ord}: {count} occurrences")


def run_exhaustive_search():
    """Run the truly exhaustive search testing ALL flag positions with ALL CNOT orderings."""
    import math
    
    # Calculate total combinations
    flag_combinations = generate_flag_position_combinations()
    cnot_total = math.factorial(8)  # 8! = 40,320
    total_combinations = len(flag_combinations) * cnot_total
    
    print("=" * 80)
    print("EXHAUSTIVE DISTANCE 5 ANALYSIS")
    print("WARNING: This will test ALL possible combinations!")
    print("=" * 80)
    print(f"Flag position combinations: {len(flag_combinations):,}")
    print(f"CNOT ordering combinations: {cnot_total:,}")
    print(f"Total combinations to test: {total_combinations:,}")
    print("Estimated time: Several hours to days depending on hardware")
    print("=" * 80)
    
    # Confirm before proceeding
    response = input("Do you want to proceed with exhaustive search? (yes/no): ")
    if response.lower() not in ['yes', 'y']:
        print("Exhaustive search cancelled.")
        return
    
    print("Starting exhaustive search...")
    return run_comprehensive_analysis(
        max_cnot_orderings=None,  # Use ALL CNOT orderings
        max_workers=19,  # Use 10 parallel workers
        output_file="d5_exhaustive_results.json",
        save_best_circuits=True,
        chunk_size=1500  # Process 500 configurations per chunk for memory efficiency
    )


if __name__ == "__main__":
    # EXHAUSTIVE SEARCH - Tests ALL flag positions with ALL CNOT orderings
    run_exhaustive_search()
    
    # Analyze final results
    print("\n" + "=" * 80)
    print("FINAL ANALYSIS")
    print("=" * 80)
    analyze_results_file("d5_exhaustive_results.json")
    
    # Alternative: Quick test with small sample (comment out exhaustive search above)
    # print("Running quick test with small sample...")
    # run_comprehensive_analysis(
    #     max_cnot_orderings=100,  # Test only 100 CNOT orderings
    #     max_workers=4,
    #     output_file="d5_quick_test_results.json",
    #     chunk_size=50
    # )
    
    # Alternative: Medium test (comment out exhaustive search above)
    # print("Running medium test...")
    # run_comprehensive_analysis(
    #     max_cnot_orderings=5000,  # Test 5000 CNOT orderings
    #     max_workers=8,
    #     output_file="d5_medium_test_results.json",
    #     chunk_size=200
    # ) 