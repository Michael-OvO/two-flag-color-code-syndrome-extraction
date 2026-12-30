// Exact batched transfer for a standard full-patch dd::Plan. A batch is a
// contiguous diagonal of the original plan. All choices, including their
// actual prices, are read from the packed steps of the caller's plan.
#pragma once

#include "frontier_dd.hpp"
#include <climits>

namespace dd::row {
using std::vector;
using std::size_t;

struct Shift {
    Key mask;
    int cost;
    bool operator==(const Shift&) const = default;
};
struct Operation {
    bool open, close;
    vector<Shift> shifts;
    bool operator==(const Operation&) const = default;
};
struct Field {
    int face;   // -1 is an auxiliary check constrained to zero at both ends
    int item;   // -1 if there is no new choice
    Operation op;
};
using Row = vector<Field>;

// Convert successive packed steps to a union of their active checks.
// A choice starts at its earliest touched check (or logical parity) and
// its bits are relative to that field. A collision inserts a zero-only
// field before the real check, with the same independent choice semantics.
struct Compiler {
    const Geometry& g;
    const int parity;
    enum { Live = 1, Opening = 2, Closing = 4, Closed = 8 };
    vector<int> active, flags, pos, count, start, first;
    Row fields;
    std::int64_t max_cost = 0;
    int closed = 0;

    explicit Compiler(const Geometry& g) : g(g), parity(int(g.faces.size())),
        active{parity}, flags(parity+1), pos(parity+1), count(parity+1), start(parity+1) {
        flags[parity] = Live;
    }

