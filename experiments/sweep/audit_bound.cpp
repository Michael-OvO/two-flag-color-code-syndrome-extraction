// An independent lower-bound check on the compressed frontier at each step.
// This checks Bellman inequalities only. It need not trust the minimization,
// node interning, normalization, pruning or memoization of the solver.
#include "../../twoflag/cpp/frontier_dd.hpp"

#include <chrono>
#include <cstdio>
#include <iostream>
#include <string>
#include <unordered_map>
#include <sys/resource.h>

namespace {
using namespace dd;
constexpr int INF = 1'000'000'000;

struct Pair {
    int from, to;
    Key mask;
    bool operator==(const Pair&) const = default;
};
struct PairHash {
    size_t operator()(Pair p) const {
        return (std::uint64_t(p.from)*1000003 + p.to)*1031 + p.mask;
    }
};

struct Inequality {
    const Diagram& before;
    const Diagram& after;
    const Step& step;
    std::vector<std::unordered_map<Pair,int,PairHash>> memo;

    // Largest gap after(z XOR mask) - before(z) on any finite input z
    // satisfying the newly closed checks. No admissible input gives -INF.
    int gap(size_t i, int x, int y, Key mask) {
        if (!x) return -INF;
        if (i == step.levels.size()) {
            require(x == 1 && y <= 1 && !mask, "audit terminal");
            return y ? 0 : INF;
        }
        auto [it, fresh] = memo[i].try_emplace(Pair{x,y,mask},-INF);
        if (!fresh) return it->second;
        const Level& level = step.levels[i];
        int flip = bool(mask & level.bit);
        for (int input = 0; input <= int(!level.open); ++input) {
            int output = input ^ flip;
            if (level.close && output) continue;
            Edge left{x,0}, right{y,0};
            if (!level.open) {
                require(x > 1, "audit input length");
                left = before.nodes.at(x)[input];
            }
            if (!level.close && y) {
                require(y > 1, "audit output length");
                right = after.nodes.at(y)[output];
            }
            int v = gap(i+1,left.id,right.id,mask & ~level.bit);
            if (v != -INF && v != INF) v += right.cost - left.cost;
            it->second = std::max(it->second,v);
        }
        return it->second;
    }

    void check(Option move) {
        int delta = gap(0,before.root.id,after.root.id,move.key);
        require(delta + after.root.cost - before.root.cost <= move.cost, "Bellman inequality failed");
    }
};

void dump(const Geometry& g, const Plan& p) {
    std::cout << g.xy.size() << ' ' << g.faces.size() << ' ' << p.steps.size() << '\n';
    for (auto [x,y] : g.xy) std::cout << x << ' ' << y << '\n';
    for (const auto& f : g.faces) {
        std::cout << f.type;
        for (int q : f.q) std::cout << ' ' << q;
        std::cout << '\n';
    }
    for (const auto& step : p.steps) {
        for (Level v : step.levels)
            std::cout << v.face << ' ' << v.bit << ' ' << v.open << ' ' << v.close << ' ';
        std::cout << '\n';
        for (Option choice : step.options) std::cout << choice.key << ' ' << choice.cost << ' ';
        std::cout << '\n';
    }
}
}  // namespace

int main(int argc, char** argv) {
    if (argc != 5) {
        std::cerr << "usage: audit_bound distance minimal|sub|all normal|ctrl solve|audit|export\n";
        return 2;
    }
    const int d = std::stoi(argv[1]);
    const std::string mode = argv[2], test = argv[3], action = argv[4];
    const bool control = test == "ctrl";
    require(mode == "minimal" || mode == "sub" || mode == "all", "unknown mode");
    require(control || test == "normal", "unknown test");
    require(action == "solve" || action == "audit" || action == "export", "unknown action");
    auto start = std::chrono::steady_clock::now();
    Geometry g(d);
    Plan p(g,mode == "all" ? Moves::All : mode == "sub" ? Moves::Sub : Moves::Minimal,control);
    if (action == "export") {
        dump(g,p);
        return 0;
    }
    size_t checked = 0;
    Result r = action == "solve" ? evaluate(p) : evaluate(p, [&](const Step& item, const Diagram& old, const Diagram& next) {
        if (checked == 0)
            require(old.root.cost == 0 && old.nodes.at(old.root.id) == Node{Edge{1,0},Edge{}}, "initial potential");
        Inequality verify{old,next,item,{}};
        verify.memo.resize(item.levels.size());
        verify.check({0,0});
        for (auto option : item.options) verify.check(option);
        checked += item.options.size() + 1;
    });
    const double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    require(r.distance == d - int(control), "unexpected distance");
    rusage usage{};
    getrusage(RUSAGE_SELF,&usage);
    long kib = usage.ru_maxrss;
#ifdef __APPLE__
    kib /= 1024;
#endif
    std::printf("{\"d\":%d,\"mode\":\"%s\",\"control\":%d,\"items\":%zu,\"width\":%d,"
                "\"peak_nodes\":%zu,\"peak_subproblems\":%zu,\"subproblems\":%zu,"
                "\"inequalities\":%zu,\"distance\":%d,\"seconds\":%.8f,\"rss_KiB\":%ld}\n",
                d, mode.c_str(), int(control), p.steps.size(),p.width,r.peak_nodes,r.peak_calls,
                r.calls,checked,r.distance,elapsed,kib);
}
