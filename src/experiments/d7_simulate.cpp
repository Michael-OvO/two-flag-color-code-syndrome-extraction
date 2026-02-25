// D7 Monte Carlo simulation entrypoint.
// Uses the generic distance simulator core with the D7 profile.

#include "./distance_profiles.h"
#include "./generic_monte_carlo_sim.h"

using namespace codez;

int main(int argc, char *argv[]) {
  return run_distance_simulator_main<D7DistanceProfile>(argc, argv);
}
