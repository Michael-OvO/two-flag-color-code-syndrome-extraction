// Configuration Search - C++ Implementation
// Enumerates CNOT+flag configurations for concatenated Steane codes.
// Supports multiple code distances (D5, D7, D9) via --distance parameter.
//
// Configuration space (same for all distances):
// - 714 flag pairs (630 standard + 84 intersecting with twist)
// - 40,320 CNOT orderings (8!)
// - Total: 28,788,480 configurations
//
// Usage:
//   ./config_search --distance 5 --job-id 0 --total-jobs 400 --output-dir /path/to/results
//   ./config_search --distance 7 --job-id 0 --total-jobs 400 --output-dir /path/to/results
//   ./config_search --distance 9 --job-id 0 --total-jobs 400 --output-dir /path/to/results
//
// For SLURM:
//   ./config_search --distance 7 --job-id $SLURM_ARRAY_TASK_ID --total-jobs 400 \
//       --output-dir /hpc/group/brownlab/results

#include "../lib/code_definitions.h"
#include "../lib/format.h"
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <string>
#include <tclap/CmdLine.h>
#include <vector>

using namespace Eigen;
using namespace codez;
using namespace std;

// ============================================================================
// DATA STRUCTURES
// ============================================================================

struct FlagPlacement {
  int start;
  int end;
};

struct FlagPairConfig {
  FlagPlacement flag1;
  FlagPlacement flag2;
  int twist_gap;  // -1 for standard, gap number for twisted
};

struct ConfigParams {
  vector<int> flag1_gaps;
  vector<int> flag2_gaps;
  vector<uint32_t> cnot_order;
  int twist_gap;
};

// ============================================================================
// CONFIGURATION GENERATION (distance-independent)
// ============================================================================

// Generate all 36 single flag placements: C(9,2)
vector<FlagPlacement> generate_single_flag_placements() {
  vector<FlagPlacement> placements;
  placements.reserve(NUM_FLAG_PLACEMENTS);

  for (int start = 0; start < NUM_GAPS; start++) {
    for (int end = start + 1; end < NUM_GAPS; end++) {
      placements.push_back({start, end});
    }
  }
  return placements;
}

// Generate all 630 standard flag pairs: C(36,2)
vector<FlagPairConfig>
generate_standard_flag_pairs(const vector<FlagPlacement> &single_placements) {
  vector<FlagPairConfig> pairs;
  pairs.reserve(NUM_STANDARD_PAIRS);

  size_t n = single_placements.size();
  for (size_t i = 0; i < n; i++) {
    for (size_t j = i + 1; j < n; j++) {
      pairs.push_back({single_placements[i], single_placements[j], -1});
    }
  }
  return pairs;
}

// Generate all 84 intersecting flag pairs: C(9,3)
vector<FlagPairConfig> generate_intersecting_flag_pairs() {
  vector<FlagPairConfig> pairs;
  pairs.reserve(NUM_INTERSECTING_PAIRS);

  for (int a = 0; a < NUM_GAPS; a++) {
    for (int b = a + 1; b < NUM_GAPS; b++) {
      for (int c = b + 1; c < NUM_GAPS; c++) {
        pairs.push_back({{a, b}, {b, c}, b});
      }
    }
  }
  return pairs;
}

// Generate all 714 flag pair configurations
vector<FlagPairConfig> generate_all_flag_pairs() {
  auto single_placements = generate_single_flag_placements();
  auto standard_pairs = generate_standard_flag_pairs(single_placements);
  auto intersecting_pairs = generate_intersecting_flag_pairs();

  vector<FlagPairConfig> all_pairs;
  all_pairs.reserve(NUM_FLAG_PAIRS);
  all_pairs.insert(all_pairs.end(), standard_pairs.begin(), standard_pairs.end());
  all_pairs.insert(all_pairs.end(), intersecting_pairs.begin(), intersecting_pairs.end());

  return all_pairs;
}

// Generate nth permutation using factoradic decomposition
vector<uint32_t> nth_permutation(int n, int num_elements = 8) {
  vector<uint32_t> elements(num_elements);
  iota(elements.begin(), elements.end(), 0);

  vector<uint32_t> result;
  result.reserve(num_elements);

  vector<int> factorials(num_elements);
  factorials[0] = 1;
  for (int i = 1; i < num_elements; i++) {
    factorials[i] = factorials[i - 1] * i;
  }

  for (int i = num_elements - 1; i >= 0; i--) {
    int idx = n / factorials[i];
    n %= factorials[i];
    result.push_back(elements[idx]);
    elements.erase(elements.begin() + idx);
  }

  return result;
}