    const Row& compile(const StepSequence& steps, size_t left, size_t right) {
        require(left < right && right <= steps.size(), "invalid batch boundary");
        first.clear();
        for (size_t j = left; j < right; ++j) {
            const auto& item = steps.packed[j];
            require(item.edits.size() >= 2 && item.edits.size() <= 10 &&
                    item.options.size() <= 127, "invalid packed item");
            for (size_t i = 0; i < item.edits.size(); ++i) {
                auto [bit,open,close,f] = item.edits[i].level;
                require(bit == (Key(1) << i) && f >= 0 &&
                        (i ? f < parity : f == parity && !open && !close), "invalid packed field");
                if (open) {
                    require(!flags[f], "check reopened");
                    active.push_back(f);
                    flags[f] = Live | Opening;
                }
                require((flags[f] & Live) && !(flags[f] & Closing), "inactive field");
                if (close) flags[f] |= Closing;
            }
            Key touched = 0;
            int high = 0;
            for (auto [mask,cost] : item.options) {
                require(cost >= 0, "negative price");
                high = std::max(high,cost);
                touched |= mask;
            }
            max_cost += high;
            require(!(touched >> item.edits.size()) && max_cost < INT_MAX/2, "price or key overflow");
            int f = touched & 1 ? parity : item.edits[1].level.face;
            first.push_back(f);
            ++count[f];
        }
        std::sort(active.begin()+1,active.end(),[&](int a, int b) {
            return std::tie(g.faces[a].order,a) < std::tie(g.faces[b].order,b);
        });
        size_t length = active.size();
        for (int f : active) if (count[f] > 1) length += count[f]-1;
        fields.resize(length);
        int index = 0;
        auto append = [&](int f, bool open, bool close) {
            Field& field = fields[index++];
            field.face = f;
            field.item = -1;
            field.op.open = open;
            field.op.close = close;
            field.op.shifts.assign(1,Shift{0,0});
        };
        size_t keep = 0;
        for (int f : active) {
            start[f] = index;
            for (int j = 1; j < count[f]; ++j) append(-1,true,true);
            count[f] = 0;
            pos[f] = index;
            append(f,flags[f] & Opening,flags[f] & Closing);
            if (flags[f] & Closing) {
                flags[f] = Closed;
                ++closed;
            } else {
                flags[f] = Live;
                active[keep++] = f;
            }
        }
        active.resize(keep);
        for (size_t j = left; j < right; ++j) {
            auto& item = steps.packed[j];
            int base = start[first[j-left]]++;
            auto& field = fields.at(base);
            require(field.item < 0, "field collision");
            field.item = int(j);
            Key local[10]{};
            for (size_t i = first[j-left] == parity ? 0 : 1; i < item.edits.size(); ++i) {
                int shift = pos[item.edits[i].level.face] - base;
                if (shift < 0 || shift >= int(sizeof(Key)*CHAR_BIT)) throw BudgetExceeded{};
                local[i] = Key(1) << shift;
            }
            auto& choices = field.op.shifts;
            choices.reserve(item.options.size()+1);
            for (auto [mask,cost] : item.options) {
                Key bits = 0;
                for (; mask; mask &= mask-1) bits |= local[std::countr_zero(mask)];
                choices.push_back({bits,cost});
            }
        }
        return fields;
    }
};

using Edges = vector<Edge>;
using Nodes = vector<Node>;
using States = vector<Terms>;
using Gap = vector<int>;
using U64 = std::uint64_t;

inline U64 hash(int a) { return unsigned(a); }
inline U64 hash(Edge a) { return (U64(a.id) << 32) | unsigned(a.cost); }
inline U64 hash(Shift a) { return (U64(a.mask) << 32) | unsigned(a.cost); }
inline U64 hash(Term a) { return (U64(a.node)*1021+a.mask)*257+unsigned(a.cost); }
template<typename T> U64 hash(const vector<T>& v);
template<typename T, size_t N> U64 hash(const std::array<T,N>& a) {
    U64 h = 0;
    for (const auto& x : a) h = h*0x9e3779b97f4a7c15ULL + hash(x);
    return h;
}
template<typename T> U64 hash(const vector<T>& v) {
    U64 h = v.size();
    for (const auto& x : v) h = h*0x9e3779b97f4a7c15ULL + hash(x);
    return h;
}
inline U64 hash(const Operation& a) { return 4*hash(a.shifts) + 2*a.open + a.close; }

// All stores are scoped to one solve. Hashes select buckets only. A
// successful lookup always compares complete objects or their interned IDs.
template<typename T> struct Store {
    dd::Index index;
    vector<T> value;
    const T& operator[](int id) const { return value.at(id); }
    template<typename U> int intern(U&& v) {
        size_t pos = index.intern(value.size(),dd::mix(hash(v)),
            [&](size_t k) { return dd::mix(hash(value[k])); },
            [&](size_t k) { return v == value[k]; });
        if (pos == value.size()) value.emplace_back(std::forward<U>(v));
        return int(pos);
    }
};
template<size_t N, typename V> struct Cache {
    using KeyTuple = std::array<int,N>;
    dd::Index index;
    vector<std::pair<KeyTuple,V>> entries;
    template<typename F> V& get(KeyTuple key, F miss) {
        size_t pos = index.intern(entries.size(),dd::mix(hash(key)),
            [&](size_t k) { return dd::mix(hash(entries[k].first)); },
            [&](size_t k) { return key == entries[k].first; });
        if (pos == entries.size()) entries.emplace_back(key,miss());
        return entries[pos].second;
    }
};

struct Machine {
    using Pair = std::pair<int,int>;
    static constexpr int INF = INT_MAX;
    // An old suffix is consulted only via predicates gap[a,b] <= delta.
    // Record an interval for each tested pair. Equal local instructions,
    // old layer and pending states suffice for reuse if and only if all
    // recorded branch decisions have the same outcomes.
    struct Test {
        int slot, lo = 0, hi = INF;
    };
    struct Variant {
        Pair result;
        vector<Test> tests;
        bool matches(const Gap& values) const {
            for (auto t : tests) {
                int d = values.at(t.slot);
                if (d < t.lo || d > t.hi) return false;
            }
            return true;
        }
    };
    struct Guard {
        const Gap& values;
        vector<Test> tests;
        vector<int> slots;
        explicit Guard(const Gap& gap) : values(gap), slots(gap.size(),-1) {}
        bool dominated(int index, int delta) {
            int& id = slots.at(index);
            if (id < 0) {
                id = int(tests.size());
                tests.push_back({index});
            }
            auto& bound = tests[id];
            bool success = values[index] <= delta;
            if (success) bound.hi = std::min(bound.hi,delta);
            else bound.lo = std::max(bound.lo,delta+1);
            return success;
        }
    };

