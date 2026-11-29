
#if !defined(CODEZ_BARE_ANCILLA_TIME_DECODER_H)
#define CODEZ_BARE_ANCILLA_TIME_DECODER_H

#include "time_decoder.h"

namespace codez {

class BareAncillaShorDetectorDecoder : public DetectorTimeDecoder {
public:
  BareAncillaShorDetectorDecoder(int n_faults)
      : DetectorTimeDecoder(n_faults) {}
  virtual ~BareAncillaShorDetectorDecoder(){};
  string decoderId() override {
    stringstream ss;
    ss << "shor.bare";
    return ss.str();
  }
  virtual vector<bool> accumulate(const vector<bool> syndrome) override {
    bool trivial = count(syndrome) == 0;
    if (!trivial) {
      length_equal_tail = 1;
    } else {
      length_equal_tail++;
    }

    return DetectorTimeDecoder::accumulate(syndrome);
  }

  bool accept() override { return length_equal_tail >= n_faults + 1; }
  void ensure_clear() override { length_equal_tail = 0; }
  bool empty() override { return last_syndrome.empty(); }

  string str() override {
    stringstream ss;
    ss << "BareAncillaShor[t=" << n_faults
       << "] last_syndrome: " << pretty_str(last_syndrome) << "\n"
       << " length_equal_tail: " << length_equal_tail;
    ss << " syndromes: \n";
    int i = 1;
    for (auto syn : syndromes) {
      ss << i++ << ". ";
      ss << "\t -> " << pretty_blocks_syn(syn) << "\n";
    }
    return ss.str();
  }

protected:
  int length_equal_tail = 0;
};

class TwoTailedBareAncilla : public DetectorTimeDecoder {
public:
  TwoTailedBareAncilla(int n_faults, bool weak, ExitType exit_type)
      : DetectorTimeDecoder(n_faults), target_faults(n_faults), weak(weak),
        trivial_first_syndrome(true), exit_type(exit_type) {}
  virtual ~TwoTailedBareAncilla() {}
  string decoderId() override {
    stringstream ss;
    ss << "twotail.bare." << (weak ? "weak" : "strong") << "."
       << Conf::str(exit_type);
    return ss.str();
  }
  struct ZeroSequence {
  public:
    int start_idx;
    int alpha;
    int beta;
    int gamma;

    string debug_info;

    ZeroSequence(int start_idx, int alpha = 0, int beta = 0, int gamma = 0,
                 int mu = 0, int nu_prime = 0, int omega = 0)
        : start_idx(start_idx), alpha(alpha), beta(beta), gamma(gamma),
          debug_info("") {}

    bool operator==(const ZeroSequence &other) const {
      return start_idx == other.start_idx && alpha == other.alpha &&
             beta == other.beta && gamma == other.gamma;
    }
    bool operator!=(const ZeroSequence &other) const {
      return !(*this == other);
    }

    friend std::ostream &operator<<(std::ostream &os, const ZeroSequence &rhs) {
      os << "start_idx: " << rhs.start_idx << " alpha: " << rhs.alpha
         << " beta: " << rhs.beta << " gamma: " << rhs.gamma
         << " debug: " << rhs.debug_info;
      return os;
    }
  };

  struct ZeroSequenceIterator {
  public:
    ZeroSequenceIterator(vector<bool> delta)
        : delta(delta), cursor(delta.size() - 1) {
      scan_to_next();
    }
    ZeroSequence next() {
      if (!has_next()) {
        throw logic_error("iterator has no more items.");
      }

      ZeroSequence result(cursor);

      result.beta =
          count_faults_from_difference_vector(delta, cursor + 2, delta.size());

      while (cursor >= 0 && !delta[cursor]) {
        result.gamma++;
        cursor--;
      }

      result.start_idx = cursor + 1;
      result.alpha = count_faults_from_difference_vector(delta, 0, cursor);

      scan_to_next();
      return result;
    }
    bool has_next() { return cursor >= 0; }

  private:
    vector<bool> delta;
    int cursor;

    void scan_to_next() {
      while (cursor >= 0 && delta[cursor]) {
        cursor--;
      }
    }
  };

  ZeroSequenceIterator iterate_zero_sequences(vector<bool> delta) {

    return ZeroSequenceIterator(delta);
  }

