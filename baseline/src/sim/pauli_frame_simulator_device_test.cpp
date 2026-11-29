//
// Created by Balint Pato on 12/16/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#include "../lib/format.h"
#include "device.h"
#include "pauli_frame_simulator_device.h"
#include <gtest/gtest.h>
#include <stim.h>
#include <vector>

using namespace codez;
using namespace std;

std::mt19937_64 rng = stim::externally_seeded_rng();

class PauliFrameSimulatorDeviceTests : public testing::Test {
protected:
  stim::FrameSimulator t_{15, 1, 1, rng};
};

TEST_F(PauliFrameSimulatorDeviceTests, DepolDecisionsTest) {
  FaultCountingPauliFrameSimulatorDevice dev(&t_);
  for (int i = 0; i < 10; i++) {
    dev.clear();
    dev.depol1(1, {1});
    auto f = dev.frame(1, 2);
    stringstream ss;
    ss << pretty_blocks(f.begin(), f.end(), 1) << "\n";
    ss << dev.depol1_decisions.back().pauli << "\n";

    ASSERT_EQ(dev.depol1_decisions.back().q, 1) << ss.str();
    ASSERT_EQ(dev.depol1_decisions.back().pauli.test(1), f[1]) << ss.str();
    ASSERT_EQ(dev.depol1_decisions.back().pauli.test(0), f[0]) << ss.str();
  }
}

TEST_F(PauliFrameSimulatorDeviceTests, Depol1DecisionsFromCircuitTest) {
  FaultCountingPauliFrameSimulatorDevice dev(&t_);
  for (int i = 0; i < 10; i++) {
    dev.clear();
    dev.run(R"CIRCUIT(
      DEPOLARIZE1(1) 1
    )CIRCUIT");
    auto f = dev.frame(1, 2);
    stringstream ss;

    ss << pretty_blocks(f.begin(), f.end(), 1) << "\n";
    ss << dev.depol1_decisions.back().pauli << "\n";

    ASSERT_EQ(dev.depol1_decisions.back().q, 1) << ss.str();
    ASSERT_EQ(dev.depol1_decisions.back().pauli.test(1), f[1]) << ss.str();
    ASSERT_EQ(dev.depol1_decisions.back().pauli.test(0), f[0]) << ss.str();
  }
}

TEST_F(PauliFrameSimulatorDeviceTests, BitflipCountingTest) {
  FaultCountingPauliFrameSimulatorDevice dev(&t_);
  ASSERT_EQ(dev.num_bit_flips, 0);

  dev.clear();
  dev.run(R"CIRCUIT(
      X_ERROR(1) 1
      X_ERROR(0) 2
    )CIRCUIT");
  auto f = dev.frame(1, 3);

  ASSERT_EQ(dev.num_bit_flips, 1);
  // X-frame should have an X error on qubit 1
  ASSERT_EQ(1, f[0]);
  ASSERT_EQ(0, f[1]);

  // Z-frame should be all zeros
  ASSERT_EQ(0, f[2]);
  ASSERT_EQ(0, f[3]);

  dev.x_error(1, {1, 2});
  f = dev.frame(1, 3);

  ASSERT_EQ(dev.num_bit_flips, 3);
  // X-frame should have an X error only on the second qubit
  ASSERT_EQ(0, f[0]);
  ASSERT_EQ(1, f[1]);

  // Z-frame should be all zeros
  ASSERT_EQ(0, f[2]);
  ASSERT_EQ(0, f[3]);

  dev.clear();
  // clear should clear num bit flips
  ASSERT_EQ(dev.num_bit_flips, 0);
}

TEST_F(PauliFrameSimulatorDeviceTests, Depol2DecisionsFromCircuitTest) {
  FaultCountingPauliFrameSimulatorDevice dev(&t_);
  for (int i = 0; i < 10; i++) {
    dev.clear();
    auto f = dev.frame(1, 3);
    stringstream debug;
    debug << pretty_blocks(f.begin(), f.end(), 1) << "\n";
    dev.run(R"CIRCUIT(
      DEPOLARIZE2(1) 1 2
    )CIRCUIT");
    f = dev.frame(1, 3);
    debug << pretty_blocks(f.begin(), f.end(), 1) << "\n";
    debug << dev.depol2_decisions.back().pauli << "\n";

    ASSERT_EQ(dev.depol2_decisions.back().q1, 1) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().q2, 2) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(3), f[3]) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(2), f[1]) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(1), f[2]) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(0), f[0]) << debug.str();
  }
}

TEST_F(PauliFrameSimulatorDeviceTests, Depol2MultipleDecisionsFromCircuitTest) {
  FaultCountingPauliFrameSimulatorDevice dev(&t_);
  for (int i = 0; i < 10; i++) {
    dev.clear();
    stringstream debug;
    debug << "Testcase debug info: \n";
    auto f = dev.frame(1, 5);

    debug << pretty_blocks(f.begin(), f.end(), 1) << "\n";
    dev.run(R"CIRCUIT(
      DEPOLARIZE2(1) 1 2 3 4
    )CIRCUIT");
    f = dev.frame(1, 5);
    debug << pretty_blocks(f.begin(), f.end(), 1) << "\n";
    ASSERT_EQ(dev.depol2_decisions.size(), 2);
    debug << "first: " << dev.depol2_decisions[0].pauli << "\n";
    debug << "second: " << dev.depol2_decisions[1].pauli << "\n";

    ASSERT_EQ(dev.depol2_decisions.back().q1, 3) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().q2, 4) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(3), f[7]) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(2), f[3]) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(1), f[6]) << debug.str();
    ASSERT_EQ(dev.depol2_decisions.back().pauli.test(0), f[2]) << debug.str();
  }
}

TEST_F(PauliFrameSimulatorDeviceTests, CappedDepolDecisionsTest) {
  FaultCountingPauliFrameSimulatorDevice dev(&t_, 3);

  dev.clear();
  dev.depol1(1, {1});
  dev.depol1(1, {1});
  dev.depol2(1, {1, 2});
  dev.depol2(1, {3, 4});

  ASSERT_EQ(dev.depol1_decisions.size(), 2);

  ASSERT_EQ(dev.depol2_decisions.size(), 1);
}

TEST_F(PauliFrameSimulatorDeviceTests, FrameTest) {
  PauliFrameSimulatorDevice dev(&t_);

  dev.clear();
  vector<bool> expected{0, 0, 0, 0, 0, 0};
  ASSERT_EQ(dev.frame(0, 3), expected);

  dev.x({0});
  expected = {1, 0, 0, 0, 0, 0};
  ASSERT_EQ(dev.frame(0, 3), expected);

  dev.z({1});

  expected = {1, 0, 0, 0, 1, 0};
  ASSERT_EQ(dev.frame(0, 3), expected);
}
