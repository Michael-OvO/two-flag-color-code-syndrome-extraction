///////////////////////////////////////////////////////////////////////////////
// Two-flag support for the d = 9 4.8.8 color code (two-flag project, 2026).
// Not part of the original release: see baseline/README.md, "Changes".
//
// The schema comes from experiments/488_vs_steane/schema488.py. Its measurement
// record per check type alternates syndrome bit / flag bit (squares: anc, flag;
// octagons: anc, flag1, PAD, flag2, with PAD a noiseless constant 0), so the
// baseline's time decoders run unchanged. The space decoder uses the 54 real
// bits (24 syndrome bits, 30 flag bits), mapped by PaddedFlagSyndromeBitLayout.
//
// effective_parity_events generalises effective_parity_single_flag (flags.h)
// from the fixed "d f d ... f d" gadget to any time-ordered event list: an
// ancilla fault just before event k propagates to every later partner (data
// qubits and flag CNOTs) of the same gadget. Columns, in order: data errors
// (N_QUBITS), flag measurement errors (N_FLAGS), ancilla faults (N_LOCATIONS,
// one per event). Rows: the 54 lookup bits in lut order, then the logical bit.
///////////////////////////////////////////////////////////////////////////////
#ifndef CODEZ_TWO_FLAG_488_H
#define CODEZ_TWO_FLAG_488_H

#include "../lib/gf2.h"
#include "../lib/linalg.h"
#include "./lut_decoder.h"
#include <Eigen/Dense>
#include <fstream>
#include <nlohmann/json.hpp>
#include <stdexcept>
#include <string>
#include <vector>

namespace codez {

struct TwoFlagSchemaInfo {
  // per check, time-ordered partners: q >= 0 data qubit, -(g+1) flag number g
  std::vector<std::vector<int>> events;
  std::vector<int> lut_record_index;    // lut bit -> position in one record half
  std::vector<int> lut_generator_index; // lut bit -> check index, -1 for a flag
  int record_half_size = 0;             // bits per check type, padding included
  std::vector<std::vector<std::string>> record_layout; // entries as strings
  std::string placement;
  std::string pi;

  static TwoFlagSchemaInfo read(const std::string &filename) {
    std::ifstream f(filename);
    if (!f.is_open()) {
      throw std::logic_error("File not found " + filename);
    }
    nlohmann::json j = nlohmann::json::parse(f);
    TwoFlagSchemaInfo info;
    info.events = j["events_global"].get<std::vector<std::vector<int>>>();
    info.lut_record_index = j["lut_record_index"].get<std::vector<int>>();
    info.lut_generator_index = j["lut_generator_index"].get<std::vector<int>>();
    info.record_half_size = (int)j["record_layout"].size();
    for (auto &e : j["record_layout"]) {
      std::vector<std::string> row;
      for (auto &x : e) {
        row.push_back(x.is_string() ? x.get<std::string>() : x.dump());
      }
      info.record_layout.push_back(row);
    }
    info.placement = j["schedule"]["placement"].get<std::string>();
    for (int d : j["schedule"]["pi"].get<std::vector<int>>()) {
      info.pi += std::to_string(d);
    }
    return info;
  }

  // Per (syndrome bit, flag bit) pair of the full [X | Z] padded record, the
  // gadget it belongs to (half * 1000 + check), for the time decoder's fault
  // count. Octagons: (anc, flag1) and (PAD, flag2) map to the same gadget.
  std::vector<int> flag_pair_groups() const {
    std::vector<int> out;
    for (int half = 0; half < 2; half++) {
      for (int j = 0; 2 * j + 1 < record_half_size; j++) {
        const auto &e = record_layout[2 * j + 1];
        if (e.size() < 2 || e[0] != "flag") {
          throw std::logic_error("record layout: odd position is not a flag");
        }
        out.push_back(half * 1000 + std::stoi(e[1]));
      }
    }
    return out;
  }

