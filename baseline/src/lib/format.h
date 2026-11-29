//
// Created by Balint Pato on 5/4/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_FORMAT_H
#define STEANE_FORMAT_H

#include "./gf2.h"
#include <Eigen/Dense>
#include <array>
#include <bitset>
// #include <boost/dynamic_bitset.hpp>
#include <chrono>
#include <fmt/format.h>
#include <numeric>
#include <set>
#include <sstream>
#include <string>
#include <vector>

using namespace Eigen;

namespace codez {

template <class T> static std::string inline N(T num) {
  return fmt::format("{}", fmt::group_digits(num));
}

template <typename T, size_t SIZE>
static std::string inline arr_to_str(const std::array<T, SIZE> &ints,
                                     std::string sep) {
  auto sep_fold = [sep](std::string a, int b) {
    return std::move(a) + sep + std::to_string(b);
  };

  return std::accumulate(std::next(ints.begin()), ints.end(),
                         std::to_string(ints[0]), // start with first element
                         sep_fold);
}

template <class INT>
static std::string inline ints_to_str(std::vector<INT> ints, std::string sep) {
  if (ints.empty()) {
    return "";
  }
  auto sep_fold = [sep](std::string a, int b) {
    return std::move(a) + sep + std::to_string(b);
  };

  return std::accumulate(std::next(ints.begin()), ints.end(),
                         std::to_string(ints[0]), // start with first element
                         sep_fold);
}

static std::string inline intset_to_str(std::set<int> ints, std::string sep) {
  if (ints.empty()) {
    return "";
  }
  auto sep_fold = [sep](std::string a, int b) {
    return std::move(a) + sep + std::to_string(b);
  };

  return std::accumulate(
      std::next(ints.begin()), ints.end(),
      std::to_string(*ints.begin()), // start with first element
      sep_fold);
}

static std::string inline ints_to_str(int const *ints, size_t size,
                                      std::string sep) {
  auto sep_fold = [sep](std::string a, int b) {
    return std::move(a) + sep + std::to_string(b);
  };

  return std::accumulate(ints + 1, ints + size,
                         std::to_string(ints[0]), // start with first element
                         sep_fold);
}

template <size_t SIZE>
static inline std::string pretty_str(std::bitset<SIZE> bits) {
  std::stringstream ss;
  for (size_t it = 0; it < SIZE; it++) {
    ss << (bits[it] ? "1" : "_");
  }

  return ss.str();
}

template <size_t SIZE>
static inline std::string pretty_blocks(std::bitset<SIZE> bits, int blocksize) {
  std::stringstream ss;
  for (size_t it = 0; it < SIZE; it++) {
    if (it % blocksize == 0) {
      ss << "|";
    }
    ss << (bits[it] ? "1" : "_");
  }
  ss << "|";
  return ss.str();
}
template <typename T>
static inline std::string pretty_blocks(T start, T end, int blocksize) {
  std::stringstream ss;
  for (auto it = start; it != end; it++) {
    if ((it - start) % blocksize == 0) {
      ss << "|";
    }
    ss << ((int)(*it) == 0 ? "_" : std::to_string((int)(*it)));
  }
  ss << "|";
  return ss.str();
}

static inline std::string pretty_blocks_flagged_syn(std::vector<bool> syn) {
  std::stringstream ss;
  ss << pretty_blocks(syn.begin(), syn.begin() + syn.size() / 2, 2) << " ][ "
     << pretty_blocks(syn.begin() + syn.size() / 2, syn.end(), 2);
  return ss.str();
}

static inline std::string pretty_blocks_syn(std::vector<bool> syn) {
  std::stringstream ss;
  ss << pretty_blocks(syn.begin(), syn.begin() + syn.size() / 2, 1) << " ][ "
     << pretty_blocks(syn.begin() + syn.size() / 2, syn.end(), 1);
  return ss.str();
}

template <typename T> static inline std::string pretty_str(T start, T end) {
  std::stringstream ss;
  for (auto it = start; it != end; it++) {
    ss << ((int)(*it) == 0 ? "_" : std::to_string((int)(*it)));
  }
  return ss.str();
}

template <typename T> static inline std::string pretty_str(std::vector<T> vec) {
  return pretty_str(vec.begin(), vec.end());
}

template <typename T, size_t SIZE>
static inline std::string pretty_str(std::array<T, SIZE> arr) {
  return pretty_str(arr.begin(), arr.end());
}

static inline std::string bools_to_str(const bool *bs, int offset) {
  return pretty_str(bs, bs + offset);
}

static inline std::string pretty_blocks(Matrix<GF2, Dynamic, Dynamic> mx,
                                        int row_blocks = -1,
                                        int col_blocks = -1) {
  std::stringstream ss;
  size_t r = mx.rows();
  size_t c = mx.cols();
  if (col_blocks == -1) {
    col_blocks = c;
  }
  if (row_blocks == -1) {
    row_blocks = r;
  }
  for (size_t i = 0; i < r; i++) {
    if (i > 0 && i % row_blocks == 0) {
      for (size_t j = 0; j < c; j++) {
        if (j % col_blocks == 0) {
          ss << "|";
        }
        ss << "=";
      }
      ss << "\n";
    }

    for (size_t j = 0; j < c; j++) {
      if (j % col_blocks == 0) {
        ss << "|";
      }
      ss << (mx.coeff(i, j) == 1 ? "1" : "_");
    }
    ss << "|";
    if (i < r - 1) {
      ss << "\n";
    }
  }
  return ss.str();
}

static inline std::string pretty_str(Matrix<GF2, Dynamic, Dynamic> mx,
                                     bool size = false) {
  std::stringstream ss;
  size_t r = mx.rows();
  size_t c = mx.cols();
  if (size) {
    ss << r << "x" << c << "\n";
  }
  for (size_t i = 0; i < r; i++) {
    for (size_t j = 0; j < c; j++) {
      ss << (mx.coeff(i, j) == 1 ? "1" : "_");
    }
    if (i < r - 1) {
      ss << "\n";
    }
  }
  return ss.str();
}

template <class... Durations, class DurationIn>
std::tuple<Durations...> break_down_durations(DurationIn d) {
  std::tuple<Durations...> retval;
  using discard = int[];
  (void)discard{0, (void(((std::get<Durations>(retval) =
                               std::chrono::duration_cast<Durations>(d)),
                          (d -= std::chrono::duration_cast<DurationIn>(
                               std::get<Durations>(retval))))),
                    0)...};
  return retval;
}

static inline std::string eta(long long samples_left, double rate) {
  auto eta_seconds =
      std::chrono::seconds(long(((long double)samples_left / rate)));
  auto [hh, mins, ss] =
      break_down_durations<std::chrono::hours, std::chrono::minutes,
                           std::chrono::seconds>(eta_seconds);
  auto formatted_eta =
      fmt::format("{:02}:{:02}:{:02}", hh.count(), mins.count(), ss.count());
  return formatted_eta;
}

} // namespace codez
#endif // STEANE_FORMAT_H
