//
// Created by Balint Pato on 6/30/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#include "flags.h"
#include <gtest/gtest.h>

using namespace codez;
using namespace Eigen;

class FlagsTests : public testing::Test {};

TEST_F(FlagsTests, PropagatorSingleFlagSmallTest) {
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1
  ;
  // clang-format on

  auto actual = propagator_single_flag(h);

  ASSERT_EQ(actual.rows(), 5);
  ASSERT_EQ(actual.cols(), 8);

  Matrix<GF2, 5, 8> expected;
  // clang-format off
  expected <<  1, 0, 0, 0,   0, 0, 0, 0,
               0, 0, 0, 0,   1, 0, 0, 0,
               0, 0, 0, 1,   0, 0, 0, 1 ,
    
               0, 1, 1, 0,   0, 0, 0, 0,
               0, 0, 0, 0,   0, 1, 1, 0
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, PropagatorSingleFlagSmallWithOrderingTest) {
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1
  ;
  // clang-format on

  auto actual = propagator_single_flag(h, {{2, 0}, {2, 1}});

  ASSERT_EQ(actual.rows(), 5);
  ASSERT_EQ(actual.cols(), 8);

  Matrix<GF2, 5, 8> expected;
  // clang-format off
  expected <<  0, 0, 0, 1,   0, 0, 0, 0,
               0, 0, 0, 0,   0, 0, 0, 1,
               1, 0, 0, 0,   1, 0, 0, 0 ,
    
               0, 1, 1, 0,   0, 0, 0, 0,
               0, 0, 0, 0,   0, 1, 1, 0
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, AggregatorSingleFlagSmallTest) {
  Matrix<GF2, 2, 3> h;
  // clang-format off
  h <<  1, 0, 1,
        0, 1, 1
  ;
  // clang-format on

  auto actual = aggregator_single_flag(h);

  ASSERT_EQ(actual.rows(), 8);
  ASSERT_EQ(actual.cols(), 8);

  Matrix<GF2, 8, 8> expected;

  // clang-format off
  expected <<  1, 0, 0, 0,   0, 0, 0, 0,
               1, 1, 0, 0,   0, 0, 0, 0,
               1, 1, 1, 0,   0, 0, 0, 0,
               1, 1, 1, 1,   0, 0, 0, 0,

               0, 0, 0, 0,   1, 0, 0, 0,
               0, 0, 0, 0,   1, 1, 0, 0,
               0, 0, 0, 0,   1, 1, 1, 0,
               0, 0, 0, 0,   1, 1, 1, 1
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, PropagatorSingleFlagTest) {
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  0, 0, 0, 1, 1, 1, 1,
        0, 1, 0, 0, 0, 1, 1,
        1, 0, 1, 0, 0, 0, 1
  ;
  // clang-format on

  auto actual = propagator_single_flag(h);

  // n qubits + (n-k) flags
  ASSERT_EQ(actual.rows(), 10);
  // locations
  ASSERT_EQ(actual.cols(), 16);

  Matrix<GF2, 10, 16> expected;
  // clang-format off
  expected <<   
                0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  1, 0, 0, 0, 0,    
                0, 0, 0, 0, 0, 0,  1, 0, 0, 0, 0,  0, 0, 0, 0, 0,    
                0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  0, 0, 1, 0, 0,  
                1, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 1, 0, 0, 0,  0, 0, 0, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 1, 0, 0,  0, 0, 1, 0, 0,  0, 0, 0, 0, 0,
                0, 0, 0, 0, 0, 1,  0, 0, 0, 0, 1,  0, 0, 0, 0, 1,
            
                0, 1, 0, 0, 1, 0,  0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  
                0, 0, 0, 0, 0, 0,  0, 1, 0, 1, 0,  0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0,  0, 0, 0, 0, 0,  0, 1, 0, 1, 0
  ;
  // clang-format on

  ASSERT_EQ(actual, expected);
}

TEST_F(FlagsTests, LowerTriangleTest) {
  auto actual = lower_triangle(7);

  ASSERT_EQ(actual.rows(), 7);
  ASSERT_EQ(actual.cols(), 7);

  Matrix<GF2, 7, 7> agg;
  // clang-format off
  agg <<    1, 0, 0, 0, 0, 0, 0,
            1, 1, 0, 0, 0, 0, 0,
            1, 1, 1, 0, 0, 0, 0,
            1, 1, 1, 1, 0, 0, 0,
            1, 1, 1, 1, 1, 0, 0,
            1, 1, 1, 1, 1, 1, 0,
            1, 1, 1, 1, 1, 1, 1
  ;
  // clang-format on  

  ASSERT_EQ(actual, agg);
}

TEST_F(FlagsTests, EffectiveParityNonAlternating) {
    Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  1, 1, 1, 0, 0, 0, 1,
        0, 0, 1, 1, 1, 0, 1,
        1, 0, 0, 0, 1, 1, 1
  ;
  // clang-format on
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

  Matrix<GF2, 7, 28> actual =
      effective_parity_single_flag<3, 7, 18>(h, {}, false);
  ASSERT_EQ(h_eff, actual);
}

TEST_F(FlagsTests, EffectiveParityAlternating) {
  Matrix<GF2, 3, 7> h;
  // clang-format off
  h <<  1, 1, 1, 0, 0, 0, 1,
        0, 0, 1, 1, 1, 0, 1,
        1, 0, 0, 0, 1, 1, 1
  ;
  // clang-format on
  Matrix<GF2, 7, 28> h_eff;
  // clang-format off
  h_eff << 
  
 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1 ,
 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 , 
 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1 ,
 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0 ,
 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1 ,
 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0 ,
 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0 ;
  // clang-format on

  Matrix<GF2, 7, 28> actual =
      effective_parity_single_flag<3, 7, 18>(h, {}, true);
  ASSERT_EQ(h_eff, actual);
}