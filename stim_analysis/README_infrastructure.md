# Steane QEC Infrastructure

A comprehensive, object-oriented library for quantum error correction circuit construction, testing, and analysis using Steane codes.

## Overview

This infrastructure provides an easy-to-use, intuitive system for working with quantum error correction circuits for distances 3, 5, 7, and 9, with support for various flag protocols (0-3 flags) and comprehensive testing capabilities.

## Features

- **Easy Circuit Creation**: Simple interface to create circuits with different parameters
- **Multiple Code Distances**: Support for D3, D5, D7, and D9 Steane codes  
- **Flexible Flag Protocols**: Bare, single, double, and triple flag implementations
- **Comprehensive Testing**: Automated distance calculation and flag permutation testing
- **Circuit Visualization**: Automatic diagram generation and comparison tools
- **Performance Analysis**: Benchmarking and optimization utilities

## Quick Start

### Basic Circuit Creation

```python
from circuit_factory import quick_circuit, CircuitFactory

# Simple circuit creation
circuit = quick_circuit(distance=5, flags=2)  # D5 with double flags

# Using the factory for more control
factory = CircuitFactory()
circuit = factory.create_circuit(
    distance=5, 
    flags=2, 
    error_rate=0.001,
    measurement_error=True,
    initial_observable=False
)
```

### Running Tests

```python
from testing_suite import quick_distance_test, TestSuite

# Quick distance test
results = quick_distance_test()
for name, result in results.items():
    print(f"{name}: distance {result.distance}")

# Comprehensive testing
suite = TestSuite(output_dir="my_results")
all_results = suite.run_comprehensive_test(quick_mode=True)
```

### Flag Permutation Testing

```python
from testing_suite import quick_permutation_test

# Test different flag positions for D5
perm_results = quick_permutation_test(distance=5)
best_distance = max(r.distance for r in perm_results.values() if r.success)
print(f"Best distance achieved: {best_distance}")
```

### Circuit Visualization

```python
from visualization import generate_all_diagrams

# Generate all standard comparison diagrams
diagrams = generate_all_diagrams(output_dir="my_diagrams")
print(f"Generated {len(diagrams)} diagrams")
```

## Module Overview

### Core Infrastructure (`steane_base.py`)

- **SteaneCode**: Represents a quantum error correction code with all parameters
- **StabilizerMeasurement**: Abstract base class for measurement protocols
- **CircuitBuilder**: Systematic circuit construction with different protocols
- **Utility Functions**: Basic quantum operations (CNOT, Hadamard, etc.)

### Code Registry (`code_registry.py`)

- **CodeRegistry**: Central registry for all code definitions
- **Predefined Codes**: D3, D5, D7, D9 with complete parameter sets
- **Easy Access**: Get codes by distance or name

```python
from code_registry import get_steane_code, get_code_info

d5_code = get_steane_code(5)
print(get_code_info("D5"))  # Human-readable information
```

### Flag Protocols (`flag_protocols.py`)

- **BareProtocol**: No flag qubits (simplest)
- **SingleFlagProtocol**: One flag per stabilizer
- **DoubleFlagProtocol**: Two flags for enhanced error detection
- **TripleFlagProtocol**: Three flags for maximum fault tolerance

```python
from flag_protocols import get_protocol

protocol = get_protocol(flags=2, code_distance=5)  # Double flag for D5
```

### Circuit Factory (`circuit_factory.py`)

- **CircuitFactory**: High-level interface for circuit creation
- **CircuitAnalyzer**: Analysis tools for circuit properties
- **Comparison Utilities**: Easy protocol and distance comparisons

```python
from circuit_factory import compare_flag_protocols, compare_distances

# Compare different flag protocols for D5
comparison = compare_flag_protocols(distance=5)

# Compare different distances with single flags
comparison = compare_distances(flags=1)
```

### Testing Suite (`testing_suite.py`)

- **TestSuite**: Comprehensive testing framework
- **Automated Testing**: Distance calculations, permutations, performance
- **Result Management**: Automatic saving and organization

```python
from testing_suite import TestSuite

suite = TestSuite(output_dir="test_results")

# Test all distance/protocol combinations
distance_results = suite.test_all_distances()

# Test flag permutations for optimal placement
perm_results = suite.test_flag_permutations(distance=5)

# Performance benchmarking
perf_results = suite.benchmark_performance()
```

### Visualization (`visualization.py`)

- **DiagramGenerator**: SVG circuit diagram generation
- **ResultsVisualizer**: Text summaries and analysis reports
- **Comparison Tools**: Side-by-side circuit comparisons

```python
from visualization import DiagramGenerator, ResultsVisualizer

# Generate circuit diagrams
generator = DiagramGenerator(output_dir="diagrams")
diagrams = generator.generate_comparison_suite()

# Create result summaries
visualizer = ResultsVisualizer(output_dir="summaries")
summary = visualizer.create_distance_summary(test_results)
```

## Advanced Usage

### Custom Flag Positions

```python
factory = CircuitFactory()

# Test specific flag positions for weight-8 stabilizers
circuit = factory.create_circuit(
    distance=5,
    flags=2,
    flag_positions=[6, 7, 3, 4]  # Custom positions
)
```

### Batch Circuit Creation

