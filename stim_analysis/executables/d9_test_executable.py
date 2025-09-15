#!/usr/bin/env python3
"""
D9 Quantum Error Correction Distance Testing Executable

Standalone executable for testing D9 (distance 9) quantum error correction circuits.
Specifically designed for running distance computation tests without internet connectivity.

Features comprehensive flag position testing that tests ALL possible flag combinations.

Usage:
    d9_test_executable.exe [--basic] [--params] [--flags] [--all]
    
Note: --flags option tests ALL 420 possible flag combinations (30-90 minutes)
"""

import time
import json
import argparse
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

# Import the D9 implementations
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from circuits.d9_circuits import (
    create_d9_circuit_level_2flag,
    test_parameter_combinations_d9,
    test_all_flag_positions_d9,
    create_circuit_with_flag_positions_d9,
    D9_DATA_QUBITS, D9_ANCILLA_QUBITS, D9_FLAG_QUBITS, D9_STABILIZERS
)

from circuits.base import compute_distance


@dataclass
class D9TestConfig:
    """Configuration for D9 test execution."""
    test_basic: bool = True
    test_params: bool = False  
    test_flags: bool = False
    output_dir: str = "d9_test_results"
    verbose: bool = False


def print_header(title: str, width: int = 60):
    """Print a clean header."""
    print("\n" + "=" * width)
    print(f"{title}")
    print("=" * width)


