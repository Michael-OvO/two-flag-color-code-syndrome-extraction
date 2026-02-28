//
// Created by Balint Pato on 6/30/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#include "flags.h"
#include <gtest/gtest.h>

using namespace codez;
using namespace Eigen;

class FlagsTests : public testing::Test
{
};

// ============================================================================
// Single Flag Tests
// ============================================================================

TEST_F(FlagsTests, PropagatorSingleFlagSmallTest)
{
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1;
  // clang-format on

  auto actual = propagator_single_flag(h);

  ASSERT_EQ(actual.rows(), 5);
  ASSERT_EQ(actual.cols(), 8);

  Matrix<GF2, 5, 8> expected;
  // clang-format off
  expected <<  1, 0, 0, 0,   0, 0, 0, 0,
               0, 0, 0, 0,   1, 0, 0, 0,
               0, 0, 0, 1,   0, 0, 0, 1,
               0, 1, 1, 0,   0, 0, 0, 0,
               0, 0, 0, 0,   0, 1, 1, 0;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, PropagatorSingleFlagSmallWithOrderingTest)
{
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1;
  // clang-format on

  auto actual = propagator_single_flag(h, {{2, 0}, {2, 1}});

  ASSERT_EQ(actual.rows(), 5);
  ASSERT_EQ(actual.cols(), 8);

  Matrix<GF2, 5, 8> expected;
  // clang-format off
  expected <<  0, 0, 0, 1,   0, 0, 0, 0,
               0, 0, 0, 0,   0, 0, 0, 1,
               1, 0, 0, 0,   1, 0, 0, 0,
               0, 1, 1, 0,   0, 0, 0, 0,
               0, 0, 0, 0,   0, 1, 1, 0;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, AggregatorSingleFlagSmallTest)
{
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1;
  // clang-format on

  auto actual = aggregator_single_flag(h);

  ASSERT_EQ(actual.rows(), 8);
  ASSERT_EQ(actual.cols(), 8);

  Matrix<GF2, 8, 8> expected;
  // clang-format off
  expected <<  1, 0, 0, 0,   0, 0, 0, 0,
               1, 1, 0, 0,   0, 0, 0, 0,
               1, 1, 1, 0,   0, 0, 0, 0,
               1, 1, 1, 1,   0, 0, 0, 0,
               0, 0, 0, 0,   1, 0, 0, 0,
               0, 0, 0, 0,   1, 1, 0, 0,
               0, 0, 0, 0,   1, 1, 1, 0,
               0, 0, 0, 0,   1, 1, 1, 1;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, PropagatorSingleFlagTest)
{
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  0, 0, 0, 1, 1, 1, 1,
        0, 1, 0, 0, 0, 1, 1,
        1, 0, 1, 0, 0, 0, 1;
  // clang-format on

  auto actual = propagator_single_flag(h);

  ASSERT_EQ(actual.rows(), 10);
  ASSERT_EQ(actual.cols(), 16);

  Matrix<GF2, 10, 16> expected;
  // clang-format off
  expected <<
                0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  1, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 0,  1, 0, 0, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  0, 0, 1, 0, 0,
                1, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 1, 0, 0, 0,  0, 0, 0, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 1, 0, 0,  0, 0, 1, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 1,  0, 0, 0, 0, 1,  0, 0, 0, 0, 1,
                0, 1, 0, 0, 1, 0,  0, 0, 0, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 0,  0, 1, 0, 1, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  0, 1, 0, 1, 0;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, LowerTriangleTest)
{
  auto actual = lower_triangle(7);

  ASSERT_EQ(actual.rows(), 7);
  ASSERT_EQ(actual.cols(), 7);

  Matrix<GF2, 7, 7> expected;
  // clang-format off
  expected <<  1, 0, 0, 0, 0, 0, 0,
               1, 1, 0, 0, 0, 0, 0,
               1, 1, 1, 0, 0, 0, 0,
               1, 1, 1, 1, 0, 0, 0,
               1, 1, 1, 1, 1, 0, 0,
               1, 1, 1, 1, 1, 1, 0,
               1, 1, 1, 1, 1, 1, 1;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, UpperTriangleTest)
{
  auto actual = upper_triangle(7);

  ASSERT_EQ(actual.rows(), 7);
  ASSERT_EQ(actual.cols(), 7);

  Matrix<GF2, 7, 7> expected;
  // clang-format off
  expected <<  1, 1, 1, 1, 1, 1, 1,
               0, 1, 1, 1, 1, 1, 1,
               0, 0, 1, 1, 1, 1, 1,
               0, 0, 0, 1, 1, 1, 1,
               0, 0, 0, 0, 1, 1, 1,
               0, 0, 0, 0, 0, 1, 1,
               0, 0, 0, 0, 0, 0, 1;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, EffectiveParityNonAlternating)
{
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  1, 1, 1, 0, 0, 0, 1,
        0, 0, 1, 1, 1, 0, 1,
        1, 0, 0, 0, 1, 1, 1;
  // clang-format on
  Matrix<GF2, 7, 28> h_eff;
  // clang-format off
  h_eff <<
 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1,
 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1,
 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1,
 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0,
 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0,
 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0;
  // clang-format on

  Matrix<GF2, 7, 28> actual =
      effective_parity_single_flag<3, 7, 18>(h, {}, false);
  ASSERT_EQ(h_eff, actual);
}

