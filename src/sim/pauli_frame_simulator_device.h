//
// Created by Balint Pato on 1/2/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_PAULI_FRAME_SIMULATOR_DEVICE_H
#define STEANE_PAULI_FRAME_SIMULATOR_DEVICE_H

#include "device.h"
#include <bitset>
#include <ostream>

namespace codez {

struct Depol1Pauli {
  uint32_t q;
  std::bitset<2> pauli;

  friend std::ostream &operator<<(std::ostream &os, const Depol1Pauli &rhs) {
    os << "q: " << rhs.q << " pauli: " << rhs.pauli;
    return os;
  }
};

struct Depol2Pauli {
  uint32_t q1;
  uint32_t q2;
  std::bitset<4> pauli;

  friend std::ostream &operator<<(std::ostream &os, const Depol2Pauli &rhs) {
    os << "q1: " << rhs.q1 << " q2: " << rhs.q2 << " pauli: " << rhs.pauli;
    return os;
  }
};

class PauliFrameSimulatorDevice : public QuantumDevice {
public:
  explicit PauliFrameSimulatorDevice(stim::FrameSimulator *sim)
      : sim(sim), measurement_record(new std::vector<bool>{}) {
    measurement_record->reserve(200);
  };
  ~PauliFrameSimulatorDevice() { delete measurement_record; };
  void clear() override;
  void x(std::vector<uint32_t> q) override;
  void y(std::vector<uint32_t> q) override;
  void z(std::vector<uint32_t> q) override;
  void h(std::vector<uint32_t> q) override;
  void cx(std::vector<uint32_t> q) override;
  void cz(std::vector<uint32_t> q) override;
  void mr(std::vector<uint32_t> q) override;
  void mz(std::vector<uint32_t> q) override;
  void reset(std::vector<uint32_t> q) override;
  virtual void depol1(double p, std::vector<uint32_t> q) override;
  virtual void depol2(double p, std::vector<uint32_t> q) override;
  void x_error(double p, std::vector<uint32_t> q) override;
  std::vector<bool> *get_measurement_record() override;
  virtual void run(const Circuit &circuit) override;
  std::vector<bool> frame(uint32_t qbegin, uint32_t qend);

protected:
  stim::FrameSimulator *sim;
  std::vector<bool> *measurement_record;
};

class FaultCountingPauliFrameSimulatorDevice
    : public PauliFrameSimulatorDevice {

public:
  FaultCountingPauliFrameSimulatorDevice(stim::FrameSimulator *sim,
                                         int max_faults = -1)
      : PauliFrameSimulatorDevice(sim), depol1_decisions(), depol2_decisions(),
        max_faults(max_faults), num_bit_flips(0) {}
  virtual void run(const Circuit &circuit) override;
  virtual void depol1(double p, std::vector<uint32_t> q) override;
  virtual void depol2(double p, std::vector<uint32_t> q) override;
  virtual void x_error(double p, std::vector<uint32_t> q) override;
  void clear() override;
  void clear_counts();
  std::vector<Depol1Pauli> depol1_decisions;
  std::vector<Depol2Pauli> depol2_decisions;
  int max_faults;
  size_t num_bit_flips;
  int num_faults();
};

} // namespace codez

// namespace steane
#endif // STEANE_PAULI_FRAME_SIMULATOR_DEVICE_H