    Store<Nodes> layers, transitions;
    Store<States> states;
    Store<Edges> maps;
    Store<Operation> ops;
    Cache<4,vector<Variant>> forward;
    Cache<3,Pair> backward;
    vector<Gap> gaps;
    vector<int> levels, transition;
    int initial, terminal;
    size_t calls = 0, variants = 0, max_nodes = 0, max_states = 0;
    size_t limit, remaining;

    explicit Machine(size_t budget) : limit(budget), remaining(std::min(budget,size_t(65536))*64) {
        layers.index.limit = transitions.index.limit = states.index.limit =
            maps.index.limit = ops.index.limit = forward.index.limit = backward.index.limit = limit;
        // IDs inside a layer start at one. ID zero is unreachable.
        initial = states.intern(States{{},{{0,1,0}}});
        terminal = maps.intern(Edges{{},{1,0}});
        levels.push_back(layers.intern(Nodes{{},Node{{{1,0},{}}}}));
    }
    void spend(size_t n) {
        if (n > remaining) throw BudgetExceeded{};
        remaining -= n;
    }

    // Maximum A(z)-B(z) over finite paths in B. If A misses one, the
    // bound is infinite. Otherwise it is nonnegative since min B = 0.
    void gap(int id, size_t pos, int w) {
        const auto& layer = layers[id];
        auto n = layer.size();
        max_nodes = std::max(max_nodes,n-1);
        auto& result = gaps[pos];
        result.assign(n*n,0);
        auto& lower = gaps[pos+1];
        for (size_t i = 1; i < n; ++i) for (size_t j = 1; j < n; ++j) if (i != j) {
            int best = 0;
            for (int q = 0; q < 2; ++q) {
                auto [x,a] = layer[i][q];
                auto [y,b] = layer[j][q];
                if (!y) continue;
                int delta = x ? lower.at(x*w+y) : INF;
                if (delta == INF) { best = INF; break; }
                best = std::max(best,a-b+delta);
            }
            result[i*n+j] = best;
        }
    }

    // Terms with an identical residual shift see all future alternatives
    // identically. A term dominated pointwise can never improve a minimum.
    Edge simplify(Terms& ts, States& next, Guard& guard, int w) {
        if (ts.empty()) return {};
        int base = ts[0].cost;
        if (ts.size() > 1) {
            std::sort(ts.begin(),ts.end(),[](Term x, Term y) {
                return x.mask != y.mask ? x.mask < y.mask : x.node < y.node;
            });
            size_t count = 0;
            for (Term x : ts) {
                base = std::min(base,x.cost);
                if (count && ts[count-1].mask == x.mask && ts[count-1].node == x.node)
                    ts[count-1].cost = std::min(ts[count-1].cost,x.cost);
                else ts[count++] = x;
            }
            ts.resize(count);
            count = 0;
            for (Term x : ts) {
                bool keep = true;
                for (size_t h = count; h && ts[h-1].mask == x.mask; --h) {
                    Term y = ts[h-1];
                    if (y.cost <= x.cost && guard.dominated(y.node*w+x.node,x.cost-y.cost)) {
                        keep = false;
                        break;
                    }
                }
                if (!keep) continue;
                for (size_t h = count; h && ts[h-1].mask == x.mask; --h) {
                    Term y = ts[h-1];
                    if (x.cost <= y.cost && guard.dominated(x.node*w+y.node,y.cost-x.cost))
                        ts[h-1] = ts[--count];
                }
                ts[count++] = x;
            }
            ts.resize(count);
        }
        for (auto& t : ts) t.cost -= base;
        size_t id = 1;
        while (id < next.size() && next[id] != ts) ++id;
        if (id == next.size()) {
            if (id > 512 || ts.size() > 2048) throw BudgetExceeded{};
            spend(1+ts.size());
            next.push_back(ts);
        }
        return {int(id),base};
    }

