#if !defined(CODEZ_SINGLE_FLAG_TIME_DECODER_H)
#define CODEZ_SINGLE_FLAG_TIME_DECODER_H

#include "time_decoder.h"

namespace codez {
class SingleFlagShorDetectorDecoder : public DetectorTimeDecoder {
public:
  SingleFlagShorDetectorDecoder(int n_faults, DeltaBits deltaBits)
      : DetectorTimeDecoder(n_faults), delta_bits(deltaBits) {}
  virtual ~SingleFlagShorDetectorDecoder(){};
  string decoderId() override {
    stringstream ss;
    ss << "shor.single_flag." << Conf::str(delta_bits);
    return ss.str();
  }
  virtual vector<bool> accumulate(const vector<bool> syndrome) override {
    bool trivial = delta_bits == WithFlags ? count(syndrome) == 0
                                           : count_even(syndrome) == 0;
    if (!trivial) {
      length_equal_tail = 1;
    } else {
      length_equal_tail++;
    }

    return DetectorTimeDecoder::accumulate(syndrome);
  }
  virtual vector<bool> add_generator_bits(vector<bool> syn1,
                                          vector<bool> syn2) override {
    return add_evens(syn1, syn2);
  }
  virtual OnlineTimeDecoderResult
  syndromes_for_css_measurer(SyndromeMeasurer *measurer) override {
    auto result = DetectorTimeDecoder::syndromes_for_css_measurer(measurer);
    if (delta_bits == DeltaBits::WithoutFlags) {
      // first of all, the ideal decoder needs to deal with the flags of the
      // last syndrome
      result.ideal_syndrome = add_odds(result.ideal_syndrome, last_syndrome);
      // second, the noisy decoder needs to deal with the Z flags of the
      // previous syndrome as we measure X (so X flags are usable from this
      // round) and then Z (Z flags from this round can't be trusted)
      size_t n = result.rounds_to_decode[0].size();
      for (size_t i = n / 2 + 1; i < n; i += 2) {
        result.rounds_to_decode[0][i] = syndromes[syndromes.size() - 2][i];
      }
    }
    return result;
  }

  bool accept() override { return length_equal_tail >= n_faults + 1; }
  void ensure_clear() override { length_equal_tail = 0; }
  bool empty() override { return last_syndrome.empty(); }

  string str() override {
    stringstream ss;
    ss << "FlaggedShor[t=" << n_faults << ", "
       << (delta_bits == WithFlags ? "+" : "-") << "flags"
       << "] last_syndrome: " << pretty_str(last_syndrome) << "\n"
       << " length_equal_tail: " << length_equal_tail;
    ss << " syndromes: \n";
    int i = 1;
    for (auto syn : syndromes) {
      ss << i++ << ". ";
      ss << "\t -> " << pretty_blocks_flagged_syn(syn) << "\n";
    }
    return ss.str();
  }

protected:
  int length_equal_tail = 0;
  DeltaBits delta_bits;
};

class TwoTailedSFATimeDecoder : public DetectorTimeDecoder {
public:
  TwoTailedSFATimeDecoder(int n_faults, bool weak, DeltaBits delta_bits,
                          ExitType exit_type)
      : DetectorTimeDecoder(n_faults), flag_bits({}), target_faults(n_faults),
        weak(weak), delta_bits(delta_bits), trivial_first_syndrome(true),
        exit_type(exit_type) {}
  virtual ~TwoTailedSFATimeDecoder() {}
  string decoderId() override {
    stringstream ss;
    ss << "twotail." << (weak ? "wfa" : "sfa") << "." << Conf::str(delta_bits)
       << "." << Conf::str(exit_type);
    return ss.str();
  }
  struct ZeroSequence {
  public:
    int start_idx;
    int alpha;
    int beta;
    int gamma;
    int mu;
    int nu_prime;
    int omega;
    string debug_info;

