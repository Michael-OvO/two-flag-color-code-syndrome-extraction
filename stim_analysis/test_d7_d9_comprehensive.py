"""
Professional Comprehensive Testing Suite for D7 and D9 Quantum Error Correction Circuits

Optimized testing framework with:
- Configurable test selection (D7, D9, or both)
- Progress tracking with visual indicators
- Clean, structured output with minimal verbosity
- Professional result reporting and analysis

Usage:
    python test_d7_d9_comprehensive.py [--d7] [--d9] [--modules basic,params,flags]
"""

import time
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from contextlib import contextmanager

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    print("Warning: tqdm not available - install with 'pip install tqdm' for progress bars")

# Import the implementations
from d7_2flag import (
    create_d7_circuit_level_2flag,
    test_parameter_combinations_d7,
    test_all_flag_positions_d7,
    create_circuit_with_flag_positions_d7,
    D7_DATA_QUBITS, D7_ANCILLA_QUBITS, D7_FLAG_QUBITS, D7_STABILIZERS
)

from d9_2flag import (
    create_d9_circuit_level_2flag,
    test_parameter_combinations_d9,
    test_all_flag_positions_d9,
    create_circuit_with_flag_positions_d9,
    D9_DATA_QUBITS, D9_ANCILLA_QUBITS, D9_FLAG_QUBITS, D9_STABILIZERS
)

from steane_circuit_level import compute_distance


@dataclass
class TestConfig:
    """Configuration for test execution."""
    test_d7: bool = True
    test_d9: bool = True
    modules: List[str] = None  # ['basic', 'params', 'flags', 'structure']
    output_dir: str = "d7_d9_test_results"
    verbose: bool = False
    
    def __post_init__(self):
        if self.modules is None:
            self.modules = ['basic', 'params', 'flags', 'structure']