    // Top-down weighted subset construction. An open check has no input
    // layer, and a closed check allows just output zero.
    Pair advance(int op_id, int old_id, int input_id, size_t below, int w) {
        auto& known = forward.get({op_id,old_id,input_id,w},[] { return vector<Variant>(); });
        for (const auto& v : known) if (v.matches(gaps[below])) return v.result;
        Guard guard(gaps[below]);
        const auto& op = ops[op_id];
        const auto& input = states[input_id];
        max_states = std::max(max_states,input.size()-1);
        Nodes edges(input.size());
        States dest(1);
        Terms ts;
        for (size_t j = 1; j < input.size(); ++j) {
            if (input[j].size()*op.shifts.size() > 65536) throw BudgetExceeded{};
            for (int out = 0; out <= int(!op.close); ++out) {
                ts.clear();
                for (auto [mask,cost] : op.shifts) for (Term t : input[j]) {
                    t.mask ^= mask;
                    t.cost += cost;
                    int in = out ^ (t.mask & 1);
                    t.mask >>= 1;
                    if (op.open) {
                        if (in) continue;
                    } else {
                        auto e = layers[old_id].at(t.node)[in];
                        if (!e.id) continue;
                        t.node = e.id;
                        t.cost += e.cost;
                    }
                    ts.push_back(t);
                }
                edges[j][out] = simplify(ts,dest,guard,w);
            }
        }
        spend(1+input.size()+guard.tests.size());
        Pair result{states.intern(std::move(dest)),transitions.intern(std::move(edges))};
        known.push_back(Variant{result,std::move(guard.tests)});
        ++variants;
        return result;
    }

    // Merge identical normalized pairs of outgoing edges bottom-up.
    // Absorb the common offset into the incoming edge of each state.
    Pair reduce(int transition_id, int mapping_id, bool close) {
        return backward.get({transition_id,mapping_id,close},[&] {
            auto& edges = transitions[transition_id];
            auto& mapping = maps[mapping_id];
            Edges result(edges.size());
            Nodes nodes(1);
            for (size_t j = 1; j < edges.size(); ++j) {
                auto follow = [&](Edge e) {
                    auto v = mapping.at(e.id);
                    return v.id ? Edge{v.id,v.cost+e.cost} : Edge{};
                };
                Edge a = follow(edges[j][0]);
                if (close) { result[j] = a; continue; }
                Edge b = follow(edges[j][1]);
                if (!a.id && !b.id) continue;
                int base = !a.id ? b.cost : (!b.id ? a.cost : std::min(a.cost,b.cost));
                if (a.id) a.cost -= base;
                if (b.id) b.cost -= base;
                Node target{a,b};
                size_t id = 1;
                while (id < nodes.size() && target != nodes[id]) ++id;
                if (id == nodes.size()) {
                    if (id > 64) throw BudgetExceeded{};
                    nodes.push_back(target);
                }
                result[j] = {int(id),base};
            }
            spend(result.size()+nodes.size());
            return Pair{maps.intern(std::move(result)),close ? -1 : layers.intern(std::move(nodes))};
        });
    }

