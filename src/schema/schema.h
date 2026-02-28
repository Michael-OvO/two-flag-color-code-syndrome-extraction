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
#include <set>

using json = nlohmann::json;
using namespace std;
using namespace codez;
using namespace stim;
namespace codez {

enum class SchemaCompatibilityMode {
  StrictCurrent,
  BridgeLegacy,
};

struct ParsedSchema {
  vector<vector<uint32_t>> checks;
  map<string, string> circuits;
  string input_noise;
  map<string, vector<int>> indices;
  bool has_indices = false;
  json metadata;
};

inline const std::vector<std::string> &required_schema_circuit_keys() {
  static const std::vector<std::string> keys{
      "noisy_measure_x",
      "noisy_measure_z",
      "ideal_measure_x",
      "ideal_measure_z",
  };
  return keys;
}

inline std::string join_with_comma(const std::set<std::string> &items) {
  std::stringstream ss;
  bool first = true;
  for (const auto &item : items) {
    if (!first) {
      ss << ", ";
    }
    ss << item;
    first = false;
  }
  return ss.str();
}

inline ParsedSchema parse_schema_file(const std::string &filename,
                                      SchemaCompatibilityMode mode) {
  if (!file_exists(filename)) {
    throw logic_error("Schema file not found: " + filename);
  }

  std::ifstream f(filename);
  json schema = json::parse(f);
  f.close();

  ParsedSchema parsed;

  if (!schema.contains("checks")) {
    throw logic_error("Schema '" + filename + "' is missing required key: checks");
  }
  parsed.checks = schema["checks"].get<vector<vector<uint32_t>>>();

  std::set<std::string> consumed_keys{"checks"};
  for (const auto &key : required_schema_circuit_keys()) {
    if (!schema.contains(key)) {
      throw logic_error("Schema '" + filename + "' is missing required key: " +
                        key);
    }
    parsed.circuits[key] = schema[key].get<std::string>();
    consumed_keys.insert(key);
  }

  if (schema.contains("input_noise")) {
    parsed.input_noise = schema["input_noise"].get<std::string>();
    consumed_keys.insert("input_noise");
  } else if (mode == SchemaCompatibilityMode::BridgeLegacy) {
    static bool warned_once = false;
    if (!warned_once) {
      cerr << "Warning: schema '" << filename
           << "' is missing input_noise. Using empty input_noise in compatibility "
              "mode.\n";
      warned_once = true;
    }
    parsed.input_noise = "";
  } else {
    throw logic_error("Schema '" + filename +
                      "' is missing required key in strict mode: input_noise");
  }
  parsed.circuits["input_noise"] = parsed.input_noise;

  if (schema.contains("indices")) {
    parsed.indices = schema["indices"].get<map<string, vector<int>>>();
    parsed.has_indices = true;
    consumed_keys.insert("indices");
  }

  for (auto it = schema.begin(); it != schema.end(); ++it) {
    if (!consumed_keys.count(it.key())) {
      parsed.metadata[it.key()] = it.value();
    }
  }

  return parsed;
}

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
      : SyndromeMeasurerWithSchema(filename, SchemaCompatibilityMode::BridgeLegacy,
                                   dev) {}

  SyndromeMeasurerWithSchema(string filename, SchemaCompatibilityMode mode,
                             QuantumDevice *dev = NULL)
      : OrderedParityCheckMatrix({}), filename(std::move(filename)),
        parsed_schema(parse_schema_file(this->filename, mode)), dev(dev) {
    ordering = parsed_schema.checks;
  }

  virtual vector<bool> measure(string function_name) override {
    if (dev == NULL) {
      throw logic_error("Schema '" + filename +
                        "' cannot execute circuit '" + function_name +
                        "' without a quantum device.");
    }

    auto circuit_it = parsed_schema.circuits.find(function_name);
    if (circuit_it == parsed_schema.circuits.end()) {
      std::set<std::string> names;
      for (const auto &kv : parsed_schema.circuits) {
        names.insert(kv.first);
      }
      throw logic_error("Schema '" + filename + "' does not define circuit '" +
                        function_name + "'. Available keys: [" +
                        join_with_comma(names) + "]");
    }

    if (circuits.find(function_name) == circuits.end()) {
      circuits[function_name] = Circuit(circuit_it->second.c_str());
    }
    auto c = circuits[function_name];
    dev->run(c);
    return vector<bool>(dev->get_measurement_record()->end() -
                            c.count_measurements(),
                        dev->get_measurement_record()->end());
  }

  virtual vector<int> indices(string label) override {
    if (!parsed_schema.has_indices) {
      throw logic_error("Schema '" + filename +
                        "' does not define 'indices' metadata.");
    }
    auto it = parsed_schema.indices.find(label);
    if (it == parsed_schema.indices.end()) {
      throw logic_error("Schema '" + filename +
                        "' does not define indices for label '" + label + "'.");
    }
    return it->second;
  }

  virtual bool supports_fault_counting() override { return false; }

  virtual ~SyndromeMeasurerWithSchema() {}

private:
  string filename;
  ParsedSchema parsed_schema;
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
