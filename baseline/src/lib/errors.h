//
// Created by Balint Pato on 5/11/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_ERRORS_H
#define STEANE_ERRORS_H
#include "fmt/core.h"
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <execinfo.h>
#include <unistd.h>

#define NOT_IMPLEMENTED()                                                      \
  throw std::logic_error(fmt::format("{}::{}() is not implemented",            \
                                     (std::string) typeid(*this).name(),       \
                                     __FUNCTION__));

[[maybe_unused]] static void handler(int sig) {
  void *array[10];
  size_t size;

  // get void*'s for all entries on the stack
  size = backtrace(array, 10);

  // print out all the frames to stderr
  fprintf(stderr, "Error: signal %d:\n", sig);
  backtrace_symbols_fd(array, size, STDERR_FILENO);
  exit(1);
}

#endif // STEANE_ERRORS_H