// ============================================================================
// CONFIGURATION INDEXING
// ============================================================================

ConfigParams get_config_from_index(long long config_idx,
                                   const vector<FlagPairConfig> &all_flag_pairs) {
  int pair_idx = config_idx / NUM_CNOT_PERMS;
  int cnot_idx = config_idx % NUM_CNOT_PERMS;

  const auto &pair = all_flag_pairs[pair_idx];
  auto cnot_order = nth_permutation(cnot_idx);

  return {{pair.flag1.start, pair.flag1.end},
          {pair.flag2.start, pair.flag2.end},
          cnot_order,
          pair.twist_gap};
}

// ============================================================================
// JOB MANAGEMENT
// ============================================================================

struct JobRange {
  long long start;
  long long end;
  long long count;
};

JobRange get_job_range(int job_id, int total_jobs) {
  long long configs_per_job = (TOTAL_CONFIGS + total_jobs - 1) / total_jobs;
  long long start = static_cast<long long>(job_id) * configs_per_job;
  long long end = min(start + configs_per_job, TOTAL_CONFIGS);
  return {start, end, end - start};
}

// ============================================================================
// CSV OUTPUT
// ============================================================================

void write_csv_header(ofstream &file) {
  file << "job_id,config_index,flag1_gaps,flag2_gaps,cnot_order,twist_gap,distance\n";
}

void write_result_row(ofstream &file, int job_id, long long config_idx,
                      const ConfigParams &params, int distance) {
  file << job_id << "," << config_idx << ",\"["
       << params.flag1_gaps[0] << ", " << params.flag1_gaps[1] << "]\",\"["
       << params.flag2_gaps[0] << ", " << params.flag2_gaps[1] << "]\",\"[";
  for (size_t i = 0; i < params.cnot_order.size(); i++) {
    file << params.cnot_order[i];
    if (i < params.cnot_order.size() - 1)
      file << ", ";
  }
  file << "]\",";
  if (params.twist_gap >= 0) {
    file << params.twist_gap;
  }
  file << "," << distance << "\n";
}

// ============================================================================
// UTILITY
// ============================================================================

string format_duration(double seconds) {
  if (seconds < 60) {
    return to_string(static_cast<int>(seconds)) + "s";
  } else if (seconds < 3600) {
    int mins = static_cast<int>(seconds / 60);
    int secs = static_cast<int>(seconds) % 60;
    return to_string(mins) + "m " + to_string(secs) + "s";
  } else {
    int hours = static_cast<int>(seconds / 3600);
    int mins = (static_cast<int>(seconds) % 3600) / 60;
    return to_string(hours) + "h " + to_string(mins) + "m";
  }
}

// ============================================================================
// TEMPLATED CONFIGURATION SEARCH
// ============================================================================

