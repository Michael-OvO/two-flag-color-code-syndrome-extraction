//
// Created by Balbool Pato on 5/11/22.
// Copyright (c) 2022 Balbool Pato. All rights reserved.
//

#include "linalg.h"
#include <Eigen/Dense>
#include <gtest/gtest.h>
#include <vector>

using namespace codez;

class LinalgTests : public testing::Test {};

TEST_F(LinalgTests, HammingPseudoInverse) {
  Matrix<GF2, 3, 7> m;
  // clang-format off
  m <<  0, 0, 0, 1, 1, 1, 1,
        0, 1, 1, 0, 0, 1, 1,
        1, 0, 1, 0, 1, 0, 1
  ;
  // clang-format on

  Matrix<GF2, 3, 3> identity;
  identity.setIdentity();

  auto actual = pseudoinverse(m);

  ASSERT_EQ(m * actual, identity);
}

TEST_F(LinalgTests, SummingPseudoInverse) {
  // for this you have to truly sum the cols
  Matrix<GF2, 3, 7> m;
  // clang-format off
  m <<  0, 1, 0, 1, 1, 1, 1,
        0, 1, 1, 0, 0, 1, 1,
        1, 0, 1, 0, 1, 0, 1
  ;
  // clang-format on

  Matrix<GF2, 3, 3> identity;
  identity.setIdentity();

  auto actual = pseudoinverse(m);

  ASSERT_EQ(m * actual, identity);
}

TEST_F(LinalgTests, GF2ConversionTest) {

  Matrix<GF2, 1, 4> m(1, 2, 3, 4);
  Matrix<GF2, 1, 4> m2;
  for (int i = 0; i < 4; i++) {
    m2[i] = m[i];
  }

  Matrix<GF2, 1, 4> expected(1, 0, 1, 0);
  ASSERT_EQ(m2, expected);
}

TEST_F(LinalgTests, Hamming_SparkTest) {
  Matrix<GF2, 3, 7> m;
  // clang-format off
  m <<  0, 0, 0, 1, 1, 1, 1,
        0, 1, 1, 0, 0, 1, 1,
        1, 0, 1, 0, 1, 0, 1
  ;
  // clang-format on

  ASSERT_EQ(spark(m), 3);
}

TEST_F(LinalgTests, IndependentCols_SparkTest) {
  Matrix<GF2, 3, 3> m;
  // clang-format off
  m <<  1, 0, 0, 
        0, 1, 0, 
        0, 0, 1
  ;
  // clang-format on

  ASSERT_EQ(spark(m), 0);
}

TEST_F(LinalgTests, RepeatedCol_SparkTest) {
  Matrix<GF2, 3, 3> m;
  // clang-format off
  m <<  0, 0, 0, 
        0, 1, 1, 
        1, 1, 1
  ;
  // clang-format on

  ASSERT_EQ(spark(m), 2);
}

TEST_F(LinalgTests, ZeroCol_SparkTest) {
  // this also tests the edge case that the zero vector on the right side, but
  // there is also a repeated col
  Matrix<GF2, 3, 3> m;
  // clang-format off
  m <<   0, 0, 0, 
         1, 1, 0, 
         1, 1, 0
  ;
  // clang-format on

  ASSERT_EQ(spark(m), 1);
}

TEST_F(LinalgTests, Hamming_SparkLogicalTest) {
  Matrix<GF2, 4, 7> m;
  // clang-format off
  m <<  0, 0, 0, 1, 1, 1, 1,
        0, 1, 1, 0, 0, 1, 1,
        1, 0, 1, 0, 1, 0, 1,
        0, 0, 0, 0, 0, 0, 0
  ;
  // clang-format on

  ASSERT_EQ(spark_logical(m), 0) << find_in_nullspace_logical(m)[0];
}
TEST_F(LinalgTests, IdentityTest) {
  Matrix<GF2, 3, 3> m = Matrix<GF2, 3, 3>::Identity();
  ASSERT_EQ(spark_logical(m), 1);
  auto col = find_in_nullspace_logical(m)[0];
  ASSERT_EQ(col.count(), 1);
  ASSERT_EQ(col[2], 1);
}

TEST_F(LinalgTests, LexicographicalEdgeCaseTest) {
  Matrix<GF2, 5, 7> h_eff;
  // clang-format off
 
  h_eff  <<  0, 0, 1, 1,  0,  0, 0, 
            1, 1, 1, 1,  0,  1, 1,
            0, 1, 1, 0,  1,  0, 1,
            0, 1, 1, 0,  0,  0, 0,
 
            0, 0, 0, 1,  0,  0, 1;
  // clang-format on
  ASSERT_EQ(spark_logical(h_eff), 3)
      << pretty_str(find_in_nullspace_logical(h_eff)[0]);
}

TEST_F(LinalgTests, HammingFullHeffTest) {
  Matrix<GF2, 7, 28> h_eff;
  // clang-format off
  h_eff << 
  
 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1 ,
 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1 ,
 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1 ,
 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 ,
 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0 ,
 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0 ,
 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0 ;
  // clang-format on
  ASSERT_EQ(spark_logical(h_eff), 3)
      << pretty_str(find_in_nullspace_logical(h_eff)[0]);
}

TEST_F(LinalgTests, Hamming_GetLogicalBasedOnPseudoInverseTest) {
  // the standard parity check matrix
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  0, 0, 0, 1, 1, 1, 1,
        0, 1, 1, 0, 0, 1, 1,
        1, 0, 1, 0, 1, 0, 1
  ;
  // clang-format on

  // get the pure errors for each bit
  Matrix<GF2, 7, 3> pure_errors = pseudoinverse(h);

  // get the pure error recovery for each column
  Matrix<GF2, 7, 7> recoveries = Transpose(h) * Transpose(pure_errors);

  // std::cout << pretty_str(recoveries) << "\n";

  // the identity matrix is the original error for each column (partial
  // syndrome)
  Matrix<GF2, 7, 7> residual = recoveries + Matrix<GF2, 7, 7>::Identity();

  // we'll get the logical class by checking the parity of each residual
  Matrix<GF2, 7, 1> logical_op = Matrix<GF2, 7, 1>::Ones();

  Matrix<GF2, 7, 1> logicals = residual * logical_op;

  Matrix<GF2, 4, 7> h_eff;

  h_eff.topRows(3) = h;
  h_eff.bottomRows(1) = Transpose(logicals);

  // std::cout << pretty_str(h_eff);

  ASSERT_EQ(spark_logical(h_eff), 3) << find_in_nullspace_logical(h_eff)[0];
}