class ProgressTracker:
    """Professional progress tracking with fallback."""
    
    def __init__(self, total: int, desc: str = "", disable: bool = False):
        self.total = total
        self.desc = desc
        self.current = 0
        self.disable = disable or not HAS_TQDM
        
        if HAS_TQDM and not self.disable:
            self.pbar = tqdm(total=total, desc=desc, ncols=80, 
                           bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]')
        else:
            self.pbar = None
            if not self.disable:
                print(f"Starting {desc}...")
    
    def update(self, n: int = 1, postfix: str = ""):
        self.current += n
        if self.pbar:
            self.pbar.update(n)
            if postfix:
                self.pbar.set_postfix_str(postfix)
        elif not self.disable and self.current % max(1, self.total // 10) == 0:
            percent = (self.current / self.total) * 100
            print(f"   Progress: {self.current}/{self.total} ({percent:.0f}%) {postfix}")
    
    def close(self, success: bool = True):
        if self.pbar:
            self.pbar.close()
        elif not self.disable:
            status = "DONE" if success else "FAILED"
            print(f"   {status}: {self.desc}")


@contextmanager
def timer(operation: str):
    """Context manager for timing operations."""
    start = time.time()
    try:
        yield
    finally:
        duration = time.time() - start
        print(f"   {operation}: {duration:.2f}s")


def create_output_directory(config: TestConfig) -> Path:
    """Create output directory for test results."""
    output_dir = Path(config.output_dir)
    output_dir.mkdir(exist_ok=True)
    return output_dir


def print_header(title: str, width: int = 60):
    """Print a clean header."""
    print("\n" + "=" * width)
    print(f"{title}")
    print("=" * width)


def test_basic_circuit_creation(config: TestConfig) -> Dict[str, Any]:
    """Test basic circuit creation for selected codes."""
    print_header("BASIC CIRCUIT CREATION")
    results = {}
    
    test_cases = []
    if config.test_d7:
        test_cases.append(("D7", create_d7_circuit_level_2flag, D7_DATA_QUBITS, D7_ANCILLA_QUBITS))
    if config.test_d9:
        test_cases.append(("D9", create_d9_circuit_level_2flag, D9_DATA_QUBITS, D9_ANCILLA_QUBITS))
    
    progress = ProgressTracker(len(test_cases), "Testing basic circuits")
    
    for code_name, create_func, data_qubits, ancilla_qubits in test_cases:
        try:
            with timer(f"{code_name} circuit creation"):
                circuit = create_func()
            
            with timer(f"{code_name} distance computation"):
                distance = compute_distance(circuit)
            
            results[f"{code_name}_basic"] = {
                "success": True,
                "qubits": circuit.num_qubits,
                "measurements": circuit.num_measurements,
                "detectors": circuit.num_detectors,
                "distance": distance,
                "data_qubits": len(data_qubits),
                "ancilla_qubits": len(ancilla_qubits)
            }
            
            print(f"SUCCESS {code_name}: d={distance}, qubits={circuit.num_qubits}, measurements={circuit.num_measurements}")
            
        except Exception as e:
            print(f"FAILED {code_name}: {str(e)[:50]}")
            results[f"{code_name}_basic"] = {"success": False, "error": str(e)}
        
        progress.update(1)
    
    progress.close()
    return results


def test_parameter_combinations(config: TestConfig) -> Dict[str, Any]:
    """Test parameter combinations for selected codes."""
    print_header("PARAMETER COMBINATION TESTING")
    results = {}
    
    test_cases = []
    if config.test_d7:
        test_cases.append(("D7", test_parameter_combinations_d7))
    if config.test_d9:
        test_cases.append(("D9", test_parameter_combinations_d9))
    
    progress = ProgressTracker(len(test_cases), "Testing parameter combinations")
    
    for code_name, test_func in test_cases:
        try:
            with timer(f"{code_name} parameter testing"):
                param_results = test_func()
            
            results[f"{code_name}_parameters"] = param_results
            
            # Count successful configurations
            success_count = sum(1 for v in param_results.values() if isinstance(v, int) and v > 0)
            best_distance = max([v for v in param_results.values() if isinstance(v, int) and v > 0], default=0)
            
            print(f"SUCCESS {code_name}: {success_count}/{len(param_results)} configs, best_distance={best_distance}")
            
        except Exception as e:
            print(f"FAILED {code_name} parameters: {str(e)[:50]}")
            results[f"{code_name}_parameters"] = {"error": str(e)}
        
        progress.update(1)
    
    progress.close()
    return results


def test_complete_flag_permutations(config: TestConfig) -> Dict[str, Any]:
    """Test complete flag permutations for selected codes (all possible combinations)."""
    print_header("COMPLETE FLAG PERMUTATION TESTING")
    results = {}
    
    test_cases = []
    if config.test_d7:
        test_cases.append(("D7", test_all_flag_positions_d7))
    if config.test_d9:
        test_cases.append(("D9", test_all_flag_positions_d9))
    
    progress = ProgressTracker(len(test_cases), "Testing complete flag permutations")
    
    for code_name, test_func in test_cases:
        try:
            print(f"\nStarting COMPLETE {code_name} flag permutation testing...")
            print(f"Warning: This will test ALL possible flag combinations (computationally intensive)")
            
            with timer(f"{code_name} complete flag testing"):
                # Run the complete flag position testing
                perm_results = test_func()
            
            # Convert results to match expected format
            formatted_results = {}
            for positions, distance in perm_results.items():
                formatted_results[positions] = {
                    "distance": distance,
                    "success": distance > 0
                }
            
            results[f"{code_name}_permutations"] = formatted_results
            
            # Analysis
            successful_results = {k: v for k, v in formatted_results.items() if v["success"]}
            best_distance = max([v["distance"] for v in successful_results.values()], default=0)
            best_configs = [k for k, v in successful_results.items() if v["distance"] == best_distance]
            
            print(f"SUCCESS {code_name}: {len(successful_results)}/{len(perm_results)} passed")
            print(f"  Best distance: {best_distance}")
            print(f"  Best configs: {len(best_configs)} found")
            if best_configs:
                print(f"  Top 3 best configs:")
                for i, flag_config in enumerate(best_configs[:3]):
                    print(f"    {i+1}. {list(flag_config)}")
            
            progress.update(1)
            
        except Exception as e:
            print(f"FAILED {code_name} complete flag testing: {str(e)[:100]}")
            results[f"{code_name}_permutations"] = {"error": str(e)}
            progress.update(1)
    
    progress.close()
    return results


def analyze_stabilizer_structures(config: TestConfig) -> Dict[str, Any]:
    """Analyze stabilizer structures for selected codes."""
    print_header("STABILIZER STRUCTURE ANALYSIS")
    results = {}
    
    analyses = []
    if config.test_d7:
        analyses.append(("D7", D7_STABILIZERS, D7_DATA_QUBITS, D7_ANCILLA_QUBITS, D7_FLAG_QUBITS))
    if config.test_d9:
        analyses.append(("D9", D9_STABILIZERS, D9_DATA_QUBITS, D9_ANCILLA_QUBITS, D9_FLAG_QUBITS))
    
    for code_name, stabilizers, data_qubits, ancilla_qubits, flag_qubits in analyses:
        weight4_indices = [i for i, stab in enumerate(stabilizers) if len(stab) == 4]
        weight8_indices = [i for i, stab in enumerate(stabilizers) if len(stab) == 8]
        
        structure_info = {
            "total_stabilizers": len(stabilizers),
            "weight4_count": len(weight4_indices),
            "weight8_count": len(weight8_indices),  
            "data_qubits": len(data_qubits),
            "ancilla_qubits": len(ancilla_qubits),
            "flag_qubits": len(flag_qubits),
            "total_qubits": len(data_qubits) + len(ancilla_qubits) + len(flag_qubits)
        }
        
        results[f"{code_name}_structure"] = structure_info
        
        # Compact summary
        print(f"{code_name}: {len(stabilizers)} stabilizers ({len(weight4_indices)}×wt4, {len(weight8_indices)}×wt8), "
              f"{len(data_qubits)}+{len(ancilla_qubits)}+{len(flag_qubits)}={structure_info['total_qubits']} qubits")
    
    return results


def generate_summary_report(all_results: Dict[str, Any], output_dir: Path, config: TestConfig):
    """Generate a comprehensive summary report."""
    print_header("GENERATING SUMMARY REPORT")
    
    # Create summary
    summary = {
        "test_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "test_configuration": {
            "tested_d7": config.test_d7,
            "tested_d9": config.test_d9,
            "modules": config.modules
        },
        "summary": {},
        "detailed_results": all_results
    }
    
    # Basic circuit results
    if "basic_circuits" in all_results:
        basic = all_results["basic_circuits"]
        summary["summary"]["basic_circuits"] = {
            "D7_success": basic.get("D7_basic", {}).get("success", False) if config.test_d7 else None,
            "D9_success": basic.get("D9_basic", {}).get("success", False) if config.test_d9 else None,
            "D7_distance": basic.get("D7_basic", {}).get("distance", -1) if config.test_d7 else None,
            "D9_distance": basic.get("D9_basic", {}).get("distance", -1) if config.test_d9 else None,
            "D7_qubits": basic.get("D7_basic", {}).get("qubits", -1) if config.test_d7 else None,
            "D9_qubits": basic.get("D9_basic", {}).get("qubits", -1) if config.test_d9 else None,
        }
    
    # Parameter testing results
    if "parameter_combinations" in all_results:
        params = all_results["parameter_combinations"]
        d7_params = params.get("D7_parameters", {}) if config.test_d7 else {}
        d9_params = params.get("D9_parameters", {}) if config.test_d9 else {}
        
        summary["summary"]["parameter_tests"] = {
            "D7_configs_tested": len([k for k in d7_params.keys() if not k == "error"]) if config.test_d7 else 0,
            "D9_configs_tested": len([k for k in d9_params.keys() if not k == "error"]) if config.test_d9 else 0,
            "D7_best_distance": max([v for v in d7_params.values() if isinstance(v, int) and v > 0], default=0) if config.test_d7 else 0,
            "D9_best_distance": max([v for v in d9_params.values() if isinstance(v, int) and v > 0], default=0) if config.test_d9 else 0,
        }
    
    # Flag permutation results
    if "flag_permutations" in all_results:
        perms = all_results["flag_permutations"]
        d7_perms = perms.get("D7_permutations", {}) if config.test_d7 else {}
        d9_perms = perms.get("D9_permutations", {}) if config.test_d9 else {}
        
        d7_successful = {k: v for k, v in d7_perms.items() if v.get("success", False)}
        d9_successful = {k: v for k, v in d9_perms.items() if v.get("success", False)}
        
        summary["summary"]["flag_permutations"] = {
            "D7_tested": len(d7_perms) if config.test_d7 else 0,
            "D9_tested": len(d9_perms) if config.test_d9 else 0,
            "D7_successful": len(d7_successful) if config.test_d7 else 0,
            "D9_successful": len(d9_successful) if config.test_d9 else 0,
            "D7_best_distance": max([v["distance"] for v in d7_successful.values()], default=0) if d7_successful else 0,
            "D9_best_distance": max([v["distance"] for v in d9_successful.values()], default=0) if d9_successful else 0,
        }
        
        if d7_successful:
            best_d7_distance = max([v["distance"] for v in d7_successful.values()])
            best_d7_configs = [k for k, v in d7_successful.items() if v["distance"] == best_d7_distance]
            summary["summary"]["D7_best_flag_configs"] = [list(flag_config) for flag_config in best_d7_configs]
        
        if d9_successful:
            best_d9_distance = max([v["distance"] for v in d9_successful.values()])
            best_d9_configs = [k for k, v in d9_successful.items() if v["distance"] == best_d9_distance]
            summary["summary"]["D9_best_flag_configs"] = [list(flag_config) for flag_config in best_d9_configs]
    
    # Save summary report (convert tuple keys to strings for JSON compatibility)
    summary_file = output_dir / "comprehensive_test_summary.json"
    
    def convert_tuple_keys_to_strings(obj):
        """Recursively convert tuple keys to strings for JSON serialization."""
        if isinstance(obj, dict):
            new_dict = {}
            for key, value in obj.items():
                if isinstance(key, tuple):
                    new_key = str(list(key))  # Convert tuple to string representation of list
                else:
                    new_key = key
                new_dict[new_key] = convert_tuple_keys_to_strings(value)
            return new_dict
        elif isinstance(obj, list):
            return [convert_tuple_keys_to_strings(item) for item in obj]
        else:
            return obj
    
    json_compatible_summary = convert_tuple_keys_to_strings(summary)
    
    with open(summary_file, 'w') as f:
        json.dump(json_compatible_summary, f, indent=2)
    
    # Create human-readable report
    report_file = output_dir / "test_report.txt"
    with open(report_file, 'w') as f:
        f.write("QUANTUM ERROR CORRECTION TESTING REPORT\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Test completed: {summary['test_timestamp']}\n")
        f.write(f"Tested: {'D7 ' if config.test_d7 else ''}{'D9 ' if config.test_d9 else ''}\n")
        f.write(f"Modules: {', '.join(config.modules)}\n\n")
        
        if "basic_circuits" in summary["summary"]:
            basic = summary["summary"]["basic_circuits"]
            f.write("BASIC CIRCUIT TESTING:\n")
            f.write("-" * 30 + "\n")
            if config.test_d7:
                f.write(f"D7 Circuit: {'✓ Success' if basic.get('D7_success') else '✗ Failed'}\n")
                f.write(f"  - Distance: {basic.get('D7_distance', 'N/A')}\n")
                f.write(f"  - Qubits: {basic.get('D7_qubits', 'N/A')}\n")
            if config.test_d9:
                f.write(f"D9 Circuit: {'✓ Success' if basic.get('D9_success') else '✗ Failed'}\n")
                f.write(f"  - Distance: {basic.get('D9_distance', 'N/A')}\n")
                f.write(f"  - Qubits: {basic.get('D9_qubits', 'N/A')}\n")
            f.write("\n")
        
        if "parameter_tests" in summary["summary"]:
            params = summary["summary"]["parameter_tests"]
            f.write("PARAMETER COMBINATION TESTING:\n")
            f.write("-" * 30 + "\n")
            if config.test_d7:
                f.write(f"D7: {params.get('D7_configs_tested', 0)} configurations tested, best distance: {params.get('D7_best_distance', 0)}\n")
            if config.test_d9:
                f.write(f"D9: {params.get('D9_configs_tested', 0)} configurations tested, best distance: {params.get('D9_best_distance', 0)}\n")
            f.write("\n")
        
        if "flag_permutations" in summary["summary"]:
            perms = summary["summary"]["flag_permutations"]
            f.write("FLAG PERMUTATION TESTING:\n")
            f.write("-" * 30 + "\n")
            if config.test_d7:
                f.write(f"D7: {perms.get('D7_tested', 0)} tested, {perms.get('D7_successful', 0)} successful, best distance: {perms.get('D7_best_distance', 0)}\n")
            if config.test_d9:
                f.write(f"D9: {perms.get('D9_tested', 0)} tested, {perms.get('D9_successful', 0)} successful, best distance: {perms.get('D9_best_distance', 0)}\n")
            
            if "D7_best_flag_configs" in summary["summary"]:
                f.write(f"\nBest D7 flag configurations:\n")
                for flag_config in summary["summary"]["D7_best_flag_configs"]:
                    f.write(f"  - {flag_config}\n")
            
            if "D9_best_flag_configs" in summary["summary"]:
                f.write(f"\nBest D9 flag configurations:\n")
                for flag_config in summary["summary"]["D9_best_flag_configs"]:
                    f.write(f"  - {flag_config}\n")
    
    print(f"Report saved: {summary_file}")
    print(f"Summary saved: {report_file}")


