///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 19/08/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#if !defined(CODEZ_DETECTOR_ACCUMULATOR)
#define CODEZ_DETECTOR_ACCUMULATOR

#include "../lib/format.h"
#include "syndrome_measurer.h"

// #include <boost/dynamic_bitset.hpp>
#include <cassert>
#include <iostream>
#include <map>
#include <string>
#include <vector>

using namespace std;
using namespace codez;

namespace codez {

extern vector<bool> add(vector<bool> left, vector<bool> right);

// adds the 0, 2, ... even indexes from right to left, leaves 1, 3, ... odd
// indices in left alone
extern vector<bool> add_evens(vector<bool> left, vector<bool> right);

// adds the 1, 3, ... odd indexes from right to left, leaves 0, 2, ... even
// indices in left alone
extern vector<bool> add_odds(vector<bool> left, vector<bool> right);
extern size_t count(vector<bool> syn);
extern size_t count_even(vector<bool> syn);
extern void concat(vector<bool> first, vector<bool> second,
                   vector<bool> &target);
extern int count_faults_from_difference_vector(vector<bool> delta, int from,
                                               int to);
extern int count_one_ones_from_difference_vector(vector<bool> delta, int from,
                                                 int to);
extern int last_one_idx(std::vector<bool> &delta);
extern int sum_ints(vector<int> ints, int from, int to);
extern int sum_ints_above_one(vector<int> ints, int from, int to);
extern vector<int>
count_faults_per_generator(vector<vector<bool>> syndrome_history, size_t from,
                           size_t to);

extern int count_faults_from_indices(map<string, vector<int>> indices,
                                     vector<vector<bool>> syndrome_history,
                                     size_t eta_from, size_t eta_to);

extern size_t
count_total_faults_from_indices(map<string, vector<int>> indices,
                                vector<vector<bool>> syndrome_history);

struct OfflineDecodingDetectorRound {
  vector<bool> noisy_syndrome;
  vector<bool> ideal_syndrome;
  bool observable;
  OfflineDecodingDetectorRound(){};
  OfflineDecodingDetectorRound(vector<bool> noisy_syndrome,
                               vector<bool> ideal_syndrome, bool observable)
      : noisy_syndrome(noisy_syndrome), ideal_syndrome(ideal_syndrome),
        observable(observable) {}

  bool operator==(const OfflineDecodingDetectorRound &other) const;
  bool operator!=(const OfflineDecodingDetectorRound &other) const;

  friend std::ostream &operator<<(std::ostream &os,
                                  const OfflineDecodingDetectorRound &rhs);
};

class OfflineDecodingDetectorShotIterator {
public:
  OfflineDecodingDetectorShotIterator(vector<bool> shot, int bits_per_round)
      : shot(shot), bits_per_round(bits_per_round),
        // we skip the first gauge + ideal detector rounds
        cursor(2) {}
  virtual OfflineDecodingDetectorRound nextRound();
  virtual bool hasNext();

  vector<bool> shot;
  int bits_per_round;
  size_t cursor;
};

struct AccumulatedOfflineDecodingRound {
public:
  size_t index;
  OfflineDecodingDetectorRound round;
  AccumulatedOfflineDecodingRound(size_t index, vector<bool> noisy_syndrome,
                                  vector<bool> ideal_syndrome,
                                  bool true_observable_value)
      : index(index),
        round{noisy_syndrome, ideal_syndrome, true_observable_value} {}

  bool operator==(const AccumulatedOfflineDecodingRound &other) const {
    return index == other.index && round == other.round;
  }
  bool operator!=(const AccumulatedOfflineDecodingRound &other) const {
    return !(*this == other);
  }

  friend std::ostream &operator<<(std::ostream &os,
                                  const AccumulatedOfflineDecodingRound &rhs) {
    os << "index: " << rhs.index
       << "\n noisy_syndrome: " << pretty_str(rhs.round.noisy_syndrome)
       << "\n ideal_syndrome: " << pretty_str(rhs.round.ideal_syndrome)
       << "\n true_observable_value: " << rhs.round.observable;
    return os;
  }
};

struct OfflineTimeDecoderResult {
public:
  vector<AccumulatedOfflineDecodingRound> rounds_to_decode;
  map<string, float> stats;

  OfflineTimeDecoderResult(
      vector<AccumulatedOfflineDecodingRound> rounds_to_decode,
      map<string, float> stats = {})
      : rounds_to_decode(rounds_to_decode), stats(stats) {}

  bool operator==(const OfflineTimeDecoderResult &other) const {
    return rounds_to_decode == other.rounds_to_decode && stats == other.stats;
  }
  bool operator!=(const OfflineTimeDecoderResult &other) const {
    return !(*this == other);
  }

