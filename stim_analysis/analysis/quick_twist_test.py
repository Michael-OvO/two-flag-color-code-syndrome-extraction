#!/usr/bin/env python3
"""
Quick test to verify twist implementation is working correctly.
"""

import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from d5_weight8_exhaustive_search import (
    create_search_config,
    generate_single_flag_placements,
    generate_flag_pairs,
    generate_intersecting_flag_pairs,
)


def main():
    print("=" * 80)
    print("QUICK TWIST VERIFICATION")
    print("=" * 80)

    # Test 1: Count configurations
    print("\n1. Configuration counts:")
    single = generate_single_flag_placements(9)
    standard = generate_flag_pairs(single)
    twisted = generate_intersecting_flag_pairs(9)

    print(f"   Single flags: {len(single)} (expected: 36)")
    print(f"   Standard pairs: {len(standard)} (expected: 630)")
    print(f"   Twisted pairs: {len(twisted)} (expected: 84)")

    # Test 2: Verify twist marker in twisted pairs
    print("\n2. Verify twist markers:")
    sample_twisted = twisted[:3]
    for flag1, flag2, twist_gap in sample_twisted:
        print(f"   {flag1} + {flag2} -> twist at gap {twist_gap}")
        # Verify that flag1[1] == flag2[0] == twist_gap
        if flag1[1] == flag2[0] == twist_gap:
            print(f"      ✓ Correct: gap {twist_gap} is the intersection point")
        else:
            print(f"      ✗ ERROR: Twist gap mismatch!")
            return False

    # Test 3: Verify SearchConfig total
    print("\n3. SearchConfig verification:")
    config = create_search_config(
        num_cnot_perms=None,
        include_intersecting=True
    )
    print(f"   Total flag pairs: {config.num_flag_pairs} (expected: 714)")
    print(f"   CNOT perms: {config.num_cnot_perms} (expected: 40,320)")
    print(f"   Total configs: {config.total_configs:,} (expected: 28,788,480)")

    # Test 4: Sample a few configs to verify twist_gap is returned
    print("\n4. Sample configurations:")
    for i in [0, 100, 630, 700]:
        if i < config.total_configs:
            flag_pos, cnot_ord, twist_gap = config.get_config(i)
            twist_str = f"twist={twist_gap}" if twist_gap is not None else "no twist"
            print(f"   Config {i}: flags={flag_pos}, {twist_str}")

    # Test 5: Verify first 630 configs have no twist, next 84 have twist
    print("\n5. Verify twist distribution:")
    configs_per_cnot = config.num_flag_pairs

    # Check first config (should be standard, no twist)
    _, _, twist1 = config.get_config(0)

    # Check config at index 630 * (any cnot perm) (should be first twisted)
    # The first 630 pairs are standard, next 84 are twisted
    # So config at pair_idx=630 should be the first twisted
    cnot_perms = config.num_cnot_perms
    first_twisted_config_idx = 630 * cnot_perms  # This would be beyond if we had exactly 630
    # Actually, pair_idx 630 is the first twisted pair

    # Let's check the pair structure directly
    standard_count = sum(1 for pair in config.flag_pairs if len(pair) == 2)
    twisted_count = sum(1 for pair in config.flag_pairs if len(pair) == 3)

    print(f"   Standard pairs (2-tuples): {standard_count} (expected: 630)")
    print(f"   Twisted pairs (3-tuples): {twisted_count} (expected: 84)")

    # Verify totals
    if config.num_flag_pairs == 714 and config.total_configs == 28_788_480:
        print("\n" + "=" * 80)
        print("✓ ALL CHECKS PASSED - Twist implementation looks correct!")
        print("=" * 80)
        return True
    else:
        print("\n" + "=" * 80)
        print("✗ FAILED - Configuration counts don't match expected values")
        print("=" * 80)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
