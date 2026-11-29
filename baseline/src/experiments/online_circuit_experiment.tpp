///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 16/09/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

template <int N_DATA>
OnlineCircuitExperiment<N_DATA>::OnlineCircuitExperiment(
    Params params, string f, string inputFileName,
    SpaceDecoder<N_DATA> *space_decoder, DetectorTimeDecoder *time_decoder,
    int seed, bool overcountingProtection, bool allowLossOfDistance)
    : Experiment(params, seed), time_decoder(time_decoder),
      space_decoder(space_decoder),
      overcountingProtection(overcountingProtection),
      allowLossOfDistance(allowLossOfDistance) {
  generate_experiment_id();
  mt = seed == -1 ? stim::externally_seeded_rng() : std::mt19937_64(seed);
  t = new stim::FrameSimulator(300, 1, 1, mt);
  if (overcountingProtection) {
    dev = new FaultCountingPauliFrameSimulatorDevice{t};
    code = new FaultCountingSyndromeMeasurerWithSchema(
        inputFileName, (FaultCountingPauliFrameSimulatorDevice *)dev);
  } else {
    dev = new PauliFrameSimulatorDevice{t};
    code = new SyndromeMeasurerWithSchema(inputFileName, dev);
  }
}

template <int N_DATA>
void OnlineCircuitExperiment<N_DATA>::generate_experiment_id() {
  random_device rd;
  auto seed_data = array<int, 6>{};
  generate(begin(seed_data), end(seed_data), ref(rd));
  seed_seq seq(begin(seed_data), end(seed_data));
  ranlux48_base generator(seq);
  uuids::basic_uuid_random_generator<ranlux48_base> gen(&generator);
  experiment_id = uuids::to_string(gen());
}

template <int N_DATA>
void OnlineCircuitExperiment<N_DATA>::prepare_for_sampling(long double p) {
  current_p = p;
  dev->clear();
}

template <int N_DATA> void OnlineCircuitExperiment<N_DATA>::reset_code() {
  dev->clear();
}

template <int N_DATA> void OnlineCircuitExperiment<N_DATA>::print_stats() {
  cout << "Total rounds: " << N(total_rounds)
       << " Total samples: " << N(total_samples)
       << " Avg rounds: " << total_rounds / total_samples << "\n";
  if (overcountingProtection) {
    cout << " Logical error rate per fault combination weight: \n";
    for (auto kv : no_error_faults_distribution) {
      std::cout << "\t" << kv.first << ":"
                << 100 * (error_faults_distribution[kv.first]) /
                       (kv.second + error_faults_distribution[kv.first])
                << "% \n";
    }
  }
}

template <int N_DATA> SamplingResult OnlineCircuitExperiment<N_DATA>::sample() {
  dev->clear();
  // std::string error_str = "DEPOLARIZE1(" + std::to_string(current_p) + ") ";
  // for (int q = 0; q < N_DATA; q++) {
  //   error_str += " " + std::to_string(q);
  // }
  // dev->run(stim::Circuit(error_str.c_str()));
  auto starting_frame = dev->frame(0, N_DATA);
  OnlineTimeDecoderResult syndromes =
      time_decoder->syndromes_for_css_measurer(code);

  total_rounds += syndromes.stats["rounds"];
  auto n_faults = syndromes.stats["faults"];
  if (overcountingProtection) {
    total_faults += n_faults;
  }
  total_samples += 1;
  vector<bool> ideal_syndrome;

  bitset<2 * N_DATA> recovery(0);

  recovery = space_decoder->recovery(syndromes.ideal_syndrome);
  for (auto syn : syndromes.rounds_to_decode) {
    recovery ^= space_decoder->recovery(syn);
  }

  bool predicted_logical = false;
  bool true_logical = false;

  auto frame = dev->frame(0, N_DATA);
  for (int i = 0; i < N_DATA; i++) {
    true_logical ^= frame[i];
    predicted_logical ^= recovery[i];
  }

  bool error = (predicted_logical != true_logical);
  if (error) {
    total_errors++;
    total_rounds_error += syndromes.stats["rounds"];
  } else {
    total_rounds_no_error += syndromes.stats["rounds"];
  }
  bool loss_of_distance = false;
  if (error && overcountingProtection) {
    loss_of_distance = n_faults <= ((size_t)time_decoder->tolerance());
    if (loss_of_distance) {
      cout << "WARNING: loss of distance!\n";
    }
    total_error_faults += n_faults;
    error_faults_distribution[n_faults]++;
  } else {
    total_no_error_faults += n_faults;
    no_error_faults_distribution[n_faults]++;
  }

  if ((overcountingProtection & error & loss_of_distance) ||
      (error & params.debug_errors)) {
    if (error) {
      count_errors++;
      cout << "Error: " << total_errors << " \n";
    } else {
      cout << "Not an error!\n";
    }
    cout << "indx: |";
    for (int i = 0; i < N_DATA; i++) {
      cout << i % 10;
    }
    cout << "|";
    for (int i = 0; i < N_DATA; i++) {
      cout << i % 10;
    }
    cout << "|\n";
    cout << "sfrm: "
         << pretty_blocks(starting_frame.begin(), starting_frame.end(), N_DATA)
         << "\n"
         << "fram: " << pretty_blocks(frame.begin(), frame.end(), N_DATA)
         << "\n"
         << "isyn: " << pretty_blocks_syn(syndromes.ideal_syndrome) << "\n";

    for (auto syn : syndromes.rounds_to_decode) {
      cout << "nsyn: " << pretty_blocks_syn(syn) << "\n";
    }

    cout << "reco: " << pretty_blocks(recovery, N_DATA) << "\n"
         << "true: " << true_logical << "\n"
         << "pred: " << predicted_logical << "\n";
    if (overcountingProtection) {
      cout << "Number of faults: " << n_faults << "\n";
      cout << "Depol1:  " << syndromes.stats["depol1"] << "\n"
           << "Depol2:  " << syndromes.stats["depol2"] << "\n"
           << "Bitflip:  " << syndromes.stats["bitflips"] << "\n"
           << "Debug info: " << syndromes.debug_info << "\n";
    }
    cout << time_decoder->str() << "\n";

    if (count_errors == 11) {
      exit(0);
    };
    if (loss_of_distance && !allowLossOfDistance) {
      cout << "Exiting due to loss of distance not allowed.\n";
      exit(1);
    }
  }

  return SamplingResult(error, syndromes.stats["rounds"],
                        syndromes.stats["faults"]);
}

template <int N_DATA>
void OnlineCircuitExperiment<N_DATA>::cleanup_after_sampling() {
  delete code;
}
