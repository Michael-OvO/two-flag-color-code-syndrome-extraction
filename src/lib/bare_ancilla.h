///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 30/08/2023.
// Copyright (c) 2023 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#if !defined(CODEZ_BARE_ANCILLA_H)
#define CODEZ_BARE_ANCILLA_H

#include "./format.h"
#include "./gf2.h"
#include "./linalg.h"
#include <Eigen/Dense>
#include <iostream>

namespace codez {

using namespace codez;

template <int N_STABGENS, int N_QUBITS>
Matrix<GF2, N_STABGENS + 1, N_QUBITS>
effective_parity_bare_ancilla_codecapacity(
    Matrix<GF2, N_STABGENS, N_QUBITS> h) {

  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(h);

  Matrix<GF2, N_QUBITS, N_QUBITS> recoveries =
      Transpose(Transpose(h) * Transpose(pinv));
  Matrix<GF2, N_QUBITS, N_QUBITS> residuals =
      recoveries + Matrix<GF2, N_QUBITS, N_QUBITS>::Identity();

  Matrix<GF2, 1, N_QUBITS> logical_op = Matrix<GF2, 1, N_QUBITS>::Ones();
  Matrix<GF2, Dynamic, Dynamic> logicals = logical_op * residuals;

  Matrix<GF2, N_STABGENS + 1, N_QUBITS> h_eff;
  h_eff.setZero();
  h_eff.topRows(N_STABGENS) = h;
  h_eff.bottomRows(1) = logicals;

  return h_eff;
}

// Expands a parity check matrix into a propagator matrix
// assuming standard syndrome extraction circuits
inline static Matrix<GF2, Dynamic, Dynamic>
propagator_bare_ancilla(Matrix<GF2, Dynamic, Dynamic> h,
                        std::vector<std::vector<uint32_t>> orderings = {}) {

  size_t c = h.cols();
  size_t r = h.rows();
  assert(orderings.empty() || orderings.size() == r);
  bool ordering = !orderings.empty();
  size_t new_cols = 0;
  size_t new_rows = c;

  for (size_t i = 0; i < r; i++) {
    new_cols += h.row(i).count();
  }

  Matrix<GF2, Dynamic, Dynamic> result(new_rows, new_cols);
  result.setZero();

  int col = 0;

  for (unsigned int i = 0; i < r; i++) {
    uint32_t l = 0;
    uint32_t w = h.row(i).count();
    if (ordering) {
      assert(orderings[i].size() == w);
    }
    for (unsigned int j = 0; j < c; j++) {
      if (h.coeff(i, j)) {

        if (ordering && !h.coeff(i, orderings[i][l])) {
          throw std::logic_error(
              "Ordering for stab.gen " + std::to_string(i) +
              " is invalid, at " + std::to_string(l) + " the value is " +
              std::to_string(orderings[i][l]) + " which is " +
              std::to_string(h.coeff(i, orderings[i][l])) + " in H.");
        }
        result.col(col++)[ordering ? orderings[i][l] : j] = 1;

        l++;
      }
    }
  }

  return result;
}

inline static Matrix<GF2, Dynamic, Dynamic>
aggregator_bare_ancilla(Matrix<GF2, Dynamic, Dynamic> h) {
  size_t r = h.rows();

  size_t w = 0;

  for (size_t i = 0; i < r; i++) {
    w += h.row(i).count();
  }

  Matrix<GF2, Dynamic, Dynamic> result(w, w);
  result.setZero();

  size_t offset = 0;
  for (size_t i = 0; i < r; i++) {
    size_t s = h.row(i).count();
    result.block(offset, offset, s, s) = lower_triangle(s);
    offset += s;
  }

  return result;
}

template <int N_STABGENS, int N_QUBITS, int N_LOCATIONS>
Matrix<GF2, N_STABGENS + 1, N_QUBITS + N_LOCATIONS>
effective_parity_bare_ancilla_circuit_level(
    Matrix<GF2, N_STABGENS, N_QUBITS> h,
    std::vector<std::vector<uint32_t>> orderings = {}) {

  Matrix<GF2, Dynamic, Dynamic> prop = propagator_bare_ancilla(h, orderings);
  Matrix<GF2, Dynamic, Dynamic> agg = aggregator_bare_ancilla(h);

  // TODO: before we release to OSS th1is should be fixed but then we'll need
  // to use dynamic bitset, which might be significantly more expensive
  // storage-wise
  if (agg.cols() != N_LOCATIONS) {
    throw std::logic_error(
        "The N_LOCATIONS template parameter (" + std::to_string(N_LOCATIONS) +
        ") does not match the calculated number of locations: " +
        std::to_string(agg.cols()));
  }

  Matrix<GF2, Dynamic, Dynamic> frames = prop * agg;
  Matrix<GF2, Dynamic, Dynamic> syns = h * frames;
  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(h);

  Matrix<GF2, Dynamic, Dynamic> recoveries =
      Transpose(Transpose(syns) * Transpose(pinv));
  Matrix<GF2, Dynamic, Dynamic> residuals = recoveries + frames;

  Matrix<GF2, 1, Dynamic> logical_op = Matrix<GF2, 1, N_QUBITS>::Ones();
  Matrix<GF2, Dynamic, Dynamic> logicals = logical_op * residuals;

  Matrix<GF2, N_STABGENS + 1, N_LOCATIONS> h_faults;
  h_faults.setZero();
  h_faults.topRows(N_STABGENS) = syns;
  h_faults.bottomRows(1) = logicals;

  Matrix<GF2, N_STABGENS + 1, N_QUBITS + N_LOCATIONS> h_eff;
  h_eff.setZero();
  h_eff.leftCols(N_QUBITS) =
      effective_parity_bare_ancilla_codecapacity<N_STABGENS, N_QUBITS>(h);
  h_eff.rightCols(N_LOCATIONS) = h_faults;

  return h_eff;
}

} // namespace codez

#endif // CODEZ_BARE_ANCILLA_H