def parse_arguments() -> TestConfig:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Professional testing suite for D7 and D9 quantum error correction circuits",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument("--d7", action="store_true", help="Test only D7 circuits")
    parser.add_argument("--d9", action="store_true", help="Test only D9 circuits")
    parser.add_argument("--modules", type=str, default="basic,params,flags,structure",
                       help="Comma-separated list of modules to test (basic,params,flags,structure)")
    parser.add_argument("--output", type=str, default="d7_d9_test_results",
                       help="Output directory for results")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    
    args = parser.parse_args()
    
    # If neither --d7 nor --d9 specified, test both
    if not args.d7 and not args.d9:
        test_d7 = test_d9 = True
    else:
        test_d7 = args.d7
        test_d9 = args.d9
    
    modules = [m.strip() for m in args.modules.split(",")]
    
    return TestConfig(
        test_d7=test_d7,
        test_d9=test_d9,
        modules=modules,
        output_dir=args.output,
        verbose=args.verbose
    )


def main():
    """Run comprehensive testing with professional output."""
    config = parse_arguments()
    
    print("QUANTUM ERROR CORRECTION TESTING SUITE")
    print("=" * 60)
    codes_to_test = []
    if config.test_d7:
        codes_to_test.append("D7")
    if config.test_d9:
        codes_to_test.append("D9")
    
    print(f"Testing: {', '.join(codes_to_test)}")
    print(f"Modules: {', '.join(config.modules)}")
    print(f"Output: {config.output_dir}")
    print("=" * 60)
    
    # Create output directory
    output_dir = create_output_directory(config)
    
    # Track overall timing
    overall_start = time.time()
    all_results = {}
    
    try:
        # Module execution based on configuration
        module_map = {
            'basic': ('Basic circuit creation', test_basic_circuit_creation),
            'structure': ('Stabilizer structure analysis', analyze_stabilizer_structures),
            'params': ('Parameter combinations', test_parameter_combinations),
            'flags': ('Complete flag permutations', test_complete_flag_permutations)
        }
        
        for module_key in config.modules:
            if module_key in module_map:
                module_name, module_func = module_map[module_key]
                print(f"\nRunning {module_name}...")
                results = module_func(config)
                all_results[module_key] = results
        
        # Generate comprehensive report
        generate_summary_report(all_results, output_dir, config)
        
        # Final summary
        total_time = time.time() - overall_start
        print_header("TESTING COMPLETED")
        print(f"Total runtime: {total_time:.2f}s")
        print(f"Results: {output_dir}")
        print("\nFiles generated:")
        print(f"  {output_dir}/comprehensive_test_summary.json")
        print(f"  {output_dir}/test_report.txt")
        if 'flags' in config.modules:
            print(f"  circuit_diagrams/*.svg (generated by flag testing)")
        
    except Exception as e:
        print(f"\nFAILED: {e}")
        if config.verbose:
            import traceback
            traceback.print_exc()
        
        # Save partial results
        if all_results:
            error_file = output_dir / "partial_results.json"
            
            def convert_tuple_keys_to_strings(obj):
                """Recursively convert tuple keys to strings for JSON serialization."""
                if isinstance(obj, dict):
                    new_dict = {}
                    for key, value in obj.items():
                        if isinstance(key, tuple):
                            new_key = str(list(key))  # Convert tuple to string representation of list
                        else:
                            new_key = key
                        new_dict[new_key] = convert_tuple_keys_to_strings(value)
                    return new_dict
                elif isinstance(obj, list):
                    return [convert_tuple_keys_to_strings(item) for item in obj]
                else:
                    return obj
            
            json_compatible_results = convert_tuple_keys_to_strings(all_results)
            
            with open(error_file, 'w') as f:
                json.dump(json_compatible_results, f, indent=2)
            print(f"Partial results: {error_file}")


if __name__ == "__main__":
    main()