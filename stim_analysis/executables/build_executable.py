#!/usr/bin/env python3
"""
Build script for creating D9 test executable for Windows

This script uses PyInstaller to create a standalone Windows executable
that includes all dependencies and can run without internet.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description, exit_on_failure=True):
    """Run a command and handle errors."""
    print(f"\n{description}...")
    print(f"Running: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(" Success!")
        return result
    except subprocess.CalledProcessError as e:
        print(f" Failed: {e}")
        if exit_on_failure:
            print(f"STDOUT: {e.stdout}")
            print(f"STDERR: {e.stderr}")
            sys.exit(1)
        else:
            return None

def install_dependencies():
    """Install required dependencies."""
    print("Installing dependencies...")
    
    # Install PyInstaller if not already installed
    try:
        import PyInstaller
        print(" PyInstaller already installed")
    except ImportError:
        run_command([sys.executable, "-m", "pip", "install", "pyinstaller"], 
                   "Installing PyInstaller")
    
    # Try to install stim using different methods
    stim_installed = False
    
    # Check if stim is already available
    try:
        import stim
        print(f" stim already installed (version {stim.__version__})")
        stim_installed = True
    except ImportError:
        pass
    
    if not stim_installed:
        print("Attempting to install stim...")
        
        # Try method 1: pre-built wheel
        result = run_command([sys.executable, "-m", "pip", "install", "--only-binary=all", "stim>=1.12.0"],
                           "Installing stim (pre-built wheel)", exit_on_failure=False)
        if result:
            stim_installed = True
        else:
            print("Pre-built wheel installation failed, trying conda...")
            
            # Try method 2: conda-forge
            result = run_command(["conda", "install", "-c", "conda-forge", "stim", "-y"],
                               "Installing stim via conda", exit_on_failure=False)
            if result:
                stim_installed = True
            else:
                print("Conda installation failed, skipping source build for now...")
                print("Source build tends to fail on Windows with non-English locales.")
    
    if not stim_installed:
        print("WARNING: Could not install stim. The executable may not work properly.")
        print("Please install stim manually before running the executable:")
        print("  pip install stim")
    
    # Install tqdm
    try:
        import tqdm
        print(" tqdm already installed")
    except ImportError:
        run_command([sys.executable, "-m", "pip", "install", "tqdm>=4.64.0"],
                   "Installing tqdm")

def create_pyinstaller_spec():
    """Create PyInstaller spec file for the executable."""
    spec_content = """
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['d9_test_executable.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('../circuits/d9_circuits.py', '.'),
        ('../circuits/d7_circuits.py', '.'),
        ('../circuits/base.py', '.'),
    ],
    hiddenimports=[
        'stim',
        'tqdm',
        'numpy',
        'typing',
        'dataclasses',
        'pathlib',
        'itertools',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'tkinter',
        'scipy',
        'pandas',
        'jupyter',
        'notebook',
        'IPython',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='d9_test_executable',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
"""
    
    with open("d9_test_executable.spec", "w") as f:
        f.write(spec_content.strip())
    
    print(" PyInstaller spec file created")

def build_executable():
    """Build the executable using PyInstaller."""
    # Clean previous builds
    if Path("build").exists():
        import shutil
        shutil.rmtree("build")
        print(" Cleaned previous build directory")
    
    if Path("dist").exists():
        import shutil
        shutil.rmtree("dist")
        print(" Cleaned previous dist directory")
    
    # Build the executable
    run_command([sys.executable, "-m", "PyInstaller", "--clean", "d9_test_executable.spec"],
               "Building executable with PyInstaller")

def verify_build():
    """Verify the build was successful."""
    exe_path = Path("dist/d9_test_executable.exe")
    
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print(f" Executable created successfully!")
        print(f"  Path: {exe_path.absolute()}")
        print(f"  Size: {size_mb:.1f} MB")
        return True
    else:
        print(" Executable not found in dist directory")
        return False

def create_user_guide():
    """Create a user guide for the executable."""
    guide_content = """
D9 QUANTUM ERROR CORRECTION TESTING EXECUTABLE
=============================================

This is a standalone Windows executable for testing D9 (distance 9) 
quantum error correction circuits. It can run on Windows servers 
without internet connectivity.

USAGE:
------
d9_test_executable.exe [options]

OPTIONS:
--------
  --basic      Run basic distance test only (default)
  --params     Run parameter combination tests  
  --flags      Run flag position tests
  --all        Run all tests (basic, params, flags)
  --output DIR Output directory for results (default: d9_test_results)
  --verbose    Enable verbose output
  --help       Show help message

EXAMPLES:
---------
# Run basic distance test (default)
d9_test_executable.exe

# Run all tests
d9_test_executable.exe --all

# Run only parameter tests with custom output directory
d9_test_executable.exe --params --output my_results

# Run with verbose output
d9_test_executable.exe --basic --verbose

OUTPUT:
-------
The executable will create an output directory containing:
- d9_test_results.json: Detailed test results in JSON format
- d9_test_report.txt: Human-readable test report

All output is printed to the terminal/console window.
The executable will pause at the end so you can read the results
before the window closes.

 EXPECTED OUTPUT EXAMPLE (Basic Test):
 ------------------------------------
 D9 QUANTUM ERROR CORRECTION DISTANCE TESTING
 ============================================================
 Standalone executable for testing D9 quantum circuits
 ============================================================
 Tests to run: Basic Distance
 Output directory: d9_test_results
 ============================================================

 ============================================================
 D9 BASIC DISTANCE TESTING
 ============================================================
 Creating D9 circuit...
 Circuit created in 0.15s
 Circuit properties:
   - Total qubits: 121
   - Measurements: 192
   - Detectors: 168
   - Data qubits: 49
   - Ancilla qubits: 24
   - Flag qubits: 48

 Computing distance (this may take several minutes)...
 Distance computed in 45.23s
 RESULT: D9 circuit distance = 9
 [SUCCESS]: Distance meets or exceeds theoretical maximum (9)

 Results saved:
   - JSON: d9_test_results\\d9_test_results.json
   - Report: d9_test_results\\d9_test_report.txt

 ============================================================
 TESTING COMPLETED
 ============================================================
 Total runtime: 45.38 seconds
 Results saved to: d9_test_results
 Tests passed: 1/1
  All tests completed successfully!

 Press Enter to exit...

 EXPECTED OUTPUT EXAMPLE (Flag Test):
 -----------------------------------
 D9 QUANTUM ERROR CORRECTION DISTANCE TESTING
 ============================================================
 Tests to run: Flag Positions
 ============================================================

 ============================================================
 D9 COMPREHENSIVE FLAG POSITION TESTING
 ============================================================
 Testing ALL D9 flag position combinations...
 WARNING: This will test ALL possible flag combinations!
 This is computationally intensive and may take 30-90 minutes.
 The test will generate all ways to choose 4 positions from 8,
 then all ways to split these 4 positions between flag1 (2) and flag2 (2).

 Total combinations to test: 420
 Starting comprehensive flag position testing...
 Testing D9 flag position combinations for weight-8 stabilizers...
 Tested 100 combinations...
 Tested 200 combinations...
 Tested 300 combinations...
 Tested 400 combinations...

 Comprehensive flag position testing completed in 2847.52s
 Summary: 387/420 positions successful
 Best distance achieved: 9
 Number of optimal configurations: 42
 Top 10 best flag configurations:
   1. [1, 5, 3, 7] -> distance 9
   2. [0, 6, 2, 4] -> distance 9
   ...

 Press Enter to exit...

SYSTEM REQUIREMENTS:
-------------------
- Windows 10 or later
- At least 4GB RAM (8GB recommended for flag testing)
- 500MB free disk space

 NOTES:
 ------
 - The basic distance test typically takes 30-60 seconds
 - Parameter tests take 2-5 minutes
 - Flag position tests are COMPREHENSIVE and test ALL possible combinations
 - Flag tests can take 30-90 minutes (tests all permutations)
 - All output appears in the console window
 - Results are automatically saved to files
 - The executable is completely self-contained
"""
    
    with open("D9_Test_User_Guide.txt", "w", encoding="utf-8") as f:
        f.write(guide_content.strip())
    
    print(" User guide created: D9_Test_User_Guide.txt")

def main():
    """Main build process."""
    print("D9 QUANTUM ERROR CORRECTION EXECUTABLE BUILD SCRIPT")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not Path("d9_test_executable.py").exists():
        print(" d9_test_executable.py not found!")
        print("Make sure you're running this script in the stim_analysis directory")
        sys.exit(1)
    
    # Build process
    try:
        install_dependencies()
        create_pyinstaller_spec()
        build_executable()
        
        if verify_build():
            create_user_guide()
            
            print("\n" + "=" * 60)
            print("BUILD COMPLETED SUCCESSFULLY!")
            print("=" * 60)
            print("Files created:")
            print("  - dist/d9_test_executable.exe  (Main executable)")
            print("  - D9_Test_User_Guide.txt       (Usage instructions)")
            print("\nTo test the executable:")
            print("  cd dist")
            print("  d9_test_executable.exe --help")
            print("  d9_test_executable.exe --basic")
            
        else:
            print(" Build failed - executable not created")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nBuild interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f" Build failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 