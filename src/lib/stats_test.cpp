///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 15/05/2023.
// Copyright (c) 2023 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include <gtest/gtest.h>

#include "./stats.h"
using namespace codez;

class StatsTests : public testing::Test {};

TEST_F(StatsTests, AllFunctions) {
  auto s = Stats();
  ASSERT_THROW(s.max(), logic_error);
  ASSERT_THROW(s.min(), logic_error);
  ASSERT_THROW(s.mean(), logic_error);
  ASSERT_THROW(s.perc(0.5), logic_error);

  s.add(5);
  ASSERT_EQ(s.max(), 5);
  ASSERT_EQ(s.min(), 5);
  ASSERT_EQ(s.mean(), 5);
  ASSERT_EQ(s.perc(0.5), 5);
  ASSERT_EQ(s.perc(0.9), 5);
  s.add(3);
  ASSERT_EQ(s.max(), 5);
  ASSERT_EQ(s.min(), 3);
  ASSERT_EQ(s.mean(), 4);
  ASSERT_FLOAT_EQ(s.perc(0.5), 4.00);
  ASSERT_FLOAT_EQ(s.perc(0.9), 4.80);
  s.add(3);
  ASSERT_EQ(s.max(), 5);
  ASSERT_EQ(s.min(), 3);
  ASSERT_FLOAT_EQ(s.mean(), 3.6666667);
  ASSERT_FLOAT_EQ(s.perc(0.5), 3.00);
  ASSERT_FLOAT_EQ(s.perc(0.9), 4.60);

  map<long double, long double> expected_dist = {
      {5, 1},
      {3, 2},
  };
  ASSERT_EQ(s.dist(), expected_dist);
  expected_dist[6] = 1;
  ASSERT_EQ(s.max(), 5);
}

TEST_F(StatsTests, Percentile) {
  // see https://en.wikipedia.org/wiki/Percentile example
  auto s = Stats();
  s.add(7);
  s.add(5);
  s.add(5);
  s.add(4);
  s.add(4);
  s.add(3);
  s.add(3);
  s.add(3);
  s.add(2);
  s.add(1);
  ASSERT_FLOAT_EQ(s.perc(0.1), 1.90);
  ASSERT_FLOAT_EQ(s.perc(0.25), 3.00);
  ASSERT_FLOAT_EQ(s.perc(0.5), 3.50);
  ASSERT_FLOAT_EQ(s.perc(0.75), 4.75);
  ASSERT_FLOAT_EQ(s.perc(0.9), 5.20);
}
