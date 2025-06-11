///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 03/08/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#ifndef CODEZ_LUT_DECODER_H
#define CODEZ_LUT_DECODER_H

#include "../lib/flags.h"
#include "../lib/format.h"
#include "../lib/gf2.h"
#include "decoder.h"

#include <Eigen/Dense>
#include <bitset>
#include <cassert>
#include <cmath>
#include <fstream>
#include <iostream>
#include <tsl/sparse_map.h>
#include <vector>

using namespace Eigen;
using namespace std;
using namespace codez;

namespace codez {

template <int N_DATA>
void write_to_file(std::string filename,
                   tsl::sparse_map<std::bitset<N_DATA>, uint8_t> effects) {
  std::ofstream out;
  std::streamsize bytes_per_entry = std::ceil((double)N_DATA / 8 + 1);
  out.open(filename.c_str(),
           std::ios::out | std::ios::trunc | std::ios::binary);

  for (auto kv : effects) {
    auto bytes = new char[bytes_per_entry];

    for (int i = 0; i < bytes_per_entry - 1; i++) {
      bytes[i] = 0;
      for (int b = i * 8; b < min(N_DATA, (i + 1) * 8); b++) {
        bytes[i] ^= kv.first.test(b) << (b % 8);
      }
    }

    bytes[bytes_per_entry - 1] = kv.second;

    // std::cout << bytes_per_entry << " bytes per entry | "
    //           << pretty_str(kv.first) << " || "
    //           << pretty_str(std::bitset<8>(kv.second)) << "\n";

    out.write(bytes, bytes_per_entry);
  }
  out.close();
} // namespace codez

template <int N_DATA>
tsl::sparse_map<std::bitset<N_DATA>, uint8_t>
read_from_file(std::string filename) {
  tsl::sparse_map<std::bitset<N_DATA>, uint8_t> lookup_table;
  int bytes_per_entry = std::ceil((double)N_DATA / 8 + 1);
  std::streampos size;
  char *memblock;

  std::ifstream file(filename.c_str(),
                     std::ios::in | std::ios::binary | std::ios::ate);
  if (!file.is_open()) {
    throw std::logic_error((char *)("Unable to open " + filename).c_str());
  }
  size = file.tellg();

  std::cout << "LutDecoder cache size is " << N(size / bytes_per_entry) << " "
            << bytes_per_entry << "-byte entries. Loading...\n";
  std::cout.flush();

  assert(size % bytes_per_entry == (size_t)0);
  memblock = new char[size];
  file.seekg(0, std::ios::beg);
  file.read(memblock, size);
  file.close();
  ProgressBar pb(size / bytes_per_entry, []() {});
  pb.start();
  long int i = 0;
  while (i < size) {
    std::bitset<N_DATA> syn_flag(0);
    for (int k = 0; k < bytes_per_entry - 1; k++) {
      for (int b = k * 8; b < min(N_DATA, (k + 1) * 8); b++) {
        syn_flag.set(b, ((memblock + i)[k] >> (b % 8)) & 1);
      }
    }
    auto kv =
        std::make_pair(syn_flag, (uint8_t)(memblock + i)[bytes_per_entry - 1]);

    lookup_table.insert(kv);

    // std::cout << bytes_per_entry << " bytes per entry | "
    //           << pretty_str(kv.first) << " || "
    //           << pretty_str(std::bitset<8>(kv.second)) << "\n";
    i += bytes_per_entry;
    pb.progress();
  }
  std::cout << "Cache initialized from file.\n";
  pb.done();
  delete[] memblock;
  return lookup_table;
}

template <typename T>
static inline std::string css_syn_flag_str(std::vector<T> vec, int blocksize) {
  std::vector<T> syn;
  std::vector<T> flags;
  for (size_t i = 0; i < vec.size(); i++) {
    if (i % 2 == 0) {
      syn.emplace_back(vec[i]);
    } else {
      flags.emplace_back(vec[i]);
    }
  }
  return pretty_blocks(syn.begin(), syn.end(), blocksize) + "\n" +
         pretty_blocks(flags.begin(), flags.end(), blocksize);
}

class StrongCSSSyndromeBitLayout {
public:
  virtual bool is_generator_bit(int i) = 0;
  virtual int generator_bit_index(int i) = 0;
  virtual bool single_axis_syn_bit(int i, vector<bool> syn, bool x) = 0;
};

class SingleFlagSyndromeBitLayout : public StrongCSSSyndromeBitLayout {
  virtual bool is_generator_bit(int i) { return i % 2 == 0; }
  virtual int generator_bit_index(int i) {
    assert(is_generator_bit(i));
    return i / 2;
  }
  virtual bool single_axis_syn_bit(int i, vector<bool> syn, bool x) {
    int flag_offset = x ? (syn.size() / 2) : 0;
    int syn_offset = x ? 0 : (syn.size() / 2);

    if (is_generator_bit(i)) {
      return syn[i + syn_offset];
    } else {
      return syn[i + flag_offset];
    }
  }
};

class BareAncillaSyndromeBitLayout : public StrongCSSSyndromeBitLayout {
  virtual bool is_generator_bit(int i) { return true; }
  virtual int generator_bit_index(int i) { return i; }
  virtual bool single_axis_syn_bit(int i, vector<bool> syn, bool x) {
    int syn_offset = x ? 0 : (syn.size() / 2);
    return syn[i + syn_offset];
  }
};

// Strong CSS lookup table decoder
template <int N_GENS, int N_DATA, int N_EFF_ROWS, int N_EFF_COLS>
class StrongCSSLutDecoder : public SpaceDecoder<N_DATA> {
public:
  StrongCSSLutDecoder(Matrix<GF2, N_GENS, N_DATA> h,
                      Matrix<GF2, N_EFF_ROWS, N_EFF_COLS> h_eff, int t,
                      int mim_search_distance, std::string filename = "",
                      StrongCSSSyndromeBitLayout *syndromeBitLayout =
                          new SingleFlagSyndromeBitLayout())
      : n_gens(N_GENS), blocksize(N_DATA), canonicals(),
        mim(mim_search_distance > 0), syndromeBitLayout(syndromeBitLayout) {

    Matrix<GF2, N_DATA, N_GENS> pinv = pseudoinverse(h);

    for (int i = 0; i < n_gens; i++) {
      bitset<2 * N_DATA> canonical_x(0);
      bitset<2 * N_DATA> canonical_z(0);
      for (int j = 0; j < blocksize; j++) {
        if (pinv(j, i)) {
          canonical_x.set(j);
          canonical_z.set(j + blocksize);
        }
      }
      canonicals[i] = canonical_x;
      canonicals[i + n_gens] = canonical_z;
    }
    if (filename != "") {
      lookup_table = read_from_file<N_EFF_ROWS - 1>(filename);
    } else {
      lookup_table = generate_lookup_table(h_eff, t);
    }

    if (mim) {
      auto mim_lookup = generate_lookup_table(h_eff, mim_search_distance);
      mim_search_space.reserve(mim_lookup.size());
      for (auto kv : mim_lookup) {
        mim_search_space.emplace_back(kv);
      }
      struct {
        bool
        operator()(std::pair<std::bitset<N_EFF_ROWS - 1>, uint8_t> a,
                   std::pair<std::bitset<N_EFF_ROWS - 1>, uint8_t> b) const {
          return (a.second & 127) < (b.second & 127);
        }
      } fault_size_ordering;
      std::sort(mim_search_space.begin(), mim_search_space.end(),
                fault_size_ordering);
    }
  }

