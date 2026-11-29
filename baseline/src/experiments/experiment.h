//
// Created by Balint Pato on 4/26/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_EXPERIMENT_H
#define STEANE_EXPERIMENT_H

#include <ostream>
#include <string>

#include "../lib/file.h"
#include "../lib/stats.h"
#include "output.h"
#include <cfloat>
#include <unistd.h>
#include <vector>

using namespace codez;

struct SamplingInterval {
public:
  int extra = 3;
  // the start of the physical error rate to be sampled
  double p_start = -3.2;
  // range of physical error rate to be sampled, i.e.
  // from 10^(p_start) to 10^(p_end)
  double p_end = 0.8;
  // How many datapoints to take from p_start to p_end
  int resolution = 20;
  double tenpow(int j) {
    return p_start + ((double)((p_end - p_start) * j) / (double)resolution);
  }
  double physical_error_rate(int j) { return pow(10, tenpow(j)); }
  long long num_samples(int j, int num_tasks) {
    return pow(10, extra - tenpow(j)) / num_tasks;
  }

  friend std::ostream &operator<<(std::ostream &os,
                                  const SamplingInterval &rhs) {
    os << "extra: " << rhs.extra << " p_start: " << rhs.p_start
       << " p_end: " << rhs.p_end << " resolution: " << rhs.resolution;
    return os;
  }
};

struct SamplingResult {
public:
  SamplingResult(bool error, long double rounds, long double num_faults = 0,
                 long double discardedRounds = 0)
      : error(error), rounds(rounds), num_faults(num_faults),
        discardedRounds(discardedRounds) {}
  bool error;
  long double rounds;
  long double num_faults;
  long double discardedRounds;
};

static long double log_factorial(long n) {
  if (n < 20) {
    long double sum = 0;
    for (long k = 1; k < n + 1; k++) {
      sum += log(k);
    }
    return sum;
  }
  return (n + 0.5) * log(n) - n + log(2 * M_PI) / 2;
}

static long double log_binomial(long double p_l, long double num_logical_errors,
                                long double total) {
  long long misses = total - num_logical_errors;
  long double result = 0;
  if ((num_logical_errors > 0 && p_l == 0) || (misses > 0 && p_l == 1)) {
    result = -DBL_MAX;
  }
  if (p_l != 0) {
    result += log(p_l) * num_logical_errors;
  }
  if (p_l != 1) {
    result += log1p(-p_l) * misses;
  }

  auto log_n_choose_hits = log_factorial(total) - log_factorial(misses) -
                           log_factorial(num_logical_errors);
  result += log_n_choose_hits;
  return result;
}

// Stores statistics of samples and reports them in CSV files
class SamplingResultAggregator {
public:
  SamplingResultAggregator(long double p, string outputFile)
      : p(p), roundStats(), errorFaults(), noErrorFaults(),
        outputFile(outputFile) {
    if (!file_exists(outputFile)) {
      log_to_file(outputFile,
                  vector<string>{"num_logical_error", "num_samples", "p",
                                 "total_rounds", "min_rounds", "max_rounds"});
    }
  }
  void sample(SamplingResult result) {
    numErrors += result.error;
    if (result.error) {
      errorFaults.add(result.num_faults);
    } else {
      noErrorFaults.add(result.num_faults);
    }
    discardedRounds += result.discardedRounds;
    roundStats.add(result.rounds);
    totalRounds += result.discardedRounds + result.rounds;
    numSamples++;
  }

  void flush() {
    cout << "Flush: " << outputFile << ":" << (numErrors / numSamples) << "\n";

    log_to_file(outputFile, vector<long double>{
                                (long double)numErrors,
                                (long double)numSamples,
                                p,
                                roundStats.total(),
                                roundStats.min(),
                                roundStats.max(),
                            });
    vector<long double> keys;
    keys.reserve(roundStats.dist().size() + 1);
    keys.push_back(-1);
    vector<long double> vals;
    vals.reserve(roundStats.dist().size() + 1);
    vals.push_back(p);
    for (auto kv : roundStats.dist()) {
      keys.push_back(kv.first);
      vals.push_back(kv.second);
    }
    log_to_file(outputFile + ".dist", keys);
    log_to_file(outputFile + ".dist", vals);
  }

  long double p;
  long double discardedRounds = 0;
  long double totalRounds = 0;
  long double numErrors = 0;
  long double numSamples = 0;
  Stats roundStats;
  Stats errorFaults;
  Stats noErrorFaults;

  string statisticalSignificance() const {
    stringstream ss;
    auto max_log_likelihood =
        log_binomial(numErrors / numSamples, numErrors, numSamples);
    long double diff = 0.1;
    auto max_likelihood_plus = log_binomial(
        (1 + diff) * (numErrors / numSamples), numErrors, numSamples);
    auto max_likelihood_minus = log_binomial(
        (1 - diff) * (numErrors / numSamples), numErrors, numSamples);
    ss << "Log binomial: " << max_log_likelihood << " +" << diff * 100
       << "%: " << max_likelihood_plus << " -" << diff * 100
       << "%:" << max_likelihood_minus << " K_low: "
       << log10(exp(max_log_likelihood - max_likelihood_minus)) * 10 << " dHart"
       << " K_high: "
       << log10(exp(max_log_likelihood - max_likelihood_plus)) * 10 << " dHart"
       << "\n";

    return ss.str();
  }

  friend std::ostream &operator<<(std::ostream &os,
                                  const SamplingResultAggregator &rhs) {
    os << "=== Aggregated stats ===\n"

       << "\nnumErrors: " << rhs.numErrors << " numSamples: " << rhs.numSamples
       << "\n"
       << "--- statistical significance --- \n"
       << rhs.statisticalSignificance() << "\n"
       << "discardedRounds: " << rhs.discardedRounds << " ("
       << rhs.discardedRounds / rhs.totalRounds << ") \n"
       << "roundStats: \n " << rhs.roundStats << "\n"
       << "no error fault stats: \n"
       << rhs.noErrorFaults << "\n"
       << "error fault stats: \n"
       << rhs.errorFaults << "\n";

    os << "p: " << rhs.p << "\n"
       << "P_L: " << (rhs.numErrors / rhs.numSamples) << "\n";
    return os;
  }

private:
  string outputFile;
};

struct Params {
public:
  // /20 for 20x tasks (these will be calculated in parallel)
  int num_tasks = 20 * 16;

  std::vector<SamplingInterval> samplingIntervals = {SamplingInterval()};

  // sampling frequency
  int freq = 10000;
  // If true, it will print out after each freq rounds the histogram of
  // repetition counts for x and z syndrome measurements
  bool debug_measurement_histogram = false;
  bool debug_errors = false;
};

class Experiment {
public:
  Experiment(Params params, int seed) : params(params), seed(seed) {}
  virtual ~Experiment() {}
  virtual void prepare_for_sampling(long double p) { NOT_IMPLEMENTED(); }
  virtual void prepare_for_sampling_from_file(long double p,
                                              std::string schema_file) {
    NOT_IMPLEMENTED();
  }

  virtual void reset_code() { NOT_IMPLEMENTED(); }
  virtual void print_stats() { NOT_IMPLEMENTED(); }
  virtual SamplingResult sample() { NOT_IMPLEMENTED(); }
  virtual void cleanup_after_sampling() { NOT_IMPLEMENTED(); }

protected:
  Params params;
  int seed;
};

#endif // STEANE_EXPERIMENT_H
