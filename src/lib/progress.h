//
// Created by Balint Pato on 12/14/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#ifndef STEANE_PROGRESS_H
#define STEANE_PROGRESS_H

#include <chrono>
#include <functional>

using namespace std;
using namespace chrono;

namespace codez {

class ProgressBar {
public:
  ProgressBar(long long total, std::function<void()> fun, bool verbose = true)
      : total(total), fun(fun), verbose(verbose) {}
  long long counter = 0;
  long long total = 0;
  std::function<void()> fun;
  bool verbose;
  chrono::time_point<std::chrono::high_resolution_clock> start_time;
  chrono::time_point<std::chrono::high_resolution_clock> last_print_time;

  void start();
  void done();
  void progress(int prog = 1);
};

} // namespace codez
#endif // STEANE_PROGRESS_H
