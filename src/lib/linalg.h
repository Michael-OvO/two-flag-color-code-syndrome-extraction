//
// Created by Balint Pato on 5/11/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_LINALG_H
#define STEANE_LINALG_H

#include "format.h"
#include "gf2.h"
#include "math.h"
#include "progress.h"
#include <iostream>
#include <tsl/sparse_map.h>
#include <unordered_set>
#include <vector>

namespace codez {

inline static Matrix<GF2, Dynamic, Dynamic> lower_triangle(int n) {
  Matrix<GF2, Dynamic, Dynamic> res(n, n);
  res.setZero();
  for (int i = 0; i < n; i++) {
    res.row(i).head(i + 1).setOnes();
  }
  return res;
}

inline static Matrix<GF2, Dynamic, Dynamic> upper_triangle(int n) {
  Matrix<GF2, Dynamic, Dynamic> res(n, n);
  res.setZero();
  for (int i = 0; i < n; i++) {
    res.row(i).tail(n - i).setOnes();
  }
  return res;
}

static inline Matrix<GF2, Dynamic, Dynamic>
pseudoinverse(Matrix<GF2, Dynamic, Dynamic> m) {
  size_t c = m.cols();
  size_t r = m.rows();

  Matrix<GF2, Dynamic, Dynamic> result(c, r);
  result.setZero();

  Matrix<GF2, Dynamic, 1> left_to_find(r, 1);
  left_to_find.setOnes();

  for (size_t t = 1; t <= c; t++) {
    for_each_combination(
        c, t,
        [&r, &m, &result, &left_to_find](int const *inds, int size) -> bool {
          Matrix<GF2, Dynamic, 1> sum(r);
          sum.setZero();
          for (int i = 1; i <= size; i++) {
            sum += m.col(inds[i]);
          }

          if (sum.count() == 1) {

            for (size_t row = 0; row < r; row++) {
              if (sum[row] == 1) {
                left_to_find[row] = 0;
                result.col(row).setZero();
                for (int i = 1; i <= size; i++) {
                  result.col(row)[inds[i]] = 1;
                }
              }
            }
          }
          return left_to_find.count() == 0;
        });
    if (left_to_find.count() == 0) {
      break;
    }
  }

  if (left_to_find.count() > 0) {
    throw std::logic_error("Couldn't find pseudoinverse for matrix.");
  }

  return result;
}

// Hash function for Eigen matrix and vector.
// The code is from `hash_combine` function of the Boost library. See
// http://www.boost.org/doc/libs/1_55_0/doc/html/hash/reference.html#boost.hash_combine
// .
template <typename T> struct gf2_matrix_hash {
  std::size_t operator()(T const &matrix) const {
    // Note that it is oblivious to the storage order of Eigen matrix (column-
    // or row-major). It will give you the same hash value for two different
    // matrices if they are the transpose of each other in different storage
    // order.
    size_t seed = 0;
    for (long int i = 0; i < matrix.size(); ++i) {
      GF2 elem = *(matrix.data() + i);
      seed ^= std::hash<bool>()(elem.value) + 0x9e3779b9 + (seed << 6) +
              (seed >> 2);
    }
    return seed;
  }
};

// finds the minimum number of linearly dependent columns, returns 0 if the
// columns are linearly independent
static inline size_t spark(Matrix<GF2, Dynamic, Dynamic> m) {
  size_t c = m.cols();
  size_t r = m.rows();
  std::unordered_map<Matrix<GF2, Dynamic, 1>, int,
                     gf2_matrix_hash<Matrix<GF2, Dynamic, 1>>>
      cache;
  size_t result = 0;
  // quick check for zero column
  for (size_t i = 0; i < c; i++) {
    if (m.col(i).count() == 0) {
      return 1;
    }
  }

  for (size_t t = 1; t <= c; t++) {
    for_each_combination_with_stop(
        c, t, [&r, &t, &m, &cache, &result](int const *inds, int size) -> bool {
          Matrix<GF2, Dynamic, 1> sum(r);
          sum.setZero();
          for (int i = 1; i <= size; i++) {
            sum += m.col(inds[i]);
          }
          if (cache.find(sum) != cache.end()) {
            // found a match
            result = cache.at(sum) + size;
            return true;
          }
          cache[sum] = size;
          return false;
        });
    if (result > 0) {
      return result;
    }
  }
  return result;
}

// Computes the minimum weight of columns that XOR to zero syndrome+flags but
// non-zero logical. This is the code distance for fault-tolerant QEC.
//
// Algorithm:
// 1. Single pass to extract signatures and check distance-1 and distance-2
// 2. Meet-in-the-middle for distance > 2
//
// Returns 0 if no undetectable logical error exists within max_distance.
template <int NUM_BITS, int NUM_COLS>
static inline size_t compute_code_distance(Matrix<GF2, NUM_BITS, NUM_COLS> m,
                                           int max_distance = -1,
                                           bool verbose = false) {
  using Signature = std::bitset<NUM_BITS - 1>;

  const size_t num_cols = m.cols();
  const size_t num_rows = m.rows();
  if (max_distance == -1) {
    max_distance = num_cols;
  }

  // Single pass: extract signatures, check distance-1 and distance-2,
  // and build deduplicated column list for meet-in-the-middle
  struct ColInfo {
    Signature sig;
    bool logical;
    size_t original_col;
  };

  // For distance-2 detection: track which signatures have been seen with each logical value
  std::unordered_map<Signature, std::pair<int, int>> sig_to_cols;  // sig -> (col_with_0, col_with_1), -1 if not seen

  // Deduplicated columns for meet-in-the-middle (keyed by signature + logical)
  std::vector<ColInfo> unique_cols;
  unique_cols.reserve(num_cols);
  std::unordered_set<Signature> seen_sig_logical0;
  std::unordered_set<Signature> seen_sig_logical1;

  for (size_t i = 0; i < num_cols; i++) {
    // Extract signature (all rows except last)
    Signature sig(0);
    for (size_t j = 0; j < num_rows - 1; j++) {
      if (m.coeff(j, i)) {
        sig.set(j);
      }
    }
    bool logical = m.coeff(num_rows - 1, i);

    // Distance-1 check: zero signature with logical=1
    if (sig.none() && logical) {
      if (verbose) {
        std::cout << "Distance-1 found at column " << i << "\n";
      }
      return 1;
    }

    // Distance-2 check: same signature with different logical
    auto it = sig_to_cols.find(sig);
    if (it == sig_to_cols.end()) {
      sig_to_cols[sig] = logical ? std::make_pair(-1, (int)i) : std::make_pair((int)i, -1);
    } else {
      auto& [col0, col1] = it->second;
      if (logical) {
        if (col0 != -1) {  // Already have logical=0 for this sig
          if (verbose) {
            std::cout << "Distance-2 found: columns " << col0 << " (logical=0) and "
                      << i << " (logical=1) have identical syndrome+flags\n";
          }
          return 2;
        }
        col1 = i;
      } else {
        if (col1 != -1) {  // Already have logical=1 for this sig
          if (verbose) {
            std::cout << "Distance-2 found: columns " << i << " (logical=0) and "
                      << col1 << " (logical=1) have identical syndrome+flags\n";
          }
          return 2;
        }
        col0 = i;
      }
    }

    // Add to deduplicated list (by signature + logical pair)
    auto& seen = logical ? seen_sig_logical1 : seen_sig_logical0;
    if (seen.find(sig) == seen.end()) {
      seen.insert(sig);
      unique_cols.push_back({sig, logical, i});
    }
  }

  if (max_distance <= 2) {
    return 0;  // No distance-1 or distance-2 found, and we're not checking higher
  }

  // Step 2: Meet-in-the-middle for distance > 2
  // Cache maps signature -> (weight, logical) encoded as: weight | (logical << 7)
  // This limits weight to 127, which is fine for practical codes
  std::unordered_map<Signature, uint8_t> cache;
  int best_distance = 0;

  const size_t n = unique_cols.size();
  const int half_max = (max_distance + 1) / 2;

  if (verbose) {
    long long total = 0;
    for (int t = 1; t <= half_max; t++) {
      total += n_choose_k(n, t);
    }
    std::cout << "Unique (signature, logical) pairs: " << n << "\n";
    std::cout << "Searching up to t=" << half_max << " combinations, total: " << N(total) << "\n";
  }

  std::unordered_map<size_t, long long> combo_counter;
  long long total_combos = 0;
  for (int t = 1; t <= half_max; t++) {
    total_combos += n_choose_k(n, t);
  }

  ProgressBar pb(total_combos,
      [&combo_counter, &cache] {
        std::cout << "cache size: " << N(cache.size()) << "\n";
        std::cout << "Combination stats:\n";
        for (auto& [weight, count] : combo_counter) {
          std::cout << "\t" << weight << ":" << N(count) << "\n";
        }
      },
      verbose);
  pb.start();

  for (int t = 1; t <= half_max; t++) {
    for_each_combination_with_stop(
        n, t,
        [&](int const* inds, int size) {
          // Compute XOR of selected columns
          Signature sum(0);
          bool logical = false;
          for (int i = 1; i <= size; i++) {
            sum ^= unique_cols[inds[i]].sig;
            logical ^= unique_cols[inds[i]].logical;
          }

          // Check if complement exists in cache
          auto it = cache.find(sum);
          if (it != cache.end()) {
            uint8_t stored = it->second;
            bool stored_logical = (stored >> 7) & 1;
            int stored_weight = stored & 0x7F;

            if (stored_logical != logical) {
              // Found a match! XOR gives zero syndrome with logical=1
              int distance = stored_weight + size;
              if (best_distance == 0 || distance < best_distance) {
                best_distance = distance;
              }
              if (best_distance <= max_distance) {
                pb.done();
                return true;  // Early exit
              }
            } else if (size < stored_weight) {
              // Update with smaller weight
              it->second = static_cast<uint8_t>(size | (logical << 7));
            }
          } else {
            cache[sum] = static_cast<uint8_t>(size | (logical << 7));
          }

          combo_counter[size]++;
          pb.progress();
          return false;
        });

    if (best_distance > 0) {
      pb.done();
      return best_distance;
    }
  }

  pb.done();
  return best_distance;
}

// DEPRECATED: Use compute_code_distance instead.
// This function has a bug where it discards columns with duplicate signatures,
// even if they have different logical values, causing it to miss distance-2 errors.
//
// logical operator returns 0 if the columns are linearly independent or always
// result in a logical identity (only single bit logical operators are supported
// for now)
template <int NUM_BITS, int NUM_COLS>
static inline size_t spark_logical(Matrix<GF2, NUM_BITS, NUM_COLS> m,
                                   int max_distance = -1, bool verbose = true) {
  size_t c = m.cols();
  if (max_distance == -1) {
    max_distance = c;
  }
  size_t r = m.rows();
  std::unordered_map<std::bitset<NUM_BITS - 1>, int> cache;
  int result = 0;

  std::unordered_set<std::bitset<NUM_BITS - 1>> unique_cols;
  std::vector<std::bitset<NUM_BITS - 1>> cols;
  cols.reserve(c);
  std::vector<bool> logicals;
  logicals.reserve(c);

  // quick check for the "zero column"
  for (size_t i = 0; i < c; i++) {
    if (m.col(i).count() == 1 && m.col(i)[r - 1] == 1) {
      return 1;
    }
  }

  if (verbose) {
    std::cout << " == cols == \n";
  }
  for (size_t i = 0; i < c; i++) {
    std::bitset<NUM_BITS - 1> col(0);
    for (size_t j = 0; j < r - 1; j++) {
      if (m.coeff(j, i)) {
        col.set(j);
      }
    }

    if (unique_cols.find(col) == unique_cols.end()) {
      unique_cols.insert(col);
      bool logical = m.coeff(r - 1, i);
      // std::cout << pretty_str(col) << (logical ? "1" : "_") << "\n";
      cols.emplace_back(col);
      logicals.emplace_back(logical);
    }
  }

  long long total = 0;
  for (size_t t = 1; t <= (unsigned int)(max_distance + 1) / 2; t++) {
    total += n_choose_k(cols.size(), t);
  }
  if (verbose) {
    std::cout << "unique cols: " << cols.size()
              << ", max distance: " << max_distance << ", "
              << " searching through up to t=" << (max_distance + 1) / 2
              << " in total: " << N(total) << "\n";
  }
  std::unordered_map<size_t, long long> combo_counter;
  ProgressBar pb(
      total,
      [&combo_counter, &cache] {
        std::cout << "cache size: " << N(cache.size()) << "\n";
        std::cout << "Combination stats:\n";
        for (auto kv : combo_counter) {
          std::cout << "\t" << kv.first << ":" << N(kv.second) << "\n";
        }
      },
      verbose);
  pb.start();

  for (size_t t = 1; (int)t <= (max_distance + 1) / 2; t++) {
    for_each_combination_with_stop(
        cols.size(), t,
        [&r, &t, &cols, &pb, &combo_counter, &logicals, &cache, &result,
         &max_distance](int const *inds, int size) {
          std::bitset<NUM_BITS - 1> sum(0);
          bool logical = false;
          for (int i = 1; i <= size; i++) {
            sum ^= cols[inds[i]];
            logical ^= logicals[inds[i]];
          }
          // std::cout << ints_to_str(inds + 1, size, ",") << " | " << sum <<
          // "|"
          // << logical << "\n";
          bool found = cache.find(sum) != cache.end();
          if (found) {
            int stored = cache.at(sum);
            bool stored_logical = stored >> 7 & 1;
            int stored_num_faults = stored ^ (128 * stored_logical);
            if (stored_logical != logical) {
              // found a match
              // std::cout << " found a match for " << sum << "\n";

              // we can't return here early, as there might be a smaller match
              // down the line see LexicographicalEdgeCaseTest in
              // linalg_test.cpp
              if (result == 0 || result > stored_num_faults + size) {
                result = stored_num_faults + size;
              }
              if (result >= max_distance) {
                pb.done();
                return true;
              }

            } else if (size < stored_num_faults) {
              cache.insert(std::make_pair(sum, size ^ (128 * logical)));
            }
          } else {
            cache.insert(std::make_pair(sum, size ^ (128 * logical)));
          }
          combo_counter[size]++;
          pb.progress();
          return false;
        });
    if (result > 0) {
      pb.done();
      return result;
    }
  }
  pb.done();
  return result;
}

// Generates a lookup table from syndrome to logical class based on an initial
// set of single fault syndromes
template <int NUM_BITS, int NUM_COLS>
static inline tsl::sparse_map<std::bitset<NUM_BITS - 1>, uint8_t>
generate_lookup_table(Matrix<GF2, NUM_BITS, NUM_COLS> m,
                      unsigned int max_fault_size, bool verbose = true) {
  size_t c = m.cols();
  size_t r = m.rows();
  tsl::sparse_map<std::bitset<NUM_BITS - 1>, uint8_t> cache;

  std::unordered_set<std::bitset<NUM_BITS - 1>> unique_cols;
  std::vector<std::bitset<NUM_BITS - 1>> cols;
  cols.reserve(c);
  std::vector<bool> logicals;
  logicals.reserve(c);

  // quick check for the "zero column"
  for (size_t i = 0; i < c; i++) {
    if (m.col(i).count() == 1 && m.col(i)[r - 1] == 1) {
      throw std::logic_error("Column " + std::to_string(i) +
                             " is all zero column with the logical bit set.");
    }
  }

  for (size_t i = 0; i < c; i++) {
    std::bitset<NUM_BITS - 1> col(0);
    for (size_t j = 0; j < r - 1; j++) {
      if (m.coeff(j, i)) {
        col.set(j);
      }
    }

    if (unique_cols.find(col) == unique_cols.end()) {
      unique_cols.insert(col);
      bool logical = m.coeff(r - 1, i);
      // std::cout << pretty_str(col) << (logical ? "1" : "_") << "\n";
      cols.emplace_back(col);
      logicals.emplace_back(logical);
    }
  }

  long long total = 0;
  for (size_t t = 1; t <= max_fault_size; t++) {
    total += n_choose_k(cols.size(), t);
  }
  if (verbose) {
    std::cout << "total cols: " << NUM_COLS << "\n"
              << "unique cols: " << cols.size()
              << " searching through up to t=" << max_fault_size
              << " in total: " << N(total) << "\n";
  }
  std::unordered_map<size_t, long long> combo_counter;
  ProgressBar pb(total, [&combo_counter, &cache] {
    std::cout << "cache size: " << N(cache.size()) << "\n";
    std::cout << "Combination stats:\n";
    for (auto kv : combo_counter) {
      std::cout << "\t" << kv.first << ":" << N(kv.second) << "\n";
    }
  });
  pb.start();

  for (size_t t = 1; t <= max_fault_size; t++) {
    for_each_combination_with_stop(
        cols.size(), t,
        [&r, &t, &cols, &pb, &combo_counter, &logicals, &cache,
         &max_fault_size](int const *inds, int size) {
          std::bitset<NUM_BITS - 1> sum(0);
          bool logical = false;
          for (int i = 1; i <= size; i++) {
            sum ^= cols[inds[i]];
            logical ^= logicals[inds[i]];
          }
          // std::cout << ints_to_str(inds + 1, size, ",") << " | " << sum <<
          // "|"
          // << logical << "\n";
          bool found = cache.find(sum) != cache.end();
          if (found) {
            int stored = cache.at(sum);
            bool stored_logical = stored >> 7 & 1;
            int stored_num_faults = stored ^ (128 * stored_logical);
            if (stored_logical != logical) {
              throw std::logic_error(
                  "Unexpected small fault combination during cache generation "
                  "that results in a logical error.");
            }
            if (size < stored_num_faults) {
              cache.insert({sum, size ^ (128 * logical)});
            }
          } else {
            cache.insert({sum, size ^ (128 * logical)});
          }
          combo_counter[size]++;
          pb.progress();
          return false;
        });
  }
  pb.done();
  return cache;
}

// returns the first minimum weight vector in the nullspace of the matrix that
// flips the logical bit at the end
template <int NUM_BITS, int NUM_COLS>
static inline std::vector<Matrix<GF2, 1, Dynamic>>
find_in_nullspace_logical(Matrix<GF2, NUM_BITS, NUM_COLS> m,
                          unsigned int num_sample = 1) {
  size_t c = m.cols();
  size_t r = m.rows();
  std::vector<Matrix<GF2, 1, Dynamic>> results;
  results.reserve(num_sample);

  std::bitset<NUM_BITS> cols[NUM_COLS];
  for (size_t i = 0; i < c; i++) {
    if (m.col(i).count() == 1 && m.col(i)[r - 1] == 1) {
      Matrix<GF2, 1, Dynamic> result(c);
      result.setZero();
      result[i] = 1;
      results.emplace_back(result);
    }
    std::bitset<NUM_BITS> col(0);
    for (size_t j = 0; j < r; j++) {
      if (m.coeff(j, i)) {
        col.set(j);
      }
    }
    cols[i] = col;
  }

  std::unordered_map<std::bitset<NUM_BITS>, std::vector<int>> cache;

  for (size_t t = 1; t <= c; t++) {
    if (results.size() == num_sample) {
      return results;
    }
    for_each_combination_with_stop(
        c, t,
        [&c, &r, &t, &cols, &cache, &results, &num_sample](int const *inds,
                                                           int size) -> bool {
          Matrix<GF2, 1, Dynamic> result(c);
          result.setZero();
          std::bitset<NUM_BITS> sum(0);
          std::vector<int> val;
          val.reserve(size);
          for (int i = 1; i <= size; i++) {

            sum ^= cols[inds[i]];
            val.emplace_back(inds[i]);
          }
          sum.flip(r - 1);
          if (cache.find(sum) != cache.end()) {
            // found a match
            for (int idx : cache.at(sum)) {
              result[idx] += 1;
            }

            for (int idx : val) {
              result[idx] += 1;
            }
            results.emplace_back(result);

            if (results.size() == num_sample) {
              return true;
            }
          }
          sum.flip(r - 1);
          cache[sum] = val;
          return false;
        });
  }
  return results;
}

} // namespace codez
#endif // STEANE_LINALG_H
