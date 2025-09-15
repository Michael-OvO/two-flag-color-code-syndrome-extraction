#!/bin/bash
# Convenience script to activate the stim_analysis virtual environment

# Navigate to the directory of this script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if virtual environment exists
if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    echo "Virtual environment not found at $SCRIPT_DIR/.venv"
    echo "Please run the setup first."
    exit 1
fi

# Activate the virtual environment
source "$SCRIPT_DIR/.venv/bin/activate"

echo "✅ Virtual environment activated!"
echo "Python: $(which python)"
echo "Python version: $(python --version)"
echo ""
echo "Available tools:"
echo "  - stim: Quantum circuit simulator"
echo "  - pytest: Run tests"
echo "  - black: Code formatter"
echo "  - OR-Tools & Z3: SAT solvers"
echo ""
echo "To deactivate, run: deactivate"