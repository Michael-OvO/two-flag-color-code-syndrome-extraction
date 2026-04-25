// Fast exact checker for two-flag schedules.
//
// The optional fingerprint path implements the reduced criterion:
//   min_{sigma,ell} rho_S(sigma,ell) + mu_d(sigma,1+ell) >= d.
//
// The default production path uses packed syndrome/flag/logical signatures and
// a below-distance meet-in-the-middle check. Unlike the original H_eff search
// path, it does not build the full effective parity matrix for each schedule.

#include "../lib/code_definitions.h"
#include "../lib/format.h"
#include "../lib/linalg.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cctype>
#include <cstdint>
#include <fstream>
#include <functional>
#include <iostream>
#include <map>
#include <numeric>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using namespace Eigen;
using namespace codez;
using namespace std;

namespace {

struct FlagPlacement {
  int start;
  int end;
};

struct FlagPairConfig {
  FlagPlacement flag1;
  FlagPlacement flag2;
  int twist_gap;
};

struct ConfigParams {
  vector<int> flag1_gaps;
  vector<int> flag2_gaps;
  vector<uint32_t> cnot_order;
  int twist_gap = -1;
};

struct CodeProfileBits {
  int distance = 0;
  int n_data = 0;
  int n_stabilizers = 0;
  int n_flags = 0;
  vector<vector<int>> stabilizers;
  vector<int> two_flag_indices;
  vector<uint64_t> h_rows;
  uint64_t logical_mask = 0;
};

struct Options {
  int distance = 5;
  string csv_path;
  string valid_out_path;
  bool use_csv = true;
  bool no_fingerprint = true;
  bool bit_mitm = true;
  bool compare_classic = false;
  bool ignore_expected_distance = false;
  int job_id = 0;
  long long max_rows = -1;
  long long start_row = 0;
  int stride = 1;
  long long start_config = 0;
  int progress_every = 1000;
  bool fail_fast = false;
};

struct CsvRow {
  long long source_row = 0;
  long long config_index = -1;
  ConfigParams params;
  int expected_distance = -1;
};

struct CheckResult {
  int clipped_distance = 0;
  bool preserves = false;
  size_t states_seen = 0;
};

struct FrameColumn {
  uint64_t data_mask = 0;
  uint32_t flag_mask = 0;
};

struct BitColumn {
  uint64_t signature = 0;
  bool logical = false;
};

struct BitCheckResult {
  int distance = 0;
  size_t unique_columns = 0;
};

struct BitVerifierContext {
  vector<uint8_t> recovery_logical;
  vector<BitColumn> fixed_columns;
};

vector<string> parse_csv_line(const string &line) {
  vector<string> fields;
  string field;
  bool in_quotes = false;
  for (char c : line) {
    if (c == '"') {
      in_quotes = !in_quotes;
    } else if (c == ',' && !in_quotes) {
      fields.push_back(field);
      field.clear();
    } else {
      field += c;
    }
  }
  fields.push_back(field);
  return fields;
}

string trim(string value) {
  auto is_space = [](unsigned char c) { return std::isspace(c); };
  value.erase(value.begin(),
              find_if(value.begin(), value.end(),
                      [&](unsigned char c) { return !is_space(c); }));
  value.erase(find_if(value.rbegin(), value.rend(),
                      [&](unsigned char c) { return !is_space(c); })
                  .base(),
              value.end());
  return value;
}

vector<int> parse_int_array(const string &s) {
  vector<int> result;
  regex num_regex("-?\\d+");
  for (auto it = sregex_iterator(s.begin(), s.end(), num_regex);
       it != sregex_iterator(); ++it) {
    result.push_back(stoi(it->str()));
  }
  return result;
}

vector<uint32_t> parse_uint_array(const string &s) {
  vector<uint32_t> result;
  regex num_regex("\\d+");
  for (auto it = sregex_iterator(s.begin(), s.end(), num_regex);
       it != sregex_iterator(); ++it) {
    result.push_back(static_cast<uint32_t>(stoul(it->str())));
  }
  return result;
}

unordered_map<string, int> header_index(const vector<string> &header) {
  unordered_map<string, int> index;
  for (size_t i = 0; i < header.size(); i++) {
    index[trim(header[i])] = static_cast<int>(i);
  }
  return index;
}

string field_or_empty(const vector<string> &fields,
                      const unordered_map<string, int> &header,
                      const string &name) {
  auto it = header.find(name);
  if (it == header.end() || it->second < 0 ||
      it->second >= static_cast<int>(fields.size())) {
    return "";
  }
  return trim(fields[it->second]);
}

CsvRow parse_row(const vector<string> &fields,
                 const unordered_map<string, int> &header,
                 long long source_row) {
  CsvRow row;
  row.source_row = source_row;
  row.config_index = stoll(field_or_empty(fields, header, "config_index"));
  row.params.flag1_gaps = parse_int_array(field_or_empty(fields, header, "flag1_gaps"));
  row.params.flag2_gaps = parse_int_array(field_or_empty(fields, header, "flag2_gaps"));
  row.params.cnot_order =
      parse_uint_array(field_or_empty(fields, header, "cnot_order"));
  string twist = field_or_empty(fields, header, "twist_gap");
  row.params.twist_gap = twist.empty() ? -1 : stoi(twist);
  row.expected_distance = stoi(field_or_empty(fields, header, "distance"));
  return row;
}

void require_csv_columns(const unordered_map<string, int> &header) {
  const vector<string> required = {"config_index", "flag1_gaps", "flag2_gaps",
                                   "cnot_order", "twist_gap", "distance"};
  for (const string &name : required) {
    if (header.find(name) == header.end()) {
      throw logic_error("input CSV is missing required column: " + name);
    }
  }
}

void validate_config_params(const ConfigParams &params) {
  if (params.flag1_gaps.size() != 2 || params.flag2_gaps.size() != 2) {
    throw logic_error("flag gap arrays must both have length 2");
  }
  for (int gap : params.flag1_gaps) {
    if (gap < 0 || gap >= NUM_GAPS) {
      throw logic_error("flag1 gap out of range: " + to_string(gap));
    }
  }
  for (int gap : params.flag2_gaps) {
    if (gap < 0 || gap >= NUM_GAPS) {
      throw logic_error("flag2 gap out of range: " + to_string(gap));
    }
  }
  if (params.flag1_gaps[0] >= params.flag1_gaps[1] ||
      params.flag2_gaps[0] >= params.flag2_gaps[1]) {
    throw logic_error("flag gaps must be strictly increasing intervals");
  }
  if (params.twist_gap >= NUM_GAPS) {
    throw logic_error("twist gap out of range: " + to_string(params.twist_gap));
  }
  if (params.cnot_order.size() != 8) {
    throw logic_error("cnot_order must have length 8");
  }
  array<bool, 8> seen{};
  for (uint32_t q : params.cnot_order) {
    if (q >= 8) {
      throw logic_error("cnot_order entry out of range: " + to_string(q));
    }
    if (seen[q]) {
      throw logic_error("cnot_order contains duplicate entry: " + to_string(q));
    }
    seen[q] = true;
  }
}

void write_csv_header(ofstream &file) {
  file << "job_id,config_index,flag1_gaps,flag2_gaps,cnot_order,twist_gap,distance\n";
}

void write_result_row(ofstream &file, int job_id, long long config_index,
                      const ConfigParams &params, int distance) {
  file << job_id << "," << config_index << ",\"["
       << params.flag1_gaps[0] << ", " << params.flag1_gaps[1] << "]\",\"["
       << params.flag2_gaps[0] << ", " << params.flag2_gaps[1] << "]\",\"[";
  for (size_t i = 0; i < params.cnot_order.size(); i++) {
    file << params.cnot_order[i];
    if (i + 1 < params.cnot_order.size()) {
      file << ", ";
    }
  }
  file << "]\",";
  if (params.twist_gap >= 0) {
    file << params.twist_gap;
  }
  file << "," << distance << "\n";
}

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

vector<FlagPairConfig>
generate_standard_flag_pairs(const vector<FlagPlacement> &single_placements) {
  vector<FlagPairConfig> pairs;
  pairs.reserve(NUM_STANDARD_PAIRS);
  for (size_t i = 0; i < single_placements.size(); i++) {
    for (size_t j = i + 1; j < single_placements.size(); j++) {
      pairs.push_back({single_placements[i], single_placements[j], -1});
    }
  }
  return pairs;
}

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

vector<FlagPairConfig> generate_all_flag_pairs() {
  auto singles = generate_single_flag_placements();
  auto standard = generate_standard_flag_pairs(singles);
  auto intersecting = generate_intersecting_flag_pairs();
  vector<FlagPairConfig> pairs;
  pairs.reserve(NUM_FLAG_PAIRS);
  pairs.insert(pairs.end(), standard.begin(), standard.end());
  pairs.insert(pairs.end(), intersecting.begin(), intersecting.end());
  return pairs;
}

vector<uint32_t> nth_permutation(int n, int num_elements = 8) {
  vector<uint32_t> elements(num_elements);
  iota(elements.begin(), elements.end(), 0);
  vector<int> factorials(num_elements);
  factorials[0] = 1;
  for (int i = 1; i < num_elements; i++) {
    factorials[i] = factorials[i - 1] * i;
  }
  vector<uint32_t> result;
  result.reserve(num_elements);
  for (int i = num_elements - 1; i >= 0; i--) {
    int idx = n / factorials[i];
    n %= factorials[i];
    result.push_back(elements[idx]);
    elements.erase(elements.begin() + idx);
  }
  return result;
}

ConfigParams get_config_from_index(long long config_index,
                                   const vector<FlagPairConfig> &pairs) {
  if (config_index < 0 || config_index >= TOTAL_CONFIGS) {
    throw logic_error("config_index out of range: " + to_string(config_index));
  }
  int pair_idx = static_cast<int>(config_index / NUM_CNOT_PERMS);
  int cnot_idx = static_cast<int>(config_index % NUM_CNOT_PERMS);
  const auto &pair = pairs.at(pair_idx);
  return {{pair.flag1.start, pair.flag1.end},
          {pair.flag2.start, pair.flag2.end},
          nth_permutation(cnot_idx),
          pair.twist_gap};
}

uint64_t support_mask(const vector<int> &support) {
  uint64_t mask = 0;
  for (int q : support) {
    mask |= (uint64_t{1} << q);
  }
  return mask;
}

CodeProfileBits make_profile(int distance) {
  CodeProfileBits profile;
  profile.distance = distance;
  if (distance == 5) {
    profile.n_data = 17;
    profile.n_stabilizers = 8;
    profile.n_flags = 9;
    profile.stabilizers = {
        {0, 1, 2, 3},
        {0, 2, 4, 5},
        {4, 5, 8, 9},
        {8, 9, 12, 13},
        {7, 11, 15, 16},
        {6, 7, 10, 11},
        {10, 11, 14, 15},
        {2, 3, 5, 6, 9, 10, 13, 14},
    };
    profile.two_flag_indices = {7};
  } else if (distance == 7) {
    profile.n_data = 31;
    profile.n_stabilizers = 15;
    profile.n_flags = 18;
    profile.stabilizers = {
        {0, 1, 2, 3},
        {0, 2, 4, 5},
        {2, 3, 5, 6, 9, 10, 14, 15},
        {4, 5, 8, 9},
        {8, 9, 13, 14, 19, 20, 26, 27},
        {6, 7, 10, 11},
        {10, 11, 15, 16, 21, 22, 28, 29},
        {7, 11, 16, 17},
        {14, 15, 20, 21},
        {12, 13, 18, 19},
        {12, 18, 24, 25},
        {16, 17, 22, 23},
        {18, 19, 25, 26},
        {20, 21, 27, 28},
        {22, 23, 29, 30},
    };
    profile.two_flag_indices = {2, 4, 6};
  } else if (distance == 9) {
    profile.n_data = 49;
    profile.n_stabilizers = 24;
    profile.n_flags = 30;
    profile.stabilizers = {
        {0, 1, 2, 3},
        {0, 2, 4, 5},
        {2, 3, 5, 6, 9, 10, 14, 15},
        {4, 5, 8, 9},
        {8, 9, 13, 14, 19, 20, 26, 27},
        {6, 7, 10, 11},
        {10, 11, 15, 16, 21, 22, 28, 29},
        {7, 11, 16, 17},
        {14, 15, 20, 21},
        {12, 13, 18, 19},
        {12, 18, 24, 25},
        {16, 17, 22, 23},
        {18, 19, 25, 26, 33, 34, 41, 42},
        {20, 21, 27, 28, 35, 36, 43, 44},
        {22, 23, 29, 30, 37, 38, 45, 46},
        {24, 25, 32, 33},
        {28, 29, 36, 37},
        {26, 27, 34, 35},
        {30, 31, 38, 39},
        {32, 33, 40, 41},
        {36, 37, 44, 45},
        {34, 35, 42, 43},
        {38, 39, 46, 47},
        {31, 39, 47, 48},
    };
    profile.two_flag_indices = {2, 4, 6, 12, 13, 14};
  } else {
    throw logic_error("distance must be 5, 7, or 9");
  }

  profile.h_rows.reserve(profile.stabilizers.size());
  for (const auto &support : profile.stabilizers) {
    profile.h_rows.push_back(support_mask(support));
  }
  profile.logical_mask = (uint64_t{1} << profile.n_data) - 1;
  return profile;
}

uint32_t syndrome_of(const CodeProfileBits &profile, uint64_t data_mask) {
  uint32_t syndrome = 0;
  for (int row = 0; row < profile.n_stabilizers; row++) {
    if ((__builtin_popcountll(data_mask & profile.h_rows[row]) & 1) != 0) {
      syndrome |= (uint32_t{1} << row);
    }
  }
  return syndrome;
}

uint64_t full_signature(const CodeProfileBits &profile, uint64_t data_mask,
                        uint32_t flag_mask) {
  uint64_t syndrome = syndrome_of(profile, data_mask);
  uint64_t ell = __builtin_popcountll(data_mask & profile.logical_mask) & 1;
  return syndrome | (ell << profile.n_stabilizers) |
         (uint64_t{flag_mask} << (profile.n_stabilizers + 1));
}

void add_suffix_generators(const CodeProfileBits &profile,
                           const vector<pair<uint64_t, uint32_t>> &events,
                           vector<uint64_t> &generators) {
  uint64_t data = 0;
  uint32_t flags = 0;
  for (int i = static_cast<int>(events.size()) - 1; i >= 0; i--) {
    data ^= events[i].first;
    flags ^= events[i].second;
    generators.push_back(full_signature(profile, data, flags));
  }
}

void add_suffix_frame_columns(const vector<pair<uint64_t, uint32_t>> &events,
                              vector<FrameColumn> &columns) {
  uint64_t data = 0;
  uint32_t flags = 0;
  for (int i = static_cast<int>(events.size()) - 1; i >= 0; i--) {
    data ^= events[i].first;
    flags ^= events[i].second;
    columns.push_back({data, flags});
  }
}

vector<pair<uint64_t, uint32_t>>
single_flag_events(const vector<int> &support, int flag_index) {
  vector<pair<uint64_t, uint32_t>> events;
  events.reserve(support.size() + 2);
  const int weight = static_cast<int>(support.size());
  for (int local = 0; local < weight; local++) {
    if (local == weight - 1) {
      events.push_back({0, uint32_t{1} << flag_index});
    }
    events.push_back({uint64_t{1} << support[local], 0});
    if (local == 0) {
      events.push_back({0, uint32_t{1} << flag_index});
    }
  }
  return events;
}

vector<pair<uint64_t, uint32_t>>
double_flag_events(const vector<int> &support, const ConfigParams &params,
                   int flag1_index, int flag2_index) {
  vector<pair<uint64_t, uint32_t>> events;
  events.reserve(12);
  const int weight = static_cast<int>(support.size());

  auto maybe_push_flag = [&](int gap, int wanted_gap, int flag_index) {
    if (gap == wanted_gap) {
      events.push_back({0, uint32_t{1} << flag_index});
    }
  };

  for (int gap = 0; gap <= weight; gap++) {
    bool twist = gap == params.twist_gap;
    if (twist) {
      maybe_push_flag(gap, params.flag1_gaps[0], flag1_index);
      maybe_push_flag(gap, params.flag2_gaps[0], flag2_index);
      maybe_push_flag(gap, params.flag2_gaps[1], flag2_index);
      maybe_push_flag(gap, params.flag1_gaps[1], flag1_index);
    } else {
      maybe_push_flag(gap, params.flag1_gaps[0], flag1_index);
      maybe_push_flag(gap, params.flag1_gaps[1], flag1_index);
      maybe_push_flag(gap, params.flag2_gaps[0], flag2_index);
      maybe_push_flag(gap, params.flag2_gaps[1], flag2_index);
    }

    if (gap < weight) {
      uint32_t local = params.cnot_order.at(gap);
      events.push_back({uint64_t{1} << support.at(local), 0});
    }
  }
  if (events.size() != 12) {
    throw logic_error("double-flag block produced " + to_string(events.size()) +
                      " events, expected 12");
  }
  return events;
}

vector<uint64_t> circuit_generators(const CodeProfileBits &profile,
                                    const ConfigParams &params) {
  vector<uint64_t> generators;
  vector<bool> is_two(profile.n_stabilizers, false);
  for (int idx : profile.two_flag_indices) {
    is_two.at(idx) = true;
  }

  int w4_flag_index = 0;
  for (int stab = 0; stab < profile.n_stabilizers; stab++) {
    if (is_two[stab]) {
      continue;
    }
    add_suffix_generators(profile,
                          single_flag_events(profile.stabilizers[stab],
                                             w4_flag_index),
                          generators);
    w4_flag_index++;
  }

  for (size_t i = 0; i < profile.two_flag_indices.size(); i++) {
    int stab = profile.two_flag_indices[i];
    int flag1 = w4_flag_index + static_cast<int>(2 * i);
    int flag2 = flag1 + 1;
    add_suffix_generators(profile,
                          double_flag_events(profile.stabilizers[stab], params,
                                             flag1, flag2),
                          generators);
  }
  return generators;
}

vector<FrameColumn> fixed_w4_frame_columns(const CodeProfileBits &profile) {
  vector<FrameColumn> columns;
  vector<bool> is_two(profile.n_stabilizers, false);
  for (int idx : profile.two_flag_indices) {
    is_two.at(idx) = true;
  }

  int w4_flag_index = 0;
  for (int stab = 0; stab < profile.n_stabilizers; stab++) {
    if (is_two[stab]) {
      continue;
    }
    add_suffix_frame_columns(
        single_flag_events(profile.stabilizers[stab], w4_flag_index), columns);
    w4_flag_index++;
  }
  return columns;
}

vector<FrameColumn> variable_w8_frame_columns(const CodeProfileBits &profile,
                                              const ConfigParams &params) {
  vector<FrameColumn> columns;
  const int n_w4 = profile.n_stabilizers -
                   static_cast<int>(profile.two_flag_indices.size());
  for (size_t i = 0; i < profile.two_flag_indices.size(); i++) {
    int stab = profile.two_flag_indices[i];
    int flag1 = n_w4 + static_cast<int>(2 * i);
    int flag2 = flag1 + 1;
    add_suffix_frame_columns(
        double_flag_events(profile.stabilizers[stab], params, flag1, flag2),
        columns);
  }
  return columns;
}

void enumerate_masks_by_weight(int n, int target_weight, int start,
                               uint64_t mask,
                               const function<void(uint64_t)> &visit) {
  if (target_weight == 0) {
    visit(mask);
    return;
  }
  for (int i = start; i <= n - target_weight; i++) {
    enumerate_masks_by_weight(n, target_weight - 1, i + 1,
                              mask | (uint64_t{1} << i), visit);
  }
}

vector<uint8_t> code_mu_table(const CodeProfileBits &profile) {
  const int table_size = 1 << (profile.n_stabilizers + 1);
  vector<uint8_t> mu(table_size, static_cast<uint8_t>(profile.distance));

  for (int weight = 0; weight < profile.distance; weight++) {
    enumerate_masks_by_weight(
        profile.n_data, weight, 0, 0, [&](uint64_t data_mask) {
          uint32_t syndrome = syndrome_of(profile, data_mask);
          uint32_t ell =
              __builtin_popcountll(data_mask & profile.logical_mask) & 1;
          uint32_t key = (syndrome << 1) | ell;
          mu[key] = min<uint8_t>(mu[key], static_cast<uint8_t>(weight));
        });
  }
  return mu;
}

Matrix<GF2, Dynamic, Dynamic> parity_matrix(const CodeProfileBits &profile) {
  Matrix<GF2, Dynamic, Dynamic> h(profile.n_stabilizers, profile.n_data);
  h.setZero();
  for (int row = 0; row < profile.n_stabilizers; row++) {
    for (int q : profile.stabilizers[row]) {
      h(row, q) = 1;
    }
  }
  return h;
}

vector<uint8_t> recovery_logical_table(const CodeProfileBits &profile) {
  auto h = parity_matrix(profile);
  auto pinv = pseudoinverse(h);

  vector<uint8_t> basis(profile.n_stabilizers, 0);
  for (int s = 0; s < profile.n_stabilizers; s++) {
    int logical = 0;
    for (int q = 0; q < profile.n_data; q++) {
      if (pinv(q, s)) {
        logical ^= 1;
      }
    }
    basis[s] = static_cast<uint8_t>(logical);
  }

  vector<uint8_t> table(1 << profile.n_stabilizers, 0);
  for (uint32_t syndrome = 0; syndrome < table.size(); syndrome++) {
    int logical = 0;
    for (int s = 0; s < profile.n_stabilizers; s++) {
      if ((syndrome >> s) & 1U) {
        logical ^= basis[s];
      }
    }
    table[syndrome] = static_cast<uint8_t>(logical);
  }
  return table;
}

BitColumn frame_to_bit_column(const CodeProfileBits &profile,
                              const vector<uint8_t> &recovery_logical,
                              const FrameColumn &frame) {
  uint32_t syndrome = syndrome_of(profile, frame.data_mask);
  bool logical =
      ((__builtin_popcountll(frame.data_mask & profile.logical_mask) & 1) != 0) ^
      (recovery_logical[syndrome] != 0);
  uint64_t signature =
      syndrome | (uint64_t{frame.flag_mask} << profile.n_stabilizers);
  return {signature, logical};
}

BitVerifierContext make_bit_context(const CodeProfileBits &profile) {
  BitVerifierContext context;
  context.recovery_logical = recovery_logical_table(profile);
  auto fixed_frames = fixed_w4_frame_columns(profile);

  context.fixed_columns.reserve(profile.n_data + profile.n_flags +
                                fixed_frames.size());

  for (int q = 0; q < profile.n_data; q++) {
    context.fixed_columns.push_back(
        frame_to_bit_column(profile, context.recovery_logical,
                            {uint64_t{1} << q, 0}));
  }
  for (int flag = 0; flag < profile.n_flags; flag++) {
    context.fixed_columns.push_back(
        {uint64_t{1} << (profile.n_stabilizers + flag), false});
  }

  for (const auto &frame : fixed_frames) {
    context.fixed_columns.push_back(
        frame_to_bit_column(profile, context.recovery_logical, frame));
  }
  return context;
}

int compute_bit_distance(const vector<BitColumn> &columns, int max_distance,
                         size_t *unique_count = nullptr) {
  unordered_map<uint64_t, uint8_t> logicals_by_signature;
  vector<BitColumn> unique_columns;
  unique_columns.reserve(columns.size());

  for (const auto &col : columns) {
    if (col.signature == 0 && col.logical) {
      return 1;
    }

    uint8_t bit = static_cast<uint8_t>(col.logical ? 2 : 1);
    auto [it, inserted] = logicals_by_signature.emplace(col.signature, bit);
    if (!inserted) {
      uint8_t opposite = static_cast<uint8_t>(col.logical ? 1 : 2);
      if ((it->second & opposite) != 0) {
        return 2;
      }
      if ((it->second & bit) == 0) {
        it->second |= bit;
        unique_columns.push_back(col);
      }
    } else {
      unique_columns.push_back(col);
    }
  }
  if (unique_count != nullptr) {
    *unique_count = unique_columns.size();
  }

  if (max_distance <= 2) {
    return 0;
  }

  struct Cached {
    uint8_t weight[2] = {255, 255};
  };

  unordered_map<uint64_t, Cached> cache;
  cache.reserve(unique_columns.size() * unique_columns.size());

  auto process = [&](uint64_t signature, bool logical,
                     uint8_t weight) -> int {
    auto &entry = cache[signature];
    int logical_idx = logical ? 1 : 0;
    int opposite_idx = logical ? 0 : 1;
    if (entry.weight[opposite_idx] != 255 &&
        entry.weight[opposite_idx] + weight <= max_distance) {
      return entry.weight[opposite_idx] + weight;
    }
    if (weight < entry.weight[logical_idx]) {
      entry.weight[logical_idx] = weight;
    }
    return 0;
  };

  const int n = static_cast<int>(unique_columns.size());
  const int half_max = (max_distance + 1) / 2;

  if (half_max >= 1) {
    for (int i = 0; i < n; i++) {
      int found = process(unique_columns[i].signature, unique_columns[i].logical, 1);
      if (found) {
        return found;
      }
    }
  }
  if (half_max >= 2) {
    for (int i = 0; i < n - 1; i++) {
      const auto &ci = unique_columns[i];
      for (int j = i + 1; j < n; j++) {
        int found = process(ci.signature ^ unique_columns[j].signature,
                            ci.logical ^ unique_columns[j].logical, 2);
        if (found) {
          return found;
        }
      }
    }
  }
  if (half_max >= 3) {
    for (int i = 0; i < n - 2; i++) {
      const auto &ci = unique_columns[i];
      for (int j = i + 1; j < n - 1; j++) {
        uint64_t sig_ij = ci.signature ^ unique_columns[j].signature;
        bool log_ij = ci.logical ^ unique_columns[j].logical;
        for (int k = j + 1; k < n; k++) {
          int found = process(sig_ij ^ unique_columns[k].signature,
                              log_ij ^ unique_columns[k].logical, 3);
          if (found) {
            return found;
          }
        }
      }
    }
  }
  if (half_max >= 4) {
    for (int i = 0; i < n - 3; i++) {
      const auto &ci = unique_columns[i];
      for (int j = i + 1; j < n - 2; j++) {
        uint64_t sig_ij = ci.signature ^ unique_columns[j].signature;
        bool log_ij = ci.logical ^ unique_columns[j].logical;
        for (int k = j + 1; k < n - 1; k++) {
          uint64_t sig_ijk = sig_ij ^ unique_columns[k].signature;
          bool log_ijk = log_ij ^ unique_columns[k].logical;
          for (int l = k + 1; l < n; l++) {
            int found = process(sig_ijk ^ unique_columns[l].signature,
                                log_ijk ^ unique_columns[l].logical, 4);
            if (found) {
              return found;
            }
          }
        }
      }
    }
  }

  return 0;
}

BitCheckResult bit_mitm_check(const CodeProfileBits &profile,
                              const BitVerifierContext &context,
                              const ConfigParams &params,
                              int max_distance) {
  vector<BitColumn> columns = context.fixed_columns;
  auto variable_frames = variable_w8_frame_columns(profile, params);
  columns.reserve(columns.size() + variable_frames.size());
  for (const auto &frame : variable_frames) {
    columns.push_back(
        frame_to_bit_column(profile, context.recovery_logical, frame));
  }

  size_t unique_count = 0;
  int distance = compute_bit_distance(columns, max_distance, &unique_count);
  return {distance, unique_count};
}

CheckResult fingerprint_check(const CodeProfileBits &profile,
                              const vector<uint8_t> &mu,
                              const ConfigParams &params) {
  const int d = profile.distance;
  const int r = profile.n_stabilizers;
  const auto generators = circuit_generators(profile, params);

  vector<unordered_set<uint64_t>> states(d);
  unordered_map<uint64_t, uint8_t> best;
  states[0].insert(0);
  best.emplace(0, 0);

  auto check_state = [&](uint64_t signature, int fault_weight) -> int {
    uint32_t syndrome = signature & ((uint64_t{1} << r) - 1);
    uint32_t ell = (signature >> r) & 1;
    uint32_t flags = signature >> (r + 1);
    uint32_t mu_key = (syndrome << 1) | (ell ^ 1);
    return fault_weight + __builtin_popcount(flags) + mu[mu_key];
  };

  int start_total = check_state(0, 0);
  if (start_total < d) {
    return {start_total, false, 1};
  }

  for (uint64_t gen : generators) {
    for (int weight = d - 2; weight >= 0; weight--) {
      vector<uint64_t> snapshot(states[weight].begin(), states[weight].end());
      for (uint64_t sig : snapshot) {
        uint64_t next = sig ^ gen;
        int next_weight = weight + 1;
        auto it = best.find(next);
        if (it != best.end() && it->second <= next_weight) {
          continue;
        }
        best[next] = static_cast<uint8_t>(next_weight);
        states[next_weight].insert(next);
        int total = check_state(next, next_weight);
        if (total < d) {
          return {total, false, best.size()};
        }
      }
    }
  }
  return {d, true, best.size()};
}

template <typename CodeConfig>
int classic_distance(const ConfigParams &params) {
  auto h_eff = CodeConfig::compute_h_eff(params.cnot_order, params.flag1_gaps,
                                         params.flag2_gaps, params.twist_gap);
  Matrix<GF2, CodeConfig::H_EFF_ROWS, CodeConfig::H_EFF_COLS> fixed = h_eff;
  return static_cast<int>(
      compute_code_distance<CodeConfig::H_EFF_ROWS, CodeConfig::H_EFF_COLS>(
          fixed, CodeConfig::MAX_DISTANCE, false));
}

bool selected_by_options(long long source_row, long long selected_so_far,
                         const Options &options) {
  if (source_row < options.start_row) {
    return false;
  }
  if (((source_row - options.start_row) % options.stride) != 0) {
    return false;
  }
  if (options.max_rows >= 0 && selected_so_far >= options.max_rows) {
    return false;
  }
  return true;
}

template <typename CodeConfig>
int run_checks(const Options &options) {
  CodeProfileBits profile = make_profile(options.distance);
  auto mu = code_mu_table(profile);
  BitVerifierContext bit_context;
  if (options.bit_mitm) {
    bit_context = make_bit_context(profile);
  }
  auto flag_pairs = generate_all_flag_pairs();

  ifstream csv;
  unordered_map<string, int> header;
  if (options.use_csv) {
    csv.open(options.csv_path);
    if (!csv.is_open()) {
      cerr << "Error: could not open CSV " << options.csv_path << "\n";
      return 1;
    }
    string header_line;
    getline(csv, header_line);
    header = header_index(parse_csv_line(header_line));
    require_csv_columns(header);
  }

  ofstream valid_out;
  if (!options.valid_out_path.empty()) {
    valid_out.open(options.valid_out_path);
    if (!valid_out.is_open()) {
      cerr << "Error: could not open output CSV " << options.valid_out_path
           << "\n";
      return 1;
    }
    write_csv_header(valid_out);
  }

  long long scanned = 0;
  long long selected = 0;
  long long fingerprint_checked = 0;
  long long bit_checked = 0;
  long long classic_checked = 0;
  long long valid_written = 0;
  long long mismatches = 0;
  long long preserves_count = 0;
  long long bit_preserves_count = 0;
  size_t max_states = 0;
  size_t max_unique_columns = 0;
  map<int, long long> fingerprint_distance_counts;
  map<int, long long> bit_distance_counts;
  map<int, long long> classic_distance_counts;

  auto start = chrono::steady_clock::now();
  string line;
  while (true) {
    CsvRow row;
    if (options.use_csv) {
      if (options.max_rows >= 0 && selected >= options.max_rows) {
        break;
      }
      if (!getline(csv, line)) {
        break;
      }
      scanned++;
      if (!selected_by_options(scanned - 1, selected, options)) {
        continue;
      }
      row = parse_row(parse_csv_line(line), header, scanned);
    } else {
      if (options.max_rows >= 0 && selected >= options.max_rows) {
        break;
      }
      long long config_index =
          options.start_config + selected * static_cast<long long>(options.stride);
      if (config_index >= TOTAL_CONFIGS) {
        break;
      }
      scanned++;
      row.config_index = config_index;
      row.params = get_config_from_index(config_index, flag_pairs);
      row.expected_distance = CodeConfig::TARGET_DISTANCE;
    }
    try {
      validate_config_params(row.params);
    } catch (const exception &e) {
      throw logic_error("invalid config at source row " + to_string(row.source_row) +
                        " config_index=" + to_string(row.config_index) + ": " +
                        e.what());
    }

    selected++;

    int fingerprint_distance = -1;
    bool fingerprint_preserves = false;
    int bit_distance = -1;
    bool bit_preserves = false;
    int classic_distance_value = -1;
    bool classic_preserves = false;
    if (!options.no_fingerprint) {
      auto result = fingerprint_check(profile, mu, row.params);
      fingerprint_distance = result.clipped_distance;
      fingerprint_preserves = result.preserves;
      fingerprint_checked++;
      max_states = max(max_states, result.states_seen);
      fingerprint_distance_counts[result.clipped_distance]++;
      if (result.preserves) {
        preserves_count++;
      }
      bool expected_preserves =
          row.expected_distance >= CodeConfig::TARGET_DISTANCE;
      if (options.use_csv && !options.ignore_expected_distance &&
          result.preserves != expected_preserves) {
        mismatches++;
        cerr << "Fingerprint mismatch at row " << row.source_row
             << " config_index=" << row.config_index
             << ": expected preserves="
             << (expected_preserves ? "true" : "false") << ", got preserves="
             << (result.preserves ? "true" : "false")
             << " with witness/pass value " << result.clipped_distance
             << "\n";
        if (options.fail_fast) {
          return 2;
        }
      }
    }

    if (options.bit_mitm) {
      auto result =
          bit_mitm_check(profile, bit_context, row.params,
                         CodeConfig::TARGET_DISTANCE - 1);
      bit_distance =
          result.distance == 0 ? CodeConfig::TARGET_DISTANCE : result.distance;
      bit_preserves = bit_distance >= CodeConfig::TARGET_DISTANCE;
      bit_checked++;
      max_unique_columns = max(max_unique_columns, result.unique_columns);
      bit_distance_counts[bit_distance]++;
      if (bit_preserves) {
        bit_preserves_count++;
      }
      bool expected_preserves =
          row.expected_distance >= CodeConfig::TARGET_DISTANCE;
      if (options.use_csv && !options.ignore_expected_distance &&
          bit_preserves != expected_preserves) {
        mismatches++;
        cerr << "Bit-MITM mismatch at row " << row.source_row
             << " config_index=" << row.config_index
             << ": expected preserves="
             << (expected_preserves ? "true" : "false") << ", got preserves="
             << (bit_preserves ? "true" : "false")
             << " with witness/pass value " << bit_distance << "\n";
        if (options.fail_fast) {
          return 2;
        }
      }
      if (!options.no_fingerprint && bit_preserves != fingerprint_preserves) {
        mismatches++;
        cerr << "Fingerprint/bit-MITM mismatch at row " << row.source_row
             << " config_index=" << row.config_index
             << ": fingerprint preserves="
             << (fingerprint_preserves ? "true" : "false")
             << ", bit preserves=" << (bit_preserves ? "true" : "false")
             << "\n";
        if (options.fail_fast) {
          return 2;
        }
      }
    }

    if (options.compare_classic) {
      int classic = classic_distance<CodeConfig>(row.params);
      classic_distance_value = classic;
      classic_preserves = classic >= CodeConfig::TARGET_DISTANCE;
      classic_checked++;
      classic_distance_counts[classic]++;
      if (!options.no_fingerprint) {
        if (classic_preserves != fingerprint_preserves) {
          mismatches++;
          cerr << "Classic/fingerprint mismatch at row " << row.source_row
               << " config_index=" << row.config_index << ": classic distance "
               << classic << " (preserves="
               << (classic_preserves ? "true" : "false")
               << "), fingerprint clipped distance " << fingerprint_distance
               << " (preserves=" << (fingerprint_preserves ? "true" : "false")
               << ")\n";
          if (options.fail_fast) {
            return 2;
          }
        }
      }
      if (options.bit_mitm) {
        if (classic_preserves != bit_preserves) {
          mismatches++;
          cerr << "Classic/bit-MITM mismatch at row " << row.source_row
               << " config_index=" << row.config_index << ": classic distance "
               << classic << " (preserves="
               << (classic_preserves ? "true" : "false")
               << "), bit distance " << bit_distance << " (preserves="
               << (bit_preserves ? "true" : "false") << ")\n";
          if (options.fail_fast) {
            return 2;
          }
        }
      }
    }

    bool have_output_decision = false;
    bool output_preserves = false;
    int output_distance = CodeConfig::TARGET_DISTANCE;
    if (options.bit_mitm) {
      have_output_decision = true;
      output_preserves = bit_preserves;
      output_distance = bit_distance;
    } else if (!options.no_fingerprint) {
      have_output_decision = true;
      output_preserves = fingerprint_preserves;
      output_distance = fingerprint_distance;
    } else if (options.compare_classic) {
      have_output_decision = true;
      output_preserves = classic_preserves;
      output_distance = classic_distance_value;
    }

    if (valid_out.is_open() && have_output_decision && output_preserves) {
      write_result_row(valid_out, options.job_id, row.config_index, row.params,
                       output_distance);
      valid_written++;
    }

    if (options.progress_every > 0 && selected % options.progress_every == 0) {
      auto now = chrono::steady_clock::now();
      auto elapsed =
          chrono::duration_cast<chrono::seconds>(now - start).count();
      cout << "Processed " << N(selected) << " rows, mismatches="
           << mismatches << ", elapsed=" << elapsed << "s\n";
    }
  }

  auto stop = chrono::steady_clock::now();
  auto elapsed_ms =
      chrono::duration_cast<chrono::milliseconds>(stop - start).count();
  cout << "\nAnalytic config check summary for D" << options.distance << "\n"
       << "  source: " << (options.use_csv ? options.csv_path : "config-index range")
       << "\n"
       << "  scanned rows: " << N(scanned) << "\n"
       << "  selected rows: " << N(selected) << "\n"
       << "  fingerprint checked: " << N(fingerprint_checked) << "\n"
       << "  bit-MITM checked: " << N(bit_checked) << "\n"
       << "  classic checked: " << N(classic_checked) << "\n"
       << "  valid rows written: " << N(valid_written) << "\n"
       << "  fingerprint preserves count: " << N(preserves_count) << "\n"
       << "  bit preserves count: " << N(bit_preserves_count) << "\n"
       << "  mismatches: " << N(mismatches) << "\n"
       << "  max fingerprint states: " << N(max_states) << "\n"
       << "  max bit unique columns: " << N(max_unique_columns) << "\n"
       << "  elapsed: " << elapsed_ms << " ms\n";
  if (!fingerprint_distance_counts.empty()) {
    cout << "  fingerprint witness/pass counts:";
    for (const auto &[distance, count] : fingerprint_distance_counts) {
      cout << " " << distance << ":" << N(count);
    }
    cout << "\n";
  }
  if (!bit_distance_counts.empty()) {
    cout << "  bit-MITM witness/pass counts:";
    for (const auto &[distance, count] : bit_distance_counts) {
      cout << " " << distance << ":" << N(count);
    }
    cout << "\n";
  }
  if (!classic_distance_counts.empty()) {
    cout << "  classic distance counts:";
    for (const auto &[distance, count] : classic_distance_counts) {
      cout << " " << distance << ":" << N(count);
    }
    cout << "\n";
  }

  return mismatches == 0 ? 0 : 2;
}

void print_usage(const char *program) {
  cout << "Usage: " << program << " --distance 5|7|9 [options]\n\n"
       << "Options:\n"
       << "  --csv PATH              Read configs from accepted-config CSV.\n"
       << "  --valid-out PATH        Write schedules that preserve distance to CSV.\n"
       << "  --range                 Read configs by config_index range instead.\n"
       << "  --job-id N              job_id value to write in --valid-out CSV.\n"
       << "  --start-config N        First config_index for --range mode.\n"
       << "  --max-rows N            Number of selected rows/configs to check.\n"
       << "  --start-row N           First zero-based CSV row to select.\n"
       << "  --stride N              Select every Nth CSV row or config index.\n"
       << "  --progress-every N      Print progress every N selected rows.\n"
       << "  --bit-mitm              Run packed-bit meet-in-the-middle verifier (default).\n"
       << "  --no-bit-mitm           Disable packed-bit verifier.\n"
       << "  --compare-classic       Also compute classic H_eff distance.\n"
       << "  --ignore-expected-distance\n"
       << "                          Do not compare CSV distance-derived pass/fail labels.\n"
       << "  --fingerprint           Also run slower danger-shell fingerprint BFS.\n"
       << "  --no-fingerprint        Disable fingerprint BFS (default).\n"
       << "  --fail-fast             Stop on first mismatch.\n";
}

Options parse_args(int argc, char **argv) {
  Options options;
  for (int i = 1; i < argc; i++) {
    string arg = argv[i];
    auto need_value = [&](const string &name) -> string {
      if (i + 1 >= argc) {
        throw logic_error(name + " requires a value");
      }
      return argv[++i];
    };

    if (arg == "--distance") {
      options.distance = stoi(need_value(arg));
    } else if (arg == "--csv") {
      options.csv_path = need_value(arg);
      options.use_csv = true;
    } else if (arg == "--valid-out") {
      options.valid_out_path = need_value(arg);
    } else if (arg == "--range") {
      options.use_csv = false;
    } else if (arg == "--job-id") {
      options.job_id = stoi(need_value(arg));
    } else if (arg == "--start-config") {
      options.start_config = stoll(need_value(arg));
    } else if (arg == "--max-rows") {
      options.max_rows = stoll(need_value(arg));
    } else if (arg == "--start-row") {
      options.start_row = stoll(need_value(arg));
    } else if (arg == "--stride") {
      options.stride = stoi(need_value(arg));
    } else if (arg == "--progress-every") {
      options.progress_every = stoi(need_value(arg));
    } else if (arg == "--bit-mitm") {
      options.bit_mitm = true;
    } else if (arg == "--no-bit-mitm") {
      options.bit_mitm = false;
    } else if (arg == "--compare-classic") {
      options.compare_classic = true;
    } else if (arg == "--ignore-expected-distance") {
      options.ignore_expected_distance = true;
    } else if (arg == "--fingerprint") {
      options.no_fingerprint = false;
    } else if (arg == "--no-fingerprint") {
      options.no_fingerprint = true;
    } else if (arg == "--fail-fast") {
      options.fail_fast = true;
    } else if (arg == "-h" || arg == "--help") {
      print_usage(argv[0]);
      exit(0);
    } else {
      throw logic_error("unknown argument: " + arg);
    }
  }

  if (options.distance != 5 && options.distance != 7 && options.distance != 9) {
    throw logic_error("--distance must be 5, 7, or 9");
  }
  if (options.csv_path.empty()) {
    if (options.distance == 5) {
      options.csv_path = "d5_distance5_configs.csv";
    } else if (options.distance == 7) {
      options.csv_path = "d7_distance7_configs.csv";
    } else {
      options.csv_path = "d9_distance9_configs.csv";
    }
  }
  if (options.stride <= 0) {
    throw logic_error("--stride must be positive");
  }
  if (options.start_row < 0) {
    throw logic_error("--start-row must be non-negative");
  }
  if (options.start_config < 0) {
    throw logic_error("--start-config must be non-negative");
  }
  if (options.max_rows < -1) {
    throw logic_error("--max-rows must be -1 or non-negative");
  }
  if (options.no_fingerprint && !options.bit_mitm && !options.compare_classic) {
    throw logic_error(
        "at least one verifier must be enabled; remove --no-fingerprint or add "
        "--bit-mitm/--compare-classic");
  }
  return options;
}

} // namespace

int main(int argc, char **argv) {
  try {
    Options options = parse_args(argc, argv);
    if (options.distance == 5) {
      return run_checks<D5Config>(options);
    } else if (options.distance == 7) {
      return run_checks<D7Config>(options);
    }
    return run_checks<D9Config>(options);
  } catch (const exception &e) {
    cerr << "Error: " << e.what() << "\n\n";
    print_usage(argc > 0 ? argv[0] : "fingerprint_config_check");
    return 1;
  }
}
