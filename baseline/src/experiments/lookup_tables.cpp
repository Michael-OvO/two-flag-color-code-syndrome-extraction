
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
#include <unordered_map>

using namespace Eigen;
using namespace codez;
using namespace codez;
using namespace std;

void generate_stl2_lookup_table() {
  Matrix<GF2, 24, 49> h;
  h.setZero();

  SyndromeMeasurerWithSchema schema(
      resolveConfigFilePath("stl2_star_ordering.json"));
  auto ordering = schema.sparse_parity_with_ordering();
  for (size_t row = 0; row < ordering.size(); row++) {
    for (auto q : ordering[row]) {
      h(row, q) = 1;
    }
  }

  Matrix<GF2, 49, 241> h_eff =
      effective_parity_single_flag<24, 49, 168>(h, ordering);

  tsl::sparse_map<std::bitset<48>, uint8_t> lut =
      generate_lookup_table(h_eff, 4);

  std::cout << "Writing file...\n";
  codez::write_to_file<48>("stl2.dat", lut);
  std::cout << "Success!\n";
}

void generate_tccd9_lookup_table() {

  SyndromeMeasurerWithSchema schema(resolveConfigFilePath("tccd9-schema.json"));
  auto ordering = schema.sparse_parity_with_ordering();
  auto h = schema.dense_parity_check_matrix();
  auto h_eff = effective_parity_single_flag<30, 61, 216>(h);

  auto lut = generate_lookup_table(h_eff, 4);

  std::cout << "Writing file...\n";
  codez::write_to_file<60>("tccd9.dat", lut);
  std::cout << "Success!\n";
}

int main() {

  generate_stl2_lookup_table();
  generate_tccd9_lookup_table();
  return 0;
}
