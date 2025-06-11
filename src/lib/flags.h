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

} // namespace codez

#endif // STEANE_FLAGS_H
