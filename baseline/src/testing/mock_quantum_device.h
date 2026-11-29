#ifndef STEANE_TEST_H
#define STEANE_TEST_H

#include "../sim/device.h"
#include "ops.h"
#include "stim.h"

using namespace stim;
using namespace codez;

namespace codez_testing {

// A mock implementation of QuantumDevice for testing purposes
class MockDevice : public QuantumDevice {
public:
  std::vector<Op> calls;
  const Circuit *last_circuit;
  std::vector<bool> measurements;

  MockDevice() : calls(), last_circuit(nullptr) {}

  void x(std::vector<uint32_t> q) override { calls.emplace_back("X", q); }

  void y(std::vector<uint32_t> q) override { calls.emplace_back("Y", q); }

  void z(std::vector<uint32_t> q) override { calls.emplace_back("Z", q); }

  void h(std::vector<uint32_t> q) override { calls.emplace_back("H", q); }

  void cx(std::vector<uint32_t> q) override { calls.emplace_back("CX", q); }

  void cz(std::vector<uint32_t> q) override { calls.emplace_back("CZ", q); }

  void mr(std::vector<uint32_t> q) override { calls.emplace_back("MR", q); }

  void depol1(double p, std::vector<uint32_t> q) override {
    calls.emplace_back("DEPOLARIZE1(" + std::to_string(p) + ")", q);
  }

  void depol2(double p, std::vector<uint32_t> q) override {
    calls.emplace_back("DEPOLARIZE2(" + std::to_string(p) + ")", q);
  }

  void reset(std::vector<uint32_t> q) override {
    //            std::vector<uint32_t> qs{};
    //            qs.reserve(q.size());
    //            std::copy(q.begin(), q.end(), std::back_inserter(qs));
    calls.emplace_back("R", q);
  }

  std::vector<bool> *get_measurement_record() override { return &measurements; }

  void run(const Circuit &circuit) override {
    last_circuit = new stim::Circuit(circuit);
  }
};
} // namespace codez_testing

#endif // STEANE_TEST_H