def print_progress(current: int, total: int, desc: str = ""):
    """Print progress without tqdm if not available."""
    if HAS_TQDM:
        return  # tqdm will handle this
    
    if current % max(1, total // 10) == 0:
        percent = (current / total) * 100
        print(f"   Progress: {current}/{total} ({percent:.0f}%) {desc}")


def test_d9_basic_distance() -> Dict[str, Any]:
    """Test basic D9 circuit creation and distance computation."""
    print_header("D9 BASIC DISTANCE TESTING")
    results = {}
    
    try:
        print("Creating D9 circuit...")
        start_time = time.time()
        
        circuit = create_d9_circuit_level_2flag()
        creation_time = time.time() - start_time
        
        print(f"Circuit created in {creation_time:.2f}s")
        print(f"Circuit properties:")
        print(f"  - Total qubits: {circuit.num_qubits}")
        print(f"  - Measurements: {circuit.num_measurements}")
        print(f"  - Detectors: {circuit.num_detectors}")
        print(f"  - Data qubits: {len(D9_DATA_QUBITS)}")
        print(f"  - Ancilla qubits: {len(D9_ANCILLA_QUBITS)}")
        print(f"  - Flag qubits: {len(D9_FLAG_QUBITS)}")
        
        print("\nComputing distance (this may take several minutes)...")
        start_time = time.time()
        
        distance = compute_distance(circuit)
        distance_time = time.time() - start_time
        
        print(f"Distance computed in {distance_time:.2f}s")
        print(f"RESULT: D9 circuit distance = {distance}")
        
        results = {
            "success": True,
            "distance": distance,
            "qubits": circuit.num_qubits,
            "measurements": circuit.num_measurements,
            "detectors": circuit.num_detectors,
            "data_qubits": len(D9_DATA_QUBITS),
            "ancilla_qubits": len(D9_ANCILLA_QUBITS),
            "flag_qubits": len(D9_FLAG_QUBITS),
            "creation_time_seconds": creation_time,
            "distance_time_seconds": distance_time
        }
        
        if distance >= 9:
            print("✓ SUCCESS: Distance meets or exceeds theoretical maximum (9)")
        elif distance > 0:
            print(f"✓ SUCCESS: Distance = {distance} (below theoretical maximum)")
        else:
            print("✗ FAILED: Distance = 0 (circuit error)")
            
    except Exception as e:
        print(f"✗ FAILED: {str(e)}")
        results = {
            "success": False,
            "error": str(e),
            "distance": 0
        }
    
    return results


def test_d9_parameter_combinations() -> Dict[str, Any]:
    """Test D9 circuits with different parameter combinations."""
    print_header("D9 PARAMETER COMBINATION TESTING")
    
    try:
        print("Testing D9 parameter combinations...")
        start_time = time.time()
        
        param_results = test_parameter_combinations_d9()
        test_time = time.time() - start_time
        
        print(f"Parameter testing completed in {test_time:.2f}s")
        print("\nParameter test results:")
        
        successful_configs = 0
        best_distance = 0
        
        for config, distance in param_results.items():
            status = "✓" if distance > 0 else "✗"
            print(f"  {status} {config}: distance = {distance}")
            
            if distance > 0:
                successful_configs += 1
                best_distance = max(best_distance, distance)
        
        print(f"\nSummary: {successful_configs}/{len(param_results)} configurations successful")
        print(f"Best distance achieved: {best_distance}")
        
        return {
            "success": True,
            "results": param_results,
            "successful_configs": successful_configs,
            "total_configs": len(param_results),
            "best_distance": best_distance,
            "test_time_seconds": test_time
        }
        
    except Exception as e:
        print(f"✗ FAILED: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


def test_d9_flag_positions() -> Dict[str, Any]:
    """Test D9 circuits with ALL possible flag positions (comprehensive testing)."""
    print_header("D9 COMPREHENSIVE FLAG POSITION TESTING")
    
    try:
        print("Testing ALL D9 flag position combinations...")
        print("WARNING: This will test ALL possible flag combinations!")
        print("This is computationally intensive and may take 30-90 minutes.")
        print("The test will generate all ways to choose 4 positions from 8,")
        print("then all ways to split these 4 positions between flag1 (2) and flag2 (2).")
        print("")
        
        # Calculate total combinations for progress tracking
        import itertools
        total_combinations = 0
        for positions in itertools.combinations(range(8), 4):
            for flag1_pair in itertools.combinations(positions, 2):
                total_combinations += 1
        
        print(f"Total combinations to test: {total_combinations}")
        print("Starting comprehensive flag position testing...")
        
        start_time = time.time()
        
        # Use the comprehensive test function from d9_2flag
        perm_results = test_all_flag_positions_d9()
        
        test_time = time.time() - start_time
        
        # Convert results to match expected format and analyze
        formatted_results = {}
        successful_tests = 0
        best_distance = 0
        
        for positions, distance in perm_results.items():
            formatted_results[str(list(positions))] = {
                "distance": distance,
                "success": distance > 0
            }
            
            if distance > 0:
                successful_tests += 1
                best_distance = max(best_distance, distance)
        
        print(f"\nComprehensive flag position testing completed in {test_time:.2f}s")
        print(f"Summary: {successful_tests}/{len(perm_results)} positions successful")
        print(f"Best distance achieved: {best_distance}")
        
        # Find and display best configurations
        if successful_tests > 0:
            best_configs = [k for k, v in formatted_results.items() if v["distance"] == best_distance]
            print(f"Number of optimal configurations: {len(best_configs)}")
            print("Top 10 best flag configurations:")
            for i, config in enumerate(best_configs[:10]):
                print(f"  {i+1}. {config} -> distance {best_distance}")
            
            if len(best_configs) > 10:
                print(f"  ... and {len(best_configs) - 10} more optimal configurations")
        
        return {
            "success": True,
            "results": formatted_results,
            "successful_positions": successful_tests,
            "total_positions": len(perm_results),
            "best_distance": best_distance,
            "test_time_seconds": test_time,
            "total_combinations_tested": total_combinations,
            "best_configurations": [k for k, v in formatted_results.items() if v["distance"] == best_distance]
        }
        
    except Exception as e:
        print(f"✗ FAILED: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


def save_results(results: Dict[str, Any], output_dir: Path):
    """Save test results to JSON file."""
    try:
        output_dir.mkdir(exist_ok=True)
        
        # Add timestamp
        results["test_timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
        results["test_type"] = "D9_distance_testing"
        
        # Save JSON results
        json_file = output_dir / "d9_test_results.json"
        with open(json_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        # Save human-readable report
        report_file = output_dir / "d9_test_report.txt"
        with open(report_file, 'w') as f:
            f.write("D9 QUANTUM ERROR CORRECTION TEST REPORT\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Test completed: {results['test_timestamp']}\n\n")
            
            if "basic_test" in results:
                basic = results["basic_test"]
                f.write("BASIC DISTANCE TEST:\n")
                f.write("-" * 20 + "\n")
                if basic.get("success", False):
                    f.write(f"✓ Success: Distance = {basic.get('distance', 'N/A')}\n")
                    f.write(f"  Circuit qubits: {basic.get('qubits', 'N/A')}\n")
                    f.write(f"  Creation time: {basic.get('creation_time_seconds', 'N/A'):.2f}s\n")
                    f.write(f"  Distance time: {basic.get('distance_time_seconds', 'N/A'):.2f}s\n")
                else:
                    f.write(f"✗ Failed: {basic.get('error', 'Unknown error')}\n")
                f.write("\n")
            
            if "parameter_test" in results:
                params = results["parameter_test"]
                f.write("PARAMETER COMBINATION TEST:\n")
                f.write("-" * 30 + "\n")
                if params.get("success", False):
                    f.write(f"Successful configs: {params.get('successful_configs', 0)}/{params.get('total_configs', 0)}\n")
                    f.write(f"Best distance: {params.get('best_distance', 0)}\n")
                    f.write(f"Test time: {params.get('test_time_seconds', 'N/A'):.2f}s\n")
                else:
                    f.write(f"✗ Failed: {params.get('error', 'Unknown error')}\n")
                f.write("\n")
                
            if "flag_test" in results:
                flags = results["flag_test"]
                f.write("COMPREHENSIVE FLAG POSITION TEST:\n")
                f.write("-" * 35 + "\n")
                if flags.get("success", False):
                    f.write(f"Total combinations tested: {flags.get('total_combinations_tested', 'N/A')}\n")
                    f.write(f"Successful positions: {flags.get('successful_positions', 0)}/{flags.get('total_positions', 0)}\n")
                    f.write(f"Best distance: {flags.get('best_distance', 0)}\n")
                    f.write(f"Test time: {flags.get('test_time_seconds', 'N/A'):.2f}s ({flags.get('test_time_seconds', 0)/60:.1f} minutes)\n")
                    
                    # List best configurations
                    best_configs = flags.get('best_configurations', [])
                    if best_configs:
                        f.write(f"Number of optimal configurations: {len(best_configs)}\n")
                        f.write("Best flag configurations:\n")
                        for i, config in enumerate(best_configs[:20]):  # Show top 20
                            f.write(f"  {i+1}. {config}\n")
                        if len(best_configs) > 20:
                            f.write(f"  ... and {len(best_configs) - 20} more optimal configurations\n")
                else:
                    f.write(f"✗ Failed: {flags.get('error', 'Unknown error')}\n")
        
        print(f"\nResults saved:")
        print(f"  - JSON: {json_file}")
        print(f"  - Report: {report_file}")
        
    except Exception as e:
        print(f"Warning: Could not save results: {e}")


def parse_arguments() -> D9TestConfig:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="D9 Quantum Error Correction Distance Testing",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--basic", action="store_true", 
                       help="Run basic distance test only (default)")
    parser.add_argument("--params", action="store_true",
                       help="Run parameter combination tests")
    parser.add_argument("--flags", action="store_true", 
                       help="Run comprehensive flag position tests (ALL combinations, 30-90 min)")
    parser.add_argument("--all", action="store_true",
                       help="Run all tests (basic, params, flags)")
    parser.add_argument("--output", type=str, default="d9_test_results",
                       help="Output directory for results")
    parser.add_argument("--verbose", action="store_true", 
                       help="Enable verbose output")
    
    args = parser.parse_args()
    
    # Default to basic test if no specific tests are selected
    if not any([args.basic, args.params, args.flags, args.all]):
        test_basic = True
        test_params = False
        test_flags = False
    elif args.all:
        test_basic = test_params = test_flags = True
    else:
        test_basic = args.basic
        test_params = args.params  
        test_flags = args.flags
    
    return D9TestConfig(
        test_basic=test_basic,
        test_params=test_params,
        test_flags=test_flags,
        output_dir=args.output,
        verbose=args.verbose
    )


def main():
    """Main execution function."""
    print("D9 QUANTUM ERROR CORRECTION DISTANCE TESTING")
    print("=" * 60)
    print("Standalone executable for testing D9 quantum circuits")
    print("=" * 60)
    
    config = parse_arguments()
    
    # Display test configuration
    tests_to_run = []
    if config.test_basic:
        tests_to_run.append("Basic Distance")
    if config.test_params:
        tests_to_run.append("Parameter Combinations")
    if config.test_flags:
        tests_to_run.append("Flag Positions")
    
    print(f"Tests to run: {', '.join(tests_to_run)}")
    print(f"Output directory: {config.output_dir}")
    print("=" * 60)
    
    # Create output directory
    output_dir = Path(config.output_dir)
    
    # Track overall results
    all_results = {}
    overall_start = time.time()
    
    try:
        # Run basic distance test
        if config.test_basic:
            basic_results = test_d9_basic_distance()
            all_results["basic_test"] = basic_results
        
        # Run parameter combination tests
        if config.test_params:
            param_results = test_d9_parameter_combinations()
            all_results["parameter_test"] = param_results
        
        # Run flag position tests  
        if config.test_flags:
            flag_results = test_d9_flag_positions()
            all_results["flag_test"] = flag_results
        
        # Calculate total time
        total_time = time.time() - overall_start
        all_results["total_time_seconds"] = total_time
        
        # Save results
        save_results(all_results, output_dir)
        
        # Final summary
        print_header("TESTING COMPLETED")
        print(f"Total runtime: {total_time:.2f} seconds")
        print(f"Results saved to: {output_dir}")
        
        # Print success summary
        success_count = 0
        total_tests = 0
        
        for test_name, test_results in all_results.items():
            if test_name.endswith("_test") and isinstance(test_results, dict):
                total_tests += 1
                if test_results.get("success", False):
                    success_count += 1
        
        print(f"Tests passed: {success_count}/{total_tests}")
        
        if success_count == total_tests:
            print("✓ All tests completed successfully!")
            return 0
        else:
            print("✗ Some tests failed - check results for details")
            return 1
            
    except KeyboardInterrupt:
        print("\n\nTest execution interrupted by user")
        return 130
        
    except Exception as e:
        print(f"\n✗ FATAL ERROR: {e}")
        if config.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = main()
    
    # Pause before exit so user can see results
    print(f"\nPress Enter to exit...")
    try:
        input()
    except:
        pass
    
    sys.exit(exit_code) 