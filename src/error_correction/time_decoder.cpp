///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 16/09/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "time_decoder.h"
#include "single_flag_time_decoder.h"
#include "two_flag_time_decoder.h"

namespace codez {

static size_t count_odd(vector<bool> syn) {
  size_t sum = 0;
  for (size_t i = 1; i < syn.size(); i += 2) {
    sum += syn[i];
  }
  return sum;
}

static TwoFlagBitLayoutSpec default_d5_two_flag_layout() {
  return {
      {0, 2, 4, 6, 8, 10, 12, 14},          // generator bits
      {1, 3, 5, 7, 9, 11, 13, 15, 17},      // flag bits
      {},                                   // z-tail defaults to flag bits
      {16},                                 // ignored bits
  };
}

static vector<DetectorTimeDecoder *>
supportedDecoders(int t, const TwoFlagBitLayoutSpec &two_flag_layout) {
  const vector<int> &generator_layout_bits = two_flag_layout.generator_layout_bits;
  const vector<int> &flag_layout_bits = two_flag_layout.flag_layout_bits;
  const vector<int> &z_tail_flag_layout_bits =
      two_flag_layout.z_tail_flag_layout_bits;
  const vector<int> &ignored_layout_bits = two_flag_layout.ignored_layout_bits;

  vector<DetectorTimeDecoder *> supported_decoders{
      new CodeCapacityShotDecoder(t),
      new TwoTailedSFATimeDecoder(t,                       //
                                  true,                    //
                                  DeltaBits::WithoutFlags, //
                                  ExitType::Early          //
                                  ),
      // Two-tailed one part - strong
      new TwoTailedSFATimeDecoder(t,                       //
                                  false,                   //
                                  DeltaBits::WithoutFlags, //
                                  ExitType::Early          //
                                  ),

      new TwoTailedSFATimeDecoder(t,                       //
                                  false,                   //
                                  DeltaBits::WithoutFlags, //
                                  ExitType::OnlyZeros      //
                                  ),
      new TwoTailedSFATimeDecoder(t,                    //
                                  false,                //
                                  DeltaBits::WithFlags, //
                                  ExitType::Early       //
                                  ),

      new TwoTailedSFATimeDecoder(t,                    //
                                  false,                //
                                  DeltaBits::WithFlags, //
                                  ExitType::OnlyZeros   //
                                  ),

      // Two-tailed one part - strong/weak, general 2-flag layout
      new TwoFlagTwoTailedSFATimeDecoder(t,                  //
                                         true,               //
                                         DeltaBits::WithoutFlags,
                                         ExitType::Early,    //
                                         generator_layout_bits,
                                         flag_layout_bits,
                                         z_tail_flag_layout_bits,
                                         ignored_layout_bits //
                                         ),
      new TwoFlagTwoTailedSFATimeDecoder(t,                  //
                                         false,              //
                                         DeltaBits::WithoutFlags,
                                         ExitType::Early,    //
                                         generator_layout_bits,
                                         flag_layout_bits,
                                         z_tail_flag_layout_bits,
                                         ignored_layout_bits //
                                         ),
      new TwoFlagTwoTailedSFATimeDecoder(t,                  //
                                         false,              //
                                         DeltaBits::WithoutFlags,
                                         ExitType::OnlyZeros, //
                                         generator_layout_bits,
                                         flag_layout_bits,
                                         z_tail_flag_layout_bits,
                                         ignored_layout_bits //
                                         ),
      new TwoFlagTwoTailedSFATimeDecoder(t,                 //
                                         false,             //
                                         DeltaBits::WithFlags,
                                         ExitType::Early,   //
                                         generator_layout_bits,
                                         flag_layout_bits,
                                         z_tail_flag_layout_bits,
                                         ignored_layout_bits //
                                         ),
      new TwoFlagTwoTailedSFATimeDecoder(t,                 //
                                         false,             //
                                         DeltaBits::WithFlags,
                                         ExitType::OnlyZeros, //
                                         generator_layout_bits,
                                         flag_layout_bits,
                                         z_tail_flag_layout_bits,
                                         ignored_layout_bits //
                                         ),

      // Two tailed two part

      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithoutFlags, //
                                  ColorStrategy::Joint,    //
                                  PartOrder::XZ,           //
                                  ExitType::Early          //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithoutFlags, //
                                  ColorStrategy::Joint,    //
                                  PartOrder::ZX,           //
                                  ExitType::Early          //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithFlags, //
                                  ColorStrategy::Joint, //
                                  PartOrder::XZ,        //
                                  ExitType::Early       //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithFlags, //
                                  ColorStrategy::Joint, //
                                  PartOrder::XZ,        //
                                  ExitType::OnlyZeros   //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithFlags, //
                                  ColorStrategy::Joint, //
                                  PartOrder::ZX,        //
                                  ExitType::OnlyZeros   //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithFlags, //
                                  ColorStrategy::Joint, //
                                  PartOrder::ZX,        //
                                  ExitType::Early       //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithoutFlags, //
                                  ColorStrategy::Joint,    //
                                  PartOrder::XZ,           //
                                  ExitType::OnlyZeros      //
                                  ),
      new TwoTailedTwoPartDecoder(t,
                                  DeltaBits::WithoutFlags, //
                                  ColorStrategy::Joint,    //
                                  PartOrder::ZX,           //
                                  ExitType::OnlyZeros      //
                                  ),

  };

