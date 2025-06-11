//
// Created by Balint Pato on 1/2/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#include "pauli_frame_simulator_device.h"
#include "stim.h"
#include <iostream>
using namespace std;

void codez::PauliFrameSimulatorDevice::x(std::vector<uint32_t> q) {
  sim->X_ERROR(toOpDataWithArgs({1.0}, q));
}
void codez::PauliFrameSimulatorDevice::y(std::vector<uint32_t> q) {
  sim->Y_ERROR(toOpDataWithArgs({1.0}, q));
}
void codez::PauliFrameSimulatorDevice::z(std::vector<uint32_t> q) {
  sim->Z_ERROR(toOpDataWithArgs({1.0}, q));
}
void codez::PauliFrameSimulatorDevice::h(std::vector<uint32_t> q) {
  sim->H_XZ(toOpData(q));
}
void codez::PauliFrameSimulatorDevice::cx(std::vector<uint32_t> q) {
  sim->ZCX(toOpData(q));
}
void codez::PauliFrameSimulatorDevice::cz(std::vector<uint32_t> q) {
  sim->ZCZ(toOpData(q));
}
void codez::PauliFrameSimulatorDevice::mr(std::vector<uint32_t> q) {
  // For some reason stim's measure_z results in extreme amount of memory usage
  // on the pinned version, instead we reimplement in a de-simd-fied (only first
  // instance is used) way the measurement + randomization
  for (size_t i = 0; i < q.size(); i++) {
    measurement_record->emplace_back(sim->x_table[q[i]][0] == 1);
    sim->x_table[q[i]].clear();
    sim->z_table[q[i]].randomize(sim->z_table[q[i]].num_bits_padded(),
                                 sim->rng);
  }
}

void codez::PauliFrameSimulatorDevice::reset(std::vector<uint32_t> q) {
  sim->reset_z(toOpData(q));
}
void codez::PauliFrameSimulatorDevice::depol1(double p,
                                              std::vector<uint32_t> qs) {
  sim->DEPOLARIZE1(toOpDataWithArgs({p}, qs));
}
void codez::PauliFrameSimulatorDevice::depol2(double p,
                                              std::vector<uint32_t> q) {

  sim->DEPOLARIZE2(toOpDataWithArgs({p}, q));
}

std::vector<bool> *codez::PauliFrameSimulatorDevice::get_measurement_record() {
  return measurement_record;
}
void codez::PauliFrameSimulatorDevice::run(const Circuit &circuit) {
  circuit.for_each_operation([&](const Operation &op) {
    if (0 == strcmp(op.gate->name, "M")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }
      mz(targets);
    } else if (0 == strcmp(op.gate->name, "R")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }
      reset(targets);
    } else if (0 == strcmp(op.gate->name, "MR")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }
      mr(targets);
    } else {
      (sim->*op.gate->frame_simulator_function)(op.target_data);
    }
  });
}
void codez::PauliFrameSimulatorDevice::clear() {
  sim->z_table.clear();
  sim->x_table.clear();
  measurement_record->clear();
#ifdef DEBUG_DEPOL_DECISIONS
  depol1_decisions.clear();
  depol2_decisions.clear();
#endif
}
void codez::PauliFrameSimulatorDevice::x_error(double p,
                                               std::vector<uint32_t> q) {
  sim->X_ERROR(toOpDataWithArgs({p}, q));
}
void codez::PauliFrameSimulatorDevice::mz(std::vector<uint32_t> q) {
  // For some reason stim's measure_z results in extreme amount of memory usage
  // on the pinned version, instead we reimplement in a de-simd-fied (only first
  // instance is used) way the measurement + randomization
  for (size_t i = 0; i < q.size(); i++) {
    measurement_record->emplace_back(sim->x_table[q[i]][0] == 1);
    sim->z_table[q[i]].randomize(sim->z_table[q[i]].num_bits_padded(),
                                 sim->rng);
  }
}

std::vector<bool> codez::PauliFrameSimulatorDevice::frame(uint32_t qbegin,
                                                          uint32_t qend) {
  uint32_t n = (qend - qbegin);
  std::vector<bool> result(2 * n, false);

  for (uint32_t q = 0; q < n; q++) {
    result[q + n] = sim->z_table[qbegin + q][0] == 1;
    result[q] = sim->x_table[qbegin + q][0] == 1;
  }

  return result;
}

