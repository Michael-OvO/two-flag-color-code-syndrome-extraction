#!/usr/bin/env python3
"""
Visualization tool for D5 flag/CNOT search coverage.

This creates visualizations to prove that all combinations are being tested correctly.
"""

import sys
import os
import json
import itertools
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from typing import List, Dict, Tuple, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d5_flag_cnot_search_improved import (
    generate_flag_position_combinations,
    generate_cnot_orderings,
    Configuration
)


def visualize_flag_combinations(save_path: Optional[str] = None):
    """
    Create a visualization of all flag position combinations.
    
    Shows a matrix where each row is a combination and columns show which
    positions are selected for flag1 (blue) and flag2 (red).
    """
    combinations = generate_flag_position_combinations()
    
    # Create matrix: rows = combinations, columns = positions 0-7
    n_combos = len(combinations)
    matrix = np.zeros((n_combos, 8))
    
    for i, combo in enumerate(combinations):
        flag1_positions = combo[:2]
        flag2_positions = combo[2:]
        
        for pos in flag1_positions:
            matrix[i, pos] = 1  # Flag1
        for pos in flag2_positions:
            matrix[i, pos] = 2  # Flag2
    
    # Create figure
    fig, ax = plt.subplots(figsize=(10, 12))
    
    # Create custom colormap: white=0, blue=1, red=2
    colors = ['white', 'cornflowerblue', 'lightcoral']
    n_bins = 3
    cmap = LinearSegmentedColormap.from_list('custom', colors, N=n_bins)
    
    # Plot matrix
    im = ax.imshow(matrix, cmap=cmap, aspect='auto', vmin=0, vmax=2)
    
    # Set labels
    ax.set_xlabel('Data Qubit Position', fontsize=12)
    ax.set_ylabel('Flag Combination Index', fontsize=12)
    ax.set_title(f'All {n_combos} Flag Position Combinations\n(Blue = Flag1, Red = Flag2)', fontsize=14)
    
    # Set ticks
    ax.set_xticks(range(8))
    ax.set_xticklabels(range(8))
    
    # Show subset of y-ticks to avoid crowding
    y_tick_spacing = max(1, n_combos // 20)
    ax.set_yticks(range(0, n_combos, y_tick_spacing))
    ax.set_yticklabels(range(0, n_combos, y_tick_spacing))
    
    # Add grid
    ax.set_xticks(np.arange(-.5, 8, 1), minor=True)
    ax.set_yticks(np.arange(-.5, n_combos, 1), minor=True)
    ax.grid(which='minor', color='gray', linestyle='-', linewidth=0.1)
    
    # Add legend
    legend_elements = [
        patches.Patch(facecolor='cornflowerblue', label='Flag 1'),
        patches.Patch(facecolor='lightcoral', label='Flag 2')
    ]
    ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.15, 1))
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved flag combinations visualization to {save_path}")
    else:
        plt.show()
    
    return fig