  virtual vector<bool> accumulate(const vector<bool> syn_diff) override {
    DetectorTimeDecoder::accumulate(syn_diff);
    int n_syndrome_bits = count(syn_diff);
    if (syndromes.size() == 1) {
      int max_rounds = (n_faults + 1) * (n_faults + 1);
      difference.reserve(max_rounds);

      if (weak) {
        if (n_syndrome_bits > 0) {
          trivial_first_syndrome = false;
          target_faults = n_faults - 1;
        } else {
          trivial_first_syndrome = true;
          target_faults = n_faults;
        }
      }

    } else {
      difference.emplace_back(n_syndrome_bits > 0);
    }

    return last_syndrome;
  }

  virtual bool accept() override { return accept(delta_weak_prime()); }

  vector<bool> delta_weak_prime() {
    if (!weak || syndromes.empty()) {
      return difference;
    }
    vector<bool> diff_prime;

    if (trivial_first_syndrome) {
      diff_prime.reserve(difference.size() + 1);
      diff_prime.emplace_back(false);

      if (!difference.empty()) {
        diff_prime.emplace_back(difference[0]);
      }

    } else if (!difference.empty()) {
      diff_prime.reserve(difference.size() - 1);
    } else {
      return difference;
    }

    for (size_t i = 1; i < difference.size(); i++) {
      diff_prime.emplace_back(difference[i]);
    }

    return diff_prime;
  }

  ZeroSequence find_usable_zero_sequence(vector<bool> delta) {
    ZeroSequence zeros(-1);

    if (delta.empty()) {
      return zeros;
    }

    auto it = iterate_zero_sequences(delta);
    bool found_usable_zeros = false;

    while (!found_usable_zeros && it.has_next()) {
      zeros = it.next();
      found_usable_zeros = t_context(zeros) + zeros.gamma >= target_faults;
    }
    if (found_usable_zeros) {
      zeros.debug_info = "3.1";
    }
    int oneones = count_one_ones_from_difference_vector(delta, 0, delta.size());

    if (exit_type == Early && !found_usable_zeros && oneones >= target_faults) {
      zeros = ZeroSequence(delta.size(), oneones, 0, 0, 0);
      found_usable_zeros = true;
      zeros.debug_info = "3.2";
    }

    // cout << "Trivial first? " << trivial_first_syrdrome << "\n"
    //      << "Found usable zeros: " << found_usable_zeros << "\n"
    //      << "oneones: " << oneones << "\n"
    //      << "zeros: " << zeros << "\n"
    //      << " diff: " << pretty_str(delta) << "\n";

    return found_usable_zeros ? zeros : ZeroSequence(-1);
  }

  bool accept(vector<bool> delta) {

    auto zeros = find_usable_zero_sequence(delta);
    return zeros.start_idx > -1;
  }

  int t_context(ZeroSequence zeros) { return zeros.alpha + zeros.beta; }

