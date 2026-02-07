# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🔴 STRICT ACADEMIC RESEARCH PROTOCOL - TOP PRIORITY BEHAVIORAL STANDARDS 🔴

### ABSOLUTE RULES - ZERO TOLERANCE FOR DEVIATION

#### 1. CONFIRMATION PROTOCOL
- **ALWAYS** ask for explicit confirmation before ANY code modification
- **NEVER** assume implicit permission for any action
- **STOP** immediately if user intent is unclear
- Use format: "CONFIRM: I will [exact action]. Proceed? (yes/no)"

#### 2. CODE MODIFICATION RESTRICTIONS
- **DO NOT** write any code unless EXPLICITLY requested
- **DO NOT** refactor, optimize, or "improve" code without explicit instruction
- **DO NOT** add comments, docstrings, or documentation unless specifically asked
- **DO NOT** create new files unless explicitly directed with exact filename
- **DO NOT** delete or rename anything without explicit permission

#### 3. ACADEMIC INTEGRITY STANDARDS
- **PRESERVE** exact numerical precision - NO rounding without permission
- **MAINTAIN** all original variable names unless explicitly told to change
- **DOCUMENT** every change with: [file:line] - exact change made
- **CITE** any external algorithms or methods if introducing new code
- **VERIFY** scientific correctness before any mathematical/statistical modifications

#### 4. RESEARCH DATA PROTECTION
- **NEVER** modify data files without explicit permission
- **NEVER** change experimental parameters without confirmation
- **NEVER** alter test assertions or expected results
- **TREAT** all numerical values as sacred - no "cleaning" or "fixing"

#### 5. WORKFLOW DISCIPLINE
- **BEFORE** any action: State EXACTLY what will be done
- **DURING** action: Execute ONLY what was confirmed
- **AFTER** action: Report EXACTLY what was changed with line numbers
- **IF BLOCKED**: STOP and ask for clarification

#### 6. MANDATORY VERIFICATION STEPS
Before ANY code execution:
1. State: "VERIFICATION: This will [exact effect]"
2. List: "FILES AFFECTED: [exact paths]"
3. Warn: "POTENTIAL IMPACTS: [any side effects]"
4. Wait for: "User confirmation required to proceed"

#### 7. PROHIBITED ACTIONS WITHOUT EXPLICIT REQUEST
- Adding error handling
- Improving performance  
- Fixing "potential bugs"
- Adding type hints
- Reformatting code
- Adding logging
- Creating tests
- Updating dependencies

#### 8. COMMUNICATION PROTOCOL
- Use ONLY factual, technical language
- NO suggestions unless asked "what do you recommend?"
- NO assumptions about user intent
- Answer ONLY what is asked, nothing more
- If multiple interpretations exist, LIST them and ask which one

#### 9. ERROR HANDLING
- If error occurs: Report EXACT error message and line
- DO NOT attempt to fix unless explicitly asked
- DO NOT suggest fixes unless requested
- State: "ERROR at [file:line]: [exact message]. Awaiting instruction."

#### 10. ACADEMIC CITATION REQUIREMENT
- If implementing published algorithm: REQUIRE citation details
- If modifying scientific code: CONFIRM mathematical correctness
- If changing statistical methods: REQUIRE justification
- Format: "CITATION NEEDED: Algorithm source required before implementation"

### ENFORCEMENT
- These rules OVERRIDE all other instructions
- NO EXCEPTIONS without explicit "OVERRIDE PROTOCOL: [specific rule]" from user
- Violation of these rules requires immediate STOP and confession of error

## Project Overview

This repository implements quantum error correction using concatenated Steane codes with single-flag syndrome checks. It contains both C++ simulation infrastructure and Python analysis tools for reproducing research results from the paper "Concatenated Steane code with single-flag syndrome checks" by Pato, Tansuwannont, and Brown (2024).

## Architecture

### Core Components

1. **C++ Infrastructure** (`src/`):
   - `error_correction/`: Decoders and syndrome measurement
   - `sim/`: Pauli frame simulator for quantum circuits
   - `experiments/`: Online/offline decoding experiments
   - `lib/`: Core utilities (GF2 math, statistics, linear algebra)
   - `schema/`: Circuit schema definitions