void codez::FaultCountingPauliFrameSimulatorDevice::depol1(
    double p, std::vector<uint32_t> qs) {
  if (max_faults > -1 && (num_faults() >= max_faults)) {
    return;
  }

  for (auto q : qs) {
    auto target_data = toOpDataWithArgs({p}, {q});
    const auto &targets = target_data.targets;
    RareErrorIterator::for_samples(
        target_data.args[0], 1, sim->rng, [&, q](size_t s) {
          auto p = 1 + (sim->rng() % 3);
          auto target_index = s;
          auto t = targets[target_index];
          sim->x_table[t.data][0] ^= p & 1;
          sim->z_table[t.data][0] ^= p & 2;

          Depol1Pauli d;
          d.pauli = std::bitset<2>(p);
          d.q = t.data;
          depol1_decisions.reserve(depol1_decisions.size() + 1);
          depol1_decisions.emplace_back(d);
        });
  }
}
void codez::FaultCountingPauliFrameSimulatorDevice::depol2(
    double p, std::vector<uint32_t> q) {

  if (max_faults > -1 && (num_faults() >= max_faults)) {
    return;
  }

  auto target_data = toOpDataWithArgs({p}, q);
  const auto &targets = target_data.targets;
  assert(!(targets.size() & 1));
  auto n = (targets.size() * 1) >> 1;
  RareErrorIterator::for_samples(
      target_data.args[0], n, sim->rng, [&](size_t s) {
        auto p = 1 + (sim->rng() % 15);
        auto target_index = s << 1;
        size_t t1 = targets[target_index].data;
        size_t t2 = targets[target_index + 1].data;
        sim->x_table[t1][0] ^= (bool)(p & 1);
        sim->z_table[t1][0] ^= (bool)(p & 2);
        sim->x_table[t2][0] ^= (bool)(p & 4);
        sim->z_table[t2][0] ^= (bool)(p & 8);
        Depol2Pauli d;
        d.pauli = std::bitset<4>(p);
        d.q1 = t1;
        d.q2 = t2;
        depol2_decisions.reserve(depol2_decisions.size() + 1);
        depol2_decisions.emplace_back(d);
      });
}
void codez::FaultCountingPauliFrameSimulatorDevice::x_error(
    double p, std::vector<uint32_t> qs) {

  if (max_faults > -1 && (num_faults() >= max_faults)) {
    return;
  }

  for (auto q : qs) {
    auto target_data = toOpDataWithArgs({p}, {q});
    const auto &targets = target_data.targets;
    RareErrorIterator::for_samples(target_data.args[0], 1, sim->rng,
                                   [&](size_t s) {
                                     auto t = targets[0];
                                     sim->x_table[t.data][0] ^= true;
                                     num_bit_flips += 1;
                                   });
  }
}

void codez::FaultCountingPauliFrameSimulatorDevice::run(
    const Circuit &circuit) {
  // TODO(technical debt): this is a dangerous pattern - it is very easy to add
  // gates to the circuits that are not covered here and should be e.g. MX, RX,
  // etc.
  circuit.for_each_operation([&](const Operation &op) {
    if (0 == strcmp(op.gate->name, "MR")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }
      mr(targets);
    } else if (0 == strcmp(op.gate->name, "M")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }
      mz(targets);
    } else if (0 == strcmp(op.gate->name, "R")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }
      reset(targets);
    } else if (0 == strcmp(op.gate->name, "X_ERROR")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }

      x_error(op.target_data.args[0], targets);
    } else if (0 == strcmp(op.gate->name, "DEPOLARIZE1")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }

      depol1(op.target_data.args[0], targets);
    } else if (0 == strcmp(op.gate->name, "DEPOLARIZE2")) {
      std::vector<uint32_t> targets{};
      targets.reserve(op.target_data.targets.size());
      for (auto q : op.target_data.targets) {
        targets.push_back(q.data);
      }

      depol2(op.target_data.args[0], targets);
    } else {

      (sim->*op.gate->frame_simulator_function)(op.target_data);
    }
  });
}

int codez::FaultCountingPauliFrameSimulatorDevice::num_faults() {
  return (int)(depol1_decisions.size() + depol2_decisions.size() +
               num_bit_flips);
}

void codez::FaultCountingPauliFrameSimulatorDevice::clear() {
  sim->z_table.clear();
  sim->x_table.clear();
  measurement_record->clear();
  PauliFrameSimulatorDevice::clear();
  clear_counts();
}

void codez::FaultCountingPauliFrameSimulatorDevice::clear_counts() {
  depol1_decisions.clear();
  depol2_decisions.clear();
  num_bit_flips = 0;
}