TEST_F(FlagsTests, EffectiveParityAlternating)
{
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  1, 1, 1, 0, 0, 0, 1,
        0, 0, 1, 1, 1, 0, 1,
        1, 0, 0, 0, 1, 1, 1;
  // clang-format on
  Matrix<GF2, 7, 28> h_eff;
  // clang-format off
  h_eff <<
 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1,
 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1,
 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0,
 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1,
 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0,
 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0;
  // clang-format on

  Matrix<GF2, 7, 28> actual =
      effective_parity_single_flag<3, 7, 18>(h, {}, true);
  ASSERT_EQ(h_eff, actual);
}

// ============================================================================
// Double Flag Tests
// ============================================================================

TEST_F(FlagsTests, AggregatorDoubleFlagTest)
{
  auto actual = aggregator_double_flag(8);

  // 8 CNOTs + 4 flag operations = 12 locations
  // Should be a lower triangular matrix
  ASSERT_EQ(actual.rows(), 12);
  ASSERT_EQ(actual.cols(), 12);

  Matrix<GF2, 12, 12> expected;
  // clang-format off
  expected <<
      1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
      1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
      1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0,
      1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0,
      1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0,
      1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0,
      1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0,
      1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0,
      1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0,
      1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0,
      1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0,
      1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, PropagatorDoubleFlagBasicTest)
{
  Matrix<GF2, 1, 8> h;
  h << 1, 1, 1, 1, 1, 1, 1, 1;

  std::vector<uint32_t> ordering = {0, 1, 2, 3, 4, 5, 6, 7};
  std::vector<int> flag0_gaps = {0, 2};
  std::vector<int> flag1_gaps = {5, 7};

  auto actual = propagator_double_flag(8, ordering, flag0_gaps, flag1_gaps);

  // 8 qubits + 2 flags = 10 rows
  // 8 CNOTs + 4 flag ops = 12 columns
  ASSERT_EQ(actual.matrix.rows(), 10);
  ASSERT_EQ(actual.matrix.cols(), 12);
}

