//
// Created by Balint Pato on 12/14/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#ifndef STEANE_DEVICE_H
#define STEANE_DEVICE_H

#include "../lib/errors.h"
#include "fmt/core.h"
#include "stim.h"

using namespace stim;

namespace codez {

/// An abstract class describing the quantum state and the error model
class QuantumDevice {
  void setTargets(std::vector<uint32_t> q);
  void setArgs(const std::vector<double> &arguments);

protected:
  std::vector<double> args;
  std::vector<stim::GateTarget> targets;

public:
  virtual ~QuantumDevice() {}
  virtual void clear() { NOT_IMPLEMENTED(); }
  virtual void x(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void y(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void z(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void h(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void cx(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void cz(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void cy(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void mr(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void mz(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void reset(std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void depol1(double p, std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void depol2(double p, std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void x_error(double p, std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual void z_error(double p, std::vector<uint32_t> q) { NOT_IMPLEMENTED(); }
  virtual std::vector<bool> *get_measurement_record() { NOT_IMPLEMENTED(); }
  virtual void run(const stim::Circuit &circuit) { NOT_IMPLEMENTED(); }

  OperationData toOpData(std::vector<uint32_t> q);
  OperationData toOpDataWithArgs(const std::vector<double> &arguments,
                                 std::vector<uint32_t> q);
};

class DummyQuantumDevice : public QuantumDevice {
private:
  std::vector<bool> *record;

public:
  DummyQuantumDevice(int measurement_record_size)
      : record(new std::vector<bool>()) {
    record->reserve(measurement_record_size);
    for (int i = 0; i < measurement_record_size; i++) {
      record->emplace_back(false);
    }
  }
  virtual ~DummyQuantumDevice() {}
  void clear() {}
  void x(std::vector<uint32_t> q) override {}
  void y(std::vector<uint32_t> q) override {}
  void z(std::vector<uint32_t> q) override {}
  void h(std::vector<uint32_t> q) override {}
  void cx(std::vector<uint32_t> q) override {}
  void cz(std::vector<uint32_t> q) override {}
  void cy(std::vector<uint32_t> q) override {}
  void mr(std::vector<uint32_t> q) override {}
  void mz(std::vector<uint32_t> q) override {}
  void reset(std::vector<uint32_t> q) override {}
  void depol1(double p, std::vector<uint32_t> q) override {}
  void depol2(double p, std::vector<uint32_t> q) override {}
  void x_error(double p, std::vector<uint32_t> q) override {}
  void z_error(double p, std::vector<uint32_t> q) override {}
  std::vector<bool> *get_measurement_record() override { return record; }
  void run(const stim::Circuit &circuit) override {}
};

} // namespace codez
#endif // STEANE_DEVICE_H