  std::string lut_filename() const {
    return "488d9_" + placement + "_" + pi + ".dat";
  }
};

template <int N_GENS, int N_QUBITS, int N_FLAGS, int N_LOCATIONS>
Matrix<GF2, N_GENS + N_FLAGS + 1, N_QUBITS + N_FLAGS + N_LOCATIONS>
effective_parity_events(Matrix<GF2, N_GENS, N_QUBITS> h,
                        const TwoFlagSchemaInfo &info) {
  constexpr int R = N_GENS + N_FLAGS + 1;
  constexpr int C = N_QUBITS + N_FLAGS + N_LOCATIONS;
  if ((int)info.events.size() != N_GENS) {
    throw std::logic_error("events: expected one list per check");
  }
  int n_locations = 0;
  for (auto &ev : info.events) {
    n_locations += (int)ev.size();
  }
  if (n_locations != N_LOCATIONS) {
    throw std::logic_error("N_LOCATIONS template parameter (" +
                           std::to_string(N_LOCATIONS) +
                           ") does not match the schema (" +
                           std::to_string(n_locations) + ")");
  }
  if ((int)info.lut_record_index.size() != N_GENS + N_FLAGS) {
    throw std::logic_error("lut_record_index has the wrong length");
  }

  Matrix<GF2, Dynamic, Dynamic> hd = h;
  Matrix<GF2, Dynamic, Dynamic> pinv = pseudoinverse(hd); // N_QUBITS x N_GENS

  // internal rows: syndrome 0..N_GENS-1, flag N_GENS + g, logical last
  Matrix<GF2, Dynamic, Dynamic> internal(R, C);
  internal.setZero();

  // a column from a data frame and a set of flipped flags
  auto fill = [&](int col, const Matrix<GF2, Dynamic, 1> &frame,
                  const std::vector<int> &flags) {
    Matrix<GF2, Dynamic, 1> syn = hd * frame;
    Matrix<GF2, Dynamic, 1> residual = pinv * syn + frame;
    GF2 logical(0);
    for (int q = 0; q < N_QUBITS; q++) {
      logical += residual[q];
    }
    for (int i = 0; i < N_GENS; i++) {
      internal(i, col) = syn[i];
    }
    for (int g : flags) {
      internal(N_GENS + g, col) += GF2(1);
    }
    internal(R - 1, col) = logical;
  };

  int col = 0;
  for (int q = 0; q < N_QUBITS; q++) { // data errors
    Matrix<GF2, Dynamic, 1> frame(N_QUBITS);
    frame.setZero();
    frame[q] = 1;
    fill(col++, frame, {});
  }
  for (int g = 0; g < N_FLAGS; g++) { // flag measurement errors
    Matrix<GF2, Dynamic, 1> frame(N_QUBITS);
    frame.setZero();
    fill(col++, frame, {g});
  }
  for (auto &ev : info.events) { // ancilla fault just before event k
    for (size_t k = 0; k < ev.size(); k++) {
      Matrix<GF2, Dynamic, 1> frame(N_QUBITS);
      frame.setZero();
      std::vector<int> flags;
      for (size_t l = k; l < ev.size(); l++) {
        if (ev[l] >= 0) {
          frame[ev[l]] += GF2(1);
        } else {
          flags.push_back(-ev[l] - 1);
        }
      }
      fill(col++, frame, flags);
    }
  }

  // reorder rows into lut order: per check its syndrome bit, then its flags
  Matrix<GF2, R, C> result;
  result.setZero();
  int flag_seen = 0;
  for (int b = 0; b < N_GENS + N_FLAGS; b++) {
    int gen = info.lut_generator_index[b];
    int row = gen >= 0 ? gen : N_GENS + flag_seen++;
    result.row(b) = internal.row(row);
  }
  if (flag_seen != N_FLAGS) {
    throw std::logic_error("lut_generator_index does not list every flag");
  }
  result.row(R - 1) = internal.row(R - 1);
  return result;
}

// Maps lut bit i to the padded measurement record. Offsets follow
// SingleFlagSyndromeBitLayout: generator bits come from one half of the
// [X-type record | Z-type record] vector, flag bits from the other.
class PaddedFlagSyndromeBitLayout : public StrongCSSSyndromeBitLayout {
public:
  PaddedFlagSyndromeBitLayout(std::vector<int> record_index,
                              std::vector<int> generator_index)
      : record_index(record_index), generator_index(generator_index) {}
  bool is_generator_bit(int i) override { return generator_index[i] >= 0; }
  int generator_bit_index(int i) override {
    assert(is_generator_bit(i));
    return generator_index[i];
  }
  bool single_axis_syn_bit(int i, vector<bool> syn, bool x) override {
    int half = (int)syn.size() / 2;
    int offset = is_generator_bit(i) ? (x ? 0 : half) : (x ? half : 0);
    return syn[offset + record_index[i]];
  }

private:
  std::vector<int> record_index;
  std::vector<int> generator_index;
};

} // namespace codez

#endif // CODEZ_TWO_FLAG_488_H
