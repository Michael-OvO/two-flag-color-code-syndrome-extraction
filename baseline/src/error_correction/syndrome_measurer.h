//
// Created by Balint Pato on 12/14/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#ifndef STEANE_ERROR_CORRECTING_CODE_H
#define STEANE_ERROR_CORRECTING_CODE_H

#include "../lib/errors.h"
#include "../lib/format.h"
#include <list>
#include <ostream>
#include <vector>
using namespace std;

namespace codez {
struct ResultWithFaultCount {
public:
  vector<bool> measurement;
  int faults;
  int depol1_count;
  int depol2_count;
  int bitflip_count;
  string debug_info;

  ResultWithFaultCount(vector<bool> measurement = {}, int faults = -1,
                       int depol1_count = -1, int depol2_count = -1,
                       int bitflip_count = -1, string debug_info = "")
      : measurement(measurement), faults(faults), depol1_count(depol1_count),
        depol2_count(depol2_count), bitflip_count(bitflip_count),
        debug_info(debug_info) {}

  bool operator==(const ResultWithFaultCount &other) const {
    return measurement == other.measurement && faults == other.faults &&
           depol1_count == other.depol1_count &&
           depol2_count == other.depol2_count &&
           bitflip_count == other.bitflip_count;
  }
  bool operator!=(const ResultWithFaultCount &other) const {
    return !(*this == other);
  }

  friend std::ostream &operator<<(std::ostream &os,
                                  const ResultWithFaultCount &rhs) {
    os << "m: " << codez::pretty_str(rhs.measurement) << " t: " << rhs.faults
       << " d1: " << rhs.depol1_count << " d2: " << rhs.depol2_count
       << " bf: " << rhs.bitflip_count;
    return os;
  }
};

class SyndromeMeasurer {
public:
  virtual ~SyndromeMeasurer(){};
  virtual vector<bool> measure(string function_name) = 0;
  virtual vector<int> indices(string label) { NOT_IMPLEMENTED(); }
  virtual bool supports_fault_counting() { return false; }
  virtual ResultWithFaultCount measure_and_count_faults(string function_name) {
    return measure(function_name);
  }
};
} // namespace codez

#endif // STEANE_ERROR_CORRECTING_CODE_H
