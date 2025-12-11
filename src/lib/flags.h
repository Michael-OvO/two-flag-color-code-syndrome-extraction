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

// Computes the effective parity matrix for the full 4.8.8 d5 code.
inline static Matrix<GF2, Dynamic, Dynamic>
effective_parity_488_d5(std::vector<uint32_t> g8_ordering,
                        std::vector<int> flag1_gaps,
                        std::vector<int> flag2_gaps,
                        int twist_gap = -1) {

  // Define the 4.8.8 code structure
  // Original C++ ordering (from OrderedParityCheckMatrix):
  // {0, 1, 3, 2}, {0, 2, 5, 4}, {4, 5, 9, 8}, {8, 9, 13, 12},
  // {7, 16, 15, 11}, {6, 7, 11, 10}, {10, 11, 15, 14}
  // Python ordering (sequential/sorted):
  std::vector<std::vector<uint32_t>> w4_stabs = {
      {0, 1, 2, 3},
      {0, 2, 4, 5},
      {4, 5, 8, 9},
      {8, 9, 12, 13},
      {7, 11, 15, 16},
      {6, 7, 10, 11},
      {10, 11, 14, 15}
  };

  std::vector<uint32_t> g8_support = {2, 3, 5, 6, 9, 10, 13, 14};

  const int N_QUBITS = 17;
  const int N_STABS = 8;
  const int N_W4_LOCS = 42;
  const int N_W8_LOCS = 12;
  const int N_LOCATIONS = N_W4_LOCS + N_W8_LOCS;
  const int N_FLAGS = 9;

  // Build parity check matrix
  Matrix<GF2, Dynamic, Dynamic> h(N_STABS, N_QUBITS);
  h.setZero();

  for (int s = 0; s < 7; s++) {
    for (uint32_t q : w4_stabs[s]) {
      h(s, q) = 1;
    }
  }
  for (uint32_t q : g8_support) {
    h(7, q) = 1;
  }

  // Weight-4 stabilizers
  Matrix<GF2, Dynamic, Dynamic> h_w4(7, N_QUBITS);
  for (int i = 0; i < 7; i++) {
    h_w4.row(i) = h.row(i);
  }
  Matrix<GF2, Dynamic, Dynamic> prop_w4 = propagator_single_flag(h_w4, w4_stabs);
  Matrix<GF2, Dynamic, Dynamic> agg_w4 = aggregator_single_flag(h_w4);

  // Weight-8 stabilizer with double flags
  auto prop_result = propagator_double_flag(8, g8_ordering, flag1_gaps, flag2_gaps, twist_gap);

  // Map local to global qubit indices
  Matrix<GF2, Dynamic, Dynamic> prop_w8(N_QUBITS + 2, N_W8_LOCS);
  prop_w8.setZero();

  for (int local_q = 0; local_q < 8; local_q++) {
    int global_q = g8_support[local_q];
    prop_w8.row(global_q) = prop_result.matrix.row(local_q);
  }
  prop_w8.row(N_QUBITS) = prop_result.matrix.row(8);
  prop_w8.row(N_QUBITS + 1) = prop_result.matrix.row(9);

  Matrix<GF2, Dynamic, Dynamic> agg_w8 = aggregator_double_flag(8);

  // Compute frames
  Matrix<GF2, Dynamic, Dynamic> ff_w4 = prop_w4 * agg_w4;
  Matrix<GF2, Dynamic, Dynamic> ff_w8 = prop_w8 * agg_w8;

  Matrix<GF2, Dynamic, Dynamic> frames(N_QUBITS, N_LOCATIONS);
  frames.setZero();
  frames.leftCols(N_W4_LOCS) = ff_w4.topRows(N_QUBITS);
  frames.rightCols(N_W8_LOCS) = ff_w8.topRows(N_QUBITS);

  // Compute syndromes, recovery, residual
  Matrix<GF2, Dynamic, Dynamic> syns = h * frames;
  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(h);
  Matrix<GF2, Dynamic, Dynamic> recoveries =
      Transpose(Transpose(syns) * Transpose(pinv));
  Matrix<GF2, Dynamic, Dynamic> residuals = recoveries + frames;

  Matrix<GF2, 1, Dynamic> logical_op(1, N_QUBITS);
  logical_op.setOnes();
  Matrix<GF2, Dynamic, Dynamic> logicals = logical_op * residuals;

  // Build flag rows
  Matrix<GF2, Dynamic, Dynamic> flag_rows(N_FLAGS, N_LOCATIONS);
  flag_rows.setZero();

  // Weight-4 flags from ff_w4
  for (int i = 0; i < 7; i++) {
    flag_rows.row(i).head(N_W4_LOCS) = ff_w4.row(N_QUBITS + i);
  }

  // Weight-8 flags using propagator * aggregator approach (like weight-4 above)
  flag_rows.row(7).tail(N_W8_LOCS) = ff_w8.row(N_QUBITS);
  flag_rows.row(8).tail(N_W8_LOCS) = ff_w8.row(N_QUBITS + 1);

  // Build H_eff
  const int N_ROWS = N_STABS + N_FLAGS + 1;
  const int N_COLS = N_QUBITS + N_FLAGS + N_LOCATIONS;

  Matrix<GF2, Dynamic, Dynamic> h_eff(N_ROWS, N_COLS);
  h_eff.setZero();

  h_eff.topRows(N_STABS).leftCols(N_QUBITS) = h;
  h_eff.row(N_ROWS - 1).head(N_QUBITS) =
      logical_op * (Transpose(Transpose(h) * Transpose(pinv)) +
                    Matrix<GF2, Dynamic, Dynamic>::Identity(N_QUBITS, N_QUBITS));

  for (int i = 0; i < N_FLAGS; i++) {
    h_eff(N_STABS + i, N_QUBITS + i) = 1;
  }

  h_eff.topRows(N_STABS).rightCols(N_LOCATIONS) = syns;
  h_eff.middleRows(N_STABS, N_FLAGS).rightCols(N_LOCATIONS) = flag_rows;
  h_eff.row(N_ROWS - 1).tail(N_LOCATIONS) = logicals;

  return h_eff;
}

} // namespace codez

#endif // STEANE_FLAGS_H
