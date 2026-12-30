// Independent checks for row_frontier.hpp. Build with -Itwoflag/cpp.
#include "../../twoflag/cpp/row_frontier.hpp"
#include <chrono>
#include <functional>
#include <cstdio>
#include <iostream>
#include <random>
#include <string>
#include <sys/resource.h>
#include <unordered_map>

namespace {
using namespace dd;
using std::vector;

struct Pair {
    int source, target;
    Key mask;
    bool operator==(const Pair&) const = default;
};
struct PairHash {
    size_t operator()(Pair v) const {
        return (size_t(v.source)*1000003+v.target)*1031 + v.mask;
    }
};

// Largest target potential minus source potential minus total price over
// all feasible assignments and all independent choices, with no dominance.
struct Bellman {
    using Weight = std::int64_t;
    static constexpr Weight infinity = Weight(1) << 60;
    const row::Row& fields;
    const Diagram& before;
    const Diagram& after;
    vector<std::unordered_map<Pair,Weight,PairHash>> memo;
    size_t branches = 0;

    Weight maximum(size_t i, int x, int y, Key shift) {
        if (!x) return -infinity;
        if (i == fields.size()) {
            require(x == 1 && y <= 1 && !shift, "unfinished audit");
            return y ? 0 : infinity;
        }
        auto [it,fresh] = memo[i].try_emplace(Pair{x,y,shift},-infinity);
        if (!fresh) return it->second;
        const auto& op = fields[i].op;
        for (auto [mask,cost] : op.shifts) {
            Key pending = shift ^ mask;
            for (int input = 0; input <= int(!op.open); ++input) {
                int output = input ^ int(pending&1);
                if (op.close && output) continue;
                Edge left{x,0}, right{y,0};
                if (!op.open) {
                    require(x > 1, "input length");
                    left = before.nodes.at(x)[input];
                }
                if (!op.close && y) {
                    require(y > 1, "output length");
                    right = after.nodes.at(y)[output];
                }
                ++branches;
                auto v = maximum(i+1,left.id,right.id,pending>>1);
                if (v != -infinity && v != infinity) v += Weight(right.cost)-left.cost-cost;
                it->second = std::max(it->second,v);
            }
        }
        return it->second;
    }
};

// Flat reduced ordered DDs have canonical outgoing offsets. Check the
// root and a bijection between the reachable nodes in the two diagrams.
void equal_diagrams(const Diagram& a, const Diagram& b) {
    vector<int> ab(a.nodes.size()), ba(b.nodes.size());
    vector<std::pair<Edge,Edge>> todo{{a.root,b.root}};
    while (!todo.empty()) {
        auto [x,y] = todo.back();
        todo.pop_back();
        require(x.cost == y.cost, "different DD edge costs");
        if (x.id <= 1 || y.id <= 1) {
            require(x.id == y.id, "different DD domains");
            continue;
        }
        if (ab.at(x.id) || ba.at(y.id)) {
            require(ab[x.id] == y.id && ba[y.id] == x.id, "different DD sharing");
            continue;
        }
        ab[x.id] = y.id;
        ba[y.id] = x.id;
        for (int i = 0; i < 2; ++i) todo.emplace_back(a.nodes[x.id][i],b.nodes[y.id][i]);
    }
}

// Independent literal dense vector. Apply one item of the original plan
// at a time. This is purposely limited to small patches.
struct Dense {
    static constexpr int INF = 100000000;
    vector<int> costs{0,INF};
    void step(const Step& item) {
        require(item.levels.size() <= 19, "dense check too large");
        unsigned size = 1u << item.levels.size(), opening = 0, closing = 0;
        for (size_t i = 0; i < item.levels.size(); ++i) {
            if (item.levels[i].open) opening |= 1u << i;
            if (item.levels[i].close) closing |= 1u << i;
        }
        vector<int> expanded(size,INF);
        size_t input = 0;
        for (unsigned m = 0; m < size; ++m)
            if (!(m & opening)) expanded[m] = costs.at(input++);
        require(input == costs.size(), "dense input length");
        vector<int> updated = expanded;
        for (auto [key,cost] : item.options) {
            unsigned shift = 0;
            for (size_t i = 0; i < item.levels.size(); ++i)
                if (item.levels[i].bit & key) shift |= 1u << i;
            for (unsigned m = 0; m < size; ++m)
                if (!(m & closing)) updated[m] = std::min(updated[m],expanded[m^shift]+cost);
        }
        costs.clear();
        for (unsigned m = 0; m < size; ++m) if (!(m & closing)) costs.push_back(updated[m]);
    }
    size_t verify(const Diagram& out) const {
        for (size_t m = 0; m < costs.size(); ++m) {
            size_t pos = 0;
            int cost = out.root.cost, node = out.root.id;
            while (node > 1) {
                auto edge = out.nodes.at(node)[(m >> pos++) & 1];
                node = edge.id;
                cost += edge.cost;
            }
            require((node ? cost : INF) == costs[m], "dense state mismatch");
            if (node) require((size_t(1)<<pos) == costs.size(), "dense output length");
        }
        return costs.size();
    }
};

struct Check {
    StepSequence::Cursor cursor;
    Transfer legacy;
    Dense literal;
    bool dense;
    size_t items = 0, rows = 0, branches = 0, masks = 0, cells = 0;