TEST_F(FlagsTests, PropagatorDoubleFlagEventOrderTest)
{
  Matrix<GF2, 1, 8> h;
  h << 1, 1, 1, 1, 1, 1, 1, 1;

  std::vector<uint32_t> ordering = {0, 1, 2, 3, 4, 5, 6, 7};

  // Flag 0: gaps [0, 4] - start at gap 0, end at gap 4
  // Flag 1: gaps [2, 6] - start at gap 2, end at gap 6
  std::vector<int> flag0_gaps = {0, 4};
  std::vector<int> flag1_gaps = {2, 6};

  auto actual = propagator_double_flag(8, ordering, flag0_gaps, flag1_gaps);

  // Circuit order: f0s, C0, C1, f1s, C2, C3, f0e, C4, C5, f1e, C6, C7
  // (at same gap: flag_end < flag_start < CNOT)
  Matrix<GF2, 10, 12> expected;
  // clang-format off
  expected <<
  //  f0s C0 C1 f1s C2 C3 f0e C4 C5 f1e C6 C7
      0,  1, 0,  0, 0, 0,  0, 0, 0,  0, 0, 0,   // q0
      0,  0, 1,  0, 0, 0,  0, 0, 0,  0, 0, 0,   // q1
      0,  0, 0,  0, 1, 0,  0, 0, 0,  0, 0, 0,   // q2
      0,  0, 0,  0, 0, 1,  0, 0, 0,  0, 0, 0,   // q3
      0,  0, 0,  0, 0, 0,  0, 1, 0,  0, 0, 0,   // q4
      0,  0, 0,  0, 0, 0,  0, 0, 1,  0, 0, 0,   // q5
      0,  0, 0,  0, 0, 0,  0, 0, 0,  0, 1, 0,   // q6
      0,  0, 0,  0, 0, 0,  0, 0, 0,  0, 0, 1,   // q7
      1,  0, 0,  0, 0, 0,  1, 0, 0,  0, 0, 0,   // f0: cols 0, 6
      0,  0, 0,  1, 0, 0,  0, 0, 0,  1, 0, 0;   // f1: cols 3, 9
  // clang-format on

  ASSERT_EQ(actual.matrix, expected);
}

TEST_F(FlagsTests, EffectiveParityDoubleFlagDimensionsTest)
{
  Matrix<GF2, 1, 8> h;
  h << 1, 1, 1, 1, 1, 1, 1, 1;

  std::vector<uint32_t> ordering = {0, 1, 2, 3, 4, 5, 6, 7};
  std::vector<int> flag0_gaps = {0, 2};
  std::vector<int> flag1_gaps = {5, 7};

  auto h_eff = effective_parity_double_flag<8, 12>(h, ordering, flag0_gaps, flag1_gaps);

  // Rows: 1 syndrome + 2 flags + 1 logical = 4
  ASSERT_EQ(h_eff.rows(), 4);
  // Cols: 8 data + 2 flag meas errors + 12 circuit faults = 22
  ASSERT_EQ(h_eff.cols(), 22);
}

TEST_F(FlagsTests, EffectiveParityDoubleFlagStructureTest)
{
  // Weight-8 stabilizer with 2 non-overlapping flags
  Matrix<GF2, 1, 8> h;
  h << 1, 1, 1, 1, 1, 1, 1, 1;

  std::vector<uint32_t> ordering = {0, 1, 2, 3, 4, 5, 6, 7};
  // Flag 0: gaps [0, 2] - monitors CNOTs 0, 1
  // Flag 1: gaps [5, 7] - monitors CNOTs 5, 6
  std::vector<int> flag0_gaps = {0, 2};
  std::vector<int> flag1_gaps = {5, 7};

  auto actual = effective_parity_double_flag<8, 12>(h, ordering, flag0_gaps, flag1_gaps);

  // Circuit order: f0s, C0, C1, f0e, C2, C3, C4, f1s, C5, C6, f1e, C7
  // Cols:           0    1   2    3   4   5   6    7   8   9   10  11
  // Using propagator*aggregator: flag rows show cumulative detection
  // f0: cols 0 and 3 → (prop*agg) shows cols 1, 2, 3
  // f1: cols 7 and 10 → (prop*agg) shows cols 8, 9, 10
  Matrix<GF2, 4, 22> expected;
  // clang-format off
  expected <<
  //  q0 q1 q2 q3 q4 q5 q6 q7  f0 f1  f0s C0 C1 f0e C2 C3 C4 f1s C5 C6 f1e C7
      1, 1, 1, 1, 1, 1, 1, 1,  0, 0,   0,  0,  1,  0, 0,  1,  0,  1,  1,  0,  1,  1,   // syndrome
      0, 0, 0, 0, 0, 0, 0, 0,  1, 0,   0,  1,  1,  1, 0,  0,  0,  0,  0,  0,  0,  0,   // flag0: (prop*agg) cols 1,2,3
      0, 0, 0, 0, 0, 0, 0, 0,  0, 1,   0,  0,  0,  0, 0,  0,  0,  0,  1,  1,  1,  0,   // flag1: (prop*agg) cols 8,9,10
      0, 0, 0, 0, 0, 0, 0, 0,  0, 0,   0,  0,  0,  0, 0,  0,  0,  0,  0,  0,  0,  0;   // logical
  // clang-format on

  ASSERT_EQ(actual, expected);
}

