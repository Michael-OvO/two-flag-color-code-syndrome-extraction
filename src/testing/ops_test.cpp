//
// Created by Balint Pato on 5/13/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#include "ops.h"
#include <Eigen/Dense>
#include <gtest/gtest.h>

using namespace Eigen;
using namespace codez_testing;

class OpsTests : public testing::Test {};

TEST_F(OpsTests, SymplecticTest) {
  Matrix<GF2, Dynamic, 1> actual;
  Matrix<GF2, Dynamic, 1> expected;
  actual = Op("X", {0}).symplectic(3);
  expected = Matrix<GF2, 6, 1>{0, 0, 0, 1, 0, 0};
  ASSERT_EQ(actual, expected);
  actual = Op("Z", {3}).symplectic(4);
  expected = Matrix<GF2, 8, 1>{0, 0, 0, 1, 0, 0, 0, 0};
  ASSERT_EQ(actual, expected);
  actual = Op("Y", {2}).symplectic(4);
  expected = Matrix<GF2, 8, 1>{0, 0, 1, 0, 0, 0, 1, 0};
  ASSERT_EQ(actual, expected);
}