  return supported_decoders;
}

vector<string> supportedDecoderIds() {
  vector<string> res;
  auto decs = supportedDecoders(1, default_d5_two_flag_layout());
  res.reserve(decs.size());
  for (auto decoder : decs) {
    res.emplace_back(decoder->decoderId());
  }
  return res;
}

DetectorTimeDecoder *newTimeDecoder(int t, const std::string &value) {
  return newTimeDecoder(t, value, default_d5_two_flag_layout());
}

DetectorTimeDecoder *newTimeDecoder(int t, const std::string &value,
                                    const TwoFlagBitLayoutSpec &layout) {
  unordered_map<std::string, DetectorTimeDecoder *> resolver{};
  auto decoders = supportedDecoders(t, layout);
  for (auto decoder : decoders) {
    resolver[decoder->decoderId()] = decoder;
  }

  if (resolver.find(value) != resolver.end()) {
    DetectorTimeDecoder *decoder = resolver[value];
    std::cout << "Time decoding with " << decoder->str() << "\n";
    return decoder;
  } else {
    stringstream ss;
    for (auto d : decoders) {
      ss << d->decoderId() << ",\n";
    }
    throw std::logic_error("Unrecognized time_decoder value: " + value +
                           " please pick between " + ss.str());
  }
}

vector<bool> add(vector<bool> left, vector<bool> right) {
  assert(left.size() == right.size());
  vector<bool> result = left;
  for (size_t i = 0; i < left.size(); i++) {
    result[i] = result[i] ^ right[i];
  }
  return result;
}

vector<bool> add_evens(vector<bool> left, vector<bool> right) {
  assert(left.size() == right.size());
  vector<bool> result = left;
  for (size_t i = 0; i < left.size() - 1; i += 2) {
    result[i] = result[i] ^ right[i];
  }
  return result;
}

vector<bool> add_odds(vector<bool> left, vector<bool> right) {
  assert(left.size() == right.size());
  vector<bool> result = left;
  for (size_t i = 0; i < left.size() - 1; i += 2) {
    result[i + 1] = result[i + 1] ^ right[i + 1];
  }
  return result;
}

size_t count(vector<bool> syn) {
  size_t sum = 0;
  for (size_t i = 0; i < syn.size(); i++) {
    sum += syn[i];
  }
  return sum;
}

size_t count_even(vector<bool> syn) {
  size_t sum = 0;
  for (size_t i = 0; i < syn.size(); i += 2) {
    sum += syn[i];
  }
  return sum;
}

void concat(vector<bool> first, vector<bool> second, vector<bool> &target) {
  target.clear();
  target.reserve(first.size() + second.size());
  copy_n(first.begin(), first.size(), back_inserter(target));
  copy_n(second.begin(), second.size(), back_inserter(target));
}

int count_faults_from_difference_vector(vector<bool> delta, int from, int to) {
  int count = 0;
  for (int i = from; i < to; i++) {
    if (delta[i]) {
      count++;
      if (i + 1 < (int)delta.size()) {
        if (delta[i + 1]) {
          i++;
        }
      }
    }
  }
  return count;
}

int count_one_ones_from_difference_vector(vector<bool> delta, int from,
                                          int to) {
  int count = 0;
  for (int i = from; i < to; i++) {
    if (delta[i]) {
      if (i + 1 < (int)delta.size()) {
        if (delta[i + 1]) {
          count++;
          i++;
        }
      }
    }
  }
  return count;
}

int last_one_idx(std::vector<bool> &delta) {
  for (int i = (int)delta.size() - 1; i >= 0; i--) {
    if (delta[i]) {
      return i;
    }
  }
  return -1;
}

int sum_ints(vector<int> ints, int from, int to) {
  int sum = 0;
  for (int i = max(0, from); i < min(to, (int)ints.size()); i++) {
    sum += ints[i];
  }
  return sum;
}

int sum_ints_above_one(vector<int> ints, int from, int to) {
  int sum = 0;
  for (int i = max(0, from); i < min(to, (int)ints.size()); i++) {
    sum += max(0, ints[i] - 1);
  }
  return sum;
}