// ZZZ toy example: weight-3 stabilizer with 2 flags
TEST_F(FlagsTests, TwoFlagZZZTest)
{
  // H = ZZZ = [1, 1, 1]
  Matrix<GF2, 1, 3> h;
  h << 1, 1, 1;

  // CNOT ordering: 0, 1, 2
  std::vector<uint32_t> ordering = {0, 1, 2};

  // Flag 0: gaps [0, 1] - start before CNOT 0, end before CNOT 1
  // Flag 1: gaps [1, 2] - start before CNOT 1, end before CNOT 2
  std::vector<int> flag0_gaps = {0, 1};
  std::vector<int> flag1_gaps = {1, 2};

  // Event order: F0s, C0, F1s, F0e, C1, F1e, C2
  // Columns:      0    1    2    3   4    5   6
  //
  // N_LOCATIONS = weight + 4 = 3 + 4 = 7

  // First check propagator
  auto prop_result = propagator_double_flag(3, ordering, flag0_gaps, flag1_gaps);

  // Propagator: 5 rows (3 qubits + 2 flags) x 7 cols (3 data CNOTs + 4 flag CNOTs)
  // Circuit order: f0_start, q0, f0_end, f1_start, q1, f1_end, q2
  //                   0       1     2       3       4     5     6
  Matrix<GF2, 5, 7> expected_prop;
  // clang-format off
  expected_prop <<
  //  f0s  q0  f0e f1s  q1  f1e  q2
      0,   1,   0,  0,   0,   0,  0,   // q0: CNOT at col 1
      0,   0,   0,  0,   1,   0,  0,   // q1: CNOT at col 4
      0,   0,   0,  0,   0,   0,  1,   // q2: CNOT at col 6
      1,   0,   1,  0,   0,   0,  0,   // f0: cols 0 and 2
      0,   0,   0,  1,   0,   1,  0;   // f1: cols 3 and 5
  // clang-format on

  std::cout << "Propagator:\n"
            << prop_result.matrix << "\n";
  ASSERT_EQ(prop_result.matrix, expected_prop);

  // Check aggregator (7x7 upper triangular)
  auto agg = aggregator_double_flag(3); // weight=3
  std::cout << "Aggregator:\n"
            << agg << "\n";

  // frames = prop * agg
  auto frames = prop_result.matrix * agg;
  std::cout << "Frames (prop * agg):\n"
            << frames << "\n";

  auto h_eff = effective_parity_double_flag<3, 7>(h, ordering, flag0_gaps, flag1_gaps);

  // H_eff structure:
  // Rows: [syndrome, flag0, flag1, logical] = 4 rows
  // Cols: [3 data qubits | 2 flag meas | 7 circuit faults] = 12 cols
  ASSERT_EQ(h_eff.rows(), 4);
  ASSERT_EQ(h_eff.cols(), 12);

  // Expected H_eff:
  // Circuit order: f0s(0), q0(1), f0e(2), f1s(3), q1(4), f1e(5), q2(6)
  // Using propagator*aggregator: flag rows show cumulative detection
  // Flag0: (prop*agg) row shows cols 1,2 (from f0_start=0, f0_end=2)
  // Flag1: (prop*agg) row shows cols 4,5 (from f1_start=3, f1_end=5)
  Matrix<GF2, 4, 12> expected;
  // clang-format off
  expected <<
  //  q0 q1 q2  f0 f1  f0s q0 f0e f1s q1 f1e q2
      1, 1, 1,  0, 0,   1,  1,  0,  0,  0,  1,  1,   // syndrome
      0, 0, 0,  1, 0,   0,  1,  1,  0,  0,  0,  0,   // flag0: (prop*agg) cols 1,2
      0, 0, 0,  0, 1,   0,  0,  0,  0,  1,  1,  0,   // flag1: (prop*agg) cols 4,5
      0, 0, 0,  0, 0,   0,  0,  0,  0,  0,  0,  0;   // logical
  // clang-format on

  std::cout << "H_eff:\n"
            << h_eff << "\n";
  ASSERT_EQ(h_eff, expected);
}