  friend std::ostream &operator<<(std::ostream &os,
                                  const OfflineTimeDecoderResult &rhs) {
    os << "rounds_to_decode: \n";
    for (auto r : rhs.rounds_to_decode) {
      os << " " << r << "\n";
    }
    os << " Stats: \n";
    for (auto const &[key, value] : rhs.stats) {
      os << "\t" << key << ":" << value << "\n";
    }
    return os;
  }
};

struct OnlineTimeDecoderResult {
public:
  vector<vector<bool>> rounds_to_decode;
  vector<bool> ideal_syndrome;
  map<string, float> stats;
  string debug_info;

  OnlineTimeDecoderResult(vector<vector<bool>> rounds_to_decode = {},
                          vector<bool> ideal_syndrome = {},
                          map<string, float> stats = {}, string debug_info = "")
      : rounds_to_decode(rounds_to_decode), ideal_syndrome(ideal_syndrome),
        stats(stats), debug_info(debug_info) {}

  bool operator==(const OnlineTimeDecoderResult &other) const {
    return rounds_to_decode == other.rounds_to_decode &&
           ideal_syndrome == other.ideal_syndrome && stats == other.stats;
  }
  bool operator!=(const OnlineTimeDecoderResult &other) const {
    return !(*this == other);
  }

  friend std::ostream &operator<<(std::ostream &os,
                                  const OnlineTimeDecoderResult &rhs) {
    os << "OnlineTimeDecoderResult:\n"
       << " rounds_to_decode:\n";
    for (auto r : rhs.rounds_to_decode) {
      os << "\t[" << pretty_str(r) << "]\n";
    }
    os << " ideal_syndrome:\n\t[" << pretty_str(rhs.ideal_syndrome) << "]\n"
       << " Stats: \n";
    for (auto const &[key, value] : rhs.stats) {
      os << "\t" << key << ":" << value << "\n";
    }
    os << " Debug info: \n" << rhs.debug_info << "\n";

    return os;
  }
};

enum DeltaBits { WithFlags, WithoutFlags };
enum LastZero { Enforced, NotEnforced };
enum ExitType { Early, OnlyZeros };
enum PartOrder { XZ, ZX };
enum ColorStrategy { Joint, Separated };

class Conf {
public:
  static string str(DeltaBits bits) {
    return bits == WithoutFlags ? "delta_no_flags" : "delta_flags";
  }
  static string str(LastZero bits) {
    return bits == Enforced ? "last_zero" : "last_non_zero";
  }
  static string str(ExitType bits) {
    return bits == Early ? "exit_early" : "exit_only_on_zero";
  }
  static string str(PartOrder bits) { return bits == XZ ? "xz" : "zx"; }
  static string str(ColorStrategy bits) {
    return bits == Separated ? "color_separated" : "color_joint";
  }
};

// Bit-role layout used by the generalized two-flag time decoder.
// Indices are per-axis positions within one syndrome measurement round.
struct TwoFlagBitLayoutSpec {
  vector<int> generator_layout_bits;
  vector<int> flag_layout_bits;
  vector<int> z_tail_flag_layout_bits;
  vector<int> ignored_layout_bits;
};

// A class to decode from a series of detector data a trustworthy one or
// more syndromes to apply the space decoder for recovery.
class DetectorTimeDecoder {
public:
  DetectorTimeDecoder(int n_faults)
      : last_syndrome(), n_faults(n_faults), true_fault_counts({}),
        bitflip_counts(0), depol1_counts(0), depol2_counts(0), syndromes({}){};
  virtual ~DetectorTimeDecoder(){};

  virtual bool accept() = 0;
  virtual string decoderId() = 0;
  virtual void ensure_clear() = 0;
  virtual bool empty() = 0;
  virtual string str() = 0;

  virtual vector<bool> accumulate(const vector<bool> noisy_syndrome_diff) {
    last_syndrome = last_syndrome.empty()
                        ? noisy_syndrome_diff
                        : add(noisy_syndrome_diff, last_syndrome);
    syndromes.emplace_back(last_syndrome);
    return last_syndrome;
  }
  virtual void clear() {
    last_syndrome.clear();
    true_fault_counts.clear();
    syndromes.clear();
    depol1_counts = 0;
    depol2_counts = 0;
    bitflip_counts = 0;
    debug_info.str("");
    debug_info.clear();
    ensure_clear();
  };

