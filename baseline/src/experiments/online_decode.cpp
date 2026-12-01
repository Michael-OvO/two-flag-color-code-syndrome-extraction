//
// Created by Balint Pato on 12/20/21.
// Copyright (c) 2021 Balint Pato. All rights reserved.
//

#include "../error_correction/lut_decoder.h"
#include "../error_correction/single_flag_time_decoder.h"
#include "../error_correction/two_flag_488.h"
#include "../lib/config.h"
#include "../lib/errors.h"
#include "../lib/flags.h"
#include "../lib/mem.h"
#include "../lib/stats.h"
#include "./online_circuit_experiment.h"
#include "experiment.h"
#include "git_version.h"

#include <chrono>
#include <cmath>

#include <tclap/CmdLine.h>
#include <thread>

using namespace std;
using namespace std::chrono;
using namespace codez;
using namespace codez;

template <int N_DATA>
void experiment(int pid, string filename, string inputFileName,
                string experiment_type, Params params,
                SpaceDecoder<N_DATA> *spaceDecoder, string time_decoder_arg,
                int tolerance, long double p, long max_samples, long max_errors,
                int seed, bool overcountingProtection) {
  cout << "[Thread-" << pid << "] "
       << "started.\n";
  cout << " Memory used: " << ((double)getMemoryUsed() / 1024 / 1024)
       << " GB\n";
  SamplingResultAggregator agg(p, filename + to_string(pid) + ".csv");
  DetectorTimeDecoder *time_decoder =
      time_decoder_arg == "" ? NULL
                             : newTimeDecoder(tolerance, time_decoder_arg);

  Experiment *experiment = new OnlineCircuitExperiment<N_DATA>(
      params, filename, inputFileName, spaceDecoder, time_decoder, seed,
      overcountingProtection, true);

  long long samples_left = max_samples;

  cout << "[Thread-" << pid << "] "
       << "Total number of samples: " << N(samples_left) << "\n";

  experiment->prepare_for_sampling(p);

  ProgressBar pb(max_samples, [&pid, &agg, &max_samples, &experiment]() {
    cout << "[Thread-" << pid << "] " << agg << "\n";

    experiment->print_stats();
  });

  pb.start();
  for (int i = 0; i < max_samples; i++) {
    samples_left--;
    SamplingResult res = experiment->sample();
    agg.sample(res);
    pb.progress();
    if (agg.numErrors >= max_errors) {
      pb.total = agg.numSamples;
      cout << "Exiting early as max_errors " << max_errors << " reached.\n";
      break;
    }
  }
  pb.done();
  experiment->cleanup_after_sampling();

  agg.flush();

  delete experiment;
  cout << "[Thread-" << pid << "] finished \n";
}

