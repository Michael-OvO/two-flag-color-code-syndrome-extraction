// Independent physical checks for the two-sided solver. Besides comparing
// the final answer against the original complete traversal, this replays
// each side one item at a time with the original DD transfer.
#include "bidirectional.hpp"
#include <chrono>
#include <cstdio>
#include <functional>
#include <random>
#include <string>

namespace {
using namespace dd;
using std::vector;

// Match all reachable normalized branches while allowing different local IDs.
void same(const Diagram& a, const Diagram& b) {
    vector<int> match(a.nodes.size());
    vector<std::pair<Edge,Edge>> todo{{a.root,b.root}};
    while (!todo.empty()) {
        auto [x,y] = todo.back();
        todo.pop_back();
        require(x.cost == y.cost, "different edge costs");
        if (x.id <= 1 || y.id <= 1) {
            require(x.id == y.id, "different domains");
        } else if (match.at(x.id)) {
            require(match[x.id] == y.id, "inconsistent reduced edges");
        } else {
            match[x.id] = y.id;
            for (int q = 0; q < 2; ++q) todo.emplace_back(a.nodes.at(x.id)[q],b.nodes.at(y.id)[q]);
        }
    }
}

struct Audit {
    struct Side {
        Transfer solver;
        vector<int> active, status;
        explicit Side(int r) : active{r}, status(r+1) { status[r] = 1; }
    };
    const Plan& plan;
    int parity;
    Side left, right;
    vector<int> used, pos;
    size_t masks = 0, rows = 0;
    Audit(const Plan& plan, const Geometry& g)
        : plan(plan), parity(int(g.faces.size())), left(parity), right(parity),
          used(plan.steps.size()), pos(parity+1,-1) {}

    void operator()(bool reverse, const row::Row& fields, const Diagram& old, const Diagram& next) {
        auto& side = reverse ? right : left;
        same(old,side.solver.snapshot());
        vector<int> sources, before, after;
        for (int i = 0; i < int(fields.size()); ++i) {
            auto& field = fields[i];
            auto& op = field.op;
            require(!op.shifts.empty() && op.shifts.front() == row::Shift{0,0}, "missing identity");
            if (field.face < 0) require(op.open && op.close, "dummy check");
            else {
                int f = field.face;
                require(pos.at(f) < 0, "duplicate face");
                pos[f] = i;
                if (op.open) {
                    require(!side.status[f], "reopened face");
                    side.status[f] = 1;
                } else before.push_back(f);
                require(side.status[f] == 1, "inactive face");
                if (op.close) side.status[f] = 2;
                else after.push_back(f);
            }
            if (field.item < 0) require(op.shifts.size() == 1, "unassigned choice");
            else {
                require(!used.at(field.item)++, "duplicate item");
                sources.push_back(i);
            }
        }
        require(side.active == before, "lost live checks");
        side.active.swap(after);

        // Order items by introduction field. Derive independent first and
        // last uses within this batch from the original physical supports.
        vector<int> first(fields.size(),INT_MAX), last(fields.size(),-1);
        for (int i : sources) {
            for (auto edit : plan.steps.packed.at(fields[i].item).edits) {
                int k = pos.at(edit.level.face);
                require(k >= 0, "missing face");
                first[k] = std::min(first[k],i);
                last[k] = i;
            }
        }
        for (int i : sources) {
            const auto& item = plan.steps.packed.at(fields[i].item);
            const auto& choices = fields[i].op.shifts;
            require(choices.size() == item.options.size()+1, "choice count");
            for (size_t j = 0; j < item.options.size(); ++j) {
                auto [key,price] = item.options[j];
                auto [bits,cost] = choices[j+1];
                require(cost == price, "changed price");
                vector<int> a,b;
                for (auto edit : item.edits) if (key & edit.level.bit) a.push_back(edit.level.face);
                for (int k = i; bits; bits >>= 1, ++k) if (bits & 1) b.push_back(fields.at(k).face);
                require(a == b, "different shift");
                ++masks;
            }
            Step step;
            step.options = item.options;
            vector<Key> bits(fields.size());
            for (auto edit : item.edits) bits[pos[edit.level.face]] = edit.level.bit;
            for (size_t k = 0; k < fields.size(); ++k) {
                const auto& field = fields[k];
                if (field.face < 0) continue;
                auto& op = field.op;
                if (op.open || op.close) require(last[k] >= 0, "unused event");
                if ((op.open && i < first[k]) || (op.close && i > last[k])) continue;
                step.levels.push_back({bits[k],op.open && i == first[k],
                                      op.close && i == last[k],field.face});
            }
            side.solver.update(step);
        }
        for (auto& field : fields) if (field.face >= 0) pos[field.face] = -1;
        same(next,side.solver.snapshot());
        ++rows;
    }

