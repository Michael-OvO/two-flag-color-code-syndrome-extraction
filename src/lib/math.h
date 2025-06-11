//
// Created by Balint Pato on 12/22/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#ifndef STEANE_MATH_H
#define STEANE_MATH_H

#include <functional>

namespace codez {

// TODO: WARNING this works up to n=64, above that it will produce garbage for
// the middle of the distribution
static inline long double n_choose_k(long double n, long double k) {
  if (k > n)
    return 0;
  if (k * 2 > n)
    k = n - k;
  if (k == 0)
    return 1;

  long double result = n;
  for (int i = 2; i <= k; ++i) {
    result *= (n - i + 1);
    result /= i;
  }
  return result;
}

// Algorithm 7.2.1.3.T from Knuth TAOCP Volume 4A.
// the provided array should be iterated from index 1 to t for the chosen
// indices in the passed in function
static inline void
for_each_combination(int n, int t,
                     std::function<void(const int *, int)> visit) {
  // we won't use c[0], it's easier indexing this way...
  int *c = new int[t + 3];
  for (int i = 1; i <= t; i++) {
    c[i] = i - 1;
  }
  c[t + 1] = n;
  c[t + 2] = 0;

  while (true) {
    visit(c, t);
    int j = 1;
    while (c[j] + 1 == c[j + 1]) {
      c[j] = j - 1;
      j = j + 1;
    }
    if (j > t) {
      break;
    }
    c[j] += 1;
  }
  delete[] c;
}

// Algorithm 7.2.1.3.T from Knuth TAOCP Volume 4A.
// the provided array should be iterated from index 1 to t for the chosen
// indices in the passed in function. It stops when the lambda returns true.
static inline void
for_each_combination_with_stop(int n, int t,
                               std::function<bool(const int *, int)> visit) {
  // we won't use c[0], it's easier indexing this way...
  int *c = new int[t + 3];
  for (int i = 1; i <= t; i++) {
    c[i] = i - 1;
  }
  c[t + 1] = n;
  c[t + 2] = 0;

  while (true) {
    if (visit(c, t)) {
      break;
    }
    int j = 1;
    while (c[j] + 1 == c[j + 1]) {
      c[j] = j - 1;
      j = j + 1;
    }
    if (j > t) {
      break;
    }
    c[j] += 1;
  }
  delete[] c;
}

} // namespace codez
#endif // STEANE_MATH_H
