// Exact min-plus frontier for the triangular 4.8.8 patches. The geometry
// and local thresholds are those of report/proof/08_alldistances.tex (T9).
// A plan uses these profiles, or one actual schedule table at every block.
#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <deque>
#include <map>
#include <numeric>
#include <set>
#include <stdexcept>
#include <tuple>
#include <type_traits>
#include <utility>
#include <vector>

namespace dd {
using Key = unsigned;
using Toll = std::array<std::uint8_t, 256>;
using Point = std::pair<int, int>;

inline void require(bool ok, const char* text) {
    if (!ok) throw std::runtime_error(text);
}

// T_m(E) = max_Y (2 |E intersect Y| - |E|). The four types differ by
// reflection (rho) and by including the (6 7) image of the boundary shapes.
inline std::array<Toll,4> profiles() {
    std::array<Toll,4> t{};
    for (int m = 0; m < 4; ++m) {
        for (unsigned omit : {0,1,2,4,6}) {
            unsigned y = 0x57 ^ (1u << omit);
            for (int swap = 0; swap <= (m & 1); ++swap) {
                unsigned z = y;
                if (swap && ((y >> 6) ^ (y >> 7)) & 1) z ^= 0xc0;
                if (m >= 2) z = ((z & 0x55) << 1) | ((z & 0xaa) >> 1);
                for (unsigned e = 0; e < 256; ++e) {
                    int saving = 2*std::popcount(e & z) - std::popcount(e);
                    t[m][e] = std::uint8_t(std::max<int>(t[m][e], std::abs(saving))); // also complement
                }
            }
        }
    }
    return t;
}

struct Geometry {
    struct Face {
        std::vector<int> q;
        int type;  // -1 if weight four
        Point order;
    };
    std::vector<Point> xy;
    std::vector<Face> faces;
    std::vector<std::vector<int>> incident;
    std::vector<int> blocks;
    std::vector<bool> logical;  // parity XOR the syndrome of every square sq

    explicit Geometry(int d) {
        require(d >= 5 && (d & 1) && d <= 32767, "invalid patch size");
        const int L = (d-3)/2;
        // Each coordinate is 8, 5 or 2 minus a nonnegative multiple
        // of 10. Give these three residues distinct contiguous slots.
        const size_t side = size_t(3)*(L+2);
        std::vector<int> ids(side*side,-1);
        auto slot = [&](int x) {
            int t = 8-x;
            require(t >= 0 && t/10 < L+2 && (t%10)%3 == 0 && t%10 < 9, "qubit coordinate");
            return 3*(t/10) + (t%10)/3;
        };
        const size_t n = size_t(d*d+2*d-1)/2;
        xy.reserve(n);
        faces.reserve(n/2);
        blocks.reserve(size_t(L)*(L+1)/2);
        auto qubit = [&](int x, int y) {
            int& id = ids[side*slot(x)+slot(y)];
            if (id < 0) {
                id = int(xy.size());
                xy.emplace_back(x,y);
            }
            return id;
        };
        std::vector<int> squares;
        auto face = [&](std::vector<int> support, int type = -1) {
            int x = 0, y = 0;
            for (int q : support) { x += xy[q].first; y += xy[q].second; }
            int scale = 8/int(support.size());
            if (type >= 0) blocks.push_back(int(faces.size()));
            faces.push_back({std::move(support), type, {(x+y)*scale,(y-x)*scale}});
        };
        constexpr int dx[] = {5,2,5,-2,2,-5,-2,-5};
        constexpr int dy[] = {2,5,-2,5,-5,2,-5,-2};
        for (int a = 0; a <= L; ++a) {
            for (int b = 0; b <= L-a; ++b) {
                int x = -10*a, y = -10*b;
                std::vector<int> oct;
                oct.reserve(8);
                for (int j = 0; j < (a+b == L ? 4 : 8); ++j)
                    oct.push_back(qubit(x+dx[j],y+dy[j]));
                face(std::move(oct), a+b == L ? -1 : 2*((a+b)%2) + int(a+b < L-1));
                squares.push_back(int(faces.size()));
                face({qubit(x+5,y+2), qubit(x+2,y+5), qubit(x+8,y+5), qubit(x+5,y+8)});
            }
        }
        for (int b = 0; b <= L; b += 2) {
            int y = -10*b;
            face({qubit(8,y+5),qubit(5,y+2),qubit(5,y-2),qubit(8,y-5)});
        }
        for (int a = 1; a <= L; a += 2) {
            int x = -10*a;
            face({qubit(x+5,8),qubit(x+2,5),qubit(x-2,5),qubit(x-5,8)});
        }
        require(int(xy.size()) == (d*d+2*d-1)/2 && 2*faces.size()+1 == xy.size() &&
                int(blocks.size()) == L*(L+1)/2, "patch counts");
        // At zero syndrome this bit equals full parity. On intermediate
        // cuts it only depends on qubits along the hypotenuse.
        logical.assign(xy.size(), true);
        for (int f : squares)
            for (int q : faces[f].q) logical[q] = !logical[q];
        require(std::count(logical.begin(), logical.end(), true) == d, "logical support");
        for (const auto& face : faces) {
            bool odd = false;
            for (int q : face.q) odd ^= logical[q];
            require(!odd, "logical boundary syndrome");
        }
        incident.resize(xy.size());
        for (auto& neighbours : incident) neighbours.reserve(3);
        for (int f = 0; f < int(faces.size()); ++f)
            for (int q : faces[f].q) incident[q].push_back(f);
    }
};

enum class Moves { Minimal, Sub, All };

struct Option {
    Key key;
    int cost;
};

// The key of a move has a bit only for each check touched BY THIS ITEM
// (and one for parity). The frontier itself can be wider than a machine word.
struct Level {
    Key bit;
    bool open, close;
    int face;  // global id for plan audits, parity has id r
};
struct Step {
    std::vector<Level> levels;
    std::vector<Option> options;
};

// One edit for each check touched by the current item, plus parity. Storing
// every untouched level for every step would require cubic space in d.
// A sequential pass over the plan expands only the current step. Newly
// opened levels are inserted in increasing order, and last-use levels are
// removed in decreasing order, so all positions refer to the same cut.
struct StepSequence {
    struct Edit { int position; Level level; };
    struct Packed {
        std::vector<Edit> edits;
        std::vector<Option> options;
    };
    std::vector<Packed> packed;