  virtual void check_overcounting(ZeroSequence zeros) {
    int t_context_lower_bound = target_faults - zeros.gamma;
    int true_fault_count =
        sum_ints(true_fault_counts, 0, true_fault_counts.size());

    if (true_fault_count < t_context_lower_bound) {
      stringstream ss;
      ss << "Overcounting detected:" << this->str() << "\n";
      ss << "true fault count: " << true_fault_count
         << " estimated lower bound: " << t_context_lower_bound << "\n";
      ss << "t_context:" << t_context(zeros) << "\n";
      ss << "true faults per syndrome:" << ints_to_str(true_fault_counts, ",")
         << "\n";

      throw logic_error(ss.str());
    }
  }
  virtual OfflineTimeDecoderResult syndromes_for_offline_decoding_shot(
      OfflineDecodingDetectorShotIterator *shot) override {
    if (weak) {
      throw std::logic_error(
          "Offline decoding is not implemented for weak adaptive");
    }
    if (!empty()) {
      clear();
    }
    assert(shot->hasNext());
    vector<bool> logicals;
    logicals.reserve(100);
    bool logical = false;
    size_t idx = 0;
    bool accepted = false;
    OfflineDecodingDetectorRound round;
    while (shot->hasNext() && !accepted &&
           idx < (n_faults + 1) * (n_faults + 1)) {
      round = shot->nextRound();
      accumulate(round.noisy_syndrome);
      accepted = accept();
      logical ^= round.observable;
      logicals.reserve(logicals.size() + 1);
      logicals.emplace_back(logical);
      idx++;
    }

    size_t noisy_index = idx - 1;
    // the actual ideal syndrome is adjusted by adding the last_syndrome's
    // generator bits into the detector result that compares the generator
    // bits of the last noisy syndrome with the ideal bits
    auto ideal_syndrome = add(round.ideal_syndrome, last_syndrome);
    auto noisy_syndrome = last_syndrome;
    bool accepted_logical = logical;
    bool true_logical = logical;

    if (accepted) {
      // then we must have a trusted zero somewhere
      auto zeros = find_usable_zero_sequence(difference);
      // we pick the last one of the zero sequence
      noisy_index = zeros.start_idx + zeros.gamma;
      accepted_logical = logicals[noisy_index];
      // due to recovery, the final logical should be adjusted with the accepted
      // round's logical
      true_logical = accepted_logical ^ logical;
      noisy_syndrome = syndromes[noisy_index];
    }

    // final_ideal_syndrome = ideal_syndrome;

    // due to recovery, we need to adjust the ideal syndrome with the accepted
    // round's syndrome
    ideal_syndrome = add(ideal_syndrome, noisy_syndrome);

    // otherwise we'll just return the last round's as usual
    return OfflineTimeDecoderResult(
        {{noisy_index, noisy_syndrome, {}, accepted_logical},
         {idx - 1, {}, ideal_syndrome, true_logical}},
        {
            {"rounds", syndromes.size()},
        });
  }

  void merge_fault_counts(SyndromeMeasurer *measurer) {
    if (!measurer->supports_fault_counting()) {
      return;
    }
    assert(true_fault_counts.size() >= 2);
    int last_count = true_fault_counts.back();
    true_fault_counts.pop_back();
    last_count += true_fault_counts.back();
    true_fault_counts.pop_back();
    true_fault_counts.emplace_back(last_count);
    assert(true_fault_counts.size() == syndromes.size());
  }

