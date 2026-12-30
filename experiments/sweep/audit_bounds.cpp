// Check the optional slack certificate against two unrestricted sweeps.
// Perturbed tables exercise all three paths: impossible, inconclusive, tight.
#define TWOFLAG_SWEEP_LIBRARY
#include "../../twoflag/cpp/fast_sweep.cpp"
#include <random>

using namespace dd;

int main(int argc, char** argv) {
    if (argc < 3) return 2;
    const int n = std::atoi(argv[1]);
    if (n < 1) return 2;
    fast::Runs prices;
    SweepResult space;
    fast::make_space(space, "all");
    std::mt19937 rng(0x5eedbabe);
    int total = 0;
    for (int k = 2; k < argc; ++k) {
        const int d = std::atoi(argv[k]);
        Geometry g(d);
        const int D = evaluate(Plan(g)).distance;
        require(D == d, "profile reference");
        require(chain::verify(d).cases > 0, "chain");
        Stopwatch watch;
        int successes = 0, negative = 0;
        for (int j = 0; j < n; ++j) {
            const auto pid = rng() % space.placements.size();
            auto pi = parse_perm("01234567");
            std::shuffle(pi.begin(), pi.end(), rng);
            Table t;
            permute_table(prices.tolls(space.placements[pid], d), pi, t);
            if (j % 4 == 1) {
                for (unsigned a = 1; a < 256; ++a)
                    t[a] = std::min(std::popcount(a), 8-std::popcount(a)) + 1;
                for (int a = 0; a < 7; ++a) t[1+rng()%127] = 2;
            }
            if (j % 4 == 2) {
                permute_table(prices.tolls(space.placements[21], d), parse_perm("03152476"), t);
                for (int a = 0; a < 3; ++a) t[1+rng()%255] = 2;
            }
            const auto exact = evaluate(Plan(g, Moves::Minimal, false, &t)).distance;
            const auto other = evaluate(Plan(g, Moves::Minimal, false, &t, true)).distance;
            require(exact == other, "mirror mismatch");
            const auto upper = evaluate(Plan(g, Moves::Minimal, false, &t, false, true)).distance;
            require(exact <= upper, "upper infeasible");
            if (tight_bound(g, t, D, upper)) {
                require(exact == upper, "certificate mismatch");
                ++successes;
            }
            require(!tight_bound(g, t, D, exact+1), "wrong accepted upper");
            if (exact < d) ++negative;
        }
        total += successes;
        std::printf("d%d: %d/%d certified, %d negatives, %.6fs\n", d, successes, n, negative, watch.total());
        std::fflush(stdout);
    }
    require(total > 0, "no successful lower bounds");
}