  // returns the list of syndromes the space decoder needs to recover
  virtual OfflineTimeDecoderResult syndromes_for_offline_decoding_shot(
      OfflineDecodingDetectorShotIterator *shot) {
    if (!empty()) {
      clear();
    }
    assert(shot->hasNext());
    bool logical = false;
    size_t idx = 0;
    bool accepted = false;
    OfflineDecodingDetectorRound round;
    int rounds_measured = 0;
    while (shot->hasNext() && !accepted &&
           rounds_measured < ((n_faults + 1) * (n_faults + 1))) {
      round = shot->nextRound();
      rounds_measured++;
      accumulate(round.noisy_syndrome);
      accepted = accept();
      logical ^= round.observable;
      idx++;
    }
    return OfflineTimeDecoderResult(
        {{idx - 1, last_syndrome, round.ideal_syndrome, logical}},
        {{"rounds", rounds_measured}});
  }

protected:
  vector<bool> measure(SyndromeMeasurer *measurer, string function_name) {
    if (measurer->supports_fault_counting()) {
      auto res = measurer->measure_and_count_faults(function_name);
      true_fault_counts.emplace_back(res.faults);
      depol1_counts += res.depol1_count;
      depol2_counts += res.depol2_count;
      bitflip_counts += res.bitflip_count;
      if (res.debug_info != "") {
        debug_info << "--" << function_name << " -- \n";
        debug_info << "\n" << res.debug_info;
      }
      return res.measurement;
    }
    return measurer->measure(function_name);
  }

public:
  // returns the list of syndromes the space decoder needs to recover
  virtual OnlineTimeDecoderResult
  syndromes_for_css_measurer(SyndromeMeasurer *measurer) {
    // The default behavior for a time decoder is to repeatedly measure
    // noisy XZ rounds, then return the last noisy syndrome with its flags
    // finally measure the noiseless final XZ syndrome
    // without merging the flags into the final syndrome. This agrees
    // with the Shor type time decoder with flags in the difference vector. For
    // other types (e.g. TailedSFA) the subclass can override this behavior.
    if (!empty()) {
      clear();
    }

    vector<bool> syn;

    measure(measurer, "input_noise");
    auto syn_x = measure(measurer, "noisy_measure_x");
    auto syn_z = measure(measurer, "noisy_measure_z");
    concat(syn_x, syn_z, syn);
    int rounds_measured = 1;
    // first one is just accumulated
    accumulate(syn);
    bool accepted = accept();

    int i = 1;

    while (!accepted && i < ((n_faults + 1) * (n_faults + 1))) {
      measure(measurer, "input_noise");
      syn_x = measure(measurer, "noisy_measure_x");
      syn_z = measure(measurer, "noisy_measure_z");
      concat(syn_x, syn_z, syn);
      // cout << "measured: " << pretty_blocks_syn(syn) << "\n";
      rounds_measured++;
      // from there after we need to calculate delta
      std::vector<bool> delta = add_generator_bits(syn, last_syndrome);

      accumulate(delta);
      accepted = accept();
      i++;
    }

    syn_x = measure(measurer, "ideal_measure_x");
    syn_z = measure(measurer, "ideal_measure_z");
    concat(syn_x, syn_z, syn);
    // final_ideal_syndrome = syn;

    syn = add_generator_bits(syn, last_syndrome);

    return {{last_syndrome},
            syn,
            {
                {"rounds", rounds_measured},
                {"faults",
                 sum_ints(true_fault_counts, 0, true_fault_counts.size())},
                {"bitflips", bitflip_counts},
                {"depol1", depol1_counts},
                {"depol2", depol2_counts},
            },
            debug_info.str()};
  }
  // the number of faults the time decoder tolerates
  // typically t=floor((d-1)/2), where d is the code distance
  int tolerance() { return n_faults; }

  virtual vector<bool> add_generator_bits(vector<bool> syn1,
                                          vector<bool> syn2) {
    return add(syn1, syn2);
  }

protected:
  vector<bool> last_syndrome;
  int n_faults;
  vector<int> true_fault_counts;
  int bitflip_counts;
  int depol1_counts;
  int depol2_counts;
  stringstream debug_info;
  vector<vector<bool>> syndromes;
};

class CodeCapacityShotDecoder : public DetectorTimeDecoder {
  // "TimeDecoder" for decoding a single round of error correction.
  // This is only useful for code capacity level simulations.
public:
  explicit CodeCapacityShotDecoder(int n_faults = 1)
      : DetectorTimeDecoder(n_faults) {}
  virtual ~CodeCapacityShotDecoder(){};
  virtual bool accept() { return true; }
  virtual string decoderId() {
    stringstream ss;
    ss << "codecap";
    return ss.str();
  }
  virtual void ensure_clear() {}
  virtual bool empty() { return last_syndrome.empty(); }
  virtual string str() { return "CodeCapacityShotDecoder"; };
};

extern DetectorTimeDecoder *newTimeDecoder(int t, const std::string &value);
extern DetectorTimeDecoder *newTimeDecoder(int t, const std::string &value,
                                           const TwoFlagBitLayoutSpec &layout);
extern vector<string> supportedDecoderIds();
} // namespace codez

#endif // CODEZ_DETECTOR_ACCUMULATOR
