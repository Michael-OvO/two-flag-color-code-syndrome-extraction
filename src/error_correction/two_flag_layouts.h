#ifndef CODEZ_TWO_FLAG_LAYOUTS_H
#define CODEZ_TWO_FLAG_LAYOUTS_H

#include "time_decoder.h"
#include <vector>

namespace codez {

inline const std::vector<int> &d5_generator_layout_bits() {
  static const std::vector<int> bits{0, 2, 4, 6, 8, 10, 12, 14};
  return bits;
}

inline const std::vector<int> &d5_flag_layout_bits_new() {
  static const std::vector<int> bits{1, 3, 5, 7, 9, 11, 13, 15, 17};
  return bits;
}

inline TwoFlagBitLayoutSpec d5_two_flag_time_layout(bool f7b_at_17 = true) {
  if (f7b_at_17) {
    return {
        d5_generator_layout_bits(),
        d5_flag_layout_bits_new(),
        {},
        {16},
    };
  }
  return {
      d5_generator_layout_bits(),
      {1, 3, 5, 7, 9, 11, 13, 15, 16},
      {},
      {17},
  };
}

inline TwoFlagBitLayoutSpec steane_l1_two_flag_time_layout() {
  return {
      {0, 2, 4},
      {1, 3, 5},
      {},
      {},
  };
}

} // namespace codez

#endif // CODEZ_TWO_FLAG_LAYOUTS_H
