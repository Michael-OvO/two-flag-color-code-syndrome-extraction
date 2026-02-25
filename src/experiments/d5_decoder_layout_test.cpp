///////////////////////////////////////////////////////////////////////////////
// D5 decoder layout tests
///////////////////////////////////////////////////////////////////////////////

#include "./d5_decoder_layout.h"
#include <gtest/gtest.h>

using namespace codez;
using namespace Eigen;
using namespace std;

class D5DecoderLayoutTests : public testing::Test {};

TEST_F(D5DecoderLayoutTests, ReorderHeffD5MatchesExpectedRowPermutation) {
  Matrix<GF2, Dynamic, Dynamic> h_eff(D5_N_EFF_ROWS, D5_N_EFF_COLS);
  h_eff.setZero();

  // Give each source row a unique marker so row mapping is unambiguous.
  for (int r = 0; r < D5_N_EFF_ROWS; r++) {
    h_eff(r, r) = 1;
  }

  auto reordered = reorder_h_eff_d5(h_eff);
  vector<int> expected_source_row = {
      0, 8, 1, 9, 2, 10, 3, 11, 4,
      12, 5, 13, 6, 14, 7, 15, 16, 17};

  for (int dst = 0; dst < D5_N_EFF_ROWS; dst++) {
    ASSERT_EQ(reordered.row(dst), h_eff.row(expected_source_row[dst]))
        << "Unexpected source row at destination row " << dst;
  }
}

TEST_F(D5DecoderLayoutTests, ReorderHeffD5RejectsWrongDimensions) {
  Matrix<GF2, Dynamic, Dynamic> bad_rows(17, D5_N_EFF_COLS);
  bad_rows.setZero();
  EXPECT_THROW(reorder_h_eff_d5(bad_rows), logic_error);

  Matrix<GF2, Dynamic, Dynamic> bad_cols(D5_N_EFF_ROWS, D5_N_EFF_COLS - 1);
  bad_cols.setZero();
  EXPECT_THROW(reorder_h_eff_d5(bad_cols), logic_error);
}

TEST_F(D5DecoderLayoutTests, D5SyndromeBitLayoutGeneratorSetIsStable) {
  D5SyndromeBitLayout layout(true);
  for (int i = 0; i <= 16; i++) {
    bool expected_generator = (i % 2 == 0) && (i <= 14);
    ASSERT_EQ(layout.is_generator_bit(i), expected_generator) << "bit " << i;
    if (expected_generator) {
      ASSERT_EQ(layout.generator_bit_index(i), i / 2) << "bit " << i;
    }
  }
}

TEST_F(D5DecoderLayoutTests, D5SyndromeBitLayoutUsesAxisCrossingRule) {
  D5SyndromeBitLayout layout(true);
  vector<bool> syn(36, false); // 18 X bits + 18 Z bits

  // X-axis decoding reads generator from X and flags from Z.
  syn[0] = true;       // X generator bit for row 0
  syn[18 + 1] = true;  // Z flag bit for row 1
  ASSERT_TRUE(layout.single_axis_syn_bit(0, syn, true));
  ASSERT_TRUE(layout.single_axis_syn_bit(1, syn, true));
  ASSERT_FALSE(layout.single_axis_syn_bit(0, syn, false));
  ASSERT_FALSE(layout.single_axis_syn_bit(1, syn, false));

  // Z-axis decoding reads generator from Z and flags from X.
  fill(syn.begin(), syn.end(), false);
  syn[18 + 0] = true; // Z generator bit for row 0
  syn[1] = true;      // X flag bit for row 1
  ASSERT_TRUE(layout.single_axis_syn_bit(0, syn, false));
  ASSERT_TRUE(layout.single_axis_syn_bit(1, syn, false));
  ASSERT_FALSE(layout.single_axis_syn_bit(0, syn, true));
  ASSERT_FALSE(layout.single_axis_syn_bit(1, syn, true));
}

TEST_F(D5DecoderLayoutTests, D5SyndromeBitLayoutF7BMappingHandlesDummyBit) {
  vector<bool> syn(36, false);

  // New layout: f7b is at bit 17, dummy at bit 16.
  D5SyndromeBitLayout new_layout(true);
  syn[18 + 17] = true;
  ASSERT_TRUE(new_layout.single_axis_syn_bit(16, syn, true));
  ASSERT_FALSE(new_layout.single_axis_syn_bit(15, syn, true));

  fill(syn.begin(), syn.end(), false);
  syn[18 + 16] = true; // dummy
  ASSERT_FALSE(new_layout.single_axis_syn_bit(16, syn, true));
  ASSERT_FALSE(new_layout.single_axis_syn_bit(15, syn, true));

  // Legacy layout: f7b is at bit 16.
  D5SyndromeBitLayout legacy_layout(false);
  ASSERT_TRUE(legacy_layout.single_axis_syn_bit(16, syn, true));
}
