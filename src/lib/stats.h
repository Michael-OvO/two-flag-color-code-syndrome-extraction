///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 15/05/2023.
// Copyright (c) 2023 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#ifndef CODEZ_STATS_H
#define CODEZ_STATS_H

#include <cmath>
#include <iostream>
#include <map>
#include <stdexcept>
#include <vector>

namespace codez {

using namespace std;

class Stats {

public:
  void add(long double element) {
    if (elements.find(element) == elements.end()) {
      elements[element] = 0;
    }
    elements[element] += 1;
    count += 1;
    sum += element;
  };

  long double mean() {
    check_empty();
    return sum / count;
  }

  long double max() {
    check_empty();
    return (*(--elements.end())).first;
  }
  long double min() {
    check_empty();
    return (*(elements.begin())).first;
  }

  long double perc(double percentage) {
    assert(percentage >= 0 && percentage <= 1);
    // Calculates the inclusive interpolated percentile score
    // see https://en.wikipedia.org/wiki/Percentile
    check_empty();
    // this is the c=1 case
    long double rank = std::min(count, percentage * (count - 1) + 1);
    long double rank_floor;
    long double rank_mod = modf(rank, &rank_floor);

    long double cur = 0;
    for (auto it = elements.cbegin(); it != elements.cend(); it++) {
      if (cur + it->second == rank_floor) {
        auto vx = it->first;
        if (rank_mod != 0) {
          // note that rank_mod == 0 when at the end
          it++;
          vx += rank_mod * (it->first - vx);
        }
        return vx;
      } else if (cur + it->second > rank_floor) {
        return it->first;
      }
      cur += it->second;
    }
    return 0;
  }

  const map<long double, long double> dist() const { return elements; }

  friend std::ostream &operator<<(std::ostream &os, const Stats &rhs) {

    os << "[Histogram]\n"
       << "  average: " << (rhs.sum / rhs.count) << "\n"
       << "  distinct count: " << rhs.count << " sum: " << rhs.sum << "\n"
       << "  elements: \n    ";

    // fit into 5 lines
    size_t perLine = std::max(rhs.elements.size() / 5, 1UL);
    size_t lineCount = 0;
    for (auto kv : rhs.elements) {
      os << kv.first << ":" << kv.second;
      os << (++lineCount < perLine ? "\t" : "\n    ");
      lineCount %= perLine;
    }
    return os;
  }

  long double total() { return sum; }

private:
  void check_empty() {
    if (elements.empty()) {
      throw logic_error("No elements.");
    }
  }

  long double count = 0;
  long double sum = 0;
  map<long double, long double> elements;
};

} // namespace codez

#endif