    struct Cursor {
        const StepSequence& sequence;
        size_t pos = 0;
        Step current;

        explicit Cursor(const StepSequence& sequence) : sequence(sequence) {
            current.levels.push_back({0,false,false,sequence.packed.front().edits.front().level.face});
            expand();
        }
        void expand() {
            const auto& entry = sequence.packed[pos];
            current.options = entry.options;
            auto& levels = current.levels;
            for (const auto& [idx,level] : entry.edits) {
                if (level.open) levels.insert(levels.begin()+idx,level);
                else {
                    require(levels[idx].face == level.face, "inconsistent frontier edit");
                    levels[idx] = level;
                }
            }
        }
        const Step& operator*() const { return current; }
        bool operator!=(size_t end) const { return pos != end; }
        void operator++() {
            const auto& edits = sequence.packed[pos].edits;
            auto& levels = current.levels;
            for (auto it = edits.rbegin(); it != edits.rend(); ++it) {
                int j = it->position;
                if (it->level.close) levels.erase(levels.begin()+j);
                else levels[j] = Level{0,false,false,it->level.face};
            }
            if (++pos < sequence.size()) expand();
        }
    };
    size_t size() const { return packed.size(); }
    Cursor begin() const { return Cursor(*this); }
    size_t end() const { return size(); }
};

// A whole octagon has zero key. After merging complementary masks one
// may assign any data corrections on this octagon to its local toll.
// This is a min-plus Hamming distance transform. Such corrections can be
// moved back into the data set, cancelling duplicates without extra cost.
inline Toll data_closure(Toll t) {
    for (unsigned e = 0; e < 128; ++e)
        t[e] = t[e ^ 255] = std::min(t[e],t[e ^ 255]);
    for (unsigned k = 1; k < 256; k <<= 1)
        for (unsigned e = 0; e < 256; ++e)
            t[e] = std::min<int>(t[e],t[e ^ k]+1);
    return t;
}

struct Plan {
    Toll required{};
    int width = 0;
    StepSequence steps;
    // Exclusive ends of maximal runs of equal data x-y, including
    // the blocks inserted at those sites. Only the full standard order
    // uses the optional batched transfer.
    std::vector<size_t> row_ends;