    Check(const Plan& p, bool dense) : cursor(p.steps), dense(dense) {}

    void operator()(size_t left, size_t right, const row::Row& line,
                    const Diagram& old, const Diagram& next) {
        require(left == items && left < right, "noncontiguous items");
        vector<int> by_item(right-left,-1), old_faces, new_faces;
        vector<std::pair<int,bool>> labels;
        for (int i = 0; i < int(line.size()); ++i) {
            const auto& field = line[i];
            const auto& op = field.op;
            require(!op.shifts.empty() && op.shifts[0] == row::Shift{0,0}, "missing identity");
            if (field.face < 0) {
                require(op.open && op.close, "unsatisfied auxiliary check");
            } else {
                if (op.open) labels.emplace_back(field.face,true);
                else old_faces.push_back(field.face);
                if (op.close) labels.emplace_back(field.face,false);
                else new_faces.push_back(field.face);
            }
            if (field.item < 0) {
                require(op.shifts.size() == 1, "unassigned choice");
            } else {
                auto& slot = by_item.at(size_t(field.item)-left);
                require(slot < 0, "duplicate item");
                slot = i;
            }
        }
        equal_diagrams(old,legacy.snapshot());
        vector<std::pair<int,bool>> expected;
        for (; items < right; ++items, ++cursor) {
            auto& item = *cursor;
            if (items == left) {
                vector<int> input;
                for (auto v : item.levels) if (!v.open) input.push_back(v.face);
                require(input == old_faces, "input frontier");
            }
            if (items+1 == right) {
                vector<int> output;
                for (auto v : item.levels) if (!v.close) output.push_back(v.face);
                require(output == new_faces, "output frontier");
            }
            for (auto v : item.levels) {
                if (v.open) expected.emplace_back(v.face,true);
                if (v.close) expected.emplace_back(v.face,false);
            }
            int i = by_item[items-left];
            auto& choices = line.at(i).op.shifts;
            require(choices.size() == item.options.size()+1, "choice count");
            for (size_t j = 0; j < item.options.size(); ++j) {
                auto [key,price] = item.options[j];
                auto [bits,cost] = choices[j+1];
                require(cost == price, "choice price");
                vector<int> a,b;
                for (auto v : item.levels) if (v.bit & key) a.push_back(v.face);
                for (int k = i; bits; bits >>= 1, ++k) if (bits & 1) b.push_back(line.at(k).face);
                require(a == b, "choice faces");
                ++masks;
            }
            if (dense) literal.step(item);
            legacy.update(item);
        }
        std::sort(labels.begin(),labels.end());
        std::sort(expected.begin(),expected.end());
        require(labels == expected, "opening or closing mismatch");
        equal_diagrams(next,legacy.snapshot());
        if (dense) cells += literal.verify(next);
        Bellman test{line,old,next,{}};
        test.memo.resize(line.size());
        require(test.maximum(0,old.root.id,next.root.id,0)+next.root.cost-old.root.cost <= 0,
                "Bellman inequality failed");
        branches += test.branches;
        ++rows;
    }
};

void random_checks(const Geometry& g, const Plan& p, unsigned seed, int count) {
    std::mt19937 rng(seed);
    size_t cells = 0, branches = 0, changed = 0, fallback = 0;
    for (int trial = 0; trial < count; ++trial) {
        auto q = p;
        for (auto& item : q.steps.packed) {
            auto& choices = item.options;
            if (choices.size() > 1 && rng()%2) {
                std::shuffle(choices.begin(),choices.end(),rng);
                choices.resize(rng()%(choices.size()+1));
            }
            for (auto& option : choices) option.cost = rng()%8;
            if (!choices.empty() && choices.size() < 127 && rng()%5 == 0) {
                auto copy = choices[rng()%choices.size()];
                copy.cost = rng()%8;
                choices.push_back(copy);
            }
        }
        Check check(q,true);
        row::Machine machine(1u << 23);
        Result r{};
        try {
            r = machine.evaluate(q,g,std::ref(check));
            require(r.distance == check.literal.costs.at(1), "final dense mismatch");
            cells += check.cells;
            branches += check.branches;
        } catch (const BudgetExceeded&) {
            bool rows = true;
            r = row_bounded(q,g,1u << 20,&rows);
            require(!rows, "unconfirmed resource fallback");
            Dense dense;
            for (const auto& item : q.steps) dense.step(item);
            require(r.distance == dense.costs.at(1), "fallback dense mismatch");
            ++fallback;
        }
        changed += r.distance != int(std::count(g.logical.begin(),g.logical.end(),true));
    }
    std::printf("random plans %d changed %zu fallback %zu dense cells %zu branches %zu\n",
                count,changed,fallback,cells,branches);
}

void fallback_checks(const Geometry& g, Plan p, bool control) {
    bool rows = false;
    auto answer = row_bounded(p,g,1024,&rows);
    require(rows, "normal batches failed");
    auto legacy = bounded(p,g);
    require(answer.distance == legacy.distance, "normal mismatch");
    auto check = [&](size_t budget) {
        rows = true;
        auto r = row_bounded(p,g,budget,&rows);
        require(!rows && r.distance == legacy.distance, "fallback mismatch");
    };
    if (g.blocks.size() == 1) check(1);  // force the legacy DFS only at d=5
    p.row_ends.insert(p.row_ends.begin(),0);
    check(1024);
    p.row_ends.clear();
    check(1024);
    const Plan mirror(g,Moves::Minimal,control,nullptr,true);
    auto r = row_bounded(mirror,g,1024,&rows);
    require(!rows && r.distance == legacy.distance, "mirror fallback");
    std::puts("normal, invalid metadata, missing metadata and mirror passed");
}
}  // namespace

