///////////////////////////////////////////////////////////////////////////////
// D7 decoder layout tests
///////////////////////////////////////////////////////////////////////////////

#include "./d7_decoder_layout.h"
#include <gtest/gtest.h>

using namespace codez;
using namespace Eigen;
using namespace std;

class D7DecoderLayoutTests : public testing::Test {};

TEST_F(D7DecoderLayoutTests, ReorderHeffD7MatchesExpectedRowPermutation) {
  Matrix<GF2, Dynamic, Dynamic> h_eff(D7_N_EFF_ROWS, D7_N_EFF_COLS);
  h_eff.setZero();

  for (int r = 0; r < D7_N_EFF_ROWS; r++) {
    h_eff(r, r) = 1;
  }

  auto reordered = reorder_h_eff_d7(h_eff);
  vector<int> expected_source_row = {
      0, 15, 1, 16, 2, 27, 28, 3, 17, 4, 29, 30, 5, 18, 6, 31, 32,
      7, 19, 8, 20, 9, 21, 10, 22, 11, 23, 12, 24, 13, 25, 14, 26, 33};

  for (int dst = 0; dst < D7_N_EFF_ROWS; dst++) {
    ASSERT_EQ(reordered.row(dst), h_eff.row(expected_source_row[dst]))
        << "Unexpected source row at destination row " << dst;
  }
}

TEST_F(D7DecoderLayoutTests, ReorderHeffD7RejectsWrongDimensions) {
  Matrix<GF2, Dynamic, Dynamic> bad_rows(D7_N_EFF_ROWS - 1, D7_N_EFF_COLS);
  bad_rows.setZero();
  EXPECT_THROW(reorder_h_eff_d7(bad_rows), logic_error);

  Matrix<GF2, Dynamic, Dynamic> bad_cols(D7_N_EFF_ROWS, D7_N_EFF_COLS - 1);
  bad_cols.setZero();
  EXPECT_THROW(reorder_h_eff_d7(bad_cols), logic_error);
}

TEST_F(D7DecoderLayoutTests, D7SyndromeBitLayoutGeneratorSetIsStable) {
  D7SyndromeBitLayout layout;
  for (int i = 0; i < D7_AXIS_BITS; i++) {
    bool expected_generator = false;
    for (int g : D7_GENERATOR_BITS) {
      if (g == i) {
        expected_generator = true;
        break;
      }
    }
    ASSERT_EQ(layout.is_generator_bit(i), expected_generator) << "bit " << i;
  }

  for (size_t idx = 0; idx < D7_GENERATOR_BITS.size(); idx++) {
    ASSERT_EQ(layout.generator_bit_index(D7_GENERATOR_BITS[idx]),
              static_cast<int>(idx));
  }
}

TEST_F(D7DecoderLayoutTests, D7SyndromeBitLayoutUsesAxisCrossingRule) {
  D7SyndromeBitLayout layout;
  vector<bool> syn(2 * D7_AXIS_BITS, false); // X axis then Z axis

  // X-axis decoding reads generator from X and flags from Z.
  syn[0] = true;                     // X generator bit
  syn[D7_AXIS_BITS + 1] = true;      // Z flag bit
  ASSERT_TRUE(layout.single_axis_syn_bit(0, syn, true));
  ASSERT_TRUE(layout.single_axis_syn_bit(1, syn, true));
  ASSERT_FALSE(layout.single_axis_syn_bit(0, syn, false));
  ASSERT_FALSE(layout.single_axis_syn_bit(1, syn, false));

  // Z-axis decoding reads generator from Z and flags from X.
  fill(syn.begin(), syn.end(), false);
  syn[D7_AXIS_BITS + 0] = true;      // Z generator bit
  syn[1] = true;                     // X flag bit
  ASSERT_TRUE(layout.single_axis_syn_bit(0, syn, false));
  ASSERT_TRUE(layout.single_axis_syn_bit(1, syn, false));
  ASSERT_FALSE(layout.single_axis_syn_bit(0, syn, true));
  ASSERT_FALSE(layout.single_axis_syn_bit(1, syn, true));
}