    size_t step(const Row& fields) {
        auto n = levels.size();
        if (gaps.size() <= n) gaps.resize(n+1);
        gaps[n].assign(4,0);
        int width = 2;
        for (size_t j = n; j-- > 0;) {
            gap(levels[j],j,width);
            width = int(layers[levels[j]].size());
        }
        transition.resize(fields.size());
        int input = initial;
        size_t cursor = 0, count = 0;
        calls = 0;
        for (size_t i = 0; i < fields.size(); ++i) {
            const auto& op = fields[i].op;
            int id = ops.intern(op);
            int old = op.open ? -1 : levels.at(cursor++);
            int w = cursor == n ? 2 : int(layers[levels[cursor]].size());
            calls += states[input].size()-1;
            if (calls > limit) throw BudgetExceeded{};
            std::tie(input,transition[i]) = advance(id,old,input,cursor,w);
        }
        require(cursor == n && input == initial, "unfinished batch");
        levels.clear();
        int mapping = terminal;
        for (size_t i = fields.size(); i-- > 0;) {
            int id;
            std::tie(mapping,id) = reduce(transition[i],mapping,fields[i].op.close);
            if (id >= 0) {
                count += layers[id].size()-1;
                if (count > limit) throw BudgetExceeded{};
                levels.push_back(id);
            }
        }
        std::reverse(levels.begin(),levels.end());
        require(maps[mapping].size() == 2 && maps[mapping][1] == Edge{1,0}, "nonzero root");
        return count;
    }

    Diagram snapshot() const {
        Diagram out;
        Edges prev{{},{1,0}};
        for (auto it = levels.rbegin(); it != levels.rend(); ++it) {
            auto& nodes = layers[*it];
            Edges current(nodes.size());
            for (size_t j = 1; j < nodes.size(); ++j) {
                auto follow = [&](Edge e) {
                    auto x = prev.at(e.id);
                    return x.id ? Edge{x.id,x.cost+e.cost} : Edge{};
                };
                current[j] = out.branch(follow(nodes[j][0]),follow(nodes[j][1]));
                require(current[j].id && !current[j].cost, "bad canonical node");
            }
            prev.swap(current);
        }
        out.root = prev.at(1);
        return out;
    }

    template<typename Audit = dd::NoAudit>
    Result evaluate(const Plan& plan, const Geometry& g, Audit audit = {}) {
        require(!plan.row_ends.empty() && plan.row_ends.back() == plan.steps.size(), "unbatched plan");
        Compiler compile(g);
        Result result{};
        Diagram graph;
        if constexpr (!std::is_same_v<Audit,dd::NoAudit>) graph = snapshot();
        size_t left = 0;
        for (size_t right : plan.row_ends) {
            const Row& fields = compile.compile(plan.steps,left,right);
            size_t count = step(fields);
            if constexpr (!std::is_same_v<Audit,dd::NoAudit>) {
                auto next = snapshot();
                audit(left,right,fields,graph,next);
                graph = std::move(next);
            }
            result.peak_nodes = std::max(result.peak_nodes,count);
            result.calls += calls;
            result.peak_calls = std::max(result.peak_calls,calls);
            left = right;
        }
        require(compile.closed == compile.parity && compile.active == vector<int>{compile.parity},
                "missing checks");
        require(levels.size() == 1 && layers[levels[0]].size() == 2, "bad final level");
        auto [a,b] = layers[levels[0]][1];
        require(a == Edge{1,0} && b.id == 1, "bad final parity");
        result.distance = b.cost;
        return result;
    }
};
}  // namespace dd::row

namespace dd {
// Any unsupported order, resource limit or invariant failure delegates
// to the original exact solver on the caller's unmodified plan.
inline BoundedResult row_bounded(const Plan& plan, const Geometry& g,
                                 size_t per_level = 1024, bool* used_rows = nullptr) {
    if (used_rows) *used_rows = false;
    if (!plan.row_ends.empty()) {
        const size_t limit = per_level * size_t(plan.width);
        try {
            auto result = row::Machine(limit).evaluate(plan,g);
            if (used_rows) *used_rows = true;
            return {result,false,limit};
        } catch (...) {
            // No partial result is usable.
        }
    }
    return bounded(plan,g,per_level);
}
}  // namespace dd
