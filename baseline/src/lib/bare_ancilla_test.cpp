#include <gtest/gtest.h>

#include "bare_ancilla.h"
using namespace codez;

class BareAncillaTests : public testing::Test {};

TEST_F(BareAncillaTests, PropagatorBareAncillaSmallTest) {
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1
  ;
  // clang-format on

  auto actual = propagator_bare_ancilla(h);

  ASSERT_EQ(actual.rows(), 3);
  ASSERT_EQ(actual.cols(), 4);

  Matrix<GF2, 3, 4> expected;
  // clang-format off
  expected <<  1, 0,   0, 0,
               0, 0,   1, 0,
               0, 1,   0, 1
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(BareAncillaTests, PropagatorBareAncillaSmallWithOrderingTest) {
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1
  ;
  // clang-format on

  auto actual = propagator_bare_ancilla(h, {{2, 0}, {2, 1}});

  ASSERT_EQ(actual.rows(), 3);
  ASSERT_EQ(actual.cols(), 4);

  Matrix<GF2, 3, 4> expected;
  // clang-format off
  expected <<  0, 1,   0, 0,
               0, 0,   0, 1,
               1, 0,   1, 0              
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(BareAncillaTests, AggregatorBareAncillaSmallTest) {
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1
  ;
  // clang-format on

  auto actual = aggregator_bare_ancilla(h);

  ASSERT_EQ(actual.rows(), 4);
  ASSERT_EQ(actual.cols(), 4);

  Matrix<GF2, 4, 4> expected;

  // clang-format off
  expected <<  1, 0,   0, 0,
               1, 1,   0, 0,              
               0, 0,    1, 0,
               0, 0,    1, 1
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(BareAncillaTests, EffectiveParityCodeCapacity) {
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  1, 1, 1, 0, 0, 0, 1,
        0, 0, 1, 1, 1, 0, 1,
        1, 0, 0, 0, 1, 1, 1
  ;
  // clang-format on
  Matrix<GF2, 4, 7> h_eff;
  // clang-format off
  h_eff <<  1, 1, 1, 0, 0, 0, 1,
            0, 0, 1, 1, 1, 0, 1,
            1, 0, 0, 0, 1, 1, 1,
            1, 0, 1, 0, 1, 0, 0
  ;
  // clang-format on

  Matrix<GF2, 4, 7> actual =
      effective_parity_bare_ancilla_codecapacity<3, 7>(h);
  ASSERT_EQ(h_eff, actual);
}

TEST_F(BareAncillaTests, EffectiveParityCircuitLevel) {
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  1, 1, 1, 0, 0, 0, 1,
        0, 0, 1, 1, 1, 0, 1,
        1, 0, 0, 0, 1, 1, 1;
  // clang-format on
  Matrix<GF2, 4, 19> h_eff;
  // clang-format off
  h_eff <<  1, 1, 1, 0, 0, 0, 1,  0, 1, 0, 1,  0, 1, 1, 1,  0, 1, 1, 1, 
            0, 0, 1, 1, 1, 0, 1,  0, 0, 0, 1,  0, 1, 0, 1,  0, 0, 1, 1,
            1, 0, 0, 0, 1, 1, 1,  0, 1, 1, 1,  0, 0, 0, 1,  0, 1, 0, 1,
            1, 0, 1, 0, 1, 0, 0,  0, 1, 1, 0,  0, 1, 1, 0,  0, 1, 0, 0;
  // clang-format on

  Matrix<GF2, 4, 19> actual =
      effective_parity_bare_ancilla_circuit_level<3, 7, 12>(h);
  ASSERT_EQ(h_eff, actual) << "h_eff: \n"
                           << pretty_str(h_eff) << "\nactual:\n"
                           << pretty_str(actual);
}