    ZeroSequence(int start_idx, int alpha = 0, int beta = 0, int gamma = 0,
                 int mu = 0, int nu_prime = 0, int omega = 0)
        : start_idx(start_idx), alpha(alpha), beta(beta), gamma(gamma), mu(mu),
          nu_prime(nu_prime), omega(omega), debug_info("") {}

    bool operator==(const ZeroSequence &other) const {
      return start_idx == other.start_idx && alpha == other.alpha &&
             beta == other.beta && gamma == other.gamma && mu == other.mu &&
             nu_prime == other.nu_prime && omega == other.omega;
    }
    bool operator!=(const ZeroSequence &other) const {
      return !(*this == other);
    }

    friend std::ostream &operator<<(std::ostream &os, const ZeroSequence &rhs) {
      os << "start_idx: " << rhs.start_idx << " alpha: " << rhs.alpha
         << " beta: " << rhs.beta << " gamma: " << rhs.gamma
         << " mu: " << rhs.mu << " nu_prime: " << rhs.nu_prime
         << " omega: " << rhs.omega << " debug: " << rhs.debug_info;
      return os;
    }
  };

  struct ZeroSequenceIterator {
  public:
    ZeroSequenceIterator(vector<bool> delta, vector<int> flags)
        : delta(delta), flags(flags), cursor(delta.size() - 1) {
      scan_to_next();
    }
    ZeroSequence next() {
      if (!has_next()) {
        throw logic_error("iterator has no more items.");
      }

      ZeroSequence result(cursor);

      result.beta =
          count_faults_from_difference_vector(delta, cursor + 2, delta.size());
      result.omega = sum_ints(flags, cursor + 2, flags.size());

      result.nu_prime += max(flags[cursor + 1] - 1, 0);
      while (cursor >= 0 && !delta[cursor]) {
        result.gamma++;
        result.nu_prime += max(flags[cursor] - 1, 0);
        cursor--;
      }

      result.start_idx = cursor + 1;
      result.alpha = count_faults_from_difference_vector(delta, 0, cursor);
      result.mu = sum_ints(flags, 0, cursor + 1);

      scan_to_next();
      return result;
    }
    bool has_next() { return cursor >= 0; }

  private:
    vector<bool> delta;
    vector<int> flags;
    int cursor;

    void scan_to_next() {
      while (cursor >= 0 && delta[cursor]) {
        cursor--;
      }
    }
  };

  ZeroSequenceIterator iterate_zero_sequences(vector<bool> delta,
                                              vector<int> flags) {

    return ZeroSequenceIterator(delta, flags);
  }

protected:
  virtual vector<int> generator_bit_indices(size_t axis_bits) const {
    vector<int> indices;
    indices.reserve((axis_bits + 1) / 2);
    for (size_t i = 0; i < axis_bits; i += 2) {
      indices.emplace_back(i);
    }
    return indices;
  }

  virtual vector<int> flag_bit_indices(size_t axis_bits) const {
    vector<int> indices;
    indices.reserve(axis_bits / 2);
    for (size_t i = 1; i < axis_bits; i += 2) {
      indices.emplace_back(i);
    }
    return indices;
  }

  virtual vector<int> z_tail_flag_bit_indices(size_t axis_bits) const {
    return flag_bit_indices(axis_bits);
  }

  virtual vector<int> ignored_bit_indices(size_t axis_bits) const {
    (void)axis_bits;
    return {};
  }

  size_t bits_per_axis(size_t total_bits) {
    if ((total_bits & 1) != 0) {
      throw logic_error("Syndrome has odd number of bits: " +
                        to_string(total_bits));
    }
    size_t axis_bits = total_bits / 2;
    if (!bit_layout_validated) {
      validate_bit_layout(axis_bits);
      bit_layout_axis_bits = axis_bits;
      bit_layout_validated = true;
    } else if (bit_layout_axis_bits != axis_bits) {
      throw logic_error("Syndrome width changed from " +
                        to_string(bit_layout_axis_bits * 2) + " to " +
                        to_string(total_bits));
    }
    return axis_bits;
  }