// Test a config from d5_best_configs_twist.csv that should achieve distance 5
TEST_F(FlagsTests, D5ConfigFromCSVTest)
{
  // From CSV row 2: flag1_gaps=[0,2], flag2_gaps=[0,7], cnot_order=[0,3,1,5,2,4,7,6]
  std::vector<uint32_t> cnot_order = {0, 3, 1, 5, 2, 4, 7, 6};
  std::vector<int> flag1_gaps = {0, 2};
  std::vector<int> flag2_gaps = {0, 7};

  // Debug: check the weight-8 propagator
  auto prop_result = propagator_double_flag(8, cnot_order, flag1_gaps, flag2_gaps, -1);
  std::cout << "Weight-8 propagator (" << prop_result.matrix.rows() << " x " << prop_result.matrix.cols() << "):\n";
  std::cout << prop_result.matrix << "\n";
  std::cout << "f0_start=" << prop_result.f0_start << " f0_end=" << prop_result.f0_end << "\n";
  std::cout << "f1_start=" << prop_result.f1_start << " f1_end=" << prop_result.f1_end << "\n";

  auto agg = aggregator_double_flag(8);
  auto ff = prop_result.matrix * agg;
  std::cout << "\nFrames and flags (prop * agg):\n" << ff << "\n";
  std::cout << "Flag0 row (row 8): " << ff.row(8) << "\n";
  std::cout << "Flag1 row (row 9): " << ff.row(9) << "\n";

  auto h_eff = effective_parity_488_d5(cnot_order, flag1_gaps, flag2_gaps, -1);

  std::cout << "CSV config H_eff dimensions: " << h_eff.rows() << " x " << h_eff.cols() << "\n";

  // H_eff should be 18 x 80
  ASSERT_EQ(h_eff.rows(), 18);
  ASSERT_EQ(h_eff.cols(), 80);

  // Compute distance - CSV says this should be 5
  Matrix<GF2, 18, 80> h_eff_fixed = h_eff;
  std::cout << "\nH_eff matrix:\n" << pretty_str(h_eff_fixed) << "\n";

  // Print specific columns for debugging
  std::cout << "\nColumn analysis for distance-3 error:\n";
  std::cout << "Col 1 (data q1): " << h_eff_fixed.col(1).transpose() << "\n";
  std::cout << "Col 51: " << h_eff_fixed.col(51).transpose() << "\n";
  std::cout << "XOR of cols 1+51: " << (h_eff_fixed.col(1) + h_eff_fixed.col(51)).transpose() << "\n";

  // Find a column that matches the XOR syndrome (with opposite logical for undetectable)
  auto xor_col = h_eff_fixed.col(1) + h_eff_fixed.col(51);
  std::cout << "XOR syndrome (rows 0-7): ";
  for (int r = 0; r < 8; r++) std::cout << (int)xor_col(r);
  std::cout << "\n";
  std::cout << "XOR flags (rows 8-16): ";
  for (int r = 8; r < 17; r++) std::cout << (int)xor_col(r);
  std::cout << "\n";
  std::cout << "XOR logical (row 17): " << (int)xor_col(17) << "\n\n";

  std::cout << "Looking for single column with SAME syndrome+flags as XOR but OPPOSITE logical:\n";
  for (int c = 0; c < 80; c++) {
    bool syndrome_match = true;
    for (int r = 0; r < 17; r++) {
      if ((GF2)h_eff_fixed(r, c) != (GF2)xor_col(r)) { syndrome_match = false; break; }
    }
    if (syndrome_match && (GF2)h_eff_fixed(17, c) != (GF2)xor_col(17)) {
      std::cout << "FOUND: col " << c << " matches! (same syndrome, opposite logical)\n";
      std::cout << "  Col " << c << ": " << h_eff_fixed.col(c).transpose() << "\n";
      std::cout << "  ==> Cols 1 + 51 + " << c << " = distance 3 undetectable logical error\n";
    }
  }

  // Also list all columns with logical=1 and their syndromes
  std::cout << "\nAll columns with logical=1:\n";
  for (int c = 0; c < 80; c++) {
    if ((GF2)h_eff_fixed(17, c) == 1) {
      std::cout << "  Col " << c << ": syn=";
      for (int r = 0; r < 8; r++) std::cout << (int)(GF2)h_eff_fixed(r, c);
      std::cout << " flags=";
      for (int r = 8; r < 17; r++) std::cout << (int)(GF2)h_eff_fixed(r, c);
      std::cout << "\n";
    }
  }

  int distance = spark_logical<18, 80>(h_eff_fixed, 6, true);  // verbose=true
  std::cout << "CSV config distance: " << distance << "\n";

  ASSERT_EQ(distance, 5);
}