template <typename CodeConfig>
int run_config_search(int job_id, int total_jobs, const string &output_dir,
                          int progress_interval) {
  // Generate all flag pair configurations
  cout << "Generating configuration space...\n";
  auto all_flag_pairs = generate_all_flag_pairs();
  cout << "Total flag pairs: " << all_flag_pairs.size() << "\n";

  if (all_flag_pairs.size() != NUM_FLAG_PAIRS) {
    cerr << "Error: Expected " << NUM_FLAG_PAIRS << " flag pairs, got "
         << all_flag_pairs.size() << "\n";
    return 1;
  }

  // Get this job's range
  auto range = get_job_range(job_id, total_jobs);

  cout << "================================================================\n";
  cout << CodeConfig::NAME << " CONFIG SEARCH - Job " << job_id
       << "/" << total_jobs << "\n";
  cout << "================================================================\n";
  cout << "Config range: " << range.start << " to " << range.end << "\n";
  cout << "Total configs for this job: " << range.count << "\n";
  cout << "Target distance: " << CodeConfig::TARGET_DISTANCE << "\n";

  // Open output file
  string output_file =
      output_dir + "/" + string(CodeConfig::OUTPUT_PREFIX) + "_job_" +
      (job_id < 100 ? (job_id < 10 ? "00" : "0") : "") + to_string(job_id) +
      ".csv";
  ofstream out(output_file);
  if (!out.is_open()) {
    cerr << "Error: Could not open output file: " << output_file << "\n";
    return 1;
  }
  write_csv_header(out);

  // Process configurations
  cout << "\nProcessing configurations...\n";

  long long processed = 0;
  int target_count = 0;
  map<int, int> distance_counts;
  auto start_time = chrono::high_resolution_clock::now();

  for (long long idx = range.start; idx < range.end; idx++) {
    // Get configuration parameters
    auto params = get_config_from_index(idx, all_flag_pairs);

    // Compute H_eff and distance using config-specific functions
    auto h_eff = CodeConfig::compute_h_eff(
        params.cnot_order, params.flag1_gaps, params.flag2_gaps, params.twist_gap);
    int distance = CodeConfig::compute_distance(h_eff);

    // Track statistics
    distance_counts[distance]++;

    // Output configurations meeting target distance
    if (distance >= CodeConfig::TARGET_DISTANCE) {
      target_count++;
      write_result_row(out, job_id, idx, params, distance);
    }

    processed++;

    // Progress reporting
    if (processed % progress_interval == 0) {
      auto now = chrono::high_resolution_clock::now();
      double elapsed = chrono::duration<double>(now - start_time).count();
      double rate = processed / elapsed;
      double eta = (range.count - processed) / rate;

      cout << "Progress: " << processed << "/" << range.count << " ("
           << fixed << setprecision(1) << (100.0 * processed / range.count)
           << "%)"
           << " | Rate: " << setprecision(1) << rate << "/s"
           << " | D>=" << CodeConfig::TARGET_DISTANCE << " found: " << target_count
           << " | ETA: " << format_duration(eta) << "\n";
    }
  }

  out.close();

  // Final summary
  auto end_time = chrono::high_resolution_clock::now();
  double total_time = chrono::duration<double>(end_time - start_time).count();

  cout << "\n================================================================\n";
  cout << "JOB " << job_id << " COMPLETE\n";
  cout << "================================================================\n";
  cout << "Configs processed: " << processed << "\n";
  cout << "Distance>=" << CodeConfig::TARGET_DISTANCE << " found: " << target_count << "\n";
  cout << "Total time: " << format_duration(total_time) << "\n";
  cout << "Average rate: " << fixed << setprecision(1)
       << (processed / total_time) << " configs/s\n";
  cout << "Output: " << output_file << "\n";

  cout << "\nDistance distribution:\n";
  for (auto &kv : distance_counts) {
    cout << "  Distance " << kv.first << ": " << kv.second << " (" << fixed
         << setprecision(2) << (100.0 * kv.second / processed) << "%)\n";
  }

  return 0;
}

// ============================================================================
// MAIN
// ============================================================================

int main(int argc, char **argv) {
  try {
    TCLAP::CmdLine cmd("Configuration Search - Concatenated Steane Codes", ' ', "2.0");

    TCLAP::ValueArg<int> distanceArg("d", "distance",
                                     "Code distance (5, 7, or 9)", true, 5, "int");
    TCLAP::ValueArg<int> jobIdArg("j", "job-id",
                                  "SLURM job ID (0 to total-jobs-1)", true, 0, "int");
    TCLAP::ValueArg<int> totalJobsArg("t", "total-jobs",
                                      "Total number of SLURM jobs", false, 400, "int");
    TCLAP::ValueArg<string> outputDirArg("o", "output-dir",
                                         "Output directory for CSV files", false, ".", "string");
    TCLAP::ValueArg<int> progressIntervalArg("p", "progress-interval",
                                             "Progress reporting interval", false, 5000, "int");

    cmd.add(distanceArg);
    cmd.add(jobIdArg);
    cmd.add(totalJobsArg);
    cmd.add(outputDirArg);
    cmd.add(progressIntervalArg);

    cmd.parse(argc, argv);

    int distance = distanceArg.getValue();
    int job_id = jobIdArg.getValue();
    int total_jobs = totalJobsArg.getValue();
    string output_dir = outputDirArg.getValue();
    int progress_interval = progressIntervalArg.getValue();

    // Validate job ID
    if (job_id < 0 || job_id >= total_jobs) {
      cerr << "Error: job-id must be in [0, " << total_jobs - 1 << "]\n";
      return 1;
    }

    // Dispatch to appropriate template instantiation
    switch (distance) {
      case 5:
        return run_config_search<D5Config>(job_id, total_jobs, output_dir, progress_interval);
      case 7:
        return run_config_search<D7Config>(job_id, total_jobs, output_dir, progress_interval);
      case 9:
        return run_config_search<D9Config>(job_id, total_jobs, output_dir, progress_interval);
      default:
        cerr << "Error: Unsupported distance " << distance << ". Supported: 5, 7, 9\n";
        return 1;
    }

  } catch (TCLAP::ArgException &e) {
    cerr << "Error: " << e.error() << " for arg " << e.argId() << "\n";
    return 1;
  } catch (exception &e) {
    cerr << "Error: " << e.what() << "\n";
    return 1;
  }
}
