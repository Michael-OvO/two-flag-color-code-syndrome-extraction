#if !defined(CODEZ_D5_DECODER_LAYOUT_H)
#define CODEZ_D5_DECODER_LAYOUT_H

#include "../error_correction/lut_decoder.h"
#include <stdexcept>

namespace codez {

static constexpr int D5_N_GENS = 8;
static constexpr int D5_N_DATA = 17;
static constexpr int D5_N_EFF_ROWS = 18; // 8 syndromes + 9 flags + 1 logical
static constexpr int D5_N_EFF_COLS = 80; // 17 data + 9 flag meas + 54 faults
static constexpr int D5_TOLERANCE = 2;   // floor((d-1)/2) for d=5

// D5 has 8 stabilizer generators and 9 flag qubits:
//   - 7 weight-4 stabilizers with 1 flag each
//   - 1 weight-8 stabilizer with 2 flags
//
// Measurement order per axis (18 measurements):
//   [syn0,f0, syn1,f1, ..., syn6,f6, syn7,f7a,dummy,f7b]
//
// Generator bits: positions 0,2,4,6,8,10,12,14
// Flag bits:      positions 1,3,5,7,9,11,13,15,17
// Dummy bit:      position 16 (ignored by decoder)
class D5SyndromeBitLayout : public StrongCSSSyndromeBitLayout {
public:
  explicit D5SyndromeBitLayout(bool f7b_at_17)
      : f7b_at_17(f7b_at_17) {}

  bool is_generator_bit(int i) override { return (i % 2 == 0) && (i <= 14); }

  int generator_bit_index(int i) override {
    assert(is_generator_bit(i));
    return i / 2;
  }

  bool single_axis_syn_bit(int i, vector<bool> syn, bool x) override {
    int axis_bits = syn.size() / 2;
    int flag_offset = x ? axis_bits : 0;
    int syn_offset = x ? 0 : axis_bits;

    if (is_generator_bit(i)) {
      return syn[i + syn_offset];
    }

    // Row 16 corresponds to f7b. Depending on schema layout this may be in
    // bit 17 (new layout) or bit 16 (legacy layout).
    if (i == 16) {
      int wanted = f7b_at_17 ? 17 : 16;
      int f7b_bit = min(axis_bits - 1, wanted);
      return syn[f7b_bit + flag_offset];
    }

    return syn[i + flag_offset];
  }

private:
  bool f7b_at_17;
};

// effective_parity_488_d5() returns rows in algebraic order:
//   Rows 0-7:   syndrome generators (syn0..syn7)
//   Rows 8-16:  flags (f0..f6, f7a, f7b)
//   Row 17:     logical operator
//
// The LUT decoder expects rows in measurement order:
//   Row 2i:     syndrome i   (i = 0..6)
//   Row 2i+1:   flag i       (i = 0..6)
//   Row 14:     syndrome 7
//   Row 15:     flag 7a
//   Row 16:     flag 7b
//   Row 17:     logical
inline Matrix<GF2, D5_N_EFF_ROWS, D5_N_EFF_COLS>
reorder_h_eff_d5(const Matrix<GF2, Dynamic, Dynamic> &h_eff) {
  if (h_eff.rows() != D5_N_EFF_ROWS || h_eff.cols() != D5_N_EFF_COLS) {
    throw logic_error("reorder_h_eff_d5 expected 18x80 matrix, got " +
                      to_string(h_eff.rows()) + "x" + to_string(h_eff.cols()));
  }

  Matrix<GF2, D5_N_EFF_ROWS, D5_N_EFF_COLS> result;
  result.setZero();

  for (int i = 0; i < 7; i++) {
    result.row(2 * i) = h_eff.row(i);         // syndrome i
    result.row(2 * i + 1) = h_eff.row(8 + i); // flag i
  }

  result.row(14) = h_eff.row(7);  // syndrome 7
  result.row(15) = h_eff.row(15); // flag 7a
  result.row(16) = h_eff.row(16); // flag 7b
  result.row(17) = h_eff.row(17); // logical

  return result;
}

} // namespace codez

#endif // CODEZ_D5_DECODER_LAYOUT_H