vector<int> count_faults_per_generator(vector<vector<bool>> syndrome_history,
                                       size_t from, size_t to) {

  if (syndrome_history.empty()) {
    return {};
  }
  assert((syndrome_history.front().size() & 1) == 0);
  size_t r = syndrome_history.front().size() / 2;
  assert(r > 0);
  vector<int> result;
  result.reserve(r);
  assert(to - from >= 0);
  size_t n = to - from;

  for (size_t g = 0; g < r; g++) {
    vector<bool> delta;
    delta.reserve(n);
    int flags = 0;
    for (size_t i = from; i < to; i++) {
      delta.emplace_back(syndrome_history[i][2 * g]);
      flags += syndrome_history[i][2 * g + 1];
    }
    result.emplace_back(
        max(count_faults_from_difference_vector(delta, 0, n), flags));
  }
  return result;
}

int count_faults_from_indices(map<string, vector<int>> indices,
                              vector<vector<bool>> syndrome_history,
                              size_t eta_from, size_t eta_to) {
  vector<int> alphas =
      count_faults_per_generator(syndrome_history, 0, eta_from);
  int alpha_flag = 0;

  for (size_t s = 0; s < eta_from; s++) {
    alpha_flag += count_odd(syndrome_history[s]);
  }

  vector<int> betas = count_faults_per_generator(syndrome_history, eta_to,
                                                 syndrome_history.size());
  int beta_flag = 0;

  for (size_t s = eta_to; s < syndrome_history.size(); s++) {
    beta_flag += count_odd(syndrome_history[s]);
  }

  int alpha_max = alpha_flag;
  int beta_max = beta_flag;
  for (const auto &[color, idxs] : indices) {
    int alpha_color_count = 0;
    int beta_color_count = 0;
    for (auto idx : idxs) {
      alpha_color_count += alphas[idx];
      beta_color_count += betas[idx];
    }
    alpha_max = max(alpha_max, alpha_color_count);
    beta_max = max(beta_max, beta_color_count);
  }
  return alpha_max + beta_max;
}

size_t count_total_faults_from_indices(map<string, vector<int>> indices,
                                       vector<vector<bool>> syndrome_history) {
  vector<int> ts =
      count_faults_per_generator(syndrome_history, 0, syndrome_history.size());
  size_t flag = 0;

  for (size_t s = 0; s < syndrome_history.size(); s++) {
    flag += count_odd(syndrome_history[s]);
  }
  size_t total_max = flag;
  for (const auto &[color, idxs] : indices) {
    size_t color_count = 0;
    for (auto idx : idxs) {
      color_count += ts[idx];
    }

    total_max = max(total_max, color_count);
  }
  return total_max;
}

std::ostream &operator<<(std::ostream &os,
                         const OfflineDecodingDetectorRound &rhs) {
  os << "noisy_syndrome: " << pretty_blocks_flagged_syn(rhs.noisy_syndrome)
     << "\n"
     << "ideal_syndrome: " << pretty_blocks_flagged_syn(rhs.ideal_syndrome)
     << "\n"
     << "observable: " << rhs.observable;
  return os;
}

OfflineDecodingDetectorRound OfflineDecodingDetectorShotIterator::nextRound() {
  std::vector<bool> syn;
  syn.reserve(bits_per_round - 1);
  std::copy(shot.begin() + cursor * bits_per_round,
            shot.begin() + (cursor + 1) * bits_per_round - 1,
            std::back_inserter(syn));
  vector<bool> ideal_syn;
  ideal_syn.reserve(bits_per_round - 1);
  std::copy(shot.begin() + (cursor + 1) * bits_per_round,
            shot.begin() + (cursor + 2) * bits_per_round - 1,
            std::back_inserter(ideal_syn));
  // this is the detector value between the logical measurements of round
  // cursor+2 and round cursor+1 between the logical value of cursor+1 and
  // cursor+2, there are only noiseless extractions, hence this detector value
  // should be 0
  if (shot[(cursor + 2) * bits_per_round - 1]) {
    throw std::logic_error(
        "In round " + std::to_string(cursor) +
        " the 2nd noiseless logical observable should be the same as "
        "the 1st one, but they differ. Please double check your extraction "
        "circuit logic, namely that there are no error channels after the "
        "measurement and reset gates, and that the detectors are setup "
        "correctly.");
  }
  OfflineDecodingDetectorRound round{syn, ideal_syn,
                                     shot[(cursor + 1) * bits_per_round - 1]};
  cursor += 2;
  return round;
}
bool OfflineDecodingDetectorShotIterator::hasNext() {
  return (cursor + 1) * bits_per_round - 1 < shot.size();
}
bool OfflineDecodingDetectorRound::operator==(
    const OfflineDecodingDetectorRound &other) const {
  return noisy_syndrome == other.noisy_syndrome &&
         ideal_syndrome == other.ideal_syndrome &&
         observable == other.observable;
}
bool OfflineDecodingDetectorRound::operator!=(
    const OfflineDecodingDetectorRound &other) const {
  return !(*this == other);
}
} // namespace codez
