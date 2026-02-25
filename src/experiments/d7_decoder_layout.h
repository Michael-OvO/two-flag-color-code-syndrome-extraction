#if !defined(CODEZ_D7_DECODER_LAYOUT_H)
#define CODEZ_D7_DECODER_LAYOUT_H

#include "../error_correction/lut_decoder.h"
#include <array>
#include <stdexcept>

namespace codez {

static constexpr int D7_N_GENS = 15;
static constexpr int D7_N_DATA = 31;
static constexpr int D7_N_EFF_ROWS = 34; // 15 syndromes + 18 flags + 1 logical
static constexpr int D7_N_EFF_COLS = 157; // 31 data + 18 flag meas + 108 faults
static constexpr int D7_TOLERANCE = 3;    // floor((d-1)/2) for d=7

static constexpr int D7_AXIS_BITS = D7_N_EFF_ROWS - 1; // 33
static constexpr std::array<int, D7_N_GENS> D7_GENERATOR_BITS = {
    0, 2, 4, 7, 9, 12, 14, 17, 19, 21, 23, 25, 27, 29, 31};
static constexpr std::array<int, 18> D7_FLAG_BITS = {
    1, 3, 5, 6, 8, 10, 11, 13, 15, 16, 18, 20, 22, 24, 26, 28, 30, 32};

// D7 has 15 stabilizer generators and 18 flags.
// Per-axis measurement order (33 bits):
//   s0,f0, s1,f1, s2,f2a,f2b, s3,f3, s4,f4a,f4b, s5,f5, s6,f6a,f6b,
//   s7,f7, s8,f8, s9,f9, s10,f10, s11,f11, s12,f12, s13,f13, s14,f14
class D7SyndromeBitLayout : public StrongCSSSyndromeBitLayout {
public:
  bool is_generator_bit(int i) override {
    for (int g : D7_GENERATOR_BITS) {
      if (g == i) {
        return true;
      }
    }
    return false;
  }

  int generator_bit_index(int i) override {
    assert(is_generator_bit(i));
    for (size_t idx = 0; idx < D7_GENERATOR_BITS.size(); idx++) {
      if (D7_GENERATOR_BITS[idx] == i) {
        return static_cast<int>(idx);
      }
    }
    throw logic_error("D7 generator bit index lookup failed for bit " +
                      to_string(i));
  }

  bool single_axis_syn_bit(int i, vector<bool> syn, bool x) override {
    int axis_bits = syn.size() / 2;
    int flag_offset = x ? axis_bits : 0;
    int syn_offset = x ? 0 : axis_bits;

    if (is_generator_bit(i)) {
      return syn[i + syn_offset];
    }
    return syn[i + flag_offset];
  }
};

// effective_parity_d7() returns rows in algebraic order:
//   Rows 0-14:  syndrome generators (s0..s14)
//   Rows 15-32: flags (f0..f11, f2a,f2b,f4a,f4b,f6a,f6b)
//   Row 33:     logical operator
//
// This reorders rows to match D7 measurement order described above.
inline Matrix<GF2, D7_N_EFF_ROWS, D7_N_EFF_COLS>
reorder_h_eff_d7(const Matrix<GF2, Dynamic, Dynamic> &h_eff) {
  if (h_eff.rows() != D7_N_EFF_ROWS || h_eff.cols() != D7_N_EFF_COLS) {
    throw logic_error("reorder_h_eff_d7 expected 34x157 matrix, got " +
                      to_string(h_eff.rows()) + "x" + to_string(h_eff.cols()));
  }

  Matrix<GF2, D7_N_EFF_ROWS, D7_N_EFF_COLS> result;
  result.setZero();

  // Source row for destination rows 0..32 (per-axis measurement order).
  // s0,f0,s1,f1,s2,f2a,f2b,s3,f3,s4,f4a,f4b,s5,f5,s6,f6a,f6b,
  // s7,f7,s8,f8,s9,f9,s10,f10,s11,f11,s12,f12,s13,f13,s14,f14
  static constexpr std::array<int, D7_AXIS_BITS> src = {
      0,  15, 1,  16, 2,  27, 28, 3,  17, 4,  29, 30, 5,  18, 6,  31, 32,
      7,  19, 8,  20, 9,  21, 10, 22, 11, 23, 12, 24, 13, 25, 14, 26};

  for (int dst = 0; dst < D7_AXIS_BITS; dst++) {
    result.row(dst) = h_eff.row(src[dst]);
  }
  result.row(D7_N_EFF_ROWS - 1) = h_eff.row(D7_N_EFF_ROWS - 1);
  return result;
}

} // namespace codez

#endif // CODEZ_D7_DECODER_LAYOUT_H