// Ken's counterexample configuration - should NOT achieve distance 5
// From ken_exact_implementation.py:
// - CNOT ordering: [2, 5, 9, 13, 3, 6, 10, 14]
// - Flags around positions 0 and 1 (qubits 2 and 5)
// - Last 4 qubits (3, 6, 10, 14) are unflagged
TEST_F(FlagsTests, KenConfigTest)
{
  // Ken's exact ordering from Python
  // Note: These are indices into g8_support = {2, 3, 5, 6, 9, 10, 13, 14}
  // Ken's ordering [2, 5, 9, 13, 3, 6, 10, 14] maps to indices [0, 2, 4, 6, 1, 3, 5, 7]
  // in the sorted g8_support array
  std::vector<uint32_t> cnot_order = {0, 2, 4, 6, 1, 3, 5, 7};

  // Flag gaps: flags "around" positions 0 and 1
  // flag1 wraps position 0: gaps [0, 1]
  // flag2 wraps position 1: gaps [1, 2]
  std::vector<int> flag1_gaps = {0, 1};
  std::vector<int> flag2_gaps = {1, 2};

  // No twist
  int twist_gap = -1;

  std::cout << "\n=== Ken's Counterexample Configuration ===\n";
  std::cout << "cnot_order: [0, 2, 4, 6, 1, 3, 5, 7]\n";
  std::cout << "  (maps to data qubits [2, 5, 9, 13, 3, 6, 10, 14])\n";
  std::cout << "flag1_gaps: [0, 1] (flag around position 0)\n";
  std::cout << "flag2_gaps: [1, 2] (flag around position 1)\n";
  std::cout << "twist_gap: -1 (no twist)\n\n";

  auto h_eff = effective_parity_488_d5(cnot_order, flag1_gaps, flag2_gaps, twist_gap);

  std::cout << "H_eff dimensions: " << h_eff.rows() << " x " << h_eff.cols() << "\n";
  ASSERT_EQ(h_eff.rows(), 18);
  ASSERT_EQ(h_eff.cols(), 80);

  Matrix<GF2, 18, 80> h_eff_fixed = h_eff;

  // Debug: Print H_eff matrix
  std::cout << "\nH_eff matrix:\n" << pretty_str(h_eff_fixed) << "\n";

  // Debug: List all columns with logical=1 and look for distance-2 pairs
  std::cout << "\n=== Columns with logical=1 (row 17) ===\n";
  std::vector<int> logical_cols;
  for (int c = 0; c < 80; c++) {
    if ((GF2)h_eff_fixed(17, c) == 1) {
      logical_cols.push_back(c);
      std::cout << "  Col " << c << ": syn=";
      for (int r = 0; r < 8; r++) std::cout << (int)(GF2)h_eff_fixed(r, c);
      std::cout << " flags=";
      for (int r = 8; r < 17; r++) std::cout << (int)(GF2)h_eff_fixed(r, c);
      std::cout << "\n";
    }
  }

  // Check for distance-2: pairs of columns with logical=1 that XOR to zero syndrome+flags
  std::cout << "\n=== Checking for distance-2 logical errors ===\n";
  for (size_t i = 0; i < logical_cols.size(); i++) {
    for (size_t j = i + 1; j < logical_cols.size(); j++) {
      int c1 = logical_cols[i];
      int c2 = logical_cols[j];
      bool all_zero = true;
      for (int r = 0; r < 17; r++) {  // Check syndrome + flags (not logical)
        if (((GF2)h_eff_fixed(r, c1) + (GF2)h_eff_fixed(r, c2)) != 0) {
          all_zero = false;
          break;
        }
      }
      if (all_zero) {
        std::cout << "  DISTANCE-2 FOUND: cols " << c1 << " + " << c2 << " = undetectable logical!\n";
      }
    }
  }

  // Use the corrected compute_code_distance function
  int distance = compute_code_distance<18, 80>(h_eff_fixed, 6, true);
  std::cout << "Ken's config distance (compute_code_distance): " << distance << "\n";

  // Ken's configuration should have distance 2
  // Col 1 (data qubit 1) and Col 76 (w8 circuit fault 8) have:
  // - Same syndrome: [1,0,0,0,0,0,0,0]
  // - Same flags: [0,0,0,0,0,0,0,0,0]
  // - Different logical: 0 and 1
  EXPECT_EQ(distance, 2) << "Ken's counterexample should have distance 2";
  std::cout << "=== Ken's config correctly has distance " << distance << " ===\n";
}

