//
// Created by Balint Pato on 5/13/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_OPS_H
#define STEANE_OPS_H

#include "../lib/gf2.h"
#include <Eigen/Dense>
#include <string>
#include <vector>

using namespace Eigen;
using namespace codez;

namespace codez_testing {
// A simple datastructure to capture operations in tests
struct Op {
  const std::string name;
  const std::vector<uint32_t> q;

  Op(std::string name, std::vector<uint32_t> q)
      : name(std::move(name)), q(std::move(q)) {}

  bool operator==(const Op &rhs) const {
    return name == rhs.name && q == rhs.q;
  }

  bool operator!=(const Op &rhs) const { return !(rhs == *this); }

  friend std::ostream &operator<<(std::ostream &os, const Op &op) {
    os << op.name << " ";
    if (op.q.empty()) {
      os << "}";
      return os;
    }
    os << op.q[0];
    for (long unsigned int i = 1; i < op.q.size(); i++) {
      os << " " << op.q[i];
    }
    return os;
  }

  Matrix<GF2, Dynamic, 1> symplectic(int num_qubits) {
    Matrix<GF2, Dynamic, 1> result =
        Matrix<GF2, Dynamic, 1>::Zero(num_qubits * 2);
    if (name != "X" and name != "Y" and name != "Z") {
      throw std::logic_error("Symplectic representation not supported for " +
                             name);
    };

    for (auto qubit : q) {
      if (name == "X") {
        result[qubit + num_qubits] = 1;
      } else if (name == "Z") {
        result[qubit] = 1;
      } else if (name == "Y") {
        result[qubit] = 1;
        result[qubit + num_qubits] = 1;
      }
    }

    return result;
  }
};
} // namespace codez_testing
#endif // STEANE_OPS_H