  int count_generator_bits(const vector<bool> &syn) {
    size_t axis_bits = bits_per_axis(syn.size());
    auto generators = generator_bit_indices(axis_bits);
    return count_role_bits(syn, axis_bits, generators);
  }

  int count_flag_bits(const vector<bool> &syn) {
    size_t axis_bits = bits_per_axis(syn.size());
    auto flags = flag_bit_indices(axis_bits);
    return count_role_bits(syn, axis_bits, flags);
  }

  vector<bool> delta_with_current_flags(const vector<bool> &syn) {
    assert(syn.size() == last_syndrome.size());
    vector<bool> delta = syn;
    size_t axis_bits = bits_per_axis(syn.size());
    auto generators = generator_bit_indices(axis_bits);
    for (size_t axis = 0; axis < 2; axis++) {
      size_t offset = axis * axis_bits;
      for (int idx : generators) {
        size_t bit = offset + idx;
        delta[bit] = syn[bit] ^ last_syndrome[bit];
      }
    }
    return delta;
  }

  vector<bool> clear_generator_role_bits(const vector<bool> &syn) {
    vector<bool> result = syn;
    size_t axis_bits = bits_per_axis(result.size());
    auto generators = generator_bit_indices(axis_bits);
    for (size_t axis = 0; axis < 2; axis++) {
      size_t offset = axis * axis_bits;
      for (int idx : generators) {
        result[offset + idx] = false;
      }
    }
    return result;
  }

  vector<bool> clear_flag_role_bits(const vector<bool> &syn) {
    vector<bool> result = syn;
    size_t axis_bits = bits_per_axis(result.size());
    auto flags = flag_bit_indices(axis_bits);
    for (size_t axis = 0; axis < 2; axis++) {
      size_t offset = axis * axis_bits;
      for (int idx : flags) {
        result[offset + idx] = false;
      }
    }
    return result;
  }

  vector<bool> add_generator_role_bits(const vector<bool> &left,
                                       const vector<bool> &right) {
    assert(left.size() == right.size());
    vector<bool> result = left;
    size_t axis_bits = bits_per_axis(left.size());
    auto generators = generator_bit_indices(axis_bits);
    for (size_t axis = 0; axis < 2; axis++) {
      size_t offset = axis * axis_bits;
      for (int idx : generators) {
        size_t bit = offset + idx;
        result[bit] = left[bit] ^ right[bit];
      }
    }
    return result;
  }

  void merge_ideal_with_recovery(vector<bool> &ideal_syndrome,
                                 const vector<bool> &noisy_syndrome,
                                 const vector<bool> &tail_syndrome) {
    assert(ideal_syndrome.size() == noisy_syndrome.size());
    assert(ideal_syndrome.size() == tail_syndrome.size());
    size_t axis_bits = bits_per_axis(ideal_syndrome.size());
    auto generators = generator_bit_indices(axis_bits);
    auto flags = flag_bit_indices(axis_bits);
    for (size_t axis = 0; axis < 2; axis++) {
      size_t offset = axis * axis_bits;
      for (int idx : generators) {
        size_t bit = offset + idx;
        ideal_syndrome[bit] = ideal_syndrome[bit] ^ noisy_syndrome[bit];
      }
      for (int idx : flags) {
        size_t bit = offset + idx;
        ideal_syndrome[bit] = ideal_syndrome[bit] ^ tail_syndrome[bit];
      }
    }
  }