  std::bitset<2 * N_DATA> recovery(std::vector<bool> syn) {
    std::bitset<2 * N_DATA> op(0);
    bool trivial = true;

    for (auto b : syn) {
      if (b) {
        trivial = false;
      }
    }
    if (trivial) {
      return op;
    }

    op ^= syndrome_recovery(syn, true);
    op ^= syndrome_recovery(syn, false);

    return op;
  }

  std::bitset<2 * N_DATA> syndrome_recovery(std::vector<bool> syn, bool x) {
    std::bitset<N_EFF_ROWS - 1> syn_bs(0);
    std::bitset<2 * N_DATA> op(0);
    int canonical_offset = x ? n_gens : 0;
    int op_offset = x ? blocksize : 0;

    for (int i = 0; i < N_EFF_ROWS - 1; i++) {
      syn_bs[i] = syndromeBitLayout->single_axis_syn_bit(i, syn, x);
      if (syndromeBitLayout->is_generator_bit(i) && syn_bs[i]) {
        op ^= canonicals[syndromeBitLayout->generator_bit_index(i) +
                         canonical_offset];
      }
    }

    bool found = lookup_table.find(syn_bs) != lookup_table.end();

    bool path_logical = false;

    if (!found && mim) {
      for (auto syn_log : mim_search_space) {

        if (lookup_table.find(syn_bs ^ syn_log.first) != lookup_table.end()) {
          found = true;
          path_logical = syn_log.second >> 7 & 1;
          syn_bs ^= syn_log.first;
          break;
        }
      }
    }

    if (found && (lookup_table.at(syn_bs) >> 7 & 1) ^ path_logical) {
      for (int i = op_offset; i < blocksize + op_offset; i++) {
        op.flip(i);
      }
    }
    return op;
  }

private:
  tsl::sparse_map<std::bitset<N_EFF_ROWS - 1>, uint8_t> lookup_table;
  std::vector<std::pair<std::bitset<N_EFF_ROWS - 1>, uint8_t>> mim_search_space;
  int n_gens;
  int blocksize;
  std::array<std::bitset<2 * N_DATA>, 2 * N_GENS> canonicals;
  bool mim;
  StrongCSSSyndromeBitLayout *syndromeBitLayout;
};
} // namespace codez
#endif