int main(int argc, char *argv[]) {
  signal(SIGSEGV, handler);
  signal(SIGILL, handler);
  signal(SIGABRT, handler);
  cout << "Git version: " << kGitHash << "\n";

  cout << " Memory used: " << ((double)getMemoryUsed() / 1024 / 1024)
       << " GB\n";

  TCLAP::CmdLine cmd("Runs serial sample-decode-predict steps, allows for "
                     "debugging individual errors"
                     "provides logical error samples in the output CSV.",
                     ' ', kGitHash);

  TCLAP::ValueArg<string> outFileNameArg(
      "o", "out-file-name", "the extensionless name of the output files", true,
      "", "string", cmd);

  TCLAP::ValueArg<string> spaceDecoderArg("d", "space-decoder",
                                          "type of space decoder", false, "ft",
                                          "string", cmd);

  TCLAP::ValueArg<string> noiseModelArg("x", "noise-model",
                                        "the noise model used", false,
                                        "circuit", "string", cmd);

  TCLAP::ValueArg<int> threadArg("j", "threads", "number of threads to use",
                                 false, 1, "int", cmd);

  TCLAP::ValueArg<string> codeArg("c", "code", "error correcting code", true,
                                  "", "string", cmd);

  TCLAP::ValueArg<int> maxErrorsArg("s", "max_errors",
                                    "maximum number of errors to stop at",
                                    false, 1000, "int", cmd);

  TCLAP::ValueArg<int> seedArg(
      "y", "seed",
      "seed for the pseudo-random generator, -1 means no predetermined seed",
      false, -1, "int", cmd);

  TCLAP::ValueArg<string> inputFileArg(
      "i", "in", "input file for the code definition", true, "", "string", cmd);

  TCLAP::ValueArg<long double> pArg(
      "p", "p",
      "physical error rate for depolarizing model - this is purely for "
      "convenience, only used in the output CSV",
      true, -1, "double", cmd);

  TCLAP::ValueArg<long> nArg("n", "nshots",
                             "number of shots expected, this is for "
                             "convenience, only used for progress tracking",
                             true, 100000, "long", cmd);
  TCLAP::SwitchArg meetInTheMiddleArg("m", "mim", "enable meet in the middle",
                                      cmd, false);
  TCLAP::SwitchArg noFlagGroupsArg(
      "", "no_flag_groups",
      "488_d9 only: count every raised flag bit as one fault in the time "
      "decoder (the original single-flag rule; S8/S9 behaviour)",
      cmd, false);
  TCLAP::ValueArg<int> lutTArg(
      "", "lut_t",
      "488_d9 only: max fault size of the lookup table (an invalid control "
      "schedule needs 3)",
      false, 4, "int", cmd);
  TCLAP::SwitchArg overcountingProtection(
      "v", "no_overcount", "enable overcount protection (slow)", cmd, false);

  TCLAP::SwitchArg debugErrorsArg(
      "e", "debugerrs", "debug errors and stop at the first 10 errors", cmd,
      false);

  TCLAP::SwitchArg debugRoundsArg("w", "debugrounds", "debug rounds", cmd,
                                  false);

  stringstream ss;

  for (string t : supportedDecoderIds()) {
    ss << t << ",\n";
  }

  TCLAP::ValueArg<string> timeDecoderArg(
      "a", "time_decoder", "time_decoder scheme, supported items:\n" + ss.str(),
      false, "shor", "string", cmd);

  cmd.parse(argc, argv);

  int n_threads = threadArg.getValue();

  string spaceDecoder = spaceDecoderArg.getValue();

  string experiment_type = noiseModelArg.getValue();

  string filename = outFileNameArg.getValue();

  cout << "Running on " << n_threads << " threads."
       << "\n"
       << "Noise model : " << experiment_type << "\n"
       << "Space decoder: LUTDecoder"
       << "[" << (meetInTheMiddleArg.getValue() ? "+" : "-") << "MIM]\n"
       << "Output file: " << filename << "\n";

  auto start = high_resolution_clock::now();

  Params params;
  params.num_tasks = n_threads;
  params.freq = 5000;
  params.debug_measurement_histogram = false;
  params.debug_errors = debugErrorsArg.getValue();

  if (codeArg.getValue() == "steane_l2") {
    SyndromeMeasurerWithSchema schema(inputFileArg.getValue());
    auto ordering = schema.sparse_parity_with_ordering();
    auto h = schema.dense_parity_check_matrix();
    auto h_eff = effective_parity_single_flag<24, 49, 168>(h, ordering);
    SpaceDecoder<49> *space_decoder = new StrongCSSLutDecoder<24, 49, 49, 241>(
        h, h_eff, 4, meetInTheMiddleArg.getValue() ? 3 : 0, "stl2.dat");

    vector<thread> threads;
    for (int t = 0; t < n_threads; t++) {
      threads.emplace_back(
          experiment<49>, t, filename, inputFileArg.getValue(), experiment_type,
          params, space_decoder, timeDecoderArg.getValue(), 4, pArg.getValue(),
          nArg.getValue(), maxErrorsArg.getValue(), seedArg.getValue(),
          overcountingProtection.getValue());
      // hack to stagger thread starting logs
      this_thread::sleep_for(100ms);
    }
    for (auto &th : threads) {
      th.join();
    }

  } else if (codeArg.getValue() == "color_code_d9") {

    SyndromeMeasurerWithSchema schema(inputFileArg.getValue());
    auto ordering = schema.sparse_parity_with_ordering();
    auto h = schema.dense_parity_check_matrix();
    auto h_eff = effective_parity_single_flag<30, 61, 216>(h, ordering);

    SpaceDecoder<61> *space_decoder = new StrongCSSLutDecoder<30, 61, 61, 307>(
        h, h_eff, 4, meetInTheMiddleArg.getValue() ? 3 : 0, "tccd9.dat");

    vector<thread> threads;
    for (int t = 0; t < n_threads; t++) {
      threads.emplace_back(
          experiment<61>, t, filename, inputFileArg.getValue(), experiment_type,
          params, space_decoder, timeDecoderArg.getValue(), 4, pArg.getValue(),
          nArg.getValue(), maxErrorsArg.getValue(), seedArg.getValue(),
          overcountingProtection.getValue());
      // hack to stagger thread starting logs
      this_thread::sleep_for(100ms);
    }
    for (auto &th : threads) {
      th.join();
    }

  } else if (codeArg.getValue() == "488_d9") {
    // Two-flag 4.8.8 d = 9 (two-flag project; not in the original release).
    // Schema from experiments/488_vs_steane/schema488.py; the table is read
    // from 488d9_<placement>_<pi>.dat (written by lut488) if it exists.
    SyndromeMeasurerWithSchema schema(inputFileArg.getValue());
    Matrix<GF2, 24, 49> h = schema.dense_parity_check_matrix();
    auto info = TwoFlagSchemaInfo::read(inputFileArg.getValue());
    // one fault can raise both flags of an octagon gadget
    if (!noFlagGroupsArg.getValue()) {
      TwoTailedSFATimeDecoder::flag_pair_group = info.flag_pair_groups();
    }
    auto h_eff = effective_parity_events<24, 49, 30, 180>(h, info);
    std::string lut_file =
        file_exists(info.lut_filename()) ? info.lut_filename() : "";
    SpaceDecoder<49> *space_decoder = new StrongCSSLutDecoder<24, 49, 55, 259>(
        h, h_eff, lutTArg.getValue(), meetInTheMiddleArg.getValue() ? 3 : 0,
        lut_file,
        new PaddedFlagSyndromeBitLayout(info.lut_record_index,
                                        info.lut_generator_index));

    vector<thread> threads;
    for (int t = 0; t < n_threads; t++) {
      threads.emplace_back(
          experiment<49>, t, filename, inputFileArg.getValue(), experiment_type,
          params, space_decoder, timeDecoderArg.getValue(), 4, pArg.getValue(),
          nArg.getValue(), maxErrorsArg.getValue(), seedArg.getValue(),
          overcountingProtection.getValue());
      this_thread::sleep_for(100ms);
    }
    for (auto &th : threads) {
      th.join();
    }

  } else {
    throw logic_error("Unsupported task: " + codeArg.getValue());
  }
  auto stop = high_resolution_clock::now();
  auto duration = duration_cast<milliseconds>(stop - start);
  cout << duration.count() << "ms \n";

  return 0;
}