// ============================================================================
// D7 Tests
// ============================================================================

// Test that effective_parity_d7 produces correct dimensions
TEST_F(FlagsTests, D7HeffDimensionsTest)
{
  std::cout << "\n=== D7 H_eff Dimensions Test ===\n";

  // Use default sequential ordering for all W8 stabilizers
  std::vector<uint32_t> g8_ordering = {0, 1, 2, 3, 4, 5, 6, 7};
  std::vector<int> flag1_gaps = {0, 1};
  std::vector<int> flag2_gaps = {4, 5};

  auto h_eff = effective_parity_d7(g8_ordering, flag1_gaps, flag2_gaps);

  std::cout << "H_eff dimensions: " << h_eff.rows() << " x " << h_eff.cols() << "\n";

  // Expected: 34 rows x 157 cols
  // Rows: 15 syndromes + 18 flags + 1 logical = 34
  // Cols: 31 data + 18 flag meas + 108 circuit faults = 157
  ASSERT_EQ(h_eff.rows(), 34) << "Expected 34 rows (15 syn + 18 flags + 1 logical)";
  ASSERT_EQ(h_eff.cols(), 157) << "Expected 157 cols (31 data + 18 flag + 108 circuit)";

  std::cout << "=== D7 dimensions correct: 34 x 157 ===\n";
}

