//
// Created by Balint Pato on 1/2/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//
#include "device.h"

// Create stim OpData using the qubit targets without any arguments.
// We need these helper functions and the centrally stored arg and target
// buffers because of how Stim is designed - namely these data were designed to
// be used by the Circuit class, and that's why Circuit has the target_buf and
// args_buf fields. We are simulating this behavior here. The caveat is that the
// args and targets are each time removed and recreated as we allow for
// individual operations to be executed.
OperationData codez::QuantumDevice::toOpData(std::vector<uint32_t> q) {
  args.clear();
  setTargets(q);
  return {args, targets};
}
void codez::QuantumDevice::setTargets(std::vector<uint32_t> q) {
  targets.clear();
  targets.reserve(q.size());
  for (auto qubit : q) {
    targets.push_back(GateTarget::qubit(qubit, false));
  }
}
void codez::QuantumDevice::setArgs(const std::vector<double> &arguments) {
  args.clear();
  args.reserve(arguments.size());
  std::copy(arguments.cbegin(), arguments.cend(), std::back_inserter(args));
}
OperationData
codez::QuantumDevice::toOpDataWithArgs(const std::vector<double> &arguments,
                                       std::vector<uint32_t> q) {
  setTargets(q);
  setArgs(arguments);
  return {args, targets};
}