    explicit Plan(const Geometry& g, Moves moves = Moves::Minimal, bool control = false,
                  const Toll* shared = nullptr, bool mirror = false, bool border = false) {
        auto tables = profiles();
        if (shared) {
            require(!control && !(*shared)[0],"invalid shared tolls");
            tables.fill(data_closure(*shared));
        }
        const int n = int(g.xy.size()), r = int(g.faces.size());
        std::vector<int> order(n), rank(n);
        std::iota(order.begin(), order.end(), 0);
        // For the upper bound, retain only data in the top and right
        // strips and blocks fully contained in those strips.
        auto allowed = [&](int q) {
            auto [x,y] = g.xy[q];
            return !border || x >= -5 || y >= -5;
        };
        if (border) std::erase_if(order,[&](int q) { return !allowed(q); });
        auto coord = [&](int q) {
            auto [x,y] = g.xy[q];
            return Point{x-y,mirror ? -x-y : x+y};
        };
        // Coordinates are bounded lattice integers. Stable counting
        // passes on y then x retain increasing ID order for exact ties.
        auto by_point = [](std::vector<int>& ids, auto point) {
            if (ids.empty()) return;
            std::vector<int> temp(ids.size()), bins;
            for (bool first_key : {false,true}) {
                auto key = [&](int i) {
                    auto [x,y] = point(i);
                    return first_key ? x : y;
                };
                int low = key(ids[0]), high = low;
                for (int i : ids) {
                    int a = key(i);
                    low = std::min(low,a);
                    high = std::max(high,a);
                }
                bins.assign(high-low+1,0);
                for (int i : ids) ++bins[key(i)-low];
                std::partial_sum(bins.begin(),bins.end(),bins.begin());
                for (auto it = ids.rbegin(); it != ids.rend(); ++it)
                    temp[--bins[key(*it)-low]] = *it;
                ids.swap(temp);
            }
        };
        by_point(order,coord);
        for (int i = 0; i < int(order.size()); ++i) rank[order[i]] = i;
        std::vector<std::vector<int>> after(n);
        for (int b : g.blocks) {
            auto support = g.faces[b].q;
            if (border && !std::all_of(support.begin(),support.end(),allowed)) continue;
            std::sort(support.begin(), support.end(), [&](int a, int b) { return rank[a] < rank[b]; });
            after[support[mirror ? 4 : 3]].push_back(b);
        }

        // Reverse the hypotenuse plan of beyond_d9/r5/frontier2.py.
        // At the fourth data site of each block the cut passes through it.
        struct Item { int q, block; };
        std::vector<Item> items;
        items.reserve(order.size()+g.blocks.size());
        std::vector<int> touched_by(r,-1);
        int previous = 0;
        for (int q : order) {
            if (!mirror && !border) {
                auto [x,y] = g.xy[q];
                if (row_ends.empty() || previous != x-y) row_ends.push_back(0);
                previous = x-y;
                row_ends.back() += 1 + after[q].size();
            }
            items.push_back({q,-1});
            for (int b : after[q]) items.push_back({-1,b});
        }
        // A mirrored traversal changes only elimination order, never the
        // support order of a block or its prices.
        if (!mirror) std::reverse(items.begin(), items.end());
        std::reverse(row_ends.begin(),row_ends.end());
        std::partial_sum(row_ends.begin(),row_ends.end(),row_ends.begin());
        std::vector<int> first(r+1, int(items.size())), last(r+1,-1);
        auto for_each_face = [&](Item item, auto visit) {
            if (item.q >= 0) {
                for (int f : g.incident[item.q]) visit(f);
            } else {
                for (int q : g.faces[item.block].q) for (int f : g.incident[q]) visit(f);
            }
        };
        for (int i = 0; i < int(items.size()); ++i) {
            for_each_face(items[i],[&](int f) {
                first[f] = std::min(first[f],i);
                last[f] = i;
            });
        }
        if (!border) for (int f = 0; f < r; ++f) require(last[f] >= 0, "unused check");
        std::vector<Key> bit(r+1);
        // A Fenwick tree of active checks supports rank queries, insertion
        // and removal without shifting the rest of the frontier.
        std::vector<int> sorted;
        sorted.reserve(r);
        for (int f = 0; f < r; ++f) if (last[f] >= 0) sorted.push_back(f);
        std::vector<int> position(r), tree(sorted.size()+1);
        std::vector<bool> present(r);
        int active = 0;
        by_point(sorted,[&](int f) {
            auto [x,y] = g.faces[f].order;
            return Point{x,mirror ? -y : y};
        });
        for (int i = 0; i < int(sorted.size()); ++i) position[sorted[i]] = i+1;
        auto change = [&](int f, int delta) {
            present[f] = delta > 0;
            active += delta;
            for (int j = position[f]; j < int(tree.size()); j += j & -j) tree[j] += delta;
        };
        // Prices and the local choice filter depend only on the table.
        // Compile each table on its first actual block. The fifth slot
        // is used only by the one modified block in the negative control.
        std::array<std::vector<Option>,5> masks;
        std::array<bool,5> compiled{};
        steps.packed.reserve(items.size());
        std::vector<int> touch;
        touch.reserve(9);
        for (int i = 0; i < int(items.size()); ++i) {
            auto& item = items[i];
            touch.clear();
            for_each_face(item,[&](int f) {
                if (touched_by[f] != i) {
                    touched_by[f] = i;
                    touch.push_back(f);
                }
            });
            require(touch.size() <= 9, "octagon neighbourhood");
            std::sort(touch.begin(),touch.end(),
                      [&](int a, int b) { return position[a] < position[b]; });
            auto& step = steps.packed.emplace_back();
            step.edits.reserve(touch.size()+1);
            step.edits.push_back({0,{1,false,false,r}}); // transformed parity first
            bit[r] = 1;
            Key next = 2;
            for (int f : touch) {
                int pos = 1;
                for (int j = position[f]-1; j; j &= j-1) pos += tree[j];
                if (first[f] == i) change(f,1);
                else require(present[f], "inactive check");
                step.edits.push_back({pos,{next,first[f] == i,last[f] == i,f}});
                bit[f] = next;
                next <<= 1;
            }
            width = std::max(width,active+1);
            for (const auto& edit : step.edits) if (edit.level.close) change(edit.level.face,-1);
            auto key_of = [&](int q) {
                Key key = g.logical[q] ? bit[r] : 0;
                for (int f : g.incident[q]) key ^= bit[f];
                return key;
            };
            if (item.block < 0) {
                step.options.push_back({key_of(item.q),1});
            } else {
                const auto& b = g.faces[item.block];
                bool adjusted = control && item.block == g.blocks[g.blocks.size()/2];
                int slot = adjusted ? 4 : b.type;
                if (!compiled[slot]) {
                    compiled[slot] = true;
                    Toll t = tables[b.type];
                    if (adjusted) {
                        auto it = std::find(t.begin(),t.end(),4);
                        require(it != t.end(), "no control entry");
                        --*it;
                    }
                    for (unsigned e = 1; e < 256; ++e)
                        required[e] = std::max(required[e],t[e]);
                    for (unsigned e = 1; e < 128; ++e) {
                        auto price = [&](unsigned a) { return std::min(t[a],t[a ^ 255]); };
                        const int c = price(e), w = std::popcount(e);
                        if (moves != Moves::All && c >= std::min(w,8-w)) continue;
                        // If a cheaper neighbour suffices together with a data
                        // flip, drop this move. Any chain strictly decreases c.
                        if (moves == Moves::Minimal) {
                            bool dominated = false;
                            for (unsigned j = 0; j < 8; ++j)
                                if (price(e ^ (1u<<j)) < c) dominated = true;
                            if (dominated) continue;
                        }
                        masks[slot].push_back({e,c});
                    }
                }
                // The XOR of the eight actual data keys must vanish.
                // Complement representatives need just the low seven.
                std::array<Key,128> keys;
                keys[0] = 0;
                for (int j = 0; j < 7; ++j) {
                    Key x = key_of(b.q[j]);
                    for (int e = 0; e < (1<<j); ++e) keys[e+(1<<j)] = keys[e] ^ x;
                }
                require(keys.back() == key_of(b.q[7]), "octagon is not a stabilizer");
                step.options.reserve(masks[slot].size());
                for (auto [e,c] : masks[slot]) step.options.push_back({keys[e],c});
            }
        }
        require(!active && (border || steps.size() == g.xy.size()+g.blocks.size()), "incomplete plan");
    }
};

// An edge represents its integer offset plus the function at its child.
// Id 0 is infinity, id 1 is the constant zero terminal. Every nonempty
// suffix has exactly one node per remaining level on each finite path.
struct Edge {
    int id = 0, cost = 0;
    bool operator==(const Edge&) const = default;
};
using Node = std::array<Edge,2>;

inline std::uint64_t mix(std::uint64_t x) {
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

struct NodeHash {
    size_t operator()(const Node& node) const {
        auto pack = [](Edge e) { return (std::uint64_t(e.id) << 32) | unsigned(e.cost); };
        return mix(pack(node[0])*0x9e3779b97f4a7c15ULL + pack(node[1]));
    }
};
// Append-only index into a vector. No bucket owns its key. Each lookup
// checks full key equality, including when two hashes coincide. The index
// and its vector are cleared together at the end of a frontier step.
struct BudgetExceeded {};

struct Index {
    size_t limit = 0x7fffffff;
    std::vector<int> slots; // vector position + 1, or 0 for an empty bucket

    void clear() { std::fill(slots.begin(),slots.end(),0); }

    // The returned position equals size iff the caller should append.
    template<typename Hash, typename Equal>
    size_t intern(size_t size, size_t hash, Hash hash_at, Equal same) {
        if (2*(size+1) > slots.size()) {
            // A relabelled layer can jump over many dead ids between
            // insertions. Grow to fit the new position and rehash only
            // indexed nodes, so holes are never interpreted as keys.
            auto previous = std::move(slots);
            slots.assign(std::max(size_t(64),std::bit_ceil(2*(size+1))),0);
            for (int pos : previous) if (pos) {
                size_t i = hash_at(pos-1) & (slots.size()-1);
                while (slots[i]) i = (i+1)&(slots.size()-1);
                slots[i] = pos;
            }
        }
        size_t i = hash & (slots.size()-1);
        while (int pos = slots[i]) {
            if (same(pos-1)) return pos-1;
            i = (i+1)&(slots.size()-1);
        }
        if (size >= limit) throw BudgetExceeded{};
        slots[i] = int(size+1);
        return size;
    }
};

struct Diagram {
    std::vector<Node> nodes{2};
    Index index;
    Edge root;

    void clear() {
        nodes.resize(2);
        index.clear();
    }

    Edge branch(Edge lo, Edge hi) {
        if (!lo.id && !hi.id) return {};
        int base = !lo.id ? hi.cost : (!hi.id ? lo.cost : std::min(lo.cost,hi.cost));
        if (lo.id) lo.cost -= base;
        if (hi.id) hi.cost -= base;
        Node node{lo,hi};
        size_t id = index.intern(nodes.size(),NodeHash{}(node),
            [&](size_t j) { return NodeHash{}(nodes[j]); },
            [&](size_t j) { return node == nodes[j]; });
        if (id == nodes.size()) nodes.push_back(node);
        return {int(id),base};
    }
};

// A subproblem is the pointwise minimum of a short list of functions
// old[node](suffix XOR mask) + cost. Remove dominated equal terms and
// factor out the common cost. Hashes are only used with full equality.
struct Term {
    Key mask;
    int node, cost;
    bool operator==(const Term&) const = default;
};
using Terms = std::vector<Term>;
// Per-step memoization. Keys of different recursion depths remain distinct,
// even if a level is being inserted and the source node has not advanced.
struct Memo {
    struct Entry {
        std::uint64_t hash;
        size_t level, begin, count;
        Edge value;
    };
    Index index;
    std::vector<Entry> entries;
    Terms terms;

    void clear() {
        entries.clear();
        terms.clear();
        index.clear();
    }

    std::pair<size_t,bool> intern(size_t level, const Terms& ts) {
        std::uint64_t h = (level<<8) | ts.size();
        for (Term t : ts) h = h*0x9e3779b97f4a7c15ULL + ((std::uint64_t(t.node)*1021+t.mask)*257+t.cost);
        h = mix(h);
        size_t pos = index.intern(entries.size(),h,
            [&](size_t j) { return entries[j].hash; },
            [&](size_t j) {
                const auto& e = entries[j];
                return e.hash == h && e.level == level && e.count == ts.size() &&
                       std::equal(ts.begin(),ts.end(),terms.begin()+e.begin);
            });
        if (pos < entries.size()) return {pos,false};
        entries.push_back({h,level,terms.size(),ts.size(),{}});
        terms.insert(terms.end(),ts.begin(),ts.end());
        return {pos,true};
    }
};

// The node ids on an edge are local to the child layer. Keep one interning
// table for each level of the frontier. A change to a window of consecutive
// levels need not rebuild either the prefix or suffix of the diagram.
struct Layer : Diagram {
    struct Pair {
        int a, b, delta, result;
        size_t hash() const {
            return mix((std::uint64_t(a)*0x9e3779b97f4a7c15ULL+b)*257 + unsigned(delta));
        }
        bool matches(int i, int j, int d) const { return a==i && b==j && d==delta; }
    };
    Index pair_index;
    bool indexed = false;
    std::vector<Pair> cache;     // persistent minima of pairs of suffixes
    std::vector<int> refs;       // incoming edges from reachable parents

    int lookup(int a, int b, int delta) {
        // Tiny suffixes are common under the shared lower bound.
        if (cache.size() < 12) {
            for (const auto& p : cache)
                if (p.matches(a,b,delta)) return p.result;
            return 0;
        }
        auto hash = [&](size_t j) { return cache[j].hash(); };
        if (!indexed) {
            pair_index.clear();
            for (size_t j = 0; j < cache.size(); ++j)
                pair_index.intern(j,hash(j),hash,[](size_t) { return false; });
            indexed = true;
        }
        // A miss reserves the next slot. Until it is filled minimum()
        // only recurses into strictly lower layers, each with its own index.
        size_t pos = pair_index.intern(cache.size(),Pair{a,b,delta,0}.hash(),hash,
            [&](size_t j) { return cache[j].matches(a,b,delta); });
        return pos < cache.size() ? cache[pos].result : 0;
    }
    void clear_pairs() { cache.clear(); indexed = false; }

    void reset() {
        clear();
        clear_pairs();
        refs.clear();
    }
    bool live(int id) const { return id < int(refs.size()) && refs[id] > 0; }
};

struct Transfer {
    // Layers are numbered upwards from the terminal (height zero). Below
    // the window they stay at their original heights even if its size changes.
    const size_t limit;
    std::deque<Layer> storage;
    std::vector<Layer*> stack, spare, replacement, source, target;
    std::vector<size_t> cached;
    std::vector<Terms> scratch;
    std::vector<Edge> mapping, temp;
    std::vector<int> incoming;
    std::vector<bool> seen;
    Edge root;
    Memo memo;
    const Step* current = nullptr;
    size_t last = 0, suffix = 0;
    size_t calls = 0, live_nodes = 0;

    explicit Transfer(size_t limit = 0x7fffffff) : limit(limit) {
        memo.index.limit = limit;
        stack.push_back(fresh()); // terminal
        stack.push_back(fresh()); // parity
        root = stack[1]->branch({1,0},{});
        change(1,root,1,false);
    }
    Layer* fresh() {
        if (spare.empty()) {
            auto& layer = storage.emplace_back();
            layer.index.limit = layer.pair_index.limit = limit;
            return &layer;
        }
        auto layer = spare.back();
        spare.pop_back();
        layer->reset();
        return layer;
    }

    // Updating the reference counts lets us work on just the live nodes
    // and report exactly the same size as a full rebuild. Attach the new
    // subgraph before dropping the old one: a shared subtree remains live.
    void change(size_t h, Edge e, int delta, bool attach) {
        if (e.id <= 1) return;
        require(h > 0,"invalid reference to terminal");
        auto layer = attach && h > suffix ? replacement[h-suffix-1] : stack[h];
        auto& refs = layer->refs;
        if (refs.size() < layer->nodes.size()) refs.resize(layer->nodes.size());
        int before = refs[e.id];
        int after = refs[e.id] += delta;
        require(after >= 0,"negative node reference count");
        if ((before == 0) != (after == 0)) {
            if (after) ++live_nodes;
            else --live_nodes;
            for (Edge child : layer->nodes[e.id]) change(h-1,child,after ? 1 : -1,attach);
        }
    }

    // Pair minima depend on all layers below them. A splice invalidates
    // every cache above the unchanged suffix, including those in a reused
    // prefix. Only levels with nonempty caches need visiting.
    void invalidate() {
        while (!cached.empty() && cached.back() > suffix) {
            stack[cached.back()]->clear_pairs();
            cached.pop_back();
        }
    }

    // At the end of the window, no flips or projections remain. The
    // pointwise minimum of two normalized subtrees has minimum value
    // min(a.cost,b.cost). Its node therefore depends only on the two ids
    // and the difference in their offsets.
    Edge minimum(size_t h, Edge a, Edge b) {
        if (!a.id) return b;
        if (!b.id) return a;
        int base = std::min(a.cost,b.cost);
        if (a.id == b.id) return {a.id,base};
        if (a.id > b.id) std::swap(a,b);
        require(h > 0,"incompatible terminal ids");
        auto& layer = *stack[h];
        int delta = a.cost - b.cost;
        if (int id = layer.lookup(a.id,b.id,delta)) return {id,base};
        if (layer.cache.size() >= limit) throw BudgetExceeded{};
        ++calls;
        Edge child[2];
        for (int j = 0; j < 2; ++j) {
            auto x = layer.nodes[a.id][j], y = layer.nodes[b.id][j];
            if (x.id) x.cost += a.cost-base;
            if (y.id) y.cost += b.cost-base;
            child[j] = minimum(h-1,x,y);
        }
        if (layer.cache.empty())
            cached.insert(std::lower_bound(cached.begin(),cached.end(),h),h);
        int id = layer.branch(child[0],child[1]).id;
        layer.cache.push_back({a.id,b.id,delta,id});
        return {id,base};
    }

    static Edge follow(Edge e, const std::vector<Edge>& map) {
        Edge v = map[e.id];
        return v.id ? Edge{v.id,v.cost+e.cost} : Edge{};
    }

    // If every live old id has a distinct finite image with zero additional
    // offset, relabel the output nodes by their old ids. This preserves all
    // incoming edges of the untouched prefix. Slots for dead ids remain
    // unreachable. Otherwise the affected region must extend up one level.
    bool relabel(size_t start, Layer* parent) {
        if (!start || (!suffix && replacement.empty())) return false;
        Layer* result = replacement.empty() ? stack[suffix] : replacement.back();
        seen.assign(result->nodes.size(),false);
        for (int id = 2; id < int(mapping.size()); ++id) {
            if (!stack[start]->live(id)) continue;
            auto v = mapping[id];
            if (!v.id || v.cost || seen[v.id]) return false;
            seen[v.id] = true;
        }
        for (int id = 2; id < int(mapping.size()); ++id) {
            if (!stack[start]->live(id)) {
                parent->nodes.emplace_back();
                continue;
            }
            auto [a,b] = result->nodes[mapping[id].id];
            require(parent->branch(a,b).id == id,"inconsistent prefix relabelling");
        }
        if (replacement.empty()) {
            --suffix;  // the first output layer was part of the suffix
            invalidate();
        } else {
            spare.push_back(result);
            replacement.pop_back();
        }
        replacement.push_back(parent);
        return true;
    }

    void splice(size_t start) {
        while (start < stack.size()-1) {
            auto parent = fresh();
            if (relabel(start,parent)) break;
            const auto& prev = stack[++start]->nodes;
            temp.assign(prev.size(),{});
            for (int id = 2; id < int(prev.size()); ++id) {
                if (!stack[start]->live(id)) continue;
                ++calls;
                auto [a,b] = prev[id];
                temp[id] = parent->branch(follow(a,mapping),follow(b,mapping));
            }
            replacement.push_back(parent);
            mapping.swap(temp);
        }
        size_t top = suffix + replacement.size();
        if (start == stack.size()-1) {
            Edge new_root = follow(root,mapping);
            change(top,new_root,1,true);
            change(start,root,-1,false);
            root = new_root;
        } else {
            // Snapshot the incoming counts: inserting levels can temporarily
            // increase the counts on that very same old layer.
            incoming = stack[start]->refs;
            for (int id = 2; id < int(incoming.size()); ++id)
                if (int m = incoming[id]) change(top,{id,0},m,true);
            for (int id = 2; id < int(incoming.size()); ++id)
                if (int m = incoming[id]) change(start,{id,0},-m,false);
        }
        for (size_t j = suffix+1; j <= start; ++j) spare.push_back(stack[j]);
        stack.erase(stack.begin()+suffix+1,stack.begin()+start+1);
        stack.insert(stack.begin()+suffix+1,replacement.begin(),replacement.end());
        if (live_nodes >= limit || calls >= limit) throw BudgetExceeded{};
    }

    void update(const Step& step) {
        current = &step;
        calls = 0;
        memo.clear();
        Key touched = 0;
        for (auto option : step.options) touched |= option.key;
        size_t first = step.levels.size();
        last = 0;
        for (size_t i = 0; i < step.levels.size(); ++i) {
            auto v = step.levels[i];
            if ((v.bit & touched) || v.open || v.close) {
                first = std::min(first,i);
                last = i+1;
            }
        }
        if (!last) return;
        if (scratch.size() <= step.levels.size()) {
            scratch.resize(step.levels.size()+1);
            source.resize(step.levels.size()+1);
            target.resize(step.levels.size()+1);
        }
        // Explicitly pair input and output layers of the window. An opening
        // has no input layer and a closing has no output layer.
        replacement.clear();
        require(first < stack.size(),"missing prefix");
        size_t start = stack.size()-1-first;
        suffix = start;
        for (size_t i = first; i < last; ++i) {
            auto v = step.levels[i];
            require(v.open || suffix > 0,"missing input level");
            source[i] = v.open ? nullptr : stack[suffix--];
            if (!v.close) replacement.push_back(target[i] = fresh());
        }
        require(suffix == step.levels.size()-last,"suffix length");
        invalidate();

        // The same window transformation applies below each unchanged
        // prefix, independently of the cost accumulated on that prefix.
        mapping.assign(stack[start]->nodes.size(),{});
        auto& ts = scratch[first];
        for (int id = start ? 2 : 1; id < int(mapping.size()); ++id) {
            if (start && !stack[start]->live(id)) continue;
            ts.clear();
            ts.push_back({0,id,0});
            for (auto [key,c] : step.options) ts.push_back({key,id,c});
            mapping[id] = solve(first);
        }
        std::reverse(replacement.begin(),replacement.end());
        splice(start);
    }

    // The independent inequality audit consumes flat, immutable snapshots.
    Diagram snapshot() const {
        Diagram out;
        out.index.limit = limit;
        std::vector<Edge> below{{},{1,0}}, next;
        for (size_t h = 1; h < stack.size(); ++h) {
            const auto& layer = *stack[h];
            next.assign(layer.nodes.size(),{});
            for (int j = 2; j < int(layer.nodes.size()); ++j) {
                if (!layer.live(j)) continue;
                auto [a,b] = layer.nodes[j];
                require((!a.id || below.at(a.id).id) && (!b.id || below.at(b.id).id),"dead link");
                next[j] = out.branch(follow(a,below),follow(b,below));
                require(next[j].id && !next[j].cost,"noncanonical node");
            }
            below.swap(next);
        }
        out.root = follow(root,below);
        require(out.nodes.size() == live_nodes+2,"incorrect active count");
        return out;
    }

    Edge solve(size_t i) {
        Terms& ts = scratch[i];
        if (ts.empty()) return {};
        int base = ts[0].cost;
        if (i == last) {
            Edge result{};
            for (Term t : ts) {
                require(!t.mask,"unfinished mask");
                result = minimum(suffix,result,{t.node,t.cost});
            }
            return result;
        }
        if (ts.size() == 2) {
            auto& a = ts[0];
            auto& b = ts[1];
            base = std::min(a.cost,b.cost);
            if (a.mask == b.mask && a.node == b.node) {
                a.cost = base;
                ts.pop_back();
            } else if (a.mask != b.mask ? a.mask > b.mask : a.node > b.node) {
                std::swap(a,b);
            }
        } else if (ts.size() > 2) {
            std::sort(ts.begin(),ts.end(),[](Term a, Term b) {
                return a.mask != b.mask ? a.mask < b.mask : a.node < b.node;
            });
            size_t k = 0;
            for (Term t : ts) {
                base = std::min(base,t.cost);
                if (k && ts[k-1].mask == t.mask && ts[k-1].node == t.node)
                    ts[k-1].cost = std::min(ts[k-1].cost,t.cost);
                else ts[k++] = t;
            }
            ts.resize(k);
        }
        for (auto& t : ts) t.cost -= base;
        auto [pos, fresh] = memo.intern(i,ts);
        if (fresh) {
            ++calls;
            auto [bit,open,close,face] = current->levels[i];
            Edge child[2];
            Terms& below = scratch[i+1];
            below.reserve(ts.size());
            for (int out = 0; out <= int(!close); ++out) {
                below.clear();
                for (Term t : ts) {
                    int in = out ^ int(bool(t.mask & bit));
                    t.mask &= ~bit;
                    if (open) {
                        if (in) continue;  // new checks start satisfied
                    } else {
                        require(t.node > 1, "frontier is missing an input level");
                        Edge e = source[i]->nodes[t.node][in];
                        if (!e.id) continue;
                        t.node = e.id;
                        t.cost += e.cost;
                    }
                    below.push_back(t);
                }
                child[out] = solve(i+1);
            }
            // Satisfied checks are projected to zero on their last use.
            memo.entries[pos].value = close ? child[0] : target[i]->branch(child[0],child[1]);
        }
        Edge result = memo.entries[pos].value;
        if (result.id) result.cost += base;
        return result;
    }
};

struct Result {
    int distance;
    size_t peak_nodes = 0, peak_calls = 0, calls = 0;
};

struct NoAudit {};
template<typename Audit>
Result evaluate(const Plan& plan, Audit audit, size_t limit = 0x7fffffff) {
    Transfer transfer(limit);
    Diagram graph;
    if constexpr (!std::is_same_v<Audit,NoAudit>) graph = transfer.snapshot();
    Result result{};
    for (const auto& item : plan.steps) {
        transfer.update(item);
        if constexpr (!std::is_same_v<Audit,NoAudit>) {
            auto next = transfer.snapshot();
            audit(item,graph,next);
            graph = std::move(next);
        }
        result.peak_nodes = std::max(result.peak_nodes,transfer.live_nodes);
        result.peak_calls = std::max(result.peak_calls,transfer.calls);
        result.calls += transfer.calls;
    }
    require(transfer.stack.size() == 2 && transfer.root.id > 1,"missing logical level");
    Node last = transfer.stack[1]->nodes[transfer.root.id];
    require(last[0] == Edge{1,0} && last[1].id == 1 && transfer.root.cost == 0,"invalid logical level");
    result.distance = last[1].cost;
    return result;
}
inline Result evaluate(const Plan& plan) {
    return evaluate(plan,NoAudit{});
}

// Keep separate polynomial bounds on the live DD and the temporary
// subproblems of a transfer. A budget exhaustion never implies a verdict.
// Recompute using positive-cost, local moves and depth-first search.
struct BoundedResult : Result {
    bool fallback = false;
    size_t limit = 0;
};

// Start with the one logical bit unsatisfied. Any completion must toggle
// the chosen unsatisfied bit. Enumerate the first such move and forbid
// earlier alternatives in its subtree, so unordered sets aren't permuted.
// Later branch points always use a local check: returning to the initial
// residual would mean a nonempty zero-key subset, impossible in a minimum.
inline Result local_search(const Plan& plan, const Geometry& g) {
    struct Move {
        int owner, cost;
        std::vector<int> flips;
    };
    const int parity = int(g.faces.size());
    std::vector<Move> moves;
    std::vector<std::vector<size_t>> incident(parity+1);
    int owner = 0;
    for (const auto& step : plan.steps) {
        for (auto [key,price] : step.options) {
            require(price > 0, "expected positive-cost moves");
            Move move{owner,price,{}};
            for (auto level : step.levels)
                if (level.bit & key) {
                    move.flips.push_back(level.face);
                    incident[level.face].push_back(moves.size());
                }
            moves.push_back(std::move(move));
        }
        ++owner;
    }
    std::vector<int> banned(moves.size(),-1);
    std::vector<bool> used(owner), need(parity+1);
    need[parity] = true;
    // The hypotenuse itself gives a data-only upper bound.
    Result result{};
    result.distance = int(std::count(g.logical.begin(),g.logical.end(),true));
    auto search = [&](auto&& self, int cost) -> void {
        ++result.calls;
        int pivot = -1;
        for (int i = 0; i < parity; ++i)
            if (need[i] && (pivot < 0 || incident[i].size() < incident[pivot].size())) pivot = i;
        if (pivot < 0) {
            if (!need[parity]) result.distance = std::min(result.distance,cost);
            if (cost || !need[parity]) return;
            pivot = parity;
        }
        if (cost+1 >= result.distance) return;
        for (size_t j : incident[pivot]) {
            const Move& move = moves[j];
            if (used[move.owner] || banned[j] >= 0 || cost+move.cost >= result.distance) continue;
            banned[j] = cost;
            used[move.owner] = true;
            for (int f : move.flips) need[f] = !need[f];
            self(self,cost+move.cost);
            for (int f : move.flips) need[f] = !need[f];
            used[move.owner] = false;
        }
        for (size_t j : incident[pivot]) if (banned[j] == cost) banned[j] = -1;
    };
    search(search,0);
    return result;
}

inline BoundedResult bounded(const Plan& plan, const Geometry& g, size_t per_level = 1024) {
    size_t limit = per_level * size_t(plan.width);
    try {
        return {evaluate(plan,NoAudit{},limit),false,limit};
    } catch (const BudgetExceeded&) {
        return {local_search(plan,g),true,limit};
    }
}

// The best elimination order for actual schedule costs can be very
// different from the T9 order. Probe both directions on a small patch.
// Only use the result to choose the order, never to infer a distance.
inline BoundedResult schedule_minimum(const Geometry& g, const Toll& tolls) {
    bool mirror = false;
    if (g.blocks.size() >= 105) { // odd d >= 31
        static const Geometry pilot(17);
        auto work = [&](bool other) -> size_t {
            const Plan small(pilot,Moves::Minimal,false,&tolls,other);
            try {
                return evaluate(small,NoAudit{},8192).calls;
            } catch (const BudgetExceeded&) {
                return 1u << 28;
            }
        };
        mirror = work(true)*5 < work(false)*4;
    }
    // More complex weights warrant a larger linear index budget. If
    // exhausted, try the opposite order before the exact DFS fallback.
    constexpr size_t budget = 8192;
    try {
        const Plan plan(g,Moves::Minimal,false,&tolls,mirror);
        const size_t limit = budget*plan.width;
        return {evaluate(plan,NoAudit{},limit),false,limit};
    } catch (const BudgetExceeded&) {
        const Plan other(g,Moves::Minimal,false,&tolls,!mirror);
        return bounded(other,g,budget);
    }
}
}  // namespace dd
