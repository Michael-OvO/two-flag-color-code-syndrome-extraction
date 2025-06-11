//
// Created by Balint Pato on 5/11/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_GF2_H
#define STEANE_GF2_H

#include <Eigen/Dense>

namespace codez {

// A GF(2) scalar datatype implementation for Eigen. It is based on
// https://stackoverflow.com/questions/68098630/using-eigen-to-solve-linear-equations-modulo-2
struct GF2 {
public:
  bool value;
  explicit GF2() : value(0){};
  GF2(int v) : value(v % 2){};
  explicit GF2(bool v) : value(v){};

  GF2 operator-() const { return *this; };

  friend std::ostream &operator<<(std::ostream &out, const GF2 &val) {
    out << val.value << " ";
    return out;
  }

  GF2 &operator+=(const GF2 &rhs) {
    this->value ^= rhs.value;
    return *this;
  }

  GF2 &operator-=(const GF2 &rhs) { return *this += rhs; }

  GF2 &operator*=(const GF2 &rhs) {
    this->value &= rhs.value;
    return *this;
  }

  GF2 &operator/=(const GF2 &rhs) {
    if (rhs.value == 0) {
      throw std::invalid_argument("Division by zero");
    }
    return *this;
  }

  GF2 operator/(int rhs) {
    if (rhs == 0) {
      throw std::invalid_argument("Division by zero");
    }
    return GF2(this->value);
  }

  operator bool() const { return value; }
};
} // namespace codez

namespace Eigen {
template <> struct NumTraits<codez::GF2> : NumTraits<bool> {
  // https://eigen.tuxfamily.org/dox/structEigen_1_1NumTraits.html
  enum {
    IsComplex = 0,
    IsInteger = 0,
    IsSigned = 0,
    RequireInitialization = 0,
    ReadCost = 1,
    AddCost = 1,
    MulCost = 1
  };
};
} // namespace Eigen

#endif