  OnlineTimeDecoderResult d3_weak_syndromes(SyndromeMeasurer *measurer) {
    vector<bool> syn;

    auto syn_x = measure(measurer, "noisy_measure_x");
    auto syn_z = measure(measurer, "noisy_measure_z");
    concat(syn_x, syn_z, syn);

    // first one is just accumulated
    accumulate(syn);
    merge_fault_counts(measurer);
    // protocol 3.2
    if (trivial_first_syndrome) {

      // we measure the ideal syndrome, which we can trust
      syn_x = measure(measurer, "ideal_measure_x");
      syn_z = measure(measurer, "ideal_measure_z");
      concat(syn_x, syn_z, syn);

      return {
          {syndromes[0]},
          syn,
          {
              {"rounds", 1},
          },
      };
    }

    syn_x = measure(measurer, "noisy_measure_x");
    syn_z = measure(measurer, "noisy_measure_z");
    concat(syn_x, syn_z, syn);

    // from there after we need to calculate delta
    std::vector<bool> delta = add(last_syndrome, syn);

    accumulate(delta);
    merge_fault_counts(measurer);

    auto noisy_syndrome = last_syndrome;
    // we measure the ideal syndrome, which we can trust
    syn_x = measure(measurer, "ideal_measure_x");
    syn_z = measure(measurer, "ideal_measure_z");
    concat(syn_x, syn_z, syn);

    /// protocol 3.1.a
    if (noisy_syndrome == syndromes[0]) {
      return {{syndromes[0]},
              add(syn, syndromes[0]),
              {
                  {"rounds", 2},
              }};
    }
    return {
        {add(syn, syn)},
        syn,
        {
            {"rounds", 2},
        },
    };
  }
  // returns the list of syndromes the space decoder needs to recover
  virtual OnlineTimeDecoderResult
  syndromes_for_css_measurer(SyndromeMeasurer *measurer) override {
    if (!empty()) {
      clear();
    }
    if (weak && n_faults == 1) {
      return d3_weak_syndromes(measurer);
    }

    vector<bool> syn;
    debug_info << "round 1\n";
    measure(measurer, "input_noise");

    auto syn_x = measure(measurer, "noisy_measure_x");
    auto syn_z = measure(measurer, "noisy_measure_z");
    concat(syn_x, syn_z, syn);

    // first one is just accumulated
    accumulate(syn);
    merge_fault_counts(measurer);
    bool accepted = accept();
    int i = 1;
    while (!accepted && i < (n_faults + 1) * (n_faults + 1)) {
      debug_info << "round " << (i + 1) << "\n";
      measure(measurer, "input_noise");
      syn_x = measure(measurer, "noisy_measure_x");
      syn_z = measure(measurer, "noisy_measure_z");
      concat(syn_x, syn_z, syn);

      // from there after we need to calculate delta
      std::vector<bool> delta = add(syn, last_syndrome);

      accumulate(delta);
      merge_fault_counts(measurer);
      accepted = accept();
      i++;
    }

    auto ideal_syndrome = syn;
    // we measure the ideal syndrome, which we can trust
    syn_x = measure(measurer, "ideal_measure_x");
    syn_z = measure(measurer, "ideal_measure_z");
    concat(syn_x, syn_z, ideal_syndrome);

    // final_ideal_syndrome = ideal_syndrome;
    size_t noisy_index = syndromes.size() - 1;

    if (accepted) {

      // then we must have a trusted zero somewhere
      auto zeros = find_usable_zero_sequence(delta_weak_prime());

      if (measurer->supports_fault_counting()) {
        check_overcounting(zeros);
      }
      // we pick the last one of the zero sequence
      noisy_index = zeros.start_idx + zeros.gamma;
      if (weak) {

        if (trivial_first_syndrome && noisy_index < syndromes.size() - 1) {
          // we removed the first bit of delta, so zeros.start_idx is 1 less.
          // We need to add that back to get the right syndrome index
          noisy_index += 1;
        } else if (noisy_index > 0) {
          // we added an extra first bit to delta, so zeros.start_idx is 1
          // less. We need to add that back to get the right syndrome index
          noisy_index -= 1;
        }
      }
    }
    auto noisy_syndrome = syndromes[noisy_index];

    ideal_syndrome = add(ideal_syndrome, noisy_syndrome);

    return {{noisy_syndrome},
            ideal_syndrome,
            {
                {"rounds", syndromes.size()},
                {"faults",
                 sum_ints(true_fault_counts, 0, true_fault_counts.size())},

                {"bitflips", bitflip_counts},
                {"depol1", depol1_counts},
                {"depol2", depol2_counts},
            },
            debug_info.str()};
  }

  std::vector<bool> delta() { return difference; }

  int gamma(vector<bool> delta) {
    return delta.size() - (1 + last_one_idx(delta));
  }
  int gamma() { return gamma(difference); }

  virtual void ensure_clear() override {
    difference.clear();
    target_faults = n_faults;
    true_fault_counts.clear();
  }

  string str() override {
    stringstream ss;
    ss << str_name() << "\n"
       << " delta: " << ints_to_str(difference, ",")
       << " delta_weak_prime: " << ints_to_str(delta_weak_prime(), ",") << "\n";

    int i = 0;
    for (auto syn : syndromes) {
      ss << i++ << ". ";
      ss << "\t -> " << pretty_blocks_syn(syn) << "\n";
    }

    ss << "zero substrings:\n";
    auto it = iterate_zero_sequences(delta_weak_prime());
    while (it.has_next()) {
      ss << "\t -> " << it.next() << "\n";
    }
    ss << "11s: "
       << count_one_ones_from_difference_vector(delta_weak_prime(), 0,
                                                delta_weak_prime().size())
       << "\n";
    ss << "Usable zerosequence solution: \n"
       << find_usable_zero_sequence(delta_weak_prime()) << "\n";

    return ss.str();
  }

  bool empty() override { return syndromes.empty(); }

  virtual string str_name() {
    stringstream ss;
    ss << "TwoTailedBareAncilla" << (weak ? "Weak" : "Strong")
       << "[t=" << target_faults << "/" << n_faults << ", "
       << (exit_type == Early ? "+" : "-") << "early_exit";

    if (weak) {
      ss << ", " << (trivial_first_syndrome ? "+" : "-") << "trivial_first";
    }

    ss << "]";
    return ss.str();
  }
  // delta
  std::vector<bool> difference;

