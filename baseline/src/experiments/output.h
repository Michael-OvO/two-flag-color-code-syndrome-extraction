//
// Created by Balint Pato on 5/3/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_OUTPUT_H
#define STEANE_OUTPUT_H

#include "../lib/mem.h"
#include "experiment.h"
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <execinfo.h>
#include <fmt/core.h>
#include <iostream>
#include <string>
#include <thread>
#include <unistd.h>
#include <utility>

static inline std::string format_number(long long int samples_left) {
  auto s = std::to_string(samples_left);

  int n = s.length() - 3;
  while (n > 0) {
    s.insert(n, ",");
    n -= 3;
  }
  return s;
}

#endif // STEANE_OUTPUT_H
