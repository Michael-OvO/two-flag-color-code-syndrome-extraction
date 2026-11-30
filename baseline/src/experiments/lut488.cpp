///////////////////////////////////////////////////////////////////////////////
// lut488: lookup table for one two-flag schedule of the d = 9 4.8.8 code
// (two-flag project, 2026; not part of the original release).
//
//   lut488 --in schema.json [--t 4] [--no-write] [--sample5 N [--seed S]]
//
// Builds the effective parity matrix from the schema's event lists and the
// lookup table of every fault combination of size <= t. generate_lookup_table
// throws if two such combinations share a syndrome-and-flag pattern but differ
// in logical class, so a run that finishes with t = 4 shows that every
// combination of at most 4 faults (in the one-round model) is decoded
// correctly. An invalid schedule must make it throw.
//
// --sample5 N (S8 schedule ranking): draws N random sets of 5 distinct fault
// columns (all 259 columns, so each fault location counts once), decodes each
// key exactly as StrongCSSLutDecoder::syndrome_recovery does (t = 4 table,
// then the MIM radius-3 search in the same order), and reports the fraction
// whose predicted logical is wrong. This estimates the one-round 5-fault
// failure fraction of the schedule; it is a ranking proxy, not a logical
// error rate.
///////////////////////////////////////////////////////////////////////////////
#include "../error_correction/two_flag_488.h"
#include "../schema/schema.h"
#include <algorithm>
#include <cmath>
#include <random>
#include <tclap/CmdLine.h>

using namespace codez;

constexpr int KEY_BITS = 54;
using Key = std::bitset<KEY_BITS>;

template <int R, int C>
void sample5(const Matrix<GF2, R, C> &h_eff,
             tsl::sparse_map<Key, uint8_t> &lut, long n, int seed,
             const TwoFlagSchemaInfo &info) {
  static_assert(R == KEY_BITS + 1, "key size");
  std::vector<Key> cols(C);
  std::vector<bool> logicals(C);
  for (int c = 0; c < C; c++) {
    for (int r = 0; r < KEY_BITS; r++) {
      if (h_eff.coeff(r, c)) cols[c].set(r);
    }
    logicals[c] = (bool)h_eff.coeff(R - 1, c);
  }
  // MIM search space, sorted exactly as in StrongCSSLutDecoder
  auto mim_lookup = generate_lookup_table(h_eff, 3, false);
  std::vector<std::pair<Key, uint8_t>> mim(mim_lookup.begin(), mim_lookup.end());
  std::sort(mim.begin(), mim.end(),
            [](const std::pair<Key, uint8_t> &a, const std::pair<Key, uint8_t> &b) {
              return (a.second & 127) < (b.second & 127);
            });

  std::mt19937_64 rng(seed);
  std::uniform_int_distribution<int> pick(0, C - 1);
  long fail = 0, unresolved = 0;
  for (long s = 0; s < n; s++) {
    int idx[5];
    for (int i = 0; i < 5; i++) {
      bool dup;
      do {
        idx[i] = pick(rng);
        dup = false;
        for (int j = 0; j < i; j++) dup |= idx[j] == idx[i];
      } while (dup);
    }
    Key key;
    bool logical = false;
    for (int i = 0; i < 5; i++) {
      key ^= cols[idx[i]];
      logical ^= logicals[idx[i]];
    }
    bool pred = false;
    if (key.any()) {
      auto it = lut.find(key);
      if (it != lut.end()) {
        pred = it->second >> 7 & 1;
      } else {
        bool found = false;
        for (auto &m : mim) {
          auto jt = lut.find(key ^ m.first);
          if (jt != lut.end()) {
            pred = ((jt->second >> 7) ^ (m.second >> 7)) & 1;
            found = true;
            break;
          }
        }
        if (!found) unresolved++;
      }
    }
    if (pred != logical) fail++;
  }
  double f = (double)fail / n;
  std::cout << "SAMPLE5 " << info.placement << " " << info.pi << " n=" << n
            << " seed=" << seed << " fail=" << fail << " frac=" << f
            << " se=" << std::sqrt(f * (1 - f) / n)
            << " unresolved=" << unresolved << "\n";
}

int main(int argc, char **argv) {
  TCLAP::CmdLine cmd("Two-flag 4.8.8 d = 9 lookup table", ' ', "0.1");
  TCLAP::ValueArg<std::string> inArg("i", "in", "schema JSON", true, "", "string", cmd);
  TCLAP::ValueArg<int> tArg("t", "t", "max faults", false, 4, "int", cmd);
  TCLAP::SwitchArg noWrite("w", "no-write", "do not write the table", cmd, false);
  TCLAP::ValueArg<long> sampleArg("s", "sample5", "random 5-fault sets to decode", false, 0, "long", cmd);
  TCLAP::ValueArg<int> seedArg("y", "seed", "sampling seed", false, 1, "int", cmd);
  cmd.parse(argc, argv);

  SyndromeMeasurerWithSchema schema(inArg.getValue());
  Matrix<GF2, 24, 49> h = schema.dense_parity_check_matrix();
  auto info = TwoFlagSchemaInfo::read(inArg.getValue());
  auto h_eff = effective_parity_events<24, 49, 30, 180>(h, info);
  std::cout << "schedule " << info.placement << " " << info.pi << ", t = "
            << tArg.getValue() << "\n";
  try {
    auto lut = generate_lookup_table(h_eff, tArg.getValue());
    std::cout << "entries: " << lut.size() << "\n";
    if (!noWrite.getValue()) {
      write_to_file<54>(info.lut_filename(), lut);
      std::cout << "wrote " << info.lut_filename() << "\n";
    }
    std::cout << "RESULT distinguishable t=" << tArg.getValue() << "\n";
    if (sampleArg.getValue() > 0) {
      sample5(h_eff, lut, sampleArg.getValue(), seedArg.getValue(), info);
    }
  } catch (std::logic_error &e) {
    std::cout << "RESULT NOT distinguishable t=" << tArg.getValue() << ": "
              << e.what() << "\n";
    return 2;
  }
  return 0;
}
