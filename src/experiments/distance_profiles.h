#if !defined(CODEZ_DISTANCE_PROFILES_H)
#define CODEZ_DISTANCE_PROFILES_H

#include "../error_correction/lut_decoder.h"
#include "../error_correction/time_decoder.h"
#include "../lib/flags.h"
#include "./d5_decoder_layout.h"
#include "./d7_decoder_layout.h"
#include <array>
#include <regex>
#include <sstream>
#include <string>
#include <vector>

namespace codez {

inline bool detect_f7b_at_17_layout(const std::string &circuit_text) {
  std::vector<int> measured_qubits;
  std::istringstream iss(circuit_text);
  std::string line;
  while (std::getline(iss, line)) {
    if (line.rfind("M ", 0) == 0) {
      std::istringstream ls(line.substr(2));
      std::string tok;
      while (ls >> tok) {
        measured_qubits.push_back(std::stoi(tok));
      }
    }
  }
  if (measured_qubits.size() < 2) {
    return true;
  }
  int penultimate = measured_qubits[measured_qubits.size() - 2];
  int last = measured_qubits[measured_qubits.size() - 1];
  if (penultimate == 34 && last == 33) {
    return true;
  }
  if (penultimate == 33 && last == 34) {
    return false;
  }
  return true;
}

struct D5DistanceProfile {
  static constexpr const char *NAME = "D5";
  static constexpr const char *DESCRIPTION =
      "D5 Monte Carlo simulation: measures logical error rate for a "
      "4.8.8 distance-5 configuration at a specified physical error rate.";
  static constexpr const char *DEFAULT_TIME_DECODER =
      "twotail2.sfa.delta_flags.exit_early";

  static constexpr int N_GENS = D5_N_GENS;
  static constexpr int N_DATA = D5_N_DATA;
  static constexpr int N_EFF_ROWS = D5_N_EFF_ROWS;
  static constexpr int N_EFF_COLS = D5_N_EFF_COLS;
  static constexpr int TOLERANCE = D5_TOLERANCE;
  static constexpr int CNOT_ORDER_SIZE = 8;
  static constexpr int FLAG_GAPS_SIZE = 2;
  static constexpr int MIM_DISTANCE = 3;

  static bool detect_layout_variant(const std::string &ideal_measure_x) {
    return detect_f7b_at_17_layout(ideal_measure_x);
  }

  static std::string layout_summary(bool f7b_at_17) {
    return std::string("f7b at bit ") + (f7b_at_17 ? "17" : "16");
  }

  static Matrix<GF2, N_GENS, N_DATA> build_parity_check() {
    int w4_stabs[7][4] = {{0, 1, 2, 3},   {0, 2, 4, 5},   {4, 5, 8, 9},
                           {8, 9, 12, 13}, {7, 11, 15, 16}, {6, 7, 10, 11},
                           {10, 11, 14, 15}};
    int w8_support[8] = {2, 3, 5, 6, 9, 10, 13, 14};

    Matrix<GF2, N_GENS, N_DATA> h;
    h.setZero();
    for (int s = 0; s < 7; s++) {
      for (int k = 0; k < 4; k++) {
        h(s, w4_stabs[s][k]) = 1;
      }
    }
    for (int k = 0; k < 8; k++) {
      h(7, w8_support[k]) = 1;
    }
    return h;
  }

  static Matrix<GF2, Dynamic, Dynamic>
  compute_h_eff_raw(const std::vector<uint32_t> &cnot_order,
                    const std::vector<int> &flag1_gaps,
                    const std::vector<int> &flag2_gaps, int twist_gap) {
    return effective_parity_488_d5(cnot_order, flag1_gaps, flag2_gaps,
                                   twist_gap);
  }

  static Matrix<GF2, N_EFF_ROWS, N_EFF_COLS>
  reorder_h_eff(const Matrix<GF2, Dynamic, Dynamic> &h_eff_raw) {
    return reorder_h_eff_d5(h_eff_raw);
  }

  static StrongCSSSyndromeBitLayout *new_syndrome_layout(bool f7b_at_17) {
    return new D5SyndromeBitLayout(f7b_at_17);
  }

