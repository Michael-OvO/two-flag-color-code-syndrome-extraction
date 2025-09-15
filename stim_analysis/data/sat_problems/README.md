# Distance 9 SAT Problems

This directory contains SAT problems in WDIMACS format generated from Distance 9 quantum error correction circuits.

## Files
- `*.wcnf`: SAT problems in WDIMACS format
- `README.md`: This file

## Solving with External Tools

### Using pysat (Python)
```python
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF

# Load and solve
wcnf = WCNF(from_file="D9_2flag_standard.wcnf")
with RC2(wcnf) as rc2:
    solution = rc2.compute()
    if solution:
        print(f"Distance: {rc2.cost}")
```

### Using CASHWMaxSAT (External)
```bash
# Download solver
wget https://maxsat-evaluations.github.io/2023/mse23-solver-src/exact/CASHWMaxSAT-CorePlus.zip
unzip CASHWMaxSAT-CorePlus.zip

# Solve problem
./CASHWMaxSAT-CorePlus/bin/cashwmaxsatcoreplus -bm -m D9_2flag_standard.wcnf
```

### Using Open-WBO
```bash
# Install Open-WBO
git clone https://github.com/sat-group/open-wbo.git
cd open-wbo && make

# Solve problem
./open-wbo D9_2flag_standard.wcnf
```

## WDIMACS Format
The WDIMACS format contains:
- Header: `p wcnf <variables> <clauses> <top_weight>`
- Clauses: `<weight> <literal1> <literal2> ... 0`

Soft clauses (weight 1) represent error mechanisms.
Hard clauses (high weight) represent consistency constraints.
The goal is to find the minimum weight of soft clauses to violate.