  void patch_without_flags_noisy_syndrome(vector<bool> &noisy_syndrome) {
    if (syndromes.size() < 2) {
      return;
    }
    size_t axis_bits = bits_per_axis(noisy_syndrome.size());
    auto z_tail_flags = z_tail_flag_bit_indices(axis_bits);
    const auto &previous = syndromes[syndromes.size() - 2];
    for (int idx : z_tail_flags) {
      noisy_syndrome[axis_bits + idx] = previous[axis_bits + idx];
    }
  }

private:
  static void validate_bit_indices(const vector<int> &indices, size_t axis_bits,
                                   const string &label, vector<bool> *used) {
    vector<bool> seen(axis_bits, false);
    for (int idx : indices) {
      if (idx < 0 || (size_t)idx >= axis_bits) {
        throw logic_error("Invalid " + label + " bit index " + to_string(idx) +
                          " for axis bits " + to_string(axis_bits));
      }
      if (seen[idx]) {
        throw logic_error("Duplicate " + label + " bit index " +
                          to_string(idx));
      }
      seen[idx] = true;
      if (used != nullptr) {
        if ((*used)[idx]) {
          throw logic_error("Bit index " + to_string(idx) +
                            " is assigned to multiple bit roles");
        }
        (*used)[idx] = true;
      }
    }
  }

  void validate_bit_layout(size_t axis_bits) const {
    auto generators = generator_bit_indices(axis_bits);
    auto flags = flag_bit_indices(axis_bits);
    auto ignored = ignored_bit_indices(axis_bits);
    vector<bool> used(axis_bits, false);
    validate_bit_indices(generators, axis_bits, "generator", &used);
    validate_bit_indices(flags, axis_bits, "flag", &used);

    validate_bit_indices(ignored, axis_bits, "ignored", nullptr);
    for (int idx : ignored) {
      if (used[idx]) {
        throw logic_error("Ignored bit index " + to_string(idx) +
                          " is assigned to generator or flag role");
      }
      used[idx] = true;
    }

    for (size_t i = 0; i < axis_bits; i++) {
      if (!used[i]) {
        throw logic_error("Bit index " + to_string(i) +
                          " is not assigned to generator, flag, or ignored role");
      }
    }

    auto z_tail_flags = z_tail_flag_bit_indices(axis_bits);
    validate_bit_indices(z_tail_flags, axis_bits, "z-tail flag", nullptr);
    vector<bool> flag_lookup(axis_bits, false);
    for (int idx : flags) {
      flag_lookup[idx] = true;
    }
    for (int idx : z_tail_flags) {
      if (!flag_lookup[idx]) {
        throw logic_error("z-tail flag bit index " + to_string(idx) +
                          " is not marked as a flag bit");
      }
    }
  }

  static int count_role_bits(const vector<bool> &syn, size_t axis_bits,
                             const vector<int> &role_bits) {
    int total = 0;
    for (size_t axis = 0; axis < 2; axis++) {
      size_t offset = axis * axis_bits;
      for (int idx : role_bits) {
        total += syn[offset + idx];
      }
    }
    return total;
  }

public:

  virtual vector<bool> accumulate(const vector<bool> syn_diff) override {
    DetectorTimeDecoder::accumulate(syn_diff);
    int n_syndrome_bits = count_generator_bits(syn_diff);
    int n_flag_bits = count_flag_bits(syn_diff);
    if (empty()) {
      int max_rounds = (n_faults + 1) * (n_faults + 1);
      difference.reserve(max_rounds);
      flag_bits.reserve(max_rounds);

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
      bool diff = delta_bits == WithFlags ? n_syndrome_bits + n_flag_bits > 0
                                          : n_syndrome_bits > 0;
      difference.emplace_back(diff);
    }

    flag_bits.emplace_back(n_flag_bits);

    return last_syndrome;
  }

  virtual bool accept() override {
    return accept(delta_weak_prime(), flags_weak_prime());
  }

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

  vector<int> flags_weak_prime() {
    if (!weak || syndromes.empty()) {
      return flag_bits;
    }
    vector<int> flags_prime;

    if (trivial_first_syndrome) {
      flags_prime.reserve(flag_bits.size() + 1);
      flags_prime.emplace_back(0);

      if (!flag_bits.empty()) {
        flags_prime.emplace_back(flag_bits[0]);
      }

    } else if (!difference.empty()) {
      flags_prime.reserve(flag_bits.size() - 1);
    } else {
      return flag_bits;
    }

    for (size_t i = 1; i < flag_bits.size(); i++) {
      flags_prime.emplace_back(flag_bits[i]);
    }

    return flags_prime;
  }

