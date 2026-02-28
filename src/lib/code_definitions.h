// Code Definitions - Centralized distance-specific constants
// This file defines configuration structs for different code distances (D5, D7, D9)
// Used by config_search and other experiments for compile-time template parameters.

#ifndef STEANE_CODE_DEFINITIONS_H
#define STEANE_CODE_DEFINITIONS_H

#include "flags.h"
#include "linalg.h"
#include <vector>

namespace codez
{

  // ============================================================================
  // CONFIGURATION SPACE CONSTANTS (same for all weight-8 stabilizers)
  // ============================================================================

  constexpr int NUM_GAPS = 9;                     // Gaps 0-8 for weight-8 stabilizer
  constexpr int NUM_FLAG_PLACEMENTS = 36;         // C(9,2) = 36
  constexpr int NUM_STANDARD_PAIRS = 630;         // C(36,2) = 630
  constexpr int NUM_INTERSECTING_PAIRS = 84;      // C(9,3) = 84
  constexpr int NUM_FLAG_PAIRS = 714;             // 630 + 84
  constexpr int NUM_CNOT_PERMS = 40320;           // 8!
  constexpr long long TOTAL_CONFIGS = 28788480LL; // 714 * 40320

  // ============================================================================
  // DISTANCE-5 CODE CONFIGURATION (4.8.8 code)
  // ============================================================================

  struct D5Config
  {
    // Matrix dimensions
    static constexpr int N_QUBITS = 17;
    static constexpr int N_STABS = 8;
    static constexpr int N_FLAGS = 9;
    static constexpr int H_EFF_ROWS = 18; // N_STABS + N_FLAGS + 1 (logical)
    static constexpr int H_EFF_COLS = 80; // N_QUBITS + N_FLAGS + N_LOCATIONS

    // Search parameters
    static constexpr int TARGET_DISTANCE = 5;
    static constexpr int MAX_DISTANCE = 6; // Early exit optimization

    // Code identifier
    static constexpr const char *NAME = "D5";
    static constexpr const char *OUTPUT_PREFIX = "d5";

    // Compute effective parity matrix for given configuration
    static Eigen::Matrix<GF2, Eigen::Dynamic, Eigen::Dynamic>
    compute_h_eff(const std::vector<uint32_t> &cnot_order,
                  const std::vector<int> &flag1_gaps,
                  const std::vector<int> &flag2_gaps,
                  int twist_gap)
    {
      return effective_parity_488_d5(cnot_order, flag1_gaps, flag2_gaps, twist_gap);
    }

    // Compute distance from H_eff matrix
    static int compute_distance(const Eigen::Matrix<GF2, Eigen::Dynamic, Eigen::Dynamic> &h_eff)
    {
      Eigen::Matrix<GF2, H_EFF_ROWS, H_EFF_COLS> h_eff_fixed = h_eff;
      return compute_code_distance<H_EFF_ROWS, H_EFF_COLS>(h_eff_fixed, MAX_DISTANCE, false);
    }
  };

  // ============================================================================
  // DISTANCE-7 CODE CONFIGURATION (4.8.8.8 code)
  // ============================================================================

  struct D7Config
  {
    // Matrix dimensions
    static constexpr int N_QUBITS = 31;
    static constexpr int N_STABS = 15;
    static constexpr int N_FLAGS = 18;
    static constexpr int H_EFF_ROWS = N_STABS + N_FLAGS + 1; // (logical)
    static constexpr int H_EFF_COLS = 157;                   // N_QUBITS + N_FLAGS + N_LOCATIONS

    // Search parameters
    static constexpr int TARGET_DISTANCE = 7;
    static constexpr int MAX_DISTANCE = 8; // Early exit optimization

    // Code identifier
    static constexpr const char *NAME = "D7";
    static constexpr const char *OUTPUT_PREFIX = "d7";

    // Compute effective parity matrix for given configuration
    // All 3 weight-8 stabilizers use the same configuration
    static Eigen::Matrix<GF2, Eigen::Dynamic, Eigen::Dynamic>
    compute_h_eff(const std::vector<uint32_t> &cnot_order,
                  const std::vector<int> &flag1_gaps,
                  const std::vector<int> &flag2_gaps,
                  int twist_gap)
    {
      return effective_parity_d7(
          cnot_order, flag1_gaps, flag2_gaps, twist_gap,
          cnot_order, flag1_gaps, flag2_gaps, twist_gap,
          cnot_order, flag1_gaps, flag2_gaps, twist_gap);
    }

    // Compute distance from H_eff matrix
    static int compute_distance(const Eigen::Matrix<GF2, Eigen::Dynamic, Eigen::Dynamic> &h_eff)
    {
      Eigen::Matrix<GF2, H_EFF_ROWS, H_EFF_COLS> h_eff_fixed = h_eff;
      return compute_code_distance<H_EFF_ROWS, H_EFF_COLS>(h_eff_fixed, MAX_DISTANCE, false);
    }
  };

  // ============================================================================
  // DISTANCE-9 CODE CONFIGURATION (4.8.8.8.8 code)
  // ============================================================================

  struct D9Config
  {
    // Matrix dimensions
    static constexpr int N_QUBITS = 49;
    static constexpr int N_STABS = 24;
    static constexpr int N_FLAGS = 30;
    static constexpr int H_EFF_ROWS = N_STABS + N_FLAGS + 1; // 55
    static constexpr int H_EFF_COLS = 259;                   // 49 + 30 + 180

    // Search parameters
    static constexpr int TARGET_DISTANCE = 9;
    static constexpr int MAX_DISTANCE = 10;

    // Code identifier
    static constexpr const char *NAME = "D9";
    static constexpr const char *OUTPUT_PREFIX = "d9";

    // Compute effective parity matrix for given configuration
    static Eigen::Matrix<GF2, Eigen::Dynamic, Eigen::Dynamic>
    compute_h_eff(const std::vector<uint32_t> &cnot_order,
                  const std::vector<int> &flag1_gaps,
                  const std::vector<int> &flag2_gaps,
                  int twist_gap)
    {
      return effective_parity_d9(cnot_order, flag1_gaps, flag2_gaps, twist_gap);
    }

    // Compute distance from H_eff matrix
    static int compute_distance(const Eigen::Matrix<GF2, Eigen::Dynamic, Eigen::Dynamic> &h_eff)
    {
      Eigen::Matrix<GF2, H_EFF_ROWS, H_EFF_COLS> h_eff_fixed = h_eff;
      return compute_code_distance<H_EFF_ROWS, H_EFF_COLS>(h_eff_fixed, MAX_DISTANCE, false);
    }
  };

} // namespace codez

#endif // STEANE_CODE_DEFINITIONS_H