  int target_faults;
  bool weak;
  bool trivial_first_syndrome;
  ExitType exit_type;
};

/// @brief Tailed SFA with separated X and then Z measurements
/// This time decoder allows for a shortened measurement cycle by reducing the
/// target fault count for Z measurements by the minimum number of faults
/// required for X syndromes
class TwoTailedTwoPartBareAncilla : public TwoTailedBareAncilla {
public:
  /// @brief constructor
  /// @param n_faults
  /// @param force_last_zero
  TwoTailedTwoPartBareAncilla(int n_faults, PartOrder part_order,
                              ExitType exit_type)
      : TwoTailedBareAncilla(n_faults, false, exit_type),
        part_order(part_order), first_zero_sequence(-1) {}
  virtual ~TwoTailedTwoPartBareAncilla() {}

  string decoderId() override {
    stringstream ss;
    ss << "twotail_twopart.bare." << Conf::str(part_order) << "."
       << Conf::str(exit_type);
    return ss.str();
  }

  vector<bool> measure_padded_first(SyndromeMeasurer *measurer) {
    return measure_padded(measurer, part_order == ZX);
  }
  vector<bool> measure_padded_second(SyndromeMeasurer *measurer) {
    return measure_padded(measurer, part_order == XZ);
  }

  vector<bool> measure_padded(SyndromeMeasurer *measurer, bool z) {
    vector<bool> syn =
        measure(measurer, z ? "noisy_measure_z" : "noisy_measure_x");

    vector<bool> padding(syn.size(), false);

    if (z) {
      concat(padding, syn, syn);
    } else {
      concat(syn, padding, syn);
    }
    return syn;
  }
  virtual OfflineTimeDecoderResult syndromes_for_offline_decoding_shot(
      OfflineDecodingDetectorShotIterator *shot) override {

    throw std::logic_error(
        "Offline decoding is not possible for separated XZ/ZX decoding!");
  }

  void check_overcounting(ZeroSequence zeros) {
    int t_context_lower_bound = target_faults - zeros.gamma;
    int true_fault_count =
        sum_ints(true_fault_counts, 0, true_fault_counts.size());

    if (true_fault_count < t_context_lower_bound) {
      stringstream ss;
      ss << "Overcounting detected:" << this->str() << "\n";
      ss << "true fault count: " << true_fault_count
         << " estimated lower bound: " << t_context_lower_bound << "\n";
      ss << "t_context:" << t_context(zeros) << "\n";
      ss << "true faults per syndrome:" << ints_to_str(true_fault_counts, ",")
         << "\n";

      throw logic_error(ss.str());
    }
  }
  vector<bool> measure_first(SyndromeMeasurer *measurer) {
    if (!empty()) {
      clear();
    }
    measure(measurer, "input_noise");
    vector<bool> syn = measure_padded_first(measurer);
    // first one is just accumulated
    accumulate(syn);
    bool accepted = accept();
    int i = 1;
    while (!accepted && i < (n_faults + 1) * (n_faults + 1)) {
      // from there after we need to calculate delta
      measure(measurer, "input_noise");
      accumulate(add(measure_padded_first(measurer), last_syndrome));
      accepted = accept();
      i++;
    }

    auto first_syndrome =
        last_syndrome; // this will be s_first without the flags
    vector<bool> x_tail_syndrome = last_syndrome; // this will have f_first

    if (accepted) {
      // then we must have a trusted zero somewhere
      auto zeros = find_usable_zero_sequence(difference);
      first_zero_sequence = zeros;

      if (measurer->supports_fault_counting()) {
        check_overcounting(zeros);
      }
      // we pick the last one of the zero sequence so that the flags are fixed
      size_t middle_index = zeros.start_idx + zeros.gamma;
      first_syndrome = syndromes[middle_index];
    }

    return first_syndrome;
  }

