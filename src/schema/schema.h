///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 24/11/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

////
/// Schemas are simply a list of named, executable circuits with some metadata
/// on top of it. By providing an API to a given program, they allow a
/// rudimentary implementation of classical control flow in Stim. Of course we
/// could generalize this whole structure further, to make it a general purpose
/// program structure, but that was not the goal for this project.
////
#ifndef CODEZ_SCHEMA_H
#define CODEZ_SCHEMA_H

#include "../error_correction/syndrome_measurer.h"
#include "../lib/file.h"
#include "../lib/format.h"
#include "../sim/device.h"
#include "../sim/pauli_frame_simulator_device.h"
#include "stim.h"
#include <fstream>
#include <map>
#include <nlohmann/json.hpp>

using json = nlohmann::json;
using namespace std;
using namespace codez;
using namespace stim;
namespace codez {

class OrderedParityCheckMatrix {
public:
  OrderedParityCheckMatrix(vector<vector<uint32_t>> ordering)
      : ordering(ordering) {}
  virtual Matrix<GF2, Dynamic, Dynamic> dense_parity_check_matrix() {
    auto ordering = sparse_parity_with_ordering();
    uint32_t n_qubits = 0;
    for (size_t row = 0; row < ordering.size(); row++) {
      for (auto q : ordering[row]) {
        n_qubits = max(n_qubits, q + 1);
      }
    }

    Matrix<GF2, Dynamic, Dynamic> h(ordering.size(), n_qubits);
    h.setZero();
    for (size_t row = 0; row < ordering.size(); row++) {
      for (auto q : ordering[row]) {
        h(row, q) = 1;
      }
    }
    return h;
  }
  virtual vector<vector<uint32_t>> sparse_parity_with_ordering() {
    return ordering;
  };

protected:
  vector<vector<uint32_t>> ordering;
};

class SyndromeMeasurerWithSchema : public SyndromeMeasurer,
                                   public OrderedParityCheckMatrix {
public:
  SyndromeMeasurerWithSchema(string filename, QuantumDevice *dev = NULL)
      : OrderedParityCheckMatrix({}), dev(dev) {
    if (!file_exists(filename)) {
      throw logic_error("File not found " + filename);
    }
    std::ifstream f(filename);
    schema = json::parse(f);
    f.close();
    ordering = schema["checks"];
  }

  virtual vector<bool> measure(string function_name) override {
    if (circuits.find(function_name) == circuits.end()) {
      circuits[function_name] =
          Circuit(schema[function_name].get<std::string>().c_str());
    }
    auto c = circuits[function_name];
    dev->run(c);
    return vector<bool>(dev->get_measurement_record()->end() -
                            c.count_measurements(),
                        dev->get_measurement_record()->end());
  }

  virtual vector<int> indices(string label) override {
    return schema["indices"][label];
  }

  virtual bool supports_fault_counting() { return false; }

  virtual ~SyndromeMeasurerWithSchema() {}

private:
  json schema;
  map<string, Circuit> circuits;

protected:
  QuantumDevice *dev;
};

class FaultCountingSyndromeMeasurerWithSchema
    : public SyndromeMeasurerWithSchema {
public:
  FaultCountingSyndromeMeasurerWithSchema(
      string filename, FaultCountingPauliFrameSimulatorDevice *dev)
      : SyndromeMeasurerWithSchema(filename, dev) {}

  virtual ResultWithFaultCount
  measure_and_count_faults(string function_name) override {
    ((FaultCountingPauliFrameSimulatorDevice *)dev)->clear_counts();

    auto res = SyndromeMeasurerWithSchema::measure(function_name);

    int faults = ((FaultCountingPauliFrameSimulatorDevice *)dev)->num_faults();
    int depol1 = ((FaultCountingPauliFrameSimulatorDevice *)dev)
                     ->depol1_decisions.size();
    int depol2 = ((FaultCountingPauliFrameSimulatorDevice *)dev)
                     ->depol2_decisions.size();
    stringstream ss;

    if (depol2 > 0) {
      ss << "depol2 details: \n";
      for (auto d :
           ((FaultCountingPauliFrameSimulatorDevice *)dev)->depol2_decisions) {
        ss << d << "\n";
      }
    }

    ss << "Got " << function_name << " causing " << faults << " faults\n";

    int bf = ((FaultCountingPauliFrameSimulatorDevice *)dev)->num_bit_flips;
    assert(bf + depol1 + depol2 == faults);
    // auto frm = ((FaultCountingPauliFrameSimulatorDevice *)dev)->frame(0, 98);
    // cout << "M: " << pretty_blocks(res.begin(), res.end(), 6)
    //      << " f: " << faults << "\n";
    // cout << "FRM: " << pretty_blocks(frm.begin(), frm.end(), 7) << "\n";
    return {res, faults, depol1, depol2, bf, ss.str()};
  }

  virtual bool supports_fault_counting() override { return true; }
};

} // namespace codez

#endif // CODEZ_SCHEMA_H
