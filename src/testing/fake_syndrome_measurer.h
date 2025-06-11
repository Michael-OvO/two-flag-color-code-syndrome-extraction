#if !defined(CODEZ_TESTING_FAKE_SYNDROME_MEASURER_H)
#define CODEZ_TESTING_FAKE_SYNDROME_MEASURER_H

#include "../error_correction/time_decoder.h"
#include "../schema/schema.h"

using namespace std;
using namespace codez;

namespace codez_testing {

class FakeSyndromeMeasurer : public SyndromeMeasurer {
public:
  FakeSyndromeMeasurer(vector<vector<bool>> noisy_x_syndromes,
                       vector<vector<bool>> noisy_z_syndromes,
                       vector<vector<bool>> ideal_x_syndromes,
                       vector<vector<bool>> ideal_z_syndromes,
                       map<string, vector<int>> fake_indices = {})
      : noisy_x_syndromes(noisy_x_syndromes),
        noisy_z_syndromes(noisy_z_syndromes),
        ideal_x_syndromes(ideal_x_syndromes),
        ideal_z_syndromes(ideal_z_syndromes), fake_indices(fake_indices) {}

  static SyndromeMeasurer *fromSyndromeList(string syns) {
    istringstream iss(syns);
    vector<vector<bool>> noisy_x_syndromes;
    vector<vector<bool>> noisy_z_syndromes;
    vector<vector<bool>> ideal_x_syndromes;
    vector<vector<bool>> ideal_z_syndromes;

    for (std::string line; std::getline(iss, line);) {
      vector<bool> syn_x;
      syn_x.reserve(line.length() / 2);
      for (size_t i = 0; i < line.length() / 2; i++) {
        syn_x.emplace_back(line[i] == '1');
      }

      vector<bool> syn_z;
      syn_z.reserve(line.length() / 2);
      for (size_t i = line.length() / 2; i < line.length(); i++) {
        syn_z.emplace_back(line[i] == '1');
      }

      noisy_x_syndromes.emplace_back(syn_x);
      noisy_z_syndromes.emplace_back(syn_z);
    }

    ideal_x_syndromes.emplace_back(noisy_x_syndromes.back());
    noisy_x_syndromes.pop_back();
    ideal_z_syndromes.emplace_back(noisy_z_syndromes.back());
    noisy_z_syndromes.pop_back();
    return new FakeSyndromeMeasurer(noisy_x_syndromes, noisy_z_syndromes,
                                    ideal_x_syndromes, ideal_z_syndromes);
  }

  virtual vector<bool> measure(string function_name) override {
    if (function_name == "noisy_measure_x") {
      return pop_first(&noisy_x_syndromes, function_name);
    } else if (function_name == "noisy_measure_z") {
      return pop_first(&noisy_z_syndromes, function_name);
    } else if (function_name == "ideal_measure_x") {
      return pop_first(&ideal_x_syndromes, function_name);
    } else if (function_name == "ideal_measure_z") {
      return pop_first(&ideal_z_syndromes, function_name);
    } else if (function_name == "input_noise") {
      return {};
    }
    NOT_IMPLEMENTED();
  }

  virtual vector<int> indices(string label) override {
    return fake_indices[label];
  }

private:
  vector<bool> pop_first(vector<vector<bool>> *responses,
                         string function_name) {
    if (responses->empty()) {
      throw logic_error("Ran out of responses for " + function_name);
    }
    auto result = responses->front();
    responses->erase(responses->begin());
    return result;
  }
  vector<vector<bool>> noisy_x_syndromes;
  vector<vector<bool>> noisy_z_syndromes;
  vector<vector<bool>> ideal_x_syndromes;
  vector<vector<bool>> ideal_z_syndromes;
  map<string, vector<int>> fake_indices;
};

} // namespace codez_testing

#endif // CODEZ_TESTING_FAKE_SYNDROME_MEASURER_H
