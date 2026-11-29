//
// Created by Balint Pato on 12/14/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#include "progress.h"
#include "format.h"
#include "mem.h"

#include <iostream>

using namespace std;
using namespace chrono;

void codez::ProgressBar::start() {

  if (verbose) {
    cout << "Started " << N(total) << " items to go.\n";
  }
  start_time = high_resolution_clock::now();
  last_print_time = start_time;
}

void codez::ProgressBar::done() {
  last_print_time = start_time;
  progress(total - counter);
}

void codez::ProgressBar::progress(int prog) {
  if (!verbose) {
    return;
  }
  counter += prog;
  auto stop = high_resolution_clock::now();
  auto last_debugged = duration_cast<milliseconds>(stop - last_print_time);
  auto duration = duration_cast<milliseconds>(stop - start_time);
  auto rate = (long double)counter * 1000 / (long double)duration.count();
  if (last_print_time == start_time || last_debugged.count() / 1000 > 5) {
    std::cout << " elapsed: " << N(duration.count()) << " ms"
              << "\n"
              << " cadence: " << N(rate) << " items/s "
              << (long double)counter / (long double)total * 100 << "%"
              << " processed:  " << N(counter) << " items"
              << " Memory used: " << ((double)getMemoryUsed() / 1024 / 1024)
              << " GB"
              << " ETA: " << eta(total - counter, rate) << "\n";
    fun();
    last_print_time = stop;
    std::flush(std::cout);
  }
}
