//
// Created by Balint Pato on 6/30/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_FLAGS_H
#define STEANE_FLAGS_H

#include "./format.h"
#include "./gf2.h"
#include "./linalg.h"
#include <Eigen/Dense>
#include <iostream>

using namespace Eigen;

namespace codez {

// Expands a parity check matrix into a propagator matrix
// assuming standard syndrome extraction circuits
inline static Matrix<GF2, Dynamic, Dynamic>
propagator_single_flag(Matrix<GF2, Dynamic, Dynamic> h,
                       std::vector<std::vector<uint32_t>> orderings = {},
                       int g8_start = 0, int g8_end = -1) {

  size_t c = h.cols();
  size_t r = h.rows();
  assert(orderings.empty() || orderings.size() == r);
  bool ordering = !orderings.empty();
  size_t new_cols = 0;
  size_t new_rows = c + r;

  for (size_t i = 0; i < r; i++) {
    new_cols += 2 + h.row(i).count();
  }

  Matrix<GF2, Dynamic, Dynamic> result(new_rows, new_cols);
  result.setZero();

  int col = 0;

  for (unsigned int i = 0; i < r; i++) {
    int l = 0;
    uint32_t w = h.row(i).count();

    // standard after 0 before the last one
    int flag_start_after = 0;
    int flag_end_before = w - 1;

    // HACK!
    if (w == 8) {
      flag_start_after = g8_start;
      flag_start_after = w - g8_end;
    }

    if (ordering) {
      assert(orderings[i].size() == w);
    }
    for (unsigned int j = 0; j < c; j++) {
      if (h.coeff(i, j)) {
        if (l == flag_end_before) {
          result.col(col++)[c + i] = 1;
        }
        if (ordering && !h.coeff(i, orderings[i][l])) {
          throw std::logic_error(
              "Ordering for stab.gen " + std::to_string(i) +
              " is invalid, at " + std::to_string(l) + " the value is " +
              std::to_string(orderings[i][l]) + " which is " +
              std::to_string(h.coeff(i, orderings[i][l])) + " in H.");
        }
        result.col(col++)[ordering ? orderings[i][l] : j] = 1;
        if (l == flag_start_after) {
          result.col(col++)[c + i] = 1;
        }
        l++;
      }
    }
  }

  return result;
}

inline static Matrix<GF2, Dynamic, Dynamic>
aggregator_single_flag(Matrix<GF2, Dynamic, Dynamic> h) {
  size_t r = h.rows();

  size_t w = 0;

  for (size_t i = 0; i < r; i++) {
    w += 2 + h.row(i).count();
  }

  Matrix<GF2, Dynamic, Dynamic> result(w, w);
  result.setZero();

  size_t offset = 0;
  for (size_t i = 0; i < r; i++) {
    size_t s = 2 + h.row(i).count();
    result.block(offset, offset, s, s) = lower_triangle(s);
    offset += s;
  }

  return result;
}

template <int N_STABGENS, int N_QUBITS, int N_LOCATIONS>
Matrix<GF2, 2 * N_STABGENS + 1, N_LOCATIONS + N_STABGENS + N_QUBITS>
effective_parity_single_flag(Matrix<GF2, N_STABGENS, N_QUBITS> h,
                             std::vector<std::vector<uint32_t>> orderings = {},
                             bool alternating_bit_layout = true,
                             int HACK_g8_start = 0, int HACK_g8_end = -1) {
  Matrix<GF2, Dynamic, Dynamic> prop =
      propagator_single_flag(h, orderings, HACK_g8_start, HACK_g8_end);
  Matrix<GF2, Dynamic, Dynamic> agg = aggregator_single_flag(h);

  // TODO: before we release to OSS th1is should be fixed but then we'll need
  // to use dynamic bitset, which might be significantly more expensive
  // storage-wise
  if (agg.cols() != N_LOCATIONS) {
    throw std::logic_error(
        "The N_LOCATIONS template parameter (" + std::to_string(N_LOCATIONS) +
        ") does not match the calculated number of locations: " +
        std::to_string(agg.cols()));
  }

  Matrix<GF2, Dynamic, Dynamic> frames_and_flags = prop * agg;
  Matrix<GF2, Dynamic, Dynamic> frames = frames_and_flags.topRows(N_QUBITS);
  Matrix<GF2, Dynamic, Dynamic> syns = h * frames_and_flags.topRows(N_QUBITS);
  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(h);

  Matrix<GF2, Dynamic, Dynamic> recoveries =
      Transpose(Transpose(syns) * Transpose(pinv));
  Matrix<GF2, Dynamic, Dynamic> residuals = recoveries + frames;

  Matrix<GF2, 1, N_QUBITS> logical_op = Matrix<GF2, 1, N_QUBITS>::Ones();
  Matrix<GF2, Dynamic, Dynamic> logicals = logical_op * residuals;

  Matrix<GF2, 2 * N_STABGENS + 1, N_LOCATIONS> h_faults;
  h_faults.setZero();
  h_faults.topRows(N_STABGENS) = syns;
  h_faults.block(N_STABGENS, 0, N_STABGENS, logicals.cols()) =
      frames_and_flags.bottomRows(N_STABGENS);
  h_faults.bottomRows(1) = logicals;
  Matrix<GF2, 2 * N_STABGENS + 1, N_QUBITS> h_orig;
  h_orig.setZero();
  h_orig.topRows(N_STABGENS) = h;
  h_orig.bottomRows(1) =
      logical_op * (Transpose(Transpose(h) * Transpose(pinv)) +
                    Matrix<GF2, N_QUBITS, N_QUBITS>::Identity());

  Matrix<GF2, 2 * N_STABGENS + 1, N_STABGENS> flag_faults;
  flag_faults.setZero();
  flag_faults.middleRows(N_STABGENS, N_STABGENS) =
      Matrix<GF2, N_STABGENS, N_STABGENS>::Identity();

  Matrix<GF2, 2 * N_STABGENS + 1, N_LOCATIONS + N_STABGENS + N_QUBITS> h_eff;
  h_eff.setZero();
  h_eff.leftCols(N_QUBITS) = h_orig;
  h_eff.middleCols(N_QUBITS, N_STABGENS) = flag_faults;
  h_eff.rightCols(N_LOCATIONS) = h_faults;

  // alternating bit layout
  if (alternating_bit_layout) {
    Matrix<GF2, 2 * N_STABGENS + 1, N_LOCATIONS + N_STABGENS + N_QUBITS>
        h_eff_alt;
    h_eff_alt.setZero();
    h_eff_alt.bottomRows(1) = h_eff.bottomRows(1);
    for (int i = 0; i < N_STABGENS; i++) {
      h_eff_alt.row(2 * i) = h_eff.row(i);
      h_eff_alt.row(2 * i + 1) = h_eff.row(i + N_STABGENS);
    }
    return h_eff_alt;
  }

  return h_eff;
}

// ============================================================================
// Double Flag (2-Flag) Implementation
// ============================================================================

struct DoubleFlagPropagator {
  Matrix<GF2, Dynamic, Dynamic> matrix;
  int f0_start, f0_end, f1_start, f1_end;
};

// Configuration for a two-flag stabilizer block (typically weight-8).
struct TwoFlagPlacementConfig {
  std::vector<uint32_t> ordering;
  std::vector<int> flag1_gaps;
  std::vector<int> flag2_gaps;
  int twist_gap = -1;
};

// Topology for building a full-code H_eff with mixed single-flag and two-flag
// stabilizers.
struct TwoFlagCodeTopology {
  int n_qubits;
  // Stabilizers in syndrome-row order.
  std::vector<std::vector<uint32_t>> stabilizers;
  // Indices within `stabilizers` that use two flags.
  std::vector<int> two_flag_stabilizer_indices;
};

// Builds the propagator matrix for a weight-w stabilizer with 2 flags.
//
// The propagator records which qubit each CNOT in the circuit touches.
// Matrix dimensions: (n_qubits + 2) rows x (weight + 4) cols
//   - Rows: data qubits, then flag0, then flag1
//   - Cols: one per CNOT in circuit order
//
// Circuit order at each gap: flag_ends, then flag_starts, then data CNOT.
// Gap k is the position before data CNOT k.
// Normally flag0 comes before flag1; twist_gap swaps this order at that gap.
inline static DoubleFlagPropagator
propagator_double_flag(int n_qubits,
                       const std::vector<uint32_t>& ordering,
                       const std::vector<int>& flag0_gaps,
                       const std::vector<int>& flag1_gaps,
                       int twist_gap = -1) {
  int weight = ordering.size();
  int flag0_row = n_qubits;
  int flag1_row = n_qubits + 1;

  Matrix<GF2, Dynamic, Dynamic> prop(n_qubits + 2, weight + 4);
  prop.setZero();

  int f0_start = -1, f0_end = -1, f1_start = -1, f1_end = -1;
  int col = 0;

  for (int gap = 0; gap <= weight; gap++) {
    bool twist = (gap == twist_gap);

    // Python order: f1a, f1b, f2a, f2b (flag0[0], flag0[1], flag1[0], flag1[1])
    // At twist_gap: swap f1b and f2a (f1a, f2a, f2b, f1b)
    if (twist) {
      if (flag0_gaps[0] == gap) { prop(flag0_row, col) = 1; f0_start = col++; }
      if (flag1_gaps[0] == gap) { prop(flag1_row, col) = 1; f1_start = col++; }
      if (flag1_gaps[1] == gap) { prop(flag1_row, col) = 1; f1_end = col++; }
      if (flag0_gaps[1] == gap) { prop(flag0_row, col) = 1; f0_end = col++; }
    } else {
      if (flag0_gaps[0] == gap) { prop(flag0_row, col) = 1; f0_start = col++; }
      if (flag0_gaps[1] == gap) { prop(flag0_row, col) = 1; f0_end = col++; }
      if (flag1_gaps[0] == gap) { prop(flag1_row, col) = 1; f1_start = col++; }
      if (flag1_gaps[1] == gap) { prop(flag1_row, col) = 1; f1_end = col++; }
    }

    // Data CNOT
    if (gap < weight) { prop(ordering[gap], col) = 1; col++; }
  }

  return {prop, f0_start, f0_end, f1_start, f1_end};
}

// Lower triangular aggregator for accumulating errors over time.
inline static Matrix<GF2, Dynamic, Dynamic>
aggregator_double_flag(int weight) {
  return lower_triangle(weight + 4);
}

// Computes H_eff for a single stabilizer with 2 flags.
//
// H_eff structure:
//   Rows: [syndrome, flag0, flag1, logical]
//   Cols: [data qubit errors | flag meas errors | circuit faults]
template <int N_QUBITS, int N_LOCATIONS>
Matrix<GF2, 4, N_QUBITS + 2 + N_LOCATIONS>
effective_parity_double_flag(Matrix<GF2, 1, N_QUBITS> h,
                             std::vector<uint32_t> ordering,
                             std::vector<int> flag0_gaps,
                             std::vector<int> flag1_gaps,
                             int twist_gap = -1) {
  auto [prop, f0_start, f0_end, f1_start, f1_end] =
      propagator_double_flag(N_QUBITS, ordering, flag0_gaps, flag1_gaps, twist_gap);

  auto agg = aggregator_double_flag(ordering.size());
  Matrix<GF2, Dynamic, Dynamic> frames_and_flags = prop * agg;
  Matrix<GF2, Dynamic, Dynamic> frames = frames_and_flags.topRows(N_QUBITS);

  Matrix<GF2, Dynamic, Dynamic> h_dyn(1, N_QUBITS);
  h_dyn.row(0) = h.row(0);
  Matrix<GF2, Dynamic, Dynamic> syns = h_dyn * frames;

  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(h_dyn);
  Matrix<GF2, Dynamic, Dynamic> residuals = frames + pinv * syns;
  Matrix<GF2, 1, N_QUBITS> logical_op = Matrix<GF2, 1, N_QUBITS>::Ones();
  Matrix<GF2, Dynamic, Dynamic> logicals = logical_op * residuals;

  // Use propagated flag rows from frames_and_flags (propagator * aggregator approach)
  Matrix<GF2, 2, N_LOCATIONS> flag_rows = frames_and_flags.bottomRows(2);

  Matrix<GF2, 4, N_QUBITS + 2 + N_LOCATIONS> h_eff;
  h_eff.setZero();

  h_eff.row(0).head(N_QUBITS) = h.row(0);
  h_eff.row(3).head(N_QUBITS) = logical_op * (Transpose(Transpose(h_dyn) * Transpose(pinv)) + Matrix<GF2, N_QUBITS, N_QUBITS>::Identity());
  h_eff(1, N_QUBITS) = 1;
  h_eff(2, N_QUBITS + 1) = 1;
  h_eff.row(0).tail(N_LOCATIONS) = syns.row(0);
  h_eff.row(1).tail(N_LOCATIONS) = flag_rows.row(0);
  h_eff.row(2).tail(N_LOCATIONS) = flag_rows.row(1);
  h_eff.row(3).tail(N_LOCATIONS) = logicals.row(0);

  return h_eff;
}

inline static Matrix<GF2, Dynamic, Dynamic>
effective_parity_two_flag_code(const TwoFlagCodeTopology &topology,
                               const std::vector<TwoFlagPlacementConfig> &w8_configs) {
  const int n_qubits = topology.n_qubits;
  const int n_stabs = static_cast<int>(topology.stabilizers.size());
  const int n_w8 = static_cast<int>(topology.two_flag_stabilizer_indices.size());

  if (n_qubits <= 0) {
    throw std::logic_error("effective_parity_two_flag_code: n_qubits must be positive");
  }
  if (n_stabs <= 0) {
    throw std::logic_error("effective_parity_two_flag_code: at least one stabilizer is required");
  }
  if (n_w8 != static_cast<int>(w8_configs.size())) {
    throw std::logic_error(
        "effective_parity_two_flag_code: two_flag_stabilizer_indices size (" +
        std::to_string(n_w8) + ") does not match w8_configs size (" +
        std::to_string(w8_configs.size()) + ")");
  }

  std::vector<bool> is_w8(n_stabs, false);
  for (int idx : topology.two_flag_stabilizer_indices) {
    if (idx < 0 || idx >= n_stabs) {
      throw std::logic_error("effective_parity_two_flag_code: two-flag stabilizer index " +
                             std::to_string(idx) + " out of range");
    }
    if (is_w8[idx]) {
      throw std::logic_error("effective_parity_two_flag_code: duplicate two-flag stabilizer index " +
                             std::to_string(idx));
    }
    is_w8[idx] = true;
  }

  std::vector<int> w4_indices;
  w4_indices.reserve(n_stabs);
  for (int s = 0; s < n_stabs; s++) {
    if (!is_w8[s]) {
      w4_indices.push_back(s);
    }
  }
  const int n_w4 = static_cast<int>(w4_indices.size());
  const int n_flags = n_w4 + 2 * n_w8;

  Matrix<GF2, Dynamic, Dynamic> h(n_stabs, n_qubits);
  h.setZero();
  for (int s = 0; s < n_stabs; s++) {
    if (topology.stabilizers[s].empty()) {
      throw std::logic_error("effective_parity_two_flag_code: stabilizer " +
                             std::to_string(s) + " has empty support");
    }
    for (uint32_t q : topology.stabilizers[s]) {
      if ((int)q < 0 || (int)q >= n_qubits) {
        throw std::logic_error("effective_parity_two_flag_code: stabilizer " +
                               std::to_string(s) + " references out-of-range qubit " +
                               std::to_string(q));
      }
      h(s, (int)q) = 1;
    }
  }

  Matrix<GF2, Dynamic, Dynamic> ff_w4;
  int n_w4_locs = 0;
  if (n_w4 > 0) {
    Matrix<GF2, Dynamic, Dynamic> h_w4(n_w4, n_qubits);
    h_w4.setZero();
    std::vector<std::vector<uint32_t>> w4_orderings;
    w4_orderings.reserve(n_w4);
    for (int i = 0; i < n_w4; i++) {
      const int stab_idx = w4_indices[i];
      h_w4.row(i) = h.row(stab_idx);
      w4_orderings.push_back(topology.stabilizers[stab_idx]);
    }
    Matrix<GF2, Dynamic, Dynamic> prop_w4 = propagator_single_flag(h_w4, w4_orderings);
    Matrix<GF2, Dynamic, Dynamic> agg_w4 = aggregator_single_flag(h_w4);
    ff_w4 = prop_w4 * agg_w4;
    n_w4_locs = static_cast<int>(agg_w4.cols());
  } else {
    ff_w4 = Matrix<GF2, Dynamic, Dynamic>(n_qubits, 0);
    ff_w4.setZero();
  }

  std::vector<Matrix<GF2, Dynamic, Dynamic>> ff_w8;
  std::vector<int> w8_locs;
  ff_w8.reserve(n_w8);
  w8_locs.reserve(n_w8);
  int n_w8_total_locs = 0;

  for (int i = 0; i < n_w8; i++) {
    const int stab_idx = topology.two_flag_stabilizer_indices[i];
    const auto &support = topology.stabilizers[stab_idx];
    const auto &cfg = w8_configs[i];
    const int weight = static_cast<int>(support.size());

    if (weight <= 0) {
      throw std::logic_error("effective_parity_two_flag_code: two-flag stabilizer " +
                             std::to_string(stab_idx) + " has empty support");
    }
    if (weight != static_cast<int>(cfg.ordering.size())) {
      throw std::logic_error("effective_parity_two_flag_code: ordering size for two-flag stabilizer " +
                             std::to_string(stab_idx) + " is " +
                             std::to_string(cfg.ordering.size()) + ", expected " +
                             std::to_string(weight));
    }
    if (cfg.flag1_gaps.size() != 2 || cfg.flag2_gaps.size() != 2) {
      throw std::logic_error(
          "effective_parity_two_flag_code: each two-flag stabilizer requires exactly 2 gaps per flag");
    }
    for (uint32_t idx : cfg.ordering) {
      if ((int)idx < 0 || (int)idx >= weight) {
        throw std::logic_error(
            "effective_parity_two_flag_code: ordering index out of range in two-flag stabilizer " +
            std::to_string(stab_idx));
      }
    }

    auto prop_result = propagator_double_flag(weight, cfg.ordering, cfg.flag1_gaps,
                                              cfg.flag2_gaps, cfg.twist_gap);
    Matrix<GF2, Dynamic, Dynamic> prop_w8(n_qubits + 2, weight + 4);
    prop_w8.setZero();
    for (int local_q = 0; local_q < weight; local_q++) {
      prop_w8.row((int)support[local_q]) = prop_result.matrix.row(local_q);
    }
    prop_w8.row(n_qubits) = prop_result.matrix.row(weight);
    prop_w8.row(n_qubits + 1) = prop_result.matrix.row(weight + 1);

    Matrix<GF2, Dynamic, Dynamic> agg_w8 = aggregator_double_flag(weight);
    ff_w8.push_back(prop_w8 * agg_w8);
    const int locs = static_cast<int>(agg_w8.cols());
    w8_locs.push_back(locs);
    n_w8_total_locs += locs;
  }

  const int n_locations = n_w4_locs + n_w8_total_locs;

  Matrix<GF2, Dynamic, Dynamic> frames(n_qubits, n_locations);
  frames.setZero();

  int col_offset = 0;
  if (n_w4_locs > 0) {
    frames.block(0, col_offset, n_qubits, n_w4_locs) = ff_w4.topRows(n_qubits);
    col_offset += n_w4_locs;
  }
  for (int i = 0; i < n_w8; i++) {
    const int locs = w8_locs[i];
    frames.block(0, col_offset, n_qubits, locs) = ff_w8[i].topRows(n_qubits);
    col_offset += locs;
  }

  Matrix<GF2, Dynamic, Dynamic> syns = h * frames;
  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(h);
  Matrix<GF2, Dynamic, Dynamic> recoveries =
      Transpose(Transpose(syns) * Transpose(pinv));
  Matrix<GF2, Dynamic, Dynamic> residuals = recoveries + frames;

  Matrix<GF2, 1, Dynamic> logical_op(1, n_qubits);
  logical_op.setOnes();
  Matrix<GF2, Dynamic, Dynamic> logicals = logical_op * residuals;

  Matrix<GF2, Dynamic, Dynamic> flag_rows(n_flags, n_locations);
  flag_rows.setZero();

  col_offset = 0;
  if (n_w4_locs > 0) {
    for (int i = 0; i < n_w4; i++) {
      flag_rows.row(i).segment(0, n_w4_locs) = ff_w4.row(n_qubits + i);
    }
    col_offset += n_w4_locs;
  }
  for (int i = 0; i < n_w8; i++) {
    const int locs = w8_locs[i];
    const int flag_row = n_w4 + 2 * i;
    flag_rows.row(flag_row).segment(col_offset, locs) = ff_w8[i].row(n_qubits);
    flag_rows.row(flag_row + 1).segment(col_offset, locs) =
        ff_w8[i].row(n_qubits + 1);
    col_offset += locs;
  }

  const int n_rows = n_stabs + n_flags + 1;
  const int n_cols = n_qubits + n_flags + n_locations;
  Matrix<GF2, Dynamic, Dynamic> h_eff(n_rows, n_cols);
  h_eff.setZero();

  h_eff.topRows(n_stabs).leftCols(n_qubits) = h;
  h_eff.row(n_rows - 1).head(n_qubits) =
      logical_op * (Transpose(Transpose(h) * Transpose(pinv)) +
                    Matrix<GF2, Dynamic, Dynamic>::Identity(n_qubits, n_qubits));

  for (int i = 0; i < n_flags; i++) {
    h_eff(n_stabs + i, n_qubits + i) = 1;
  }

  h_eff.topRows(n_stabs).rightCols(n_locations) = syns;
  h_eff.middleRows(n_stabs, n_flags).rightCols(n_locations) = flag_rows;
  h_eff.row(n_rows - 1).tail(n_locations) = logicals;

  return h_eff;
}

// Computes the effective parity matrix for the full 4.8.8 d5 code.
inline static Matrix<GF2, Dynamic, Dynamic>
effective_parity_488_d5(std::vector<uint32_t> g8_ordering,
                        std::vector<int> flag1_gaps,
                        std::vector<int> flag2_gaps,
                        int twist_gap = -1) {
  const TwoFlagCodeTopology topology{
      17,
      {
          {0, 1, 2, 3},
          {0, 2, 4, 5},
          {4, 5, 8, 9},
          {8, 9, 12, 13},
          {7, 11, 15, 16},
          {6, 7, 10, 11},
          {10, 11, 14, 15},
          {2, 3, 5, 6, 9, 10, 13, 14},
      },
      {7},
  };
  const std::vector<TwoFlagPlacementConfig> w8_configs = {{
      g8_ordering, flag1_gaps, flag2_gaps, twist_gap,
  }};
  return effective_parity_two_flag_code(topology, w8_configs);
}

// ============================================================================
// Distance-7 (D7) 4.8.8.8 Code Implementation
// ============================================================================
//
// D7 code structure:
//   - 31 data qubits
//   - 15 stabilizers: 12 weight-4, 3 weight-8
//   - 18 flags: 12 for weight-4 (single flag each), 6 for weight-8 (2 each)
//   - H_eff dimensions: 34 rows x 157 cols
//     Rows: 15 syndromes + 18 flags + 1 logical = 34
//     Cols: 31 data + 18 flag meas + 108 circuit faults = 157

// Computes the effective parity matrix for the full D7 code.
// Parameters allow varying each weight-8 stabilizer's configuration independently.
inline static Matrix<GF2, Dynamic, Dynamic>
effective_parity_d7(
    // W8#1 (stabilizer index 2) configuration
    std::vector<uint32_t> g8_ordering_1,
    std::vector<int> flag1_gaps_1,
    std::vector<int> flag2_gaps_1,
    int twist_gap_1 = -1,
    // W8#2 (stabilizer index 4) configuration - defaults to sequential
    std::vector<uint32_t> g8_ordering_2 = {0, 1, 2, 3, 4, 5, 6, 7},
    std::vector<int> flag1_gaps_2 = {0, 1},
    std::vector<int> flag2_gaps_2 = {4, 5},
    int twist_gap_2 = -1,
    // W8#3 (stabilizer index 6) configuration - defaults to sequential
    std::vector<uint32_t> g8_ordering_3 = {0, 1, 2, 3, 4, 5, 6, 7},
    std::vector<int> flag1_gaps_3 = {0, 1},
    std::vector<int> flag2_gaps_3 = {4, 5},
    int twist_gap_3 = -1) {
  const TwoFlagCodeTopology topology{
      31,
      {
          {0, 1, 2, 3},
          {0, 2, 4, 5},
          {2, 3, 5, 6, 9, 10, 14, 15},
          {4, 5, 8, 9},
          {8, 9, 13, 14, 19, 20, 26, 27},
          {6, 7, 10, 11},
          {10, 11, 15, 16, 21, 22, 28, 29},
          {7, 11, 16, 17},
          {14, 15, 20, 21},
          {12, 13, 18, 19},
          {12, 18, 24, 25},
          {16, 17, 22, 23},
          {18, 19, 25, 26},
          {20, 21, 27, 28},
          {22, 23, 29, 30},
      },
      {2, 4, 6},
  };
  const std::vector<TwoFlagPlacementConfig> w8_configs = {
      {g8_ordering_1, flag1_gaps_1, flag2_gaps_1, twist_gap_1},
      {g8_ordering_2, flag1_gaps_2, flag2_gaps_2, twist_gap_2},
      {g8_ordering_3, flag1_gaps_3, flag2_gaps_3, twist_gap_3},
  };
  return effective_parity_two_flag_code(topology, w8_configs);
}

// ============================================================================
// Distance-9 (D9) 4.8.8.8.8 Code Implementation
// ============================================================================
//
// D9 code structure:
//   - 49 data qubits
//   - 24 stabilizers: 18 weight-4, 6 weight-8
//   - 30 flags: 18 for weight-4 (single flag each), 12 for weight-8 (2 each)
//   - H_eff dimensions: 55 rows x 259 cols
//     Rows: 24 syndromes + 30 flags + 1 logical = 55
//     Cols: 49 data + 30 flag meas + 180 circuit faults = 259
//
// This variant applies the same two-flag placement to each weight-8
// stabilizer (matching the D7 search pattern).
inline static Matrix<GF2, Dynamic, Dynamic>
effective_parity_d9(std::vector<uint32_t> g8_ordering,
                    std::vector<int> flag1_gaps,
                    std::vector<int> flag2_gaps,
                    int twist_gap = -1) {
  const TwoFlagCodeTopology topology{
      49,
      {
          {0, 1, 2, 3},
          {0, 2, 4, 5},
          {2, 3, 5, 6, 9, 10, 14, 15},
          {4, 5, 8, 9},
          {8, 9, 13, 14, 19, 20, 26, 27},
          {6, 7, 10, 11},
          {10, 11, 15, 16, 21, 22, 28, 29},
          {7, 11, 16, 17},
          {14, 15, 20, 21},
          {12, 13, 18, 19},
          {12, 18, 24, 25},
          {16, 17, 22, 23},
          {18, 19, 25, 26, 33, 34, 41, 42},
          {20, 21, 27, 28, 35, 36, 43, 44},
          {22, 23, 29, 30, 37, 38, 45, 46},
          {24, 25, 32, 33},
          {28, 29, 36, 37},
          {26, 27, 34, 35},
          {30, 31, 38, 39},
          {32, 33, 40, 41},
          {36, 37, 44, 45},
          {34, 35, 42, 43},
          {38, 39, 46, 47},
          {31, 39, 47, 48},
      },
      {2, 4, 6, 12, 13, 14},
  };

  std::vector<TwoFlagPlacementConfig> w8_configs(6, {
      g8_ordering, flag1_gaps, flag2_gaps, twist_gap,
  });
  return effective_parity_two_flag_code(topology, w8_configs);
}

} // namespace codez

#endif // STEANE_FLAGS_H