    void verify() const {
        require(std::all_of(used.begin(),used.end(),[](int n) { return n == 1; }), "missing item");
        require(left.active == right.active && left.active.at(0) == parity, "join mismatch");
        for (int f = 0; f < parity; ++f)
            require(left.status[f]+right.status[f] == 2, "join check lifetime");
    }
};

// Literal vector DP on the original single items, including all prices.
int dense(const Plan& plan) {
    constexpr int INF = 100000000;
    vector<int> costs{0,INF};
    for (const auto& step : plan.steps) {
        require(step.levels.size() <= 18, "dense audit too large");
        unsigned n = 1u << step.levels.size(), opens = 0, closes = 0;
        for (size_t i = 0; i < step.levels.size(); ++i) {
            if (step.levels[i].open) opens |= 1u << i;
            if (step.levels[i].close) closes |= 1u << i;
        }
        vector<int> old(n,INF);
        size_t input = 0;
        for (unsigned i = 0; i < n; ++i) if (!(i & opens)) old[i] = costs.at(input++);
        require(input == costs.size(), "dense input");
        auto next = old;
        for (auto [key,cost] : step.options) {
            unsigned mask = 0;
            for (size_t i = 0; i < step.levels.size(); ++i)
                if (step.levels[i].bit & key) mask |= 1u << i;
            for (unsigned i = 0; i < n; ++i) next[i] = std::min(next[i],old[i^mask]+cost);
        }
        costs.clear();
        for (unsigned i = 0; i < n; ++i) if (!(i & closes)) costs.push_back(next[i]);
    }
    require(costs.size() == 2, "dense output");
    return costs[1];
}

void random_checks(const Plan& original, const Geometry& g, int count) {
    std::mt19937 rng(1127+unsigned(original.steps.size()));
    size_t fallback = 0, changed = 0;
    for (int i = 0; i < count; ++i) {
        auto p = original;
        for (auto& item : p.steps.packed) {
            auto& opts = item.options;
            if (opts.size() > 1 && rng()%2) {
                std::shuffle(opts.begin(),opts.end(),rng);
                opts.resize(rng()%(opts.size()+1));
            }
            for (auto& opt : opts) opt.cost = rng()%8;
        }
        auto pivot = rng()%p.steps.size();
        int answer = dense(p);
        try {
            Audit audit(p,g);
            auto r = bidirectional::evaluate(p,g,pivot,1u<<23,std::ref(audit));
            audit.verify();
            require(r.distance == answer, "random mismatch");
        } catch (const BudgetExceeded&) {
            bool used = true;
            auto r = bidirectional::bounded(p,g,pivot,1u<<20,&used);
            require(!used && r.distance == answer, "fallback mismatch");
            ++fallback;
        }
        changed += answer != std::count(g.logical.begin(),g.logical.end(),true);
    }
    std::printf("random %d changed %zu fallback %zu\n",count,changed,fallback);
}
}  // namespace

int main(int argc, char** argv) {
    if (argc != 5 && argc != 6) {
        std::fprintf(stderr,"usage: audit_bidirectional d minimal|sub|all normal|ctrl "
                            "solve|audit|legacy|rows|random [pivot_or_count]\n");
        return 2;
    }
    using Clock = std::chrono::steady_clock;
    int d = std::stoi(argv[1]);
    std::string mode = argv[2], test = argv[3], action = argv[4];
    require(mode == "minimal" || mode == "sub" || mode == "all", "mode");
    require(test == "normal" || test == "ctrl", "control");
    auto start = Clock::now();
    Geometry g(d);
    Plan p(g,mode == "all" ? Moves::All : mode == "sub" ? Moves::Sub : Moves::Minimal,test == "ctrl");
    if (action == "random") {
        require(d <= 11, "small patches only");
        random_checks(p,g,argc == 6 ? std::stoi(argv[5]) : 100);
        return 0;
    }
    auto begin = Clock::now();
    size_t pivot = argc == 6 ? std::stoull(argv[5]) : bidirectional::middle_block(p,g);
    size_t masks = 0, rows = 0;
    Result r{};
    if (action == "audit") {
        Audit audit(p,g);
        r = bidirectional::evaluate(p,g,pivot,1024*p.width,std::ref(audit));
        audit.verify();
        require(r.distance == dd::bounded(p,g).distance, "original traversal mismatch");
        if (d <= 11) require(r.distance == dense(p), "dense mismatch");
        rows = audit.rows;
        masks = audit.masks;
    } else if (action == "legacy") r = dd::bounded(p,g);
    else if (action == "rows") r = dd::row_bounded(p,g);
    else {
        require(action == "solve", "unknown action");
        bool used = false;
        r = bidirectional::bounded(p,g,pivot,1024,&used);
        require(used, "unexpected fallback");
    }
    auto end = Clock::now();
    require(r.distance == d-int(test=="ctrl"), "unexpected profile minimum");
    std::printf("{\"d\":%d,\"mode\":\"%s\",\"test\":\"%s\",\"action\":\"%s\","
                "\"pivot\":%zu,\"items\":%zu,\"audited_rows\":%zu,\"audited_masks\":%zu,"
                "\"distance\":%d,\"peak_nodes\":%zu,\"seconds\":%.8f,\"solver_seconds\":%.8f}\n",
                d,mode.c_str(),test.c_str(),action.c_str(),pivot,p.steps.size(),rows,masks,
                r.distance,r.peak_nodes,std::chrono::duration<double>(end-start).count(),
                std::chrono::duration<double>(end-begin).count());
}