  // returns the list of syndromes the space decoder needs to recover
  virtual OnlineTimeDecoderResult
  syndromes_for_css_measurer(SyndromeMeasurer *measurer) override {
    // variable names reflect head = x
    auto syn_first = measure_first(measurer);
    int head_rounds = syndromes.size();
    auto s_first = syn_first;

    // the number of faults are estimated from the difference vector
    t_first =
        count_faults_from_difference_vector(difference, 0, difference.size());

    // save debugging information before clearing out the state
    fault_count = sum_ints(true_fault_counts, 0, true_fault_counts.size());

    bf_count = bitflip_counts;
    dp1_count = depol1_counts;
    dp2_count = depol2_counts;

    first_diff = difference;
    first_syndromes = syndromes;

    debug_info << first_zero_sequence.debug_info << "\n";

    if (!empty()) {
      clear();
    }

    target_faults = max(0, target_faults - t_first);
    measure(measurer, "input_noise");
    vector<bool> syn = measure_padded_second(measurer);
    // first one is just accumulated
    accumulate(syn);

    vector<bool> second_syndrome =
        last_syndrome; // this will be s_second without the flags

    vector<bool> second_tail_syndrome = last_syndrome; // this will have f_z

    if (target_faults > 0) {
      bool accepted = accept();
      int i = 1;
      while (!accepted && i < (n_faults + 1) * (n_faults + 1)) {
        // from there after we need to calculate delta
        measure(measurer, "input_noise");
        accumulate(add(last_syndrome, measure_padded_second(measurer)));
        accepted = accept();
        i++;
      }

      second_syndrome =
          last_syndrome; // this will be s_second without the flags
      second_tail_syndrome = last_syndrome; // this will have f_z

      if (accepted) {
        // then we must have a trusted zero somewhere
        auto zeros = find_usable_zero_sequence(difference);
        debug_info << zeros.debug_info << "\n";
        if (measurer->supports_fault_counting()) {
          check_overcounting(zeros);
        }
        // we pick the last one of the zero sequence so that the flags are fixed
        size_t noisy_index = zeros.start_idx + zeros.gamma;
        second_syndrome = syndromes[noisy_index];
      }
    }

    // s_second is the second_syndrome without the flags
    auto s_second = second_syndrome;

    // we measure the ideal syndrome, which we can trust
    auto syn_x = measure(measurer, "ideal_measure_x");
    auto syn_z = measure(measurer, "ideal_measure_z");
    concat(syn_x, syn_z, syn);

    syn = add(syn, s_second);
    syn = add(syn, s_first);

    return {{s_first, s_second},
            syn,
            {
                {"rounds", syndromes.size() + head_rounds},
                {"head_rounds", head_rounds},
                {"tail_rounds", syndromes.size()},
                {"t_head", t_first},
                {"faults", fault_count + sum_ints(true_fault_counts, 0,
                                                  true_fault_counts.size())},

                {"bitflips", bf_count + bitflip_counts},
                {"depol1", dp1_count + depol1_counts},
                {"depol2", dp2_count + depol2_counts},
            },
            debug_info.str()};
  }

protected:
  virtual string str_name() override {
    stringstream ss;
    ss << "TwoTailedTwoPartBare" << (part_order == XZ ? "XZ" : "ZX")
       << "[t=" << n_faults << "," << (exit_type == Early ? "+" : "-")
       << "early_exit"

       << "\n";
    ss << "==== " << (part_order == XZ ? "X" : "Z") << " syndromes"
       << " ===============\n";

    ss << " delta: " << ints_to_str(first_diff, ",") << "\n";

    int i = 0;
    for (auto syn : first_syndromes) {
      ss << i++ << ". ";
      ss << "\t -> " << pretty_blocks_syn(syn) << "\n";
    }

    ss << "Usable zero: " << first_zero_sequence << "\n";

    ss << "faults: " << fault_count << "\n"

       << "bitflips: " << bf_count << "\n"
       << "depol1: " << dp1_count << "\n"
       << "depol2: " << dp2_count << "\n";

    ss << "==== " << (part_order == XZ ? "Z" : "X")
       << " syndromes [t=" << n_faults - t_first << "] ===============\n";

    return ss.str();
  }

private:
  PartOrder part_order;
  map<string, vector<int>> colors;
  ZeroSequence first_zero_sequence;
  vector<vector<bool>> first_syndromes;
  vector<bool> first_diff;
  int t_first = 0;
  int fault_count = 0;

  int bf_count = 0;
  int dp1_count = 0;
  int dp2_count = 0;
};

} // namespace codez

#endif // CODEZ_BARE_ANCILLA_TIME_DECODER_H
