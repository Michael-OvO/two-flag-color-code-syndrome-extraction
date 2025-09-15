# Virtual Environment Setup for stim_analysis

## Quick Start

A Python virtual environment has been set up in `.venv/` with all necessary dependencies installed.

### Activation

**Option 1: Use the convenience script**
```bash
source activate.sh
```

**Option 2: Direct activation**
```bash
source .venv/bin/activate
```

### Deactivation
```bash
deactivate
```

## Installed Packages

### Core Dependencies
- **stim** (1.15.0): Quantum circuit simulator
- **cirq-core** & **cirq-web**: Quantum computing framework
- **numpy**, **scipy**, **matplotlib**: Scientific computing
- **galois**: Finite field arithmetic
- **sinter**: Error correction analysis

### SAT Solvers
- **python-sat**: PyS SAT toolkit
- **ortools**: Google OR-Tools optimization suite
- **z3-solver**: Z3 theorem prover

### Development Tools
- **pytest** & **pytest-cov**: Testing framework
- **black**: Code formatter
- **pymatching**: MWPM decoder
- **ipykernel**: Jupyter notebook support

## Running Scripts

After activation, you can run any script:

```bash
# Run distance calculations
python d5_comprehensive_analysis.py

# Run SAT solver
python solve_wcnf_ortools.py [wcnf_file]

# Run tests
pytest test_d7_d9_comprehensive.py

# Format code
black *.py
```

## Python Version

This environment uses Python 3.13.7. While the main README mentions Python 3.8-3.11, version 3.13 works fine with all dependencies.

## Troubleshooting

If you encounter issues:

1. **Rebuild the environment:**
```bash
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r ../requirements.txt -r ../requirements.dev.txt -r requirements.txt
pip install ortools z3-solver
```

2. **Check Python version:**
```bash
python --version  # Should show Python 3.13.7
```

3. **Verify installations:**
```bash
python -c "import stim; print(f'Stim version: {stim.__version__}')"
python -c "import ortools; print('OR-Tools installed')"
python -c "import z3; print(f'Z3 version: {z3.get_version_string()}')"
```

## Notes

- The virtual environment is local to the `stim_analysis` directory
- All paths in scripts should be relative or use proper path resolution
- The environment includes all dependencies from both root and stim_analysis requirements