int main(int argc, char** argv) {
    if (argc != 5 && argc != 6) {
        std::cerr << "usage: audit_rows distance minimal|sub|all normal|ctrl "
                     "legacy|solve|audit|random|fallback [count]\n";
        return 2;
    }
    int d = std::stoi(argv[1]);
    std::string mode = argv[2], test = argv[3], action = argv[4];
    require(mode == "minimal" || mode == "sub" || mode == "all", "mode");
    require(test == "normal" || test == "ctrl", "test");
    bool control = test == "ctrl";
    auto moves = mode == "all" ? Moves::All : mode == "sub" ? Moves::Sub : Moves::Minimal;
    using Clock = std::chrono::steady_clock;
    auto start = Clock::now();
    Geometry g(d);
    Plan p(g,moves,control);
    if (action == "random") {
        require(d <= 11, "small dense checks only");
        random_checks(g,p,1037*d+17*int(moves)+control,argc == 6 ? std::stoi(argv[5]) : 100);
        return 0;
    }
    if (action == "fallback") {
        require(d <= 9, "small DFS checks only");
        fallback_checks(g,p,control);
        return 0;
    }
    require(action == "legacy" || action == "solve" || action == "audit", "action");
    size_t branches = 0, masks = 0, cells = 0, variants = 0, max_width = 0;
    Result result{};
    auto begin = Clock::now();
    if (action == "legacy") result = bounded(p,g);
    else if (action == "audit") {
        Check check(p,d <= 11);
        row::Machine machine(1024*p.width);
        result = machine.evaluate(p,g,std::ref(check));
        require(check.items == p.steps.size() && check.rows == p.row_ends.size(), "incomplete audit");
        branches = check.branches;
        masks = check.masks;
        cells = check.cells;
        variants = machine.variants;
        max_width = machine.max_nodes;
    } else {
        bool rows = false;
        result = row_bounded(p,g,1024,&rows);
        require(rows, "unexpected fallback");
    }
    auto stop = Clock::now();
    require(result.distance == d-int(control), "unexpected T9 distance");
    rusage usage{};
    getrusage(RUSAGE_SELF,&usage);
    long kib = usage.ru_maxrss;
#ifdef __APPLE__
    kib /= 1024;
#endif
    std::printf("{\"d\":%d,\"mode\":\"%s\",\"control\":%d,\"action\":\"%s\","
                "\"items\":%zu,\"rows\":%zu,\"peak_nodes\":%zu,\"subproblems\":%zu,"
                "\"audited_masks\":%zu,\"dense_cells\":%zu,\"branches\":%zu,"
                "\"variants\":%zu,\"max_width\":%zu,\"distance\":%d,"
                "\"seconds\":%.8f,\"solver_seconds\":%.8f,\"rss_KiB\":%ld}\n",
                d,mode.c_str(),control,action.c_str(),p.steps.size(),p.row_ends.size(),
                result.peak_nodes,result.calls,masks,cells,branches,variants,max_width,
                result.distance,std::chrono::duration<double>(stop-start).count(),
                std::chrono::duration<double>(stop-begin).count(),kib);
}
