//
// Created by Balint Pato on 06/26/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_CIRCUIT_LEVEL_STEANE_L2_H
#define STEANE_CIRCUIT_LEVEL_STEANE_L2_H

#include "../error_correction/decoder.h"
#include "../error_correction/syndrome_measurer.h"
#include "../error_correction/time_decoder.h"
#include "../schema/schema.h"
#include "../sim/pauli_frame_simulator_device.h"
#include "experiment.h"
#include "stim.h"
#include "uuid.h"
#include <map>
#include <random>
#include <thread>

using namespace codez;
using namespace std;
using namespace codez;

template <int N_DATA> class OnlineCircuitExperiment : public Experiment {
public:
  PauliFrameSimulatorDevice *dev;
  stim::FrameSimulator *t;
  SyndromeMeasurer *code;

  long double current_p;
  mt19937_64 mt;
  string experiment_id;
  DetectorTimeDecoder *time_decoder;

  SpaceDecoder<N_DATA> *space_decoder;
  bool overcountingProtection;
  bool allowLossOfDistance;
  map<long double, long double> error_faults_distribution = {};
  map<long double, long double> no_error_faults_distribution = {};
  long double total_rounds = 0;
  long double total_rounds_no_error = 0;
  long double total_rounds_error = 0;
  long double total_faults = 0;
  long double total_error_faults = 0;
  long double total_no_error_faults = 0;
  long double total_errors = 0;
  long double total_samples = 0;
  long count_errors = 0;

public:
  OnlineCircuitExperiment(Params params, string f, string inputFileName,
                          SpaceDecoder<N_DATA> *space_decoder,
                          DetectorTimeDecoder *time_decoder, int seed,
                          bool overcountingProtection,
                          bool allowLossOfDistance = false);

  ~OnlineCircuitExperiment() {
    delete dev;
    delete t;
  }
  void clear_depol_stats();
  void prepare_for_sampling(long double p);
  void reset_code();
  void print_stats();
  SamplingResult sample();
  void cleanup_after_sampling();

private:
  void generate_experiment_id();
};

#include "online_circuit_experiment.tpp"

#endif // STEANE_CIRCUIT_LEVEL_STEANE_L2_H
