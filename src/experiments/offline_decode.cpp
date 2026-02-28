///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 15/07/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "../error_correction/lut_decoder.h"
#include "../error_correction/time_decoder.h"
#include "../lib/bare_ancilla.h"
#include "../lib/config.h"
#include "../lib/file.h"
#include "../lib/flags.h"
#include "../lib/format.h"
#include "../lib/progress.h"
#include "../lib/r8.h"
#include "../schema/schema.h"
#include "./experiment.h"
#include "fmt/core.h"
#include "git_version.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <tclap/CmdLine.h>

namespace fs = std::filesystem;

using namespace std;
using namespace codez;
using namespace codez;

template <int N_DATA>
void decode(SpaceDecoder<N_DATA> *space_decoder,
            DetectorTimeDecoder *time_detector_decoder, std::string inputFile,
            std::string outputFile, int rounds_per_shot, int bits_per_round,
            long double p, long n_shots, bool debug_errors, int max_errors) {

  bool measured_logical = false;

  SamplingResultAggregator agg(p, outputFile);

  ProgressBar pb(n_shots, [&agg]() { cout << agg << "\n"; });
  pb.start();
  for_r8_shots(
      inputFile.c_str(), ((rounds_per_shot + 1) * 2) * bits_per_round,
      [&rounds_per_shot, &bits_per_round, &pb, &agg, &time_detector_decoder,
       &measured_logical, &debug_errors, &space_decoder,
       &max_errors](std::vector<bool> shot, long shot_id) {
        OfflineDecodingDetectorShotIterator round_iterator(shot,
                                                           bits_per_round);
        auto result =
            time_detector_decoder->syndromes_for_offline_decoding_shot(
                &round_iterator);

        int rounds_processed = result.stats["rounds"];

        bitset<N_DATA * 2> noisy_recovery(0);
        bool measured_logical = false;
        for (auto round : result.rounds_to_decode) {
          noisy_recovery ^= space_decoder->recovery(round.round.noisy_syndrome);
          measured_logical ^= round.round.observable;
        }

        auto accepted_round = result.rounds_to_decode.back();

        auto ideal_recovery =
            space_decoder->recovery(accepted_round.round.ideal_syndrome);
        auto recovery = noisy_recovery ^ ideal_recovery;
        bool predicted_logical = false;
        for (int i = 0; i < N_DATA; i++) {
          predicted_logical ^= recovery.test(i);
        }
        bool error = predicted_logical ^ measured_logical;

        agg.sample(SamplingResult(error, rounds_processed,
                                  rounds_per_shot - rounds_processed));
        if (error && debug_errors) {

          std::cout << "============== \n";
          std::cout << "==== ERROR ==== \n";
          std::cout << (time_detector_decoder->str()) << "\n";
          std::cout << "============== \n";
          std::cout << "Rounds processed: " << rounds_processed << "\n";
          std::cout << "Measured logical: " << measured_logical << "\n"
                    << "Predicted logical: " << predicted_logical << "\n";
          std::cout << "Rounds " << 0 << " to " << accepted_round.index
                    << " shot id: " << shot_id << "\n";
          std::cout << result << "\n";
          std::cout << "Rec1: " << pretty_blocks(noisy_recovery, 7) << "\n";
          std::cout << "Rec2: " << pretty_blocks(ideal_recovery, 7) << "\n";
          std::cout << "RecT: " << pretty_blocks(recovery, 7) << "\n";
          std::cout << "======================================== \n";
          if (agg.numErrors > 10) {
            exit(0);
          }
        }

        // reset
        measured_logical = false;
        time_detector_decoder->clear();
        rounds_processed = 0;
        pb.progress();
        if (agg.numErrors >= max_errors) {
          pb.total = agg.numSamples;
          return std::string("Maximum errors " + std::to_string(max_errors) +
                             " reached.");
        }
        return std::string("");
      }

  );
  pb.done();

  agg.flush();
}

void decode_l2_codecap(std::string inputFile, std::string outputFile,
                       int rounds_per_shot, int bits_per_round, long double p,
                       long n_shots, bool debug_errors, bool mim,
                       string time_decoder, int max_errors) {

  Matrix<GF2, 24, 49> h;
  h.setZero();
  SyndromeMeasurerWithSchema schema(
      resolveConfigFilePath("stl2_star_ordering.json"));
  h = schema.dense_parity_check_matrix();
  Matrix<GF2, 25, 49> h_eff =
      effective_parity_bare_ancilla_codecapacity<24, 49>(h);
  SpaceDecoder<49> *space_decoder = new StrongCSSLutDecoder<24, 49, 25, 49>(
      h, h_eff, 4, mim ? 4 : 0, "", new BareAncillaSyndromeBitLayout());
  DetectorTimeDecoder *time_detector_decoder = newTimeDecoder(4, time_decoder);
  decode(space_decoder, time_detector_decoder, inputFile, outputFile,
         rounds_per_shot, bits_per_round, p, n_shots, debug_errors, max_errors);
}