```python
factory = CircuitFactory()

# Create test suite with specific configurations
circuits = factory.create_test_suite(
    distances=[3, 5, 7],
    flag_counts=[1, 2, 3],
    measurement_error=True
)

# Create permutation circuits for analysis
perm_circuits = factory.create_flag_permutation_circuits(
    distance=5,
    flag_positions_list=[
        [1, 5, 3, 7],  # Configuration 1
        [0, 6, 2, 4],  # Configuration 2
        [6, 7, 3, 4],  # Configuration 3
    ]
)
```

### Comprehensive Analysis Workflow

```python
from testing_suite import TestSuite
from visualization import DiagramGenerator, ResultsVisualizer

# 1. Run comprehensive tests
suite = TestSuite(output_dir="analysis_results")
results = suite.run_comprehensive_test(quick_mode=False)

# 2. Generate visualizations
generator = DiagramGenerator(output_dir="circuit_diagrams")
diagrams = generator.generate_comparison_suite()

# 3. Create summaries
visualizer = ResultsVisualizer(output_dir="summaries")
if "distance_tests" in results:
    distance_summary = visualizer.create_distance_summary(results["distance_tests"])
if "permutation_tests" in results:
    perm_summary = visualizer.create_permutation_summary(
        results["permutation_tests"]["D5"], distance=5
    )
```

## Example Scripts

### `example_usage.py`

Comprehensive demonstration script showing all infrastructure capabilities:

```bash
cd stim_analysis
python example_usage.py
```

This will:
- Create circuits with different configurations
- Run distance and permutation tests
- Generate circuit diagrams
- Create analysis summaries
- Save all results to `example_output/`

## File Organization

After running tests and visualizations, your directory will be organized as:

```
stim_analysis/
├── steane_base.py              # Core infrastructure
├── code_registry.py            # Code definitions
├── flag_protocols.py           # Flag measurement protocols
├── circuit_factory.py          # Circuit creation interface
├── testing_suite.py            # Testing framework
├── visualization.py            # Diagram and summary generation
├── example_usage.py            # Comprehensive examples
├── README_infrastructure.md    # This file
│
├── test_results/               # Test outputs
│   ├── distance_test_results.json
│   ├── flag_permutation_D5_results.json
│   ├── performance_benchmark_results.json
│   └── test_summary.json
│
├── circuit_diagrams/           # SVG diagrams
│   ├── distance_comparison_*.svg
│   ├── protocol_comparison_*.svg
│   └── permutation_*.svg
│
└── analysis_summaries/         # Text summaries
    ├── distance_summary.txt
    ├── permutation_summary_D5.txt
    └── performance_summary.txt
```

## Integration with Existing Code

This infrastructure is designed to **complement** your existing code without modification. It:

- Uses the same utility functions (`reset_with_noise`, `cnot_with_noise`, etc.)
- Implements the same measurement protocols as your existing files
- Provides the same `compute_distance` function interface
- Maintains compatibility with existing Stim circuit structures

You can continue using your existing files (`steane_circuit_level.py`, `d5_2_flag_3_flag_exp.py`, etc.) while also utilizing this infrastructure for easier circuit creation and testing.

## Performance Considerations

- **Quick Mode**: Most functions have a `quick_mode` option for faster testing
- **Batch Processing**: Use test suites for efficient multiple circuit testing
- **Selective Testing**: Specify which distances/protocols to test
- **Caching**: Results are automatically saved to avoid re-computation

## Extending the Infrastructure

### Adding New Codes

```python
from steane_base import CodeParameters
from code_registry import CodeRegistry

# Define new code parameters
new_code_params = CodeParameters(
    distance=11,
    name="D11",
    data_qubits=list(range(127)),  # Your qubit assignments
    # ... other parameters
)

# Register the new code
CodeRegistry.register_code(new_code_params)
```

### Adding New Protocols

```python
from steane_base import StabilizerMeasurement

class MyCustomProtocol(StabilizerMeasurement):
    def measure_x_stabilizer(self, circuit, data_qubits, ancilla, 
                           gate_error_rate, measurement_error_rate, **kwargs):
        # Your custom implementation
        pass
    
    def measure_z_stabilizer(self, circuit, data_qubits, ancilla,
                           gate_error_rate, measurement_error_rate, **kwargs):
        # Your custom implementation  
        pass
    
    def get_measurements_per_stabilizer(self):
        return 2  # Number of measurements per stabilizer
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all files are in the same directory
2. **Memory Issues**: Use `quick_mode=True` for large test suites
3. **Missing Dependencies**: Ensure `stim` is installed and working
4. **File Permissions**: Check write permissions for output directories

### Performance Tips

1. **Start Small**: Test with D3 and D5 before moving to larger codes
2. **Use Quick Mode**: Enable quick mode for initial exploration
3. **Limit Combinations**: Use `max_combinations` parameter for permutation tests
4. **Save Results**: Results are cached to avoid re-computation

## Getting Help

1. **Example Script**: Run `python example_usage.py` for comprehensive examples
2. **Function Documentation**: All functions have detailed docstrings
3. **Code Info**: Use `get_code_info()` to understand code parameters
4. **Test Results**: Check saved JSON files for detailed results

## Summary

This infrastructure provides a complete, easy-to-use system for quantum error correction research with Steane codes. It eliminates repetitive code, provides comprehensive testing capabilities, and maintains compatibility with existing implementations while offering significant improvements in usability and organization.