// Compare every state after every random decision-diagram transfer against
// a dense recurrence. Includes empty move sets, repeated keys, and levels
// that are inserted and removed in the very same transfer.
#include "../../twoflag/cpp/frontier_dd.hpp"

#include <cstdio>
#include <random>

// Relabelling may leave large gaps. An index must grow to the requested
// position and only rehash live keys from its old slots.
static void sparse_ids() {
    dd::Diagram graph;
    for (int id : {2,3,1000,1001,8192,65535,100000,250000}) {
        graph.nodes.resize(id);
        for (int repeat = 0; repeat < 2; ++repeat) {
            auto node = graph.branch({1,id},{1,0});
            dd::require(node.id == id && node.cost == 0,"sparse insertion");
        }
    }
    int occupied = 0;
    for (int slot : graph.index.slots) occupied += slot != 0;
    dd::require(occupied == 8,"indexed a dead node");
}

int main() {
    sparse_ids();
    constexpr int inf = 1 << 22;
    std::mt19937 rng(438723);
    long long states = 0;
    for (int trial = 0; trial < 5000; ++trial) {
        dd::Transfer solver;
        int depth = 1;
        std::vector<int> dense{0,inf};
        for (int i = 0; i < 24; ++i) {
            dd::Step step;
            int remaining = depth, output_depth = 0;
            dd::Key limit = 1;
            while (remaining) {
                int position = int(step.levels.size());
                bool open = remaining + position < 11 && rng()%3 == 0;
                bool close = rng()%4 == 0;
                if (remaining == 1 && !open && output_depth == 0) close = false;
                bool touched = rng()%4 != 0;
                step.levels.push_back({touched ? limit : 0,open,close,position});
                if (touched) limit *= 2;
                remaining -= !open;
                output_depth += !close;
            }
            int options = int(rng()%24);
            for (int j = 0; j < options; ++j)
                step.options.push_back({dd::Key(rng()%limit),int(rng()%5)});

            std::vector<int> next(1<<output_depth,inf);
            for (int input = 0; input < 1<<depth; ++input) {
                if (dense[input] == inf) continue;
                auto apply = [&](dd::Key mask, int price) {
                    int a = input, output = 0, pos = 0;
                    for (const auto& level : step.levels) {
                        int bit = level.open ? 0 : (a & 1);
                        if (!level.open) a >>= 1;
                        bit ^= bool(mask & level.bit);
                        if (level.close && bit) return;
                        if (!level.close) output |= bit<<pos++;
                    }
                    next[output] = std::min(next[output],dense[input]+price);
                };
                apply(0,0);
                for (auto option : step.options) apply(option.key,option.cost);
            }
            solver.update(step);
            auto graph = solver.snapshot();
            depth = output_depth;
            dense.swap(next);
            for (int output = 0; output < 1<<depth; ++output) {
                auto [id,cost] = graph.root;
                for (int j = 0; j < depth && id; ++j) {
                    dd::require(id > 1,"early terminal");
                    auto edge = graph.nodes.at(id)[(output>>j)&1];
                    id = edge.id;
                    cost += edge.cost;
                }
                dd::require(id <= 1 && (id ? cost : inf) == dense[output],"dense state mismatch");
                ++states;
            }
        }
    }
    std::printf("120000 random transfers matched %lld dense state values\n",states);
}