def visualize_cnot_orderings_sample(sample_size: int = 100, save_path: Optional[str] = None):
    """
    Visualize a sample of CNOT orderings to show the diversity of permutations.
    
    Creates a heatmap where each row is a CNOT ordering and columns show
    the order in which each data qubit is accessed.
    """
    orderings = generate_cnot_orderings(sample_size=sample_size, seed=42)
    
    # Create matrix: rows = orderings, columns = positions in sequence
    matrix = np.array(orderings)
    
    # Create figure
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Plot heatmap
    im = ax.imshow(matrix, cmap='viridis', aspect='auto', vmin=0, vmax=7)
    
    # Set labels
    ax.set_xlabel('Position in CNOT Sequence', fontsize=12)
    ax.set_ylabel('CNOT Ordering Index', fontsize=12)
    ax.set_title(f'Sample of {sample_size} CNOT Orderings\n(Color = Data Qubit Index)', fontsize=14)
    
    # Set ticks
    ax.set_xticks(range(8))
    ax.set_xticklabels(range(8))
    
    # Show subset of y-ticks
    y_tick_spacing = max(1, sample_size // 20)
    ax.set_yticks(range(0, sample_size, y_tick_spacing))
    ax.set_yticklabels(range(0, sample_size, y_tick_spacing))
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Data Qubit Index', rotation=270, labelpad=15)
    cbar.set_ticks(range(8))
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved CNOT orderings visualization to {save_path}")
    else:
        plt.show()
    
    return fig


def visualize_coverage_matrix(
    results_file: Optional[str] = None,
    save_path: Optional[str] = None
):
    """
    Create a coverage matrix showing which flag/CNOT combinations have been tested.
    
    If results_file is provided, shows actual test coverage.
    Otherwise, shows the theoretical coverage space.
    """
    flag_combos = generate_flag_position_combinations()
    cnot_sample = generate_cnot_orderings(sample_size=100, seed=42)
    
    # Create coverage matrix
    n_flags = len(flag_combos)
    n_cnots = len(cnot_sample)
    coverage = np.zeros((n_flags, n_cnots))
    
    # If results file provided, load actual coverage
    if results_file and os.path.exists(results_file):
        with open(results_file, 'r') as f:
            data = json.load(f)
        
        results = data.get('results', {})
        
        # Map results to matrix
        for config_str in results.keys():
            try:
                config = Configuration.from_string(config_str)
                
                # Find indices
                flag_idx = None
                cnot_idx = None
                
                for i, fc in enumerate(flag_combos):
                    if fc == config.flag_positions:
                        flag_idx = i
                        break
                
                for j, co in enumerate(cnot_sample):
                    if co == config.cnot_ordering:
                        cnot_idx = j
                        break
                
                if flag_idx is not None and cnot_idx is not None:
                    coverage[flag_idx, cnot_idx] = 1
            except:
                continue
        
        title = f'Actual Test Coverage\n({np.sum(coverage):.0f}/{n_flags*n_cnots} tested)'
    else:
        # Show theoretical full coverage
        coverage = np.ones((n_flags, n_cnots))
        title = f'Theoretical Full Coverage\n({n_flags} flags × {n_cnots} CNOTs = {n_flags*n_cnots} configs)'
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Plot coverage
    im = ax.imshow(coverage, cmap='RdYlGn', aspect='auto', vmin=0, vmax=1)
    
    # Set labels
    ax.set_xlabel('CNOT Ordering Index', fontsize=12)
    ax.set_ylabel('Flag Combination Index', fontsize=12)
    ax.set_title(title, fontsize=14)
    
    # Set ticks
    x_tick_spacing = max(1, n_cnots // 20)
    ax.set_xticks(range(0, n_cnots, x_tick_spacing))
    ax.set_xticklabels(range(0, n_cnots, x_tick_spacing))
    
    y_tick_spacing = max(1, n_flags // 20)
    ax.set_yticks(range(0, n_flags, y_tick_spacing))
    ax.set_yticklabels(range(0, n_flags, y_tick_spacing))
    
    # Add grid
    ax.grid(which='both', color='gray', linestyle='-', linewidth=0.1, alpha=0.3)
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Tested', rotation=270, labelpad=15)
    cbar.set_ticks([0, 1])
    cbar.set_ticklabels(['No', 'Yes'])
    
    # Add coverage statistics
    coverage_pct = 100 * np.sum(coverage) / (n_flags * n_cnots)
    ax.text(0.02, 0.98, f'Coverage: {coverage_pct:.1f}%', 
            transform=ax.transAxes, fontsize=10,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved coverage matrix to {save_path}")
    else:
        plt.show()
    
    return fig


def create_circuit_diagram_comparison(sample_configs: int = 3, save_path: Optional[str] = None):
    """
    Create visual comparison of different circuit configurations.
    
    Shows how flag positions and CNOT orderings affect the circuit structure.
    """
    import stim
    
    # Select diverse configurations
    configs = [
        # Standard configuration
        ([0, 1, 2, 3], [0, 1, 2, 3, 4, 5, 6, 7], "Standard"),
        # Reversed CNOT ordering
        ([0, 1, 2, 3], [7, 6, 5, 4, 3, 2, 1, 0], "Reversed CNOTs"),
        # Different flag positions
        ([0, 7, 3, 5], [0, 1, 2, 3, 4, 5, 6, 7], "Alternate Flags"),
    ]
    
    fig, axes = plt.subplots(sample_configs, 1, figsize=(14, 4*sample_configs))
    if sample_configs == 1:
        axes = [axes]
    
    for idx, (flag_pos, cnot_ord, label) in enumerate(configs[:sample_configs]):
        ax = axes[idx]
        
        # Create simplified representation of the circuit
        # Show the order of operations
        operations = []
        
        # Track CNOT sequence with flag insertions
        flag1_positions = set(flag_pos[:2])
        flag2_positions = set(flag_pos[2:])
        
        for i, data_idx in enumerate(cnot_ord):
            operations.append(('D', data_idx))
            if data_idx in flag1_positions:
                operations.append(('F1', -1))
            if data_idx in flag2_positions:
                operations.append(('F2', -1))
        
        # Visualize as timeline
        x_positions = range(len(operations))
        colors = []
        labels_list = []
        
        for op_type, op_idx in operations:
            if op_type == 'D':
                colors.append('steelblue')
                labels_list.append(f'D{op_idx}')
            elif op_type == 'F1':
                colors.append('cornflowerblue')
                labels_list.append('F1')
            else:  # F2
                colors.append('lightcoral')
                labels_list.append('F2')
        
        # Plot
        bars = ax.bar(x_positions, [1]*len(operations), color=colors, edgecolor='black', linewidth=0.5)
        
        # Add labels
        for i, (bar, lbl) in enumerate(zip(bars, labels_list)):
            ax.text(bar.get_x() + bar.get_width()/2, 0.5, lbl, 
                   ha='center', va='center', fontsize=8, fontweight='bold')
        
        ax.set_ylim(0, 1.5)
        ax.set_xlim(-0.5, len(operations)-0.5)
        ax.set_title(f'{label}: Flags={flag_pos}, CNOTs={cnot_ord}', fontsize=10)
        ax.set_ylabel('Circuit Step')
        ax.set_xticks([])
        ax.set_yticks([])
        
        # Add legend for first subplot
        if idx == 0:
            legend_elements = [
                patches.Patch(facecolor='steelblue', label='Data CNOT'),
                patches.Patch(facecolor='cornflowerblue', label='Flag1 CNOT'),
                patches.Patch(facecolor='lightcoral', label='Flag2 CNOT')
            ]
            ax.legend(handles=legend_elements, loc='upper right', fontsize=8)
    
    plt.suptitle('Circuit Structure Comparison', fontsize=14, y=1.02)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Saved circuit comparison to {save_path}")
    else:
        plt.show()
    
    return fig


def generate_all_visualizations(output_dir: str = "visualizations"):
    """Generate all visualizations and save them."""
    os.makedirs(output_dir, exist_ok=True)
    
    print("Generating visualizations...")
    print("=" * 60)
    
    # 1. Flag combinations
    print("1. Creating flag combinations visualization...")
    visualize_flag_combinations(
        save_path=os.path.join(output_dir, "flag_combinations.png")
    )
    
    # 2. CNOT orderings sample
    print("2. Creating CNOT orderings visualization...")
    visualize_cnot_orderings_sample(
        sample_size=100,
        save_path=os.path.join(output_dir, "cnot_orderings_sample.png")
    )
    
    # 3. Coverage matrix
    print("3. Creating coverage matrix...")
    visualize_coverage_matrix(
        save_path=os.path.join(output_dir, "coverage_matrix_theoretical.png")
    )
    
    # 4. Circuit comparison
    print("4. Creating circuit structure comparison...")
    create_circuit_diagram_comparison(
        sample_configs=3,
        save_path=os.path.join(output_dir, "circuit_comparison.png")
    )
    
    print("\n✅ All visualizations saved to:", output_dir)
    print("\nVisualization files:")
    for file in os.listdir(output_dir):
        if file.endswith('.png'):
            size = os.path.getsize(os.path.join(output_dir, file)) / 1024
            print(f"  - {file} ({size:.1f} KB)")


def analyze_results_file(results_file: str):
    """Analyze a results file and create visualizations."""
    if not os.path.exists(results_file):
        print(f"Error: Results file '{results_file}' not found")
        return
    
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    info = data.get('analysis_info', {})
    results = data.get('results', {})
    
    print("Results File Analysis")
    print("=" * 60)
    print(f"File: {results_file}")
    print(f"Total configurations: {info.get('total_configurations', 'N/A'):,}")
    print(f"Completed: {info.get('completed_configurations', len(results)):,}")
    
    # Analyze distances
    distances = [r['distance'] for r in results.values() if r.get('distance', 0) > 0]
    if distances:
        print(f"\nDistance Statistics:")
        print(f"  Min: {min(distances)}")
        print(f"  Max: {max(distances)}")
        print(f"  Mean: {np.mean(distances):.2f}")
        print(f"  Median: {np.median(distances):.1f}")
    
    # Create coverage visualization
    print("\nGenerating coverage visualization...")
    visualize_coverage_matrix(
        results_file=results_file,
        save_path=f"{results_file.replace('.json', '')}_coverage.png"
    )


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Visualize D5 flag/CNOT search coverage")
    parser.add_argument('--all', action='store_true', help='Generate all visualizations')
    parser.add_argument('--analyze', type=str, help='Analyze a results file')
    parser.add_argument('--output-dir', type=str, default='visualizations',
                       help='Output directory for visualizations')
    
    args = parser.parse_args()
    
    if args.analyze:
        analyze_results_file(args.analyze)
    else:
        generate_all_visualizations(args.output_dir)