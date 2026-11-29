///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 24/11/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "../testing/mock_quantum_device.h"
#include "./schema.h"
#include <gtest/gtest.h>
#include <vector>
using namespace codez;
using namespace std;
using namespace codez_testing;

class SchemaTests : public testing::Test {};

TEST_F(SchemaTests, SteaneL1DepolFromFileTest) {
  QuantumDevice *mock = new MockDevice();

  SyndromeMeasurerWithSchema *schema =
      new SyndromeMeasurerWithSchema("../test_data/steane_l1_test.json", mock);

  vector<vector<uint32_t>> expected_parity = {
      {{0, 1, 2, 6}, {2, 3, 4, 6}, {4, 5, 0, 6}}};

  ASSERT_EQ(schema->sparse_parity_with_ordering(), expected_parity);

  Matrix<GF2, 3, 7> expected_h;
  // clang-format off
  expected_h << 
      1, 1, 1, 0, 0, 0, 1,
      0, 0, 1, 1, 1, 0, 1,
      1, 0, 0, 0, 1, 1, 1
  ;
  // clang-format on

  ASSERT_EQ(schema->dense_parity_check_matrix(), expected_h);

  vector<int> expected_indices{0};
  ASSERT_EQ(schema->indices("red"), expected_indices);
  expected_indices = {1};
  ASSERT_EQ(schema->indices("green"), expected_indices);
  expected_indices = {2};
  ASSERT_EQ(schema->indices("blue"), expected_indices);

  ((MockDevice *)mock)->measurements = {1, 1, 1, 1, 1, 1, 0, 1};
  vector<bool> expected_syn{1, 1, 1, 1, 0, 1};
  auto syn = schema->measure("ideal_measure_x");
  ASSERT_EQ(syn, expected_syn);
  vector<Op> no_calls = {};
  ASSERT_EQ(((MockDevice *)mock)->calls, no_calls);

  Circuit expected_circuit = Circuit(R"CIRCUIT(
R 10 7
H 7
CX 7 0 7 10 7 1 7 2 7 10 7 6
H 7
M 7 10
R 11 8
H 8
CX 8 2 8 11 8 3 8 4 8 11 8 6
H 8
M 8 11
R 12 9
H 9
CX 9 4 9 12 9 5 9 0 9 12 9 6
H 9
M 9 12)CIRCUIT");
  ASSERT_EQ(((MockDevice *)mock)->last_circuit->str(), expected_circuit.str())
      << "Ran circuit: \n"
      << ((MockDevice *)mock)->last_circuit->str();

  syn = schema->measure("ideal_measure_z");
  ((MockDevice *)mock)->measurements = {1, 1, 1, 1, 1, 0, 1, 1};
  expected_syn = {1, 1, 1, 0, 1, 1};
  ASSERT_EQ(((MockDevice *)mock)->calls, no_calls);

  expected_circuit = Circuit(R"CIRCUIT(
R 10
H 10
R 7
CX 0 7 10 7 1 7 2 7 10 7 6 7
M 7
H 10
M 10
R 11
H 11
R 8
CX 2 8 11 8 3 8 4 8 11 8 6 8
M 8
H 11
M 11
R 12
H 12
R 9
CX 4 9 12 9 5 9 0 9 12 9 6 9
M 9
H 12
M 12)CIRCUIT");
  ASSERT_EQ(((MockDevice *)mock)->last_circuit->str(), expected_circuit.str())
      << "Ran circuit: \n"
      << ((MockDevice *)mock)->last_circuit->str();

  syn = schema->measure("noisy_measure_x");
  ((MockDevice *)mock)->measurements = {0, 0, 0, 1, 1, 1, 1};
  expected_syn = {0, 0, 1, 1, 1, 1};
  ASSERT_EQ(((MockDevice *)mock)->calls, no_calls);

  expected_circuit = Circuit(R"CIRCUIT(
    R 10
X_ERROR(0.1) 10
R 7
X_ERROR(0.1) 7
H 7
DEPOLARIZE1(0.1) 7
CX 7 0
DEPOLARIZE2(0.1) 7 0
CX 7 10
DEPOLARIZE2(0.1) 7 10
CX 7 1
DEPOLARIZE2(0.1) 7 1
CX 7 2
DEPOLARIZE2(0.1) 7 2
CX 7 10
DEPOLARIZE2(0.1) 7 10
CX 7 6
DEPOLARIZE2(0.1) 7 6
H 7
DEPOLARIZE1(0.1) 7
X_ERROR(0.1) 7
M 7
X_ERROR(0.1) 10
M 10
R 11
X_ERROR(0.1) 11
R 8
X_ERROR(0.1) 8
H 8
DEPOLARIZE1(0.1) 8
CX 8 2
DEPOLARIZE2(0.1) 8 2
CX 8 11
DEPOLARIZE2(0.1) 8 11
CX 8 3
DEPOLARIZE2(0.1) 8 3
CX 8 4
DEPOLARIZE2(0.1) 8 4
CX 8 11
DEPOLARIZE2(0.1) 8 11
CX 8 6
DEPOLARIZE2(0.1) 8 6
H 8
DEPOLARIZE1(0.1) 8
X_ERROR(0.1) 8
M 8
X_ERROR(0.1) 11
M 11
R 12
X_ERROR(0.1) 12
R 9
X_ERROR(0.1) 9
H 9
DEPOLARIZE1(0.1) 9
CX 9 4
DEPOLARIZE2(0.1) 9 4
CX 9 12
DEPOLARIZE2(0.1) 9 12
CX 9 5
DEPOLARIZE2(0.1) 9 5
CX 9 0
DEPOLARIZE2(0.1) 9 0
CX 9 12
DEPOLARIZE2(0.1) 9 12
CX 9 6
DEPOLARIZE2(0.1) 9 6
H 9
DEPOLARIZE1(0.1) 9
X_ERROR(0.1) 9
M 9
X_ERROR(0.1) 12
M 12
)CIRCUIT");
  ASSERT_EQ(((MockDevice *)mock)->last_circuit->str(), expected_circuit.str())
      << "Ran circuit: \n"
      << ((MockDevice *)mock)->last_circuit->str();

  syn = schema->measure("noisy_measure_z");
  ((MockDevice *)mock)->measurements = {0, 0, 0, 1, 1, 0, 0};
  expected_syn = {0, 0, 1, 1, 0, 0};
  ASSERT_EQ(((MockDevice *)mock)->calls, no_calls);

  expected_circuit = Circuit(R"CIRCUIT(
R 10
X_ERROR(0.1) 10
H 10
DEPOLARIZE1(0.1) 10
R 7
X_ERROR(0.1) 7
CX 0 7
DEPOLARIZE2(0.1) 0 7
CX 10 7
DEPOLARIZE2(0.1) 10 7
CX 1 7
DEPOLARIZE2(0.1) 1 7
CX 2 7
DEPOLARIZE2(0.1) 2 7
CX 10 7
DEPOLARIZE2(0.1) 10 7
CX 6 7
DEPOLARIZE2(0.1) 6 7
X_ERROR(0.1) 7
M 7
H 10
DEPOLARIZE1(0.1) 10
X_ERROR(0.1) 10
M 10
R 11
X_ERROR(0.1) 11
H 11
DEPOLARIZE1(0.1) 11
R 8
X_ERROR(0.1) 8
CX 2 8
DEPOLARIZE2(0.1) 2 8
CX 11 8
DEPOLARIZE2(0.1) 11 8
CX 3 8
DEPOLARIZE2(0.1) 3 8
CX 4 8
DEPOLARIZE2(0.1) 4 8
CX 11 8
DEPOLARIZE2(0.1) 11 8
CX 6 8
DEPOLARIZE2(0.1) 6 8
X_ERROR(0.1) 8
M 8
H 11
DEPOLARIZE1(0.1) 11
X_ERROR(0.1) 11
M 11
R 12
X_ERROR(0.1) 12
H 12
DEPOLARIZE1(0.1) 12
R 9
X_ERROR(0.1) 9
CX 4 9
DEPOLARIZE2(0.1) 4 9
CX 12 9
DEPOLARIZE2(0.1) 12 9
CX 5 9
DEPOLARIZE2(0.1) 5 9
CX 0 9
DEPOLARIZE2(0.1) 0 9
CX 12 9
DEPOLARIZE2(0.1) 12 9
CX 6 9
DEPOLARIZE2(0.1) 6 9
X_ERROR(0.1) 9
M 9
H 12
DEPOLARIZE1(0.1) 12
X_ERROR(0.1) 12
M 12
)CIRCUIT");
  ASSERT_EQ(((MockDevice *)mock)->last_circuit->str(), expected_circuit.str())
      << "Ran circuit: \n"
      << ((MockDevice *)mock)->last_circuit->str();
}
