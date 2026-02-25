#if !defined(CODEZ_TWO_FLAG_TIME_DECODER_H)
#define CODEZ_TWO_FLAG_TIME_DECODER_H

#include "single_flag_time_decoder.h"

namespace codez {

class TwoFlagTwoTailedSFATimeDecoder : public TwoTailedSFATimeDecoder {
public:
  TwoFlagTwoTailedSFATimeDecoder(int n_faults, bool weak, DeltaBits delta_bits,
                                 ExitType exit_type,
                                 vector<int> generator_layout_bits,
                                 vector<int> flag_layout_bits,
                                 vector<int> z_tail_flag_layout_bits = {},
                                 vector<int> ignored_layout_bits = {})
      : TwoTailedSFATimeDecoder(n_faults, weak, delta_bits, exit_type),
        generator_layout_bits(generator_layout_bits),
        flag_layout_bits(flag_layout_bits),
        z_tail_flag_layout_bits(z_tail_flag_layout_bits.empty()
                                    ? this->flag_layout_bits
                                    : z_tail_flag_layout_bits),
        ignored_layout_bits(ignored_layout_bits) {}

  virtual ~TwoFlagTwoTailedSFATimeDecoder() {}

  string decoderId() override {
    stringstream ss;
    ss << "twotail2." << (weak ? "wfa" : "sfa") << "." << Conf::str(delta_bits)
       << "." << Conf::str(exit_type);
    return ss.str();
  }

protected:
  vector<int> generator_bit_indices(size_t axis_bits) const override {
    (void)axis_bits;
    return generator_layout_bits;
  }

  vector<int> flag_bit_indices(size_t axis_bits) const override {
    (void)axis_bits;
    return flag_layout_bits;
  }

  vector<int> z_tail_flag_bit_indices(size_t axis_bits) const override {
    (void)axis_bits;
    return z_tail_flag_layout_bits;
  }

  vector<int> ignored_bit_indices(size_t axis_bits) const override {
    (void)axis_bits;
    return ignored_layout_bits;
  }

  string str_name() override {
    stringstream ss;
    ss << "TwoTailed2Flag" << (weak ? "W" : "S") << "FA[t=" << target_faults
       << "/" << n_faults << ", " << (delta_bits == WithFlags ? "+" : "-")
       << "delta_flags"
       << ", " << (exit_type == Early ? "+" : "-") << "early_exit";
    if (weak) {
      ss << ", " << (trivial_first_syndrome ? "+" : "-") << "trivial_first";
    }
    ss << "]";
    return ss.str();
  }

private:
  vector<int> generator_layout_bits;
  vector<int> flag_layout_bits;
  vector<int> z_tail_flag_layout_bits;
  vector<int> ignored_layout_bits;
};

} // namespace codez

#endif // CODEZ_TWO_FLAG_TIME_DECODER_H