  ZeroSequence find_usable_zero_sequence(vector<bool> delta,
                                         vector<int> flags) {
    ZeroSequence zeros(-1);

    if (delta.empty()) {
      return zeros;
    }

    auto it = iterate_zero_sequences(delta, flags);
    bool found_usable_zeros = false;

    while (!found_usable_zeros && it.has_next()) {
      zeros = it.next();
      found_usable_zeros = t_context(zeros) + zeros.gamma >= target_faults;
    }
    if (found_usable_zeros) {
      zeros.debug_info = "3.1";
    }
    int oneones = count_one_ones_from_difference_vector(delta, 0, delta.size());
    // int alpha_all = count_faults_from_difference_vector(delta, 0,
    // delta.size());

    // int mu_flags_before_last = sum_ints(flag_bits, 0, flag_bits.size() - 1);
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

  bool accept(vector<bool> delta, vector<int> flags) {

    auto zeros = find_usable_zero_sequence(delta, flags);
    return zeros.start_idx > -1;
  }

  int t_context(ZeroSequence zeros) {

    return max(zeros.alpha, zeros.mu) + zeros.nu_prime +
           max(zeros.beta, zeros.omega);
  }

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
    auto ideal_syndrome = add_generator_role_bits(round.ideal_syndrome,
                                                  last_syndrome);
    auto noisy_syndrome = last_syndrome;
    bool accepted_logical = logical;
    bool true_logical = logical;

    if (accepted) {
      // then we must have a trusted zero somewhere
      auto zeros = find_usable_zero_sequence(difference, flag_bits);
      // we pick the last one of the zero sequence so that the flags are fixed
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
    merge_ideal_with_recovery(ideal_syndrome, noisy_syndrome, last_syndrome);

    if (delta_bits == DeltaBits::WithoutFlags) {
      // second, the noisy decoder needs to deal with the Z flags of the
      // previous syndrome as we measure X (so X flags are usable from this
      // round) and then Z (Z flags from this round can't be trusted)
      patch_without_flags_noisy_syndrome(noisy_syndrome);
    }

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
    auto delta = delta_with_current_flags(syn);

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
      syn_x = measure(measurer, "noisy_measure_x");
      syn_z = measure(measurer, "noisy_measure_z");
      concat(syn_x, syn_z, syn);

      // from there after we need to calculate delta
      std::vector<bool> delta = delta_with_current_flags(syn);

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
      auto zeros =
          find_usable_zero_sequence(delta_weak_prime(), flags_weak_prime());

      if (measurer->supports_fault_counting()) {
        check_overcounting(zeros);
      }
      // we pick the last one of the zero sequence so that the flags are fixed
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

    merge_ideal_with_recovery(ideal_syndrome, noisy_syndrome, last_syndrome);

    if (delta_bits == DeltaBits::WithoutFlags) {
      // second, the noisy decoder needs to deal with the Z flags of the
      // previous syndrome as we measure X (so X flags are usable from this
      // round) and then Z (Z flags from this round can't be trusted)
      patch_without_flags_noisy_syndrome(noisy_syndrome);
    }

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
  std::vector<bool> delta_prime() { return delta_prime(difference, flag_bits); }
  std::vector<bool> delta_prime(vector<bool> delta, vector<int> flags) {
    vector<bool> result = delta;
    int last_one = last_one_idx(delta);
    for (int i = 0; i < last_one + 1; i++) {
      if (flags[i] > 0) {
        if (i < last_one) {
          result[i] = 0;
        }
        if (i > 0) {
          result[i - 1] = 0;
        }
      }
    }
    return result;
  }

  int gamma(vector<bool> delta) {
    return delta.size() - (1 + last_one_idx(delta));
  }
  int gamma() { return gamma(difference); }

  int mu() { return mu(difference, flag_bits); }
  int mu(vector<bool> delta, vector<int> flags) {
    return sum_ints(flags, 0, last_one_idx(delta) + 1);
  }
  int nu() { return nu(difference, flag_bits); }

  int nu(vector<bool> delta, vector<int> flags) {
    int sum = 0;
    for (int i = last_one_idx(delta) + 1; i < (int)flags.size(); i++) {
      sum += max(0, flags[i] - 1);
    }
    return sum;
  }

  virtual void ensure_clear() override {
    flag_bits.clear();
    difference.clear();
    target_faults = n_faults;
    true_fault_counts.clear();
  }

  string str() override {
    stringstream ss;
    ss << str_name() << "\n"
       << " delta: " << ints_to_str(difference, ",")
       << " flags: " << ints_to_str(flag_bits, ",") << "\n"
       << " delta_weak_prime: " << ints_to_str(delta_weak_prime(), ",") << "\n";

    int i = 0;
    for (auto syn : syndromes) {
      ss << i++ << ". ";
      ss << "\t -> " << pretty_blocks_flagged_syn(syn) << "\n";
    }

    // ss << "ideal syndrome:\n\t -> "
    //    << pretty_blocks_flagged_syn(final_ideal_syndrome) << "\n";
    ss << "zero substrings:\n";
    auto it = iterate_zero_sequences(delta_weak_prime(), flags_weak_prime());
    while (it.has_next()) {
      ss << "\t -> " << it.next() << "\n";
    }
    ss << "11s: "
       << count_one_ones_from_difference_vector(delta_weak_prime(), 0,
                                                delta_weak_prime().size())
       << "\n";
    ss << "Usable zerosequence solution: \n"
       << find_usable_zero_sequence(delta_weak_prime(), flags_weak_prime())
       << "\n";

    return ss.str();
  }

  bool empty() override { return flag_bits.empty(); }

  virtual string str_name() {
    stringstream ss;
    ss << "TwoTailed" << (weak ? "W" : "S") << "FA[t=" << target_faults << "/"
       << n_faults << ", " << (delta_bits == WithFlags ? "+" : "-")
       << "delta_flags"
       << ", " << (exit_type == Early ? "+" : "-") << "early_exit";

    if (weak) {
      ss << ", " << (trivial_first_syndrome ? "+" : "-") << "trivial_first";
    }

    ss << "]";
    return ss.str();
  }
  // delta
  std::vector<bool> difference;

  vector<int> flag_bits;

  int target_faults;
  bool weak;
  DeltaBits delta_bits;
  bool trivial_first_syndrome;
  ExitType exit_type;
  bool bit_layout_validated = false;
  size_t bit_layout_axis_bits = 0;
};

/// @brief Tailed SFA with separated X and then Z measurements
/// This time decoder allows for a shortened measurement cycle by reducing the
/// target fault count for Z measurements by the minimum number of faults
/// required for X syndromes
class TwoTailedTwoPartDecoder : public TwoTailedSFATimeDecoder {
public:
  /// @brief constructor
  /// @param n_faults
  /// @param force_last_zero
  TwoTailedTwoPartDecoder(int n_faults, DeltaBits delta_bits,
                          ColorStrategy color_strategy, PartOrder part_order,
                          ExitType exit_type,
                          map<string, vector<int>> colors = {})
      : TwoTailedSFATimeDecoder(n_faults, false, delta_bits, exit_type),
        color_strategy(color_strategy), part_order(part_order), colors(colors),
        first_zero_sequence(-1) {

    assert(color_strategy == Joint ||
           (color_strategy == Separated && !colors.empty()));
  }
  virtual ~TwoTailedTwoPartDecoder() {}

  string decoderId() override {
    stringstream ss;
    ss << "twotail_twopart." << Conf::str(part_order) << "."
       << Conf::str(delta_bits) << "." << Conf::str(exit_type);
    return ss.str();
  }
  int t_context(ZeroSequence zeros, vector<vector<bool>> syns,
                map<string, vector<int>> indices, bool use_colors) {

    return use_colors
               ? count_faults_from_indices(indices, syns,
                                           max(0, (int)zeros.start_idx - 1),
                                           zeros.start_idx + zeros.gamma + 1)
               : (max(zeros.alpha, zeros.mu) + zeros.nu_prime +
                  max(zeros.beta, zeros.omega));
  }
  ZeroSequence find_usable_zero_sequence(vector<bool> delta, vector<int> flags,
                                         vector<vector<bool>> syns,
                                         map<string, vector<int>> indices,
                                         bool use_colors) {
    ZeroSequence zeros(-1);
    if (delta.empty()) {
      return zeros;
    }

    auto it = iterate_zero_sequences(delta, flags);
    bool found_usable_zeros = false;

    while (!found_usable_zeros && it.has_next()) {
      zeros = it.next();

      found_usable_zeros =
          zeros.gamma + t_context(zeros, syns, indices, use_colors) >=
          target_faults;
      zeros.debug_info = "3.1";
    }

    int oneones = count_one_ones_from_difference_vector(delta, 0, delta.size());
    // int mu_flags_before_last = sum_ints(flag_bits, 0, flag_bits.size() - 1);
    if (exit_type == Early && !found_usable_zeros && oneones >= target_faults) {
      zeros = ZeroSequence(delta.size(), oneones, 0, 0, 0);
      found_usable_zeros = true;
      zeros.debug_info = "3.2";
    }
    return found_usable_zeros ? zeros : ZeroSequence(-1);
  }

  bool accept(vector<bool> delta, vector<int> flags, vector<vector<bool>> syns,
              map<string, vector<int>> indices, bool use_colors) {
    auto zeros =
        find_usable_zero_sequence(delta, flags, syns, indices, use_colors);
    return zeros.start_idx > -1;
  }
  virtual bool accept() override {
    return accept(difference, flag_bits, syndromes, colors,
                  color_strategy == Separated);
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

  void check_overcounting(ZeroSequence zeros) {
    int t_context_lower_bound = target_faults - zeros.gamma;
    int true_fault_count =
        sum_ints(true_fault_counts, 0, true_fault_counts.size());

    if (true_fault_count < t_context_lower_bound) {
      stringstream ss;
      ss << "Overcounting detected:" << this->str() << "\n";
      ss << "true fault count: " << true_fault_count
         << " estimated lower bound: " << t_context_lower_bound << "\n";
      ss << "t_context:" << t_context(zeros, syndromes, colors, color_strategy)
         << "\n";
      ss << "true faults per syndrome:" << ints_to_str(true_fault_counts, ",")
         << "\n";

      throw logic_error(ss.str());
    }
  }
  pair<vector<bool>, vector<bool>> measure_first(SyndromeMeasurer *measurer) {
    if (!empty()) {
      clear();
    }

    vector<bool> syn = measure_padded_first(measurer);
    // first one is just accumulated
    accumulate(syn);
    bool accepted = accept();
    int i = 1;
    while (!accepted && i < (n_faults + 1) * (n_faults + 1)) {
      syn = measure_padded_first(measurer);
      // from there after we need to calculate delta
      std::vector<bool> delta = delta_with_current_flags(syn);

      accumulate(delta);
      accepted = accept();
      i++;
    }

    auto first_syndrome =
        last_syndrome; // this will be s_first without the flags
    vector<bool> x_tail_syndrome = last_syndrome; // this will have f_first

    if (accepted) {
      // then we must have a trusted zero somewhere
      auto zeros =
          find_usable_zero_sequence(difference, flag_bits, syndromes, colors,
                                    color_strategy == Separated);
      first_zero_sequence = zeros;

      if (measurer->supports_fault_counting()) {
        check_overcounting(zeros);
      }
      // we pick the last one of the zero sequence so that the flags are fixed
      size_t middle_index = zeros.start_idx + zeros.gamma;
      first_syndrome = syndromes[middle_index];
    }

    // s_first is the x_syndrome without the flags
    auto s_first = clear_flag_role_bits(first_syndrome);
    // f_first is the tail x syndrome without the generator bits
    auto f_first = clear_generator_role_bits(x_tail_syndrome);
    return {s_first, f_first};
  }

  // returns the list of syndromes the space decoder needs to recover
  virtual OnlineTimeDecoderResult
  syndromes_for_css_measurer(SyndromeMeasurer *measurer) override {
    // variable names reflect head = x
    auto syn_first = measure_first(measurer);
    int head_rounds = syndromes.size();
    auto s_first = syn_first.first;
    auto f_first = syn_first.second;

    if (color_strategy == Separated) {
      t_first = count_total_faults_from_indices(colors, syndromes);
    } else {
      auto alpha_first =
          count_faults_from_difference_vector(difference, 0, difference.size());
      auto mu_first = sum_ints(flag_bits, 0, flag_bits.size());
      t_first = max(alpha_first, mu_first);
    }

    // save debugging information before clearing out the state

    fault_count = sum_ints(true_fault_counts, 0, true_fault_counts.size());

    bf_count = bitflip_counts;
    dp1_count = depol1_counts;
    dp2_count = depol2_counts;

    first_diff = difference;
    first_flags = flag_bits;
    first_syndromes = syndromes;

    debug_info << first_zero_sequence.debug_info << "\n";

    if (!empty()) {
      clear();
    }

    target_faults = max(0, target_faults - t_first);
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
        syn = measure_padded_second(measurer);
        // from there after we need to calculate delta
        std::vector<bool> delta = delta_with_current_flags(syn);

        accumulate(delta);
        accepted = accept();
        i++;
      }

      second_syndrome =
          last_syndrome; // this will be s_second without the flags
      second_tail_syndrome = last_syndrome; // this will have f_z

      if (accepted) {
        // then we must have a trusted zero somewhere
        auto zeros =
            find_usable_zero_sequence(difference, flag_bits, syndromes, colors,
                                      color_strategy == Separated);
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
    auto s_second = clear_flag_role_bits(second_syndrome);
    // f_second is the tail second syndrome without the generator bits
    auto f_second = clear_generator_role_bits(second_tail_syndrome);

    // we measure the ideal syndrome, which we can trust
    auto syn_x = measure(measurer, "ideal_measure_x");
    auto syn_z = measure(measurer, "ideal_measure_z");
    concat(syn_x, syn_z, syn);

    syn = add(syn, s_second);
    syn = add(syn, s_first);
    syn = add(syn, f_second);

    return {{s_first, add(s_second, f_first)},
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
    ss << "TwoTailedSFASeparate" << (part_order == XZ ? "XZ" : "ZX")
       << "[t=" << n_faults << "," << (delta_bits == WithFlags ? "+" : "-")
       << "delta_flags"
       << "," << (exit_type == Early ? "+" : "-") << "early_exit"

       << "," << (color_strategy == Separated ? "+" : "-")
       << "separated_colors]\n";
    ss << "==== " << (part_order == XZ ? "X" : "Z") << " syndromes"
       << " ===============\n";

    ss << " delta: " << ints_to_str(first_diff, ",")
       << " flags: " << ints_to_str(first_flags, ",") << "\n";

    int i = 0;
    for (auto syn : first_syndromes) {
      ss << i++ << ". ";
      ss << "\t -> " << pretty_blocks_flagged_syn(syn) << "\n";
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
  ColorStrategy color_strategy;
  PartOrder part_order;
  map<string, vector<int>> colors;
  ZeroSequence first_zero_sequence;
  vector<vector<bool>> first_syndromes;
  vector<bool> first_diff;
  vector<int> first_flags;
  int t_first = 0;
  int fault_count = 0;

  int bf_count = 0;
  int dp1_count = 0;
  int dp2_count = 0;
};

} // namespace codez

#endif // CODEZ_SINGLE_FLAG_TIME_DECODER_H
