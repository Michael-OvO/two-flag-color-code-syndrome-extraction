#if !defined(CODEZ_GENERIC_MONTE_CARLO_SIM_H)
#define CODEZ_GENERIC_MONTE_CARLO_SIM_H

#include "../error_correction/lut_decoder.h"
#include "../error_correction/time_decoder.h"
#include "../lib/config.h"
#include "../lib/errors.h"
#include "../lib/mem.h"
#include "../lib/stats.h"
#include "./online_circuit_experiment.h"
#include "experiment.h"
#include "git_version.h"

#include <chrono>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <nlohmann/json.hpp>
#include <regex>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#include <tclap/CmdLine.h>

using json = nlohmann::json;

namespace codez {

inline std::vector<uint32_t> parse_uint_list(const std::string &s) {
  std::vector<uint32_t> result;
  std::regex num_regex("\\d+");
  auto it = std::sregex_iterator(s.begin(), s.end(), num_regex);
  auto end = std::sregex_iterator();
  for (; it != end; ++it) {
    result.push_back(static_cast<uint32_t>(std::stoi(it->str())));
  }
  return result;
}

inline std::vector<int> parse_int_list(const std::string &s) {
  std::vector<int> result;
  std::regex num_regex("-?\\d+");
  auto it = std::sregex_iterator(s.begin(), s.end(), num_regex);
  auto end = std::sregex_iterator();
  for (; it != end; ++it) {
    result.push_back(std::stoi(it->str()));
  }
  return result;
}

template <typename Profile>
void run_experiment_thread(int pid, std::string filename,
                           std::string input_file_name, Params params,
                           SpaceDecoder<Profile::N_DATA> *space_decoder,
                           const TwoFlagBitLayoutSpec &time_layout,
                           std::string time_decoder_arg, long double p,
                           long max_samples, long max_errors, int seed,
                           bool overcounting_protection) {
  std::cout << "[Thread-" << pid << "] started.\n";
  std::cout << " Memory used: " << ((double)getMemoryUsed() / 1024 / 1024)
            << " GB\n";

  SamplingResultAggregator agg(p, filename + std::to_string(pid) + ".csv");
  DetectorTimeDecoder *time_decoder =
      time_decoder_arg == ""
          ? NULL
          : newTimeDecoder(Profile::TOLERANCE, time_decoder_arg, time_layout);

  Experiment *experiment = new OnlineCircuitExperiment<Profile::N_DATA>(
      params, filename, input_file_name, space_decoder, time_decoder, seed,
      overcounting_protection, true);

  std::cout << "[Thread-" << pid << "] "
            << "Total number of samples: " << N(max_samples) << "\n";

  experiment->prepare_for_sampling(p);

  ProgressBar pb(max_samples, [&pid, &agg, &experiment]() {
    std::cout << "[Thread-" << pid << "] " << agg << "\n";
    experiment->print_stats();
  });

  pb.start();
  for (long i = 0; i < max_samples; i++) {
    SamplingResult res = experiment->sample();
    agg.sample(res);
    pb.progress();
    if (agg.numErrors >= max_errors) {
      pb.total = agg.numSamples;
      std::cout << "Exiting early as max_errors " << max_errors
                << " reached.\n";
      break;
    }
  }
  pb.done();
  experiment->cleanup_after_sampling();

  agg.flush();
  delete experiment;
  std::cout << "[Thread-" << pid << "] finished.\n";
}

template <typename Profile> int run_distance_simulator_main(int argc, char *argv[]) {
  signal(SIGSEGV, handler);
  signal(SIGILL, handler);
  signal(SIGABRT, handler);
  std::cout << "Git version: " << kGitHash << "\n";
  std::cout << " Memory used: " << ((double)getMemoryUsed() / 1024 / 1024)
            << " GB\n";

  try {
    TCLAP::CmdLine cmd(Profile::DESCRIPTION, ' ', kGitHash);

    TCLAP::ValueArg<std::string> input_file_arg(
        "i", "in", "JSON schema file for circuit definition", true, "",
        "string", cmd);

    TCLAP::ValueArg<std::string> out_file_name_arg(
        "o", "out-file-name", "extensionless name of the output files", true,
        "", "string", cmd);

    TCLAP::ValueArg<long double> p_arg("p", "p", "physical error rate", true,
                                       -1, "double", cmd);

    TCLAP::ValueArg<long> n_arg("n", "nshots", "number of shots", true, 100000,
                                "long", cmd);

    TCLAP::ValueArg<int> max_errors_arg(
        "s", "max_errors", "maximum errors before early exit", false, 1000,
        "int", cmd);

    TCLAP::ValueArg<std::string> cnot_order_arg(
        "", "cnot-order",
        "CNOT ordering for weight-8 stabilizer (comma-separated, 8 values). "
        "Required in legacy mode, read from JSON in multi-config mode.",
        false, "", "string", cmd);

    TCLAP::ValueArg<std::string> flag1_gaps_arg(
        "", "flag1-gaps",
        "flag 1 gap positions (comma-separated, 2 values). "
        "Required in legacy mode, read from JSON in multi-config mode.",
        false, "", "string", cmd);

    TCLAP::ValueArg<std::string> flag2_gaps_arg(
        "", "flag2-gaps",
        "flag 2 gap positions (comma-separated, 2 values). "
        "Required in legacy mode, read from JSON in multi-config mode.",
        false, "", "string", cmd);

    TCLAP::ValueArg<int> twist_gap_arg(
        "", "twist-gap", "twist gap position (-1 for standard)", false, -1,
        "int", cmd);

    std::stringstream ss;
    for (const std::string &t : supportedDecoderIds()) {
      ss << t << ",\n";
    }

    TCLAP::ValueArg<std::string> time_decoder_arg(
        "a", "time_decoder",
        "time decoder scheme, supported:\n" + ss.str(), false,
        Profile::DEFAULT_TIME_DECODER, "string", cmd);

    TCLAP::ValueArg<int> thread_arg("j", "threads", "number of threads", false,
                                    1, "int", cmd);

    TCLAP::ValueArg<int> seed_arg(
        "y", "seed",
        "seed for pseudo-random generator, -1 means no predetermined seed",
        false, -1, "int", cmd);

    TCLAP::SwitchArg meet_in_the_middle_arg(
        "m", "mim", "enable meet-in-the-middle", cmd, false);

    TCLAP::SwitchArg overcounting_protection_arg(
        "v", "no_overcount", "enable overcount protection (slow)", cmd, false);

    TCLAP::ValueArg<int> config_idx_arg(
        "", "config-idx",
        "config index within multi-config batch JSON (-1 = legacy mode)",
        false, -1, "int", cmd);

    cmd.parse(argc, argv);

    int config_idx = config_idx_arg.getValue();
    std::string effective_input = input_file_arg.getValue();
    std::string temp_schema_path;
    std::vector<uint32_t> cnot_order;
    std::vector<int> flag1_gaps;
    std::vector<int> flag2_gaps;
    int twist_gap = -1;
    bool layout_variant = true;

    if (config_idx >= 0) {
      std::ifstream f(input_file_arg.getValue());
      if (!f.is_open()) {
        throw std::logic_error("Cannot open input file: " +
                               input_file_arg.getValue());
      }
      json batch = json::parse(f);
      f.close();

      auto &configs = batch["configs"];
      if (config_idx >= (int)configs.size()) {
        throw std::logic_error("config-idx " + std::to_string(config_idx) +
                               " out of range (batch has " +
                               std::to_string(configs.size()) + " configs)");
      }

      auto &cfg = configs[config_idx];
      cnot_order = cfg["cnot_order"].get<std::vector<uint32_t>>();
      flag1_gaps = cfg["flag1_gaps"].get<std::vector<int>>();
      flag2_gaps = cfg["flag2_gaps"].get<std::vector<int>>();
      twist_gap = cfg.value("twist_gap", -1);

      auto &noisy = cfg["noisy_circuits"];
      if (cfg.contains("ideal_measure_x")) {
        layout_variant =
            Profile::detect_layout_variant(cfg["ideal_measure_x"].get<std::string>());
      }

      long double p = p_arg.getValue();
      std::stringstream p_ss;
      p_ss << p;
      std::string p_key = p_ss.str();

      if (noisy.find(p_key) == noisy.end()) {
        long double min_diff = 1e100L;
        std::string closest_key;
        for (auto &[key, val] : noisy.items()) {
          long double diff = fabsl(stold(key) - p);
          if (diff < min_diff) {
            min_diff = diff;
            closest_key = key;
          }
        }

        long double tol =
            std::max((long double)1e-12L, fabsl(p) * (long double)1e-12L);
        if (!closest_key.empty() && min_diff <= tol) {
          p_key = closest_key;
          std::cout << "Note: using near-equal error-rate key " << p_key
                    << " for requested p=" << p << " (|diff|=" << min_diff
                    << ")\n";
        } else {
          std::stringstream available;
          bool first = true;
          for (auto &[key, val] : noisy.items()) {
            if (!first) {
              available << ",";
            }
            available << key;
            first = false;
          }
          throw std::logic_error(
              "Requested p=" + std::to_string((double)p) +
              " not found in batch JSON noisy_circuits. Available rates: [" +
              available.str() + "]");
        }
      }

      json flat;
      flat["checks"] = cfg["checks"];
      flat["ideal_measure_x"] = cfg["ideal_measure_x"];
      flat["ideal_measure_z"] = cfg["ideal_measure_z"];
      flat["noisy_measure_x"] = noisy[p_key]["noisy_measure_x"];
      flat["noisy_measure_z"] = noisy[p_key]["noisy_measure_z"];
      flat["input_noise"] = noisy[p_key]["input_noise"];

      temp_schema_path = "/tmp/" + std::string(Profile::NAME) + "_schema_cfg" +
                         std::to_string(config_idx) + "_p" + p_key + "_pid" +
                         std::to_string(getpid()) + ".json";
      std::ofstream out(temp_schema_path);
      out << flat.dump();
      out.close();

      effective_input = temp_schema_path;
      std::cout << "Extracted config " << config_idx
                << " (config_index=" << cfg.value("config_index", -1)
                << ") at p=" << p_key << "\n";
    } else {
      if (cnot_order_arg.getValue().empty()) {
        throw std::logic_error(
            "In legacy mode (no --config-idx), --cnot-order is required");
      }
      cnot_order = parse_uint_list(cnot_order_arg.getValue());
      flag1_gaps = parse_int_list(flag1_gaps_arg.getValue());
      flag2_gaps = parse_int_list(flag2_gaps_arg.getValue());
      twist_gap = twist_gap_arg.getValue();

      std::ifstream schema_in(input_file_arg.getValue());
      if (schema_in.is_open()) {
        try {
          json schema = json::parse(schema_in);
          if (schema.contains("ideal_measure_x")) {
            layout_variant = Profile::detect_layout_variant(
                schema["ideal_measure_x"].get<std::string>());
          }
        } catch (...) {
          // keep default layout
        }
        schema_in.close();
      }
    }

    if ((int)cnot_order.size() != Profile::CNOT_ORDER_SIZE) {
      throw std::logic_error("cnot-order must have exactly " +
                             std::to_string(Profile::CNOT_ORDER_SIZE) +
                             " elements, got " +
                             std::to_string(cnot_order.size()));
    }
    if ((int)flag1_gaps.size() != Profile::FLAG_GAPS_SIZE) {
      throw std::logic_error("flag1-gaps must have exactly " +
                             std::to_string(Profile::FLAG_GAPS_SIZE) +
                             " elements, got " +
                             std::to_string(flag1_gaps.size()));
    }
    if ((int)flag2_gaps.size() != Profile::FLAG_GAPS_SIZE) {
      throw std::logic_error("flag2-gaps must have exactly " +
                             std::to_string(Profile::FLAG_GAPS_SIZE) +
                             " elements, got " +
                             std::to_string(flag2_gaps.size()));
    }

    int n_threads = thread_arg.getValue();
    std::string filename = out_file_name_arg.getValue();

    std::cout << Profile::NAME << " simulation\n"
              << "  cnot_order: [";
    for (size_t i = 0; i < cnot_order.size(); i++) {
      std::cout << cnot_order[i] << (i + 1 < cnot_order.size() ? "," : "");
    }
    std::cout << "]\n"
              << "  flag1_gaps: [" << flag1_gaps[0] << "," << flag1_gaps[1]
              << "]\n"
              << "  flag2_gaps: [" << flag2_gaps[0] << "," << flag2_gaps[1]
              << "]\n"
              << "  twist_gap:  " << twist_gap << "\n"
              << "  p: " << p_arg.getValue() << "\n"
              << "  shots: " << n_arg.getValue() << "\n"
              << "  max_errors: " << max_errors_arg.getValue() << "\n"
              << "  threads: " << n_threads << "\n"
              << "  time_decoder: " << time_decoder_arg.getValue() << "\n"
              << "  layout: " << Profile::layout_summary(layout_variant)
              << "\n"
              << "  MIM: "
              << (meet_in_the_middle_arg.getValue() ? "on" : "off") << "\n"
              << "  Output: " << filename << "\n";

    auto start = std::chrono::high_resolution_clock::now();

    auto h = Profile::build_parity_check();
    auto h_eff_raw =
        Profile::compute_h_eff_raw(cnot_order, flag1_gaps, flag2_gaps, twist_gap);
    auto h_eff = Profile::reorder_h_eff(h_eff_raw);
    std::cout << "H_eff computed: " << h_eff.rows() << "x" << h_eff.cols()
              << "\n";

    SpaceDecoder<Profile::N_DATA> *space_decoder =
        new StrongCSSLutDecoder<Profile::N_GENS, Profile::N_DATA,
                                Profile::N_EFF_ROWS, Profile::N_EFF_COLS>(
            h, h_eff, Profile::TOLERANCE,
            meet_in_the_middle_arg.getValue() ? Profile::MIM_DISTANCE : 0, "",
            Profile::new_syndrome_layout(layout_variant));

    std::cout << "LUT decoder initialized.\n";

    TwoFlagBitLayoutSpec time_layout =
        Profile::two_flag_time_layout(layout_variant);

    Params params;
    params.num_tasks = n_threads;
    params.freq = 5000;
    params.debug_measurement_histogram = false;
    params.debug_errors = false;

    std::vector<std::thread> threads;
    for (int t = 0; t < n_threads; t++) {
      threads.emplace_back(
          run_experiment_thread<Profile>, t, filename, effective_input, params,
          space_decoder, time_layout, time_decoder_arg.getValue(),
          p_arg.getValue(), n_arg.getValue(), max_errors_arg.getValue(),
          seed_arg.getValue(), overcounting_protection_arg.getValue());
      std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
    for (auto &th : threads) {
      th.join();
    }

    if (!temp_schema_path.empty()) {
      std::remove(temp_schema_path.c_str());
    }

    auto stop = std::chrono::high_resolution_clock::now();
    auto duration =
        std::chrono::duration_cast<std::chrono::milliseconds>(stop - start);
    std::cout << duration.count() << "ms\n";
    return 0;
  } catch (const std::exception &e) {
    std::cerr << "Error: " << e.what() << "\n";
    return 1;
  }
}

} // namespace codez

#endif // CODEZ_GENERIC_MONTE_CARLO_SIM_H
