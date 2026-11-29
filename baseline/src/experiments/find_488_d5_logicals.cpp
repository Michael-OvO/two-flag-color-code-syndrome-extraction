

#include "../error_correction/lut_decoder.h"
#include "../lib/config.h"
#include "../lib/flags.h"
#include "../lib/format.h"
#include "../lib/linalg.h"
#include "../schema/schema.h"
#include <algorithm>
#include <bitset>
#include <fstream>
#include <iostream>
#include <set>
#include <unordered_map>
#include <vector>

using namespace Eigen;
using namespace codez;
using namespace codez;
using namespace std;

void find_logicals_with_g8_overlap(Matrix<GF2, Dynamic, Dynamic> h,
                                   vector<uint32_t> g8, int wanted_g8_overlap) {
  cout << "Logicals of weight 5 with overlap " << wanted_g8_overlap << "\n";
  Eigen::Matrix<GF2, 1, 17> logical;
  logical.setZero();
  logical[0] = 1;
  logical[1] = 1;
  logical[4] = 1;
  logical[8] = 1;
  logical[12] = 1;

  vector<std::tuple<vector<int>, std::string>> logicals{};

  set<std::string> overlaps{};

  // cout << (num_l5_logicals) << ".\t" << pretty_str(logical) << "\n\n";
  for (int t = 1; t <= 8; t++) {
    for_each_combination(
        8, t,
        [&h, &logical, &g8, &wanted_g8_overlap, &logicals,
         &overlaps](int const *gens, int size) -> bool {
          Eigen::Matrix<GF2, 1, 17> stabilizer;
          stabilizer.setZero();
          for (int i = 1; i <= size; i++) {
            stabilizer = stabilizer + h.row(gens[i]);
          }

          auto new_logical = logical + stabilizer;

          if (new_logical.count() == 5) {
            int g8_support_size = 0;
            std::string overlap = "";
            vector<int> overlap_indices{};
            for (auto idx : g8) {
              if (new_logical[idx] == 1) {
                g8_support_size++;
                overlap += "1";
                overlap_indices.push_back(idx);
              } else {
                overlap += "_";
              }
            }
            std::sort(overlap_indices.begin(), overlap_indices.end());
            // we don't want to repeat overlaps, there are
            // multiple strings that have the same overlap with
            // g8 but differ in their support of g8
            if (g8_support_size == wanted_g8_overlap &&
                !overlaps.contains(overlap)) {
              logicals.push_back({overlap_indices, pretty_str(new_logical)});
              overlaps.insert(overlap);
            }
          }

          return true;
        });
  }

  std::sort(logicals.begin(), logicals.end());
  for (auto [overlap, logical] : logicals) {
    cout << logical << "\n";
  }
}

void find_the_d5_488_logicals() {

  vector<uint32_t> g8{2, 6, 14, 9, 3, 10, 13, 5};

  auto parity = new OrderedParityCheckMatrix(
      std::vector<std::vector<uint32_t>>{{{0, 1, 3, 2},
                                          {0, 2, 5, 4},
                                          {4, 5, 9, 8},
                                          {8, 9, 13, 12},
                                          {7, 16, 15, 11},
                                          {6, 7, 11, 10},
                                          {10, 11, 15, 14},
                                          g8}});
  auto h = parity->dense_parity_check_matrix();
  cout << "Parity check matrix:\n";
  cout << pretty_str(h) << "\n";

  find_logicals_with_g8_overlap(h, g8, 4);
  find_logicals_with_g8_overlap(h, g8, 2);
}

int main() {

  find_the_d5_488_logicals();
  return 0;
}