void decode_tccd9_codecap(std::string inputFile, std::string outputFile,
                          int rounds_per_shot, int bits_per_round,
                          long double p, long n_shots, bool debug_errors,
                          bool debug_rounds, bool mim, string time_decoder,
                          int max_errors) {

  DetectorTimeDecoder *time_detector_decoder = newTimeDecoder(4, time_decoder);

  std::cout << "MIM: " << (mim ? "true" : "false") << "\n";
  SyndromeMeasurerWithSchema schema(resolveConfigFilePath("tccd9-schema.json"));
  Matrix<GF2, 30, 61> h = schema.dense_parity_check_matrix();
  Matrix<GF2, 31, 61> h_eff = effective_parity_bare_ancilla_codecapacity(h);
  SpaceDecoder<61> *space_decoder = new StrongCSSLutDecoder<30, 61, 31, 61>(
      h, h_eff, 4, mim ? 4 : 0, "", new BareAncillaSyndromeBitLayout());
  decode(space_decoder, time_detector_decoder, inputFile, outputFile,
         rounds_per_shot, bits_per_round, p, n_shots, debug_errors, max_errors);
}

int main(int argc, char *argv[]) {
  cout << "Git version: " << kGitHash << "\n";

  try {

    TCLAP::CmdLine cmd("Runs the given decoder on an r8 sample file and "
                       "provides logical error samples in the output CSV.",
                       ' ', kGitHash);

    TCLAP::ValueArg<string> codeArg("c", "code", "error correcting code", true,
                                    "", "string", cmd);

    TCLAP::ValueArg<int> maxErrorsArg("s", "max_errors",
                                      "maximum number of errors to stop at",
                                      false, 1000, "int", cmd);

    TCLAP::ValueArg<long double> pArg(
        "p", "p",
        "reported physical error rate metadata for CSV/progress output. "
        "Runtime noise comes from schema circuits / sampled input.",
        true, -1, "double", cmd);

    TCLAP::ValueArg<long> nArg("n", "nshots",
                               "number of shots expected, this is for "
                               "convenience, only used for progress tracking",
                               true, 100000, "long", cmd);
    TCLAP::SwitchArg meetInTheMiddleArg("m", "mim", "enable meet in the middle",
                                        cmd, false);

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
        "a", "time_decoder",
        "time_decoder scheme, supported items:\n" + ss.str(), false, "codecap",
        "string", cmd);

    TCLAP::ValueArg<std::string> inputFileArg(
        "i", "input", "input file in r8 format", true, "", "string", cmd);

    TCLAP::ValueArg<std::string> outputFileArg("o", "output", "output csv file",
                                               true, "", "string", cmd);

    TCLAP::ValueArg<int> roundsArg("r", "rps", "rounds per shot", true, -1,
                                   "int", cmd);

    TCLAP::ValueArg<int> bitsPerRoundArg("b", "bpr", "bits per round", true, -1,
                                         "int", cmd);

    cmd.parse(argc, argv);

    cout << "Noise source: schema circuits / sampled input data; -p is reported "
            "metadata only.\n";

    if (codeArg.getValue() == "steane_l2") {

      decode_l2_codecap(inputFileArg.getValue(), outputFileArg.getValue(),
                        roundsArg.getValue(), bitsPerRoundArg.getValue(),
                        pArg.getValue(), nArg.getValue(),
                        debugErrorsArg.getValue(),
                        meetInTheMiddleArg.getValue(),
                        timeDecoderArg.getValue(), maxErrorsArg.getValue());
    }

    else if (codeArg.getValue() == "color_code_d9") {

      decode_tccd9_codecap(inputFileArg.getValue(), outputFileArg.getValue(),
                           roundsArg.getValue(), bitsPerRoundArg.getValue(),
                           pArg.getValue(), nArg.getValue(),
                           debugErrorsArg.getValue(), debugRoundsArg.getValue(),
                           meetInTheMiddleArg.getValue(),
                           timeDecoderArg.getValue(), maxErrorsArg.getValue());
    } else {
      std::cerr << "error: " << codeArg.getValue() << " for arg "
                << codeArg.getDescription() << " is not valid" << std::endl;
      return 1;
    }
  } catch (TCLAP::ArgException &e) {
    std::cerr << "error: " << e.error() << " for arg " << e.argId()
              << std::endl;
    return 1;
  }

  return 0;
}
