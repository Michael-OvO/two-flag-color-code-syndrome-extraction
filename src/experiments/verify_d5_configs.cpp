// Verification executable for d5_best_configs_twist.csv
// Uses double-flag effective parity matrix to verify distance-5 configurations

#include "../lib/flags.h"
#include "../lib/format.h"
#include "../lib/linalg.h"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <regex>
#include <sstream>
#include <string>
#include <vector>

using namespace Eigen;
using namespace codez;
using namespace std;

// Parse a JSON-style array string like "[0, 2]" into a vector<int>
vector<int> parse_int_array(const string& s) {
  vector<int> result;
  regex num_regex("\\d+");
  auto nums_begin = sregex_iterator(s.begin(), s.end(), num_regex);
  auto nums_end = sregex_iterator();
  for (auto it = nums_begin; it != nums_end; ++it) {
    result.push_back(stoi(it->str()));
  }
  return result;
}

// Parse a JSON-style array string like "[0, 3, 1, 5, 2, 4, 7, 6]" into a vector<uint32_t>
vector<uint32_t> parse_uint_array(const string& s) {
  vector<uint32_t> result;
  regex num_regex("\\d+");
  auto nums_begin = sregex_iterator(s.begin(), s.end(), num_regex);
  auto nums_end = sregex_iterator();
  for (auto it = nums_begin; it != nums_end; ++it) {
    result.push_back(static_cast<uint32_t>(stoi(it->str())));
  }
  return result;
}

// Parse CSV line into fields, handling quoted strings
vector<string> parse_csv_line(const string& line) {
  vector<string> fields;
  string field;
  bool in_quotes = false;

  for (size_t i = 0; i < line.size(); i++) {
    char c = line[i];
    if (c == '"') {
      in_quotes = !in_quotes;
    } else if (c == ',' && !in_quotes) {
      fields.push_back(field);
      field.clear();
    } else {
      field += c;
    }
  }
  fields.push_back(field);  // Last field
  return fields;
}

// The 4.8.8 code structure for d5:
// 7 weight-4 stabilizers + 1 weight-8 stabilizer on 17 qubits
// We analyze the full code with single flags on weight-4 and double flags on weight-8

int verify_single_config(
    const vector<int>& flag1_gaps,
    const vector<int>& flag2_gaps,
    const vector<uint32_t>& cnot_order,
    int twist_gap,
    int expected_distance,
    bool verbose = false) {

  if (verbose) {
    cout << "Configuration:\n";
    cout << "  flag1_gaps: [" << flag1_gaps[0] << ", " << flag1_gaps[1] << "]\n";
    cout << "  flag2_gaps: [" << flag2_gaps[0] << ", " << flag2_gaps[1] << "]\n";
    cout << "  cnot_order: [";
    for (size_t i = 0; i < cnot_order.size(); i++) {
      cout << cnot_order[i];
      if (i < cnot_order.size() - 1) cout << ", ";
    }
    cout << "]\n";
    cout << "  twist_gap: " << twist_gap << "\n";
  }

  // Build the effective parity matrix for the full 4.8.8 code
  auto h_eff = effective_parity_488_d5(cnot_order, flag1_gaps, flag2_gaps, twist_gap);

  if (verbose) {
    cout << "\nEffective parity matrix H_eff (" << h_eff.rows() << " x " << h_eff.cols() << "):\n";
    cout << pretty_str(h_eff) << "\n";
  }

  // H_eff is 18 x 80:
  // - 18 rows = 8 syndromes + 9 flags + 1 logical
  // - 80 cols = 17 data + 9 flag meas + 54 circuit faults

  // Convert dynamic matrix to fixed size for spark_logical
  // spark_logical<NUM_BITS, NUM_COLS> expects NUM_BITS = rows, NUM_COLS = cols
  Matrix<GF2, 18, 80> h_eff_fixed = h_eff;

  // Compute the distance using spark_logical
  // spark_logical finds minimum weight fault combination causing logical error
  int distance = spark_logical<18, 80>(h_eff_fixed, expected_distance + 1, verbose);

  if (verbose) {
    cout << "\nComputed distance: " << distance << "\n";
    cout << "Expected distance: " << expected_distance << "\n";
    cout << (distance == expected_distance ? "PASS" : "FAIL") << "\n";
  }

  return distance;
}