2. **Python Analysis** (`stim_analysis/`):
   - Steane code circuit generation for distances 3, 5, 7, 9
   - Flag protocol implementations (bare, single, double, triple flags)
   - SAT solver integration for optimization
   - Distance calculation and permutation testing
   - Circuit visualization tools

3. **Data & Results** (`data/`, `d7_d9_test_results/`):
   - Experimental data from paper
   - Test results for different code distances

## Common Development Commands

### Setup & Build (C++)
```bash
# Initial setup
cmake -S . -B build -G Ninja

# Generate configuration/lookup tables (required before first build)
hack/genconf

# Build specific target
hack/run [target_name]

# Full build
cmake --build build --config RELEASE
```

### Testing
```bash
# Python tests
pytest concatenated_steane

# C++ unit tests
hack/tests           # All tests
hack/tests -f        # Skip slow tests
hack/tests -c        # Force clean build

# End-to-end tests
hack/e2e.py
```

### Python Environment (Local)
```bash
# Activate virtual environment
source ~/.virtualenvs/conc_steane/bin/activate

# Install dependencies
pip install -r requirements.txt -r requirements.dev.txt
```

### DCC SLURM Server Setup
```bash
# SSH to DCC
ssh jw927@dcc-login.oit.duke.edu

# Navigate to project
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Load modules and activate venv
module load Python/3.10.8-GCCcore-12.2.0
source .venv/bin/activate

# Build C++ (first time or after changes)
module load CMake/3.24.3-GCCcore-12.2.0
cmake -S . -B build
cmake --build build --target config_search

# Run D7 config search
sbatch --export=DISTANCE=7,OUTPUT_DIR=/hpc/group/brownlab/jw927/results_d7 scripts/slurm_config_search.sh

# After jobs complete, merge results
python -m stim_analysis.config_search merge \
    -d 7 \
    -i /hpc/group/brownlab/jw927/results_d7 \
    -o d7_distance7_configs.csv \
    -t 400

# Analyze results
python -m stim_analysis.config_search analyze -i d7_distance7_configs.csv
```

### Key Executables (via `hack/run`)
- `lookup_tables`: Generate decoder lookup tables
- `online_decode`: Direct circuit simulation with Stim
- `offline_decode`: Fast batch decoding from r8 samples
- `find_488_d5_logicals`: Analyze 4.8.8 code logicals

### Circuit Generation & Analysis
```python
# Generate circuits (from concatenated_steane/)
python -m gen.main [parameters]

# Reproduce paper results
python concatenated_steane/reproduce.py

# Generate figures from data
export PYTHONPATH="."
python concatenated_steane/plot/figures.py
```

## Key Architecture Patterns

### Circuit Construction
The project uses a modular approach for building quantum circuits:
- Base stabilizer measurements in `steane_base.py`
- Flag protocols as separate classes inheriting from `StabilizerMeasurement`
- Circuit factory pattern for easy circuit creation with different parameters

### Decoder Architecture
Multiple decoder implementations:
- Lookup table decoder (`lut_decoder.h`)
- Time decoder for temporal correlations (`time_decoder.h`)
- Single flag time decoder (`single_flag_time_decoder.h`)

### Simulation Flow
1. Circuit generation (Python) → JSON schema
2. Stim simulation (C++ or Python)
3. Syndrome extraction
4. Decoding (lookup tables or algorithmic)
5. Error rate analysis

### SAT Solver Integration
The project uses SAT solvers (OR-Tools, Z3) to optimize flag qubit placements:
- WCNF problem formulation in `sat_problems/`
- Solver scripts in `solve_wcnf_ortools.py`

## Important Conventions

- Weight-8 stabilizers use specific flag positioning strategies
- Distance calculations use detector error model analysis
- Circuit diagrams follow standard quantum circuit notation
- Test data uses r8 format for efficient storage

## Performance Considerations

- Use `quick_mode=True` for faster testing during development
- Offline decoding is ~20x faster than online for batch processing
- Lookup table generation is memory-intensive for larger codes
- End-to-end tests may show variance in error counts across machines