// Test D7 with default configuration and compute distance
TEST_F(FlagsTests, D7DefaultConfigTest)
{
  std::cout << "\n=== D7 Default Config Distance Test ===\n";

  // Use default sequential ordering for all W8 stabilizers
  std::vector<uint32_t> g8_ordering = {0, 1, 2, 3, 4, 5, 6, 7};
  std::vector<int> flag1_gaps = {0, 1};
  std::vector<int> flag2_gaps = {4, 5};

  auto h_eff = effective_parity_d7(g8_ordering, flag1_gaps, flag2_gaps);

  std::cout << "H_eff dimensions: " << h_eff.rows() << " x " << h_eff.cols() << "\n";

  // Convert to fixed size for compute_code_distance
  Matrix<GF2, 34, 157> h_eff_fixed = h_eff;

  // Compute distance (max_distance=8 since we're looking for d=7)
  int distance = compute_code_distance<34, 157>(h_eff_fixed, 8, false);
  std::cout << "D7 default config distance: " << distance << "\n";

  // For now, just verify computation completes and returns a reasonable value
  EXPECT_GE(distance, 1) << "Distance should be at least 1";
  EXPECT_LE(distance, 7) << "Distance should be at most 7 for D7 code";

  std::cout << "=== D7 default config has distance " << distance << " ===\n";
}

// Test varying W8#1 while keeping W8#2 and W8#3 at defaults
TEST_F(FlagsTests, D7SingleW8VariationTest)
{
  std::cout << "\n=== D7 Single W8 Variation Test ===\n";

  // Test a few different W8#1 configurations
  std::vector<std::pair<std::vector<uint32_t>, std::string>> test_orderings = {
      {{0, 1, 2, 3, 4, 5, 6, 7}, "sequential"},
      {{7, 6, 5, 4, 3, 2, 1, 0}, "reversed"},
      {{0, 2, 4, 6, 1, 3, 5, 7}, "evens-first"},
  };

  std::vector<int> flag1_gaps = {0, 1};
  std::vector<int> flag2_gaps = {4, 5};

  for (const auto& [ordering, name] : test_orderings) {
    std::cout << "Testing W8#1 ordering: " << name << "\n";

    auto h_eff = effective_parity_d7(ordering, flag1_gaps, flag2_gaps);

    ASSERT_EQ(h_eff.rows(), 34) << "Dimensions should remain 34 x 157";
    ASSERT_EQ(h_eff.cols(), 157);

    Matrix<GF2, 34, 157> h_eff_fixed = h_eff;
    int distance = compute_code_distance<34, 157>(h_eff_fixed, 8, false);
    std::cout << "  Distance: " << distance << "\n";

    EXPECT_GE(distance, 1);
  }

  std::cout << "=== D7 W8#1 variation test complete ===\n";
}

// ============================================================================
// D9 Tests
// ============================================================================

TEST_F(FlagsTests, D9HeffDimensionsTest)
{
  std::cout << "\n=== D9 H_eff Dimensions Test ===\n";

  std::vector<uint32_t> g8_ordering = {0, 1, 2, 3, 4, 5, 6, 7};
  std::vector<int> flag1_gaps = {0, 1};
  std::vector<int> flag2_gaps = {4, 5};

  auto h_eff = effective_parity_d9(g8_ordering, flag1_gaps, flag2_gaps);

  std::cout << "H_eff dimensions: " << h_eff.rows() << " x " << h_eff.cols() << "\n";

  // Expected:
  // Rows: 24 syndromes + 30 flags + 1 logical = 55
  // Cols: 49 data + 30 flag meas + 180 circuit faults = 259
  ASSERT_EQ(h_eff.rows(), 55) << "Expected 55 rows (24 syn + 30 flags + 1 logical)";
  ASSERT_EQ(h_eff.cols(), 259) << "Expected 259 cols (49 data + 30 flag + 180 circuit)";

  std::cout << "=== D9 dimensions correct: 55 x 259 ===\n";
}