int main(int argc, char* argv[]) {
  string csv_path = "d5_best_configs_twist.csv";
  string output_path = "";
  int max_rows = -1;  // Default: all rows
  bool verbose = false;
  bool filter_d5 = false;

  // Simple argument parsing
  for (int i = 1; i < argc; i++) {
    string arg = argv[i];
    if (arg == "-v" || arg == "--verbose") {
      verbose = true;
    } else if (arg == "-n" && i + 1 < argc) {
      max_rows = stoi(argv[++i]);
    } else if (arg == "-f" && i + 1 < argc) {
      csv_path = argv[++i];
    } else if (arg == "-o" && i + 1 < argc) {
      output_path = argv[++i];
    } else if (arg == "--filter-d5") {
      filter_d5 = true;
    } else if (arg == "-h" || arg == "--help") {
      cout << "Usage: " << argv[0] << " [-v] [-n NUM_ROWS] [-f CSV_PATH] [-o OUTPUT_PATH] [--filter-d5]\n";
      cout << "  -v, --verbose    Verbose output\n";
      cout << "  -n NUM_ROWS      Number of rows to verify (default: all)\n";
      cout << "  -f CSV_PATH      Path to CSV file (default: d5_best_configs_twist.csv)\n";
      cout << "  -o OUTPUT_PATH   Output file for verified configs\n";
      cout << "  --filter-d5      Only output configs that achieve distance 5\n";
      return 0;
    }
  }

  if (max_rows == -1) {
    cout << "Verifying all configurations from " << csv_path << "\n";
  } else {
    cout << "Verifying " << max_rows << " configurations from " << csv_path << "\n";
  }
  if (filter_d5) {
    cout << "Filtering for distance-5 configurations only\n";
  }
  if (!output_path.empty()) {
    cout << "Output file: " << output_path << "\n";
  }
  cout << "\n";

  ifstream file(csv_path);
  if (!file.is_open()) {
    cerr << "Error: Could not open " << csv_path << "\n";
    return 1;
  }

  ofstream outfile;
  if (!output_path.empty()) {
    outfile.open(output_path);
    if (!outfile.is_open()) {
      cerr << "Error: Could not open output file " << output_path << "\n";
      return 1;
    }
    // Write header
    outfile << "flag1_gaps,flag2_gaps,cnot_order,twist_gap,computed_distance\n";
  }

  string line;
  // Skip header
  getline(file, line);

  int row = 0;
  int total_processed = 0;
  int d5_count = 0;
  map<int, int> distance_counts;

  while (getline(file, line)) {
    if (max_rows != -1 && row >= max_rows) break;

    auto fields = parse_csv_line(line);

    if (fields.size() < 7) {
      cerr << "Warning: Skipping malformed row " << row << "\n";
      row++;
      continue;
    }

    // Parse fields
    // job_id, config_index, flag1_gaps, flag2_gaps, cnot_order, twist_gap, distance, ...
    auto flag1_gaps = parse_int_array(fields[2]);
    auto flag2_gaps = parse_int_array(fields[3]);
    auto cnot_order = parse_uint_array(fields[4]);

    int twist_gap = -1;
    if (!fields[5].empty()) {
      twist_gap = stoi(fields[5]);
    }

    int expected_distance = stoi(fields[6]);

    if (verbose) {
      cout << "=== Row " << row << " ===\n";
    }

    int computed_distance = verify_single_config(
        flag1_gaps, flag2_gaps, cnot_order, twist_gap, expected_distance, verbose);

    distance_counts[computed_distance]++;
    total_processed++;

    if (computed_distance == 5) {
      d5_count++;
      if (!output_path.empty()) {
        // Write to output file
        outfile << "\"[" << flag1_gaps[0] << ", " << flag1_gaps[1] << "]\",";
        outfile << "\"[" << flag2_gaps[0] << ", " << flag2_gaps[1] << "]\",";
        outfile << "\"[";
        for (size_t i = 0; i < cnot_order.size(); i++) {
          outfile << cnot_order[i];
          if (i < cnot_order.size() - 1) outfile << ", ";
        }
        outfile << "]\",";
        outfile << twist_gap << ",";
        outfile << computed_distance << "\n";
      }
      if (!filter_d5 || verbose) {
        cout << "Row " << row << ": DISTANCE 5 found!\n";
      }
    } else if (!filter_d5) {
      cout << "Row " << row << ": distance=" << computed_distance << "\n";
    }

    // Progress update every 1000 rows
    if (row % 1000 == 0 && row > 0) {
      cout << "Progress: " << row << " rows processed, " << d5_count << " distance-5 found\n";
    }

    row++;
  }

  cout << "\n=== Summary ===\n";
  cout << "Total processed: " << total_processed << "\n";
  cout << "Distance-5 configs: " << d5_count << "\n";
  cout << "\nDistance distribution:\n";
  for (auto& kv : distance_counts) {
    cout << "  Distance " << kv.first << ": " << kv.second << " ("
         << (100.0 * kv.second / total_processed) << "%)\n";
  }

  if (!output_path.empty()) {
    outfile.close();
    cout << "\nDistance-5 configs written to: " << output_path << "\n";
  }

  return 0;
}