  static TwoFlagBitLayoutSpec two_flag_time_layout(bool f7b_at_17) {
    if (f7b_at_17) {
      return {
          {0, 2, 4, 6, 8, 10, 12, 14},
          {1, 3, 5, 7, 9, 11, 13, 15, 17},
          {},
          {16},
      };
    }
    return {
        {0, 2, 4, 6, 8, 10, 12, 14},
        {1, 3, 5, 7, 9, 11, 13, 15, 16},
        {},
        {17},
    };
  }
};

struct D7DistanceProfile {
  static constexpr const char *NAME = "D7";
  static constexpr const char *DESCRIPTION =
      "D7 Monte Carlo simulation: measures logical error rate for a "
      "4.8.8.8 distance-7 configuration at a specified physical error rate.";
  static constexpr const char *DEFAULT_TIME_DECODER =
      "twotail2.sfa.delta_flags.exit_early";

  static constexpr int N_GENS = D7_N_GENS;
  static constexpr int N_DATA = D7_N_DATA;
  static constexpr int N_EFF_ROWS = D7_N_EFF_ROWS;
  static constexpr int N_EFF_COLS = D7_N_EFF_COLS;
  static constexpr int TOLERANCE = D7_TOLERANCE;
  static constexpr int CNOT_ORDER_SIZE = 8;
  static constexpr int FLAG_GAPS_SIZE = 2;
  static constexpr int MIM_DISTANCE = 3;

  static bool detect_layout_variant(const std::string &) {
    // D7 currently uses a single canonical layout.
    return true;
  }

  static std::string layout_summary(bool) {
    return "standard D7 layout (33 bits/axis, no dummy bit)";
  }

  static Matrix<GF2, N_GENS, N_DATA> build_parity_check() {
    static constexpr std::array<std::array<int, 8>, N_GENS> stabs = {{
        {{0, 1, 2, 3, -1, -1, -1, -1}},
        {{0, 2, 4, 5, -1, -1, -1, -1}},
        {{2, 3, 5, 6, 9, 10, 14, 15}},
        {{4, 5, 8, 9, -1, -1, -1, -1}},
        {{8, 9, 13, 14, 19, 20, 26, 27}},
        {{6, 7, 10, 11, -1, -1, -1, -1}},
        {{10, 11, 15, 16, 21, 22, 28, 29}},
        {{7, 11, 16, 17, -1, -1, -1, -1}},
        {{14, 15, 20, 21, -1, -1, -1, -1}},
        {{12, 13, 18, 19, -1, -1, -1, -1}},
        {{12, 18, 24, 25, -1, -1, -1, -1}},
        {{16, 17, 22, 23, -1, -1, -1, -1}},
        {{18, 19, 25, 26, -1, -1, -1, -1}},
        {{20, 21, 27, 28, -1, -1, -1, -1}},
        {{22, 23, 29, 30, -1, -1, -1, -1}},
    }};

    Matrix<GF2, N_GENS, N_DATA> h;
    h.setZero();
    for (int s = 0; s < N_GENS; s++) {
      for (int k = 0; k < 8; k++) {
        if (stabs[s][k] >= 0) {
          h(s, stabs[s][k]) = 1;
        }
      }
    }
    return h;
  }

  static Matrix<GF2, Dynamic, Dynamic>
  compute_h_eff_raw(const std::vector<uint32_t> &cnot_order,
                    const std::vector<int> &flag1_gaps,
                    const std::vector<int> &flag2_gaps, int twist_gap) {
    return effective_parity_d7(cnot_order, flag1_gaps, flag2_gaps, twist_gap,
                               cnot_order, flag1_gaps, flag2_gaps, twist_gap,
                               cnot_order, flag1_gaps, flag2_gaps, twist_gap);
  }

  static Matrix<GF2, N_EFF_ROWS, N_EFF_COLS>
  reorder_h_eff(const Matrix<GF2, Dynamic, Dynamic> &h_eff_raw) {
    return reorder_h_eff_d7(h_eff_raw);
  }

  static StrongCSSSyndromeBitLayout *new_syndrome_layout(bool) {
    return new D7SyndromeBitLayout();
  }

  static TwoFlagBitLayoutSpec two_flag_time_layout(bool) {
    return {
        std::vector<int>(D7_GENERATOR_BITS.begin(), D7_GENERATOR_BITS.end()),
        std::vector<int>(D7_FLAG_BITS.begin(), D7_FLAG_BITS.end()),
        {},
        {},
    };
  }
};

} // namespace codez

#endif // CODEZ_DISTANCE_PROFILES_H
