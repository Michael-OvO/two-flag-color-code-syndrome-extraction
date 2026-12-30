// Min-plus contraction of a geometrically split binary linear system.
// Only the patch geometry and T9 profiles are shared with the frontier method.
#include "frontier_dd.hpp"
#include <chrono>
#include <cmath>
#include <climits>
#include <cstdio>
#include <memory>
#include <iterator>
#include <limits>
#include <string>
#include <sys/resource.h>

namespace sep {
using dd::require;
using Bits = std::vector<int>;  // sorted support, including parity as the last check
using Vecs = std::vector<Bits>;

Bits add(const Bits& a, const Bits& b) {
    Bits out;
    out.reserve(a.size() + b.size());
    std::set_symmetric_difference(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(out));
    return out;
}

struct Linear {
    struct Row { Bits x, label; };
    std::map<int,Row> rows;
    // Apply the same elementary operations to both arguments.
    void reduce(Bits& x, Bits& label) const {
        while (!x.empty()) {
            auto it = rows.find(x.back());
            if (it == rows.end()) break;
            x = add(x,it->second.x);
            label = add(label,it->second.label);
        }
    }
    void insert(Bits x, Bits label) {
        int p = x.back();
        require(rows.emplace(p,Row{std::move(x),std::move(label)}).second,"repeated pivot");
    }
    Bits project(Bits x) const {
        Bits result;
        reduce(x,result);
        require(x.empty(),"target outside image");
        return result;
    }
};

struct Coordinates {
    Linear chart;
    Vecs basis;
    Bits encode(Bits x) {
        Bits code, original = x;
        chart.reduce(x,code);
        if (!x.empty()) {
            int i = int(basis.size());
            code.push_back(i);
            chart.insert(std::move(x),std::move(code));
            basis.push_back(std::move(original));
            return {i};
        }
        return code;
    }
};

// Each site can choose any subset of its columns at a tabulated cost.
// Group each data bit with the first octagon containing it if there is one.
// This local min-plus elimination works for arbitrary toll tables.
struct Site {
    int x,y;
    Vecs columns;
    std::vector<int> cost;
    unsigned offset;

    int coord(int axis) const {
        return axis == 0 ? x-y : x+y;
    }
    Bits signal(unsigned mask) const {
        Bits result;
        while (mask) {
            result = add(result,columns[std::countr_zero(mask)]);
            mask &= mask - 1;
        }
        return result;
    }
};

std::vector<Site> make_sites(const dd::Geometry& g, bool control) {
    const int n = int(g.xy.size()), r = int(g.faces.size());
    const auto t = dd::profiles();
    Vecs keys = g.incident;
    for (auto& v : keys) v.push_back(r);
    std::vector<bool> taken(n,false);
    std::vector<Site> sites;
    for (int b : g.blocks) {
        const auto& face = g.faces[b];
        const auto& price = t[face.type];
        Site site{0,0,{},std::vector<int>(price.begin(),price.end()),0};
        if (control && b == g.blocks[g.blocks.size()/2]) {
            auto at = std::find(site.cost.begin(),site.cost.end(),4);
            require(at != site.cost.end(),"no test entry");
            --*at;
        }
        for (int j = 0; j < 8; ++j) {
            int q = face.q[j];
            site.columns.push_back(keys[q]);
            site.x += g.xy[q].first;
            site.y += g.xy[q].second;
            if (taken[q]) continue;
            taken[q] = true;
            unsigned bit = 1u << j;
            site.offset |= bit;
            for (unsigned a = 0; a < 256; ++a) if (!(a & bit)) {
                int u = site.cost[a], v = site.cost[a|bit];
                site.cost[a] = std::min(u,v+1);
                site.cost[a|bit] = std::min(v,u+1);
            }
        }
        site.x /= 8;
        site.y /= 8;
        sites.push_back(std::move(site));
    }
    for (int q = 0; q < n; ++q) if (!taken[q])
        sites.push_back({g.xy[q].first,g.xy[q].second,{keys[q]},{0,1},1});
    // Shift each site by its owned data bits. Their XOR is the target.
    // From here on the root has the homogeneous target and no external bits.
    Bits check;
    for (const auto& site : sites) check = add(check,site.signal(site.offset));
    require(check == Bits{r},"wrong logical offset");
    return sites;
}

// Optional local optimizer for a tile of at most 128 sites. Its ordering
// affects work only. The unbounded part of the algorithm uses 2D cuts.
struct Layout {
    struct Entry {
        int rank = 0, port = 0, cut = 0;
        double fixed = 0, variable = 0;
    };
    int n;
    std::vector<Entry> interval;
    Entry& at(int i,int j) { return interval[i*(n+1)+j]; }

    static void extend(Linear& basis, const Vecs& columns) {
        for (Bits x : columns) {
            Bits empty;
            basis.reduce(x,empty);
            if (!x.empty()) basis.insert(std::move(x),{});
        }
    }

    Layout(const std::vector<const Site*>& sites, const Coordinates& in, int cap)
        : n(int(sites.size())), interval((n+1)*(n+1)) {
        // Rank of each interval of sites. The intersection of its image
        // with the rest of the patch has dimension
        //    rank(interval) + rank(tile remainder plus incoming) - rank(tile).
        for (int i = 0; i < n; ++i) {
            Linear b;
            for (int j = i; j < n; ++j) {
                extend(b,sites[j]->columns);
                at(i,j+1).rank = int(b.rows.size());
            }
        }
        for (int i = 0; i < n; ++i) {
            Linear b = in.chart;
            for (int j = 0; j < i; ++j) extend(b,sites[j]->columns);
            for (int j = n; j > i; --j) {
                auto& node = at(i,j);
                node.port = node.rank + int(b.rows.size()) - at(0,n).rank;
                extend(b,sites[j-1]->columns);
            }
        }
        // Score each split by estimating the number of min-plus terms.
        // Cached work is done once. Extra input preimages multiply only
        // uncached work. This heuristic never discards a fault choice.
        for (int len = 2; len <= n; ++len) for (int i = 0; i <= n-len; ++i) {
            int j = i+len;
            auto& v = at(i,j);
            for (int h = i+1; h < j; ++h) {
                const auto& a = at(i,h);
                const auto& b = at(h,j);
                int bits = v.port + a.rank + b.rank - v.rank;
                double fixed = a.fixed + b.fixed;
                double variable = std::ldexp(1.,bits) + std::ldexp(a.variable,bits-a.port)
                                                    + std::ldexp(b.variable,bits-b.port);
                if (!v.cut || fixed+variable < v.fixed+v.variable) {
                    v.cut = h;
                    v.fixed = v.port <= cap ? fixed+variable : fixed;
                    v.variable = v.port <= cap ? 0 : variable;
                }
            }
        }
    }
};

struct Stats {
    int max_port = 0, max_join = 0, max_sum = 0;
    uint64_t entries = 0, cuts = 0, uncached = 0, calls = 0, terms = 0, misses = 0;
};
struct Wire {
    uint64_t low[2]{};
    Bits high[2];
    void put(int side, const Bits& x) {
        for (int j : x) {
            if (j < 64) low[side] |= uint64_t(1) << j;
            else high[side].push_back(j-64);
        }
    }
};
template<class Cost> struct Node {
    const Site* site = nullptr;
    std::unique_ptr<Node> left,right;
    Linear split;
    Vecs common;
    int ports = 0, free = 0;
    std::vector<Wire> wires;
    static constexpr Cost EMPTY = std::numeric_limits<Cost>::max();
    std::vector<Cost> table;
    uint64_t low = 0;
    std::vector<unsigned char> high;

    using Sites = std::vector<const Site*>;
    Sites tile;

    // Longest-side bisection in rotated coordinates. Both dimensions
    // shrink by a factor of at least two every two geometric cuts.
    Node(Sites sites, int limit, Stats& stats) {
        if (int(sites.size()) <= limit) {
            std::sort(sites.begin(), sites.end(), [](auto* a, auto* b) {
                return std::pair{a->coord(0),a->coord(1)} < std::pair{b->coord(0),b->coord(1)};
            });
            for (auto* v : sites) Layout::extend(split,v->columns);
            if (sites.size() == 1) site = sites.front();
            else tile = std::move(sites);
            return;
        }
        ++stats.cuts;
        int axis = -1, length = 0, midpoint = 0;
        for (int a : {0,1}) {
            auto [lo,hi] = std::minmax_element(sites.begin(),sites.end(),
                [a](auto* p, auto* q){return p->coord(a) < q->coord(a);});
            int x = (*lo)->coord(a), y = (*hi)->coord(a);
            if (y-x > length) { axis = a; length = y-x; midpoint = x+length/2; }
        }
        require(axis != -1,"coincident sites");
        auto mid = std::partition(sites.begin(),sites.end(),[&](auto* v) {return v->coord(axis) <= midpoint;});
        left = std::make_unique<Node>(Sites(sites.begin(),mid),limit,stats);
        right = std::make_unique<Node>(Sites(mid,sites.end()),limit,stats);
        join();
    }

    Node() = default;
    void refine(const Sites& order, Layout& layout, int i, int j) {
        if (j == i+1) {
            site = order[i];
            Layout::extend(split,site->columns);
            return;
        }
        int mid = layout.at(i,j).cut;
        left = std::make_unique<Node>();
        right = std::make_unique<Node>();
        left->refine(order,layout,i,mid);
        right->refine(order,layout,mid,j);
        join();
    }

    void join() {
        // Label every vector of the parent basis with one left projection.
        // Each dependent right column contributes a basis vector of A∩B.
        for (const auto& [_,v] : left->split.rows) split.insert(v.x,v.x);
        for (const auto& [_,v] : right->split.rows) {
            Bits x = v.x, part;
            split.reduce(x,part);
            if (x.empty()) {
                require(!part.empty(),"dependent right basis");
                common.push_back(std::move(part));
            } else split.insert(std::move(x),std::move(part));
        }
    }

    void connect(const Coordinates& in, int cap, Stats& stats, bool plan, bool dense) {
        if (!tile.empty()) {
            split.rows.clear();
            Layout layout(tile,in,cap);
            refine(tile,layout,0,int(tile.size()));
            tile.clear();
        }
        ports = int(in.basis.size());
        free = int(common.size());
        stats.max_port = std::max(stats.max_port,ports);
        stats.max_join = std::max(stats.max_join,free);
        stats.max_sum = std::max(stats.max_sum,ports+free);
        if (ports > 64) high.resize(ports-64);
        if (site || ports <= cap) {
            require(ports <= 27,"invalid bounded cache");
            stats.entries += size_t(1) << ports;
            if (site) table.assign(size_t(1) << ports,EMPTY);
        } else ++stats.uncached;
        if (site) {
            for (unsigned e = 0; e < site->cost.size(); ++e) {
                Bits x = site->signal(e ^ site->offset), indices;
                in.chart.reduce(x,indices);
                if (!x.empty()) continue;
                int mask = 0;
                for (int i : indices) mask |= 1 << i;
                if (table[mask] > site->cost[e]) table[mask] = Cost(site->cost[e]);
            }
            require(*std::max_element(table.begin(),table.end()) < EMPTY,"unreachable leaf port");
            complete = dense;
            split.rows.clear();
            return;
        }
        Coordinates children[2];
        wires.resize(ports+free);
        auto column = [&](int i, const Bits& a, const Bits& b) {
            auto& w = wires[i];
            w.put(0,children[0].encode(a));
            w.put(1,children[1].encode(b));
        };
        // Insert the independent common basis first on both sides.
        // Coordinates::encode preserves the original independent vectors,
        // so each of these wires flips precisely low bit j in both children.
        for (int j = 0; j < free; ++j) column(ports+j,common[j],common[j]);
        for (int j = 0; j < ports; ++j) {
            Bits a = split.project(in.basis[j]);
            column(j,a,add(in.basis[j],a));
        }
        split.rows.clear();
        common.clear();
        left->connect(children[0],cap,stats,plan,dense);
        right->connect(children[1],cap,stats,plan,dense);
        if (ports <= cap && !plan) {
            table.assign(size_t(1) << ports,EMPTY);
            if (left->complete && right->complete) contract(stats);
        }
    }

    bool complete = false;
    // Common directions occupy exactly the same low bits on each side.
    // Absorb one side's offset by relabelling the common vector.
    int pair_min(unsigned a, unsigned b) const {
        unsigned n = 1u << free;
        const Cost* u = left->table.data() + (a & -n);
        const Cost* v = right->table.data() + (b & -n);
        unsigned shift = (a^b) & (n-1);
        int best = INT_MAX;
        for (unsigned z = 0; z < n; ++z) best = std::min(best,int(u[z])+v[z^shift]);
        return best;
    }

    // Contract a complete bounded table in Gray order and release its
    // children's buffers. This is optional and uses the same recurrence.
    void contract(Stats& stats) {
        unsigned a = 0, b = 0;
        for (unsigned x = 0; x < table.size(); ++x) {
            if (x) {
                const auto& w = wires[std::countr_zero(x)];
                a ^= w.low[0];
                b ^= w.low[1];
            }
            table[x^(x>>1)] = Cost(pair_min(a,b));
        }
        stats.misses += table.size();
        stats.terms += table.size() << free;
        std::vector<Cost>().swap(left->table);
        std::vector<Cost>().swap(right->table);
        complete = true;
    }

    template<bool wide> void toggle(int i) {
        const Wire& w = wires[i];
        left->low ^= w.low[0];
        right->low ^= w.low[1];
        if constexpr (wide) {
            for (int j : w.high[0]) left->high[j] ^= 1;
            for (int j : w.high[1]) right->high[j] ^= 1;
        }
    }

    template<bool wide> int solve(Stats& stats) {
        ++stats.calls;
        if (!table.empty() && table[low] != EMPTY) return table[low];
        ++stats.misses;
        left->low = right->low = 0;
        if constexpr (wide) {
            std::fill(left->high.begin(),left->high.end(),0);
            std::fill(right->high.begin(),right->high.end(),0);
            for (int i = 0; i < int(high.size()); ++i) if (high[i]) toggle<wide>(i+64);
        }
        for (uint64_t w = low; w; w &= w-1) toggle<wide>(std::countr_zero(w));
        if (left->complete && right->complete) {
            stats.terms += uint64_t(1) << free;
            return pair_min(unsigned(left->low),unsigned(right->low));
        }
        int best = INT_MAX;
        auto pair = [&] {
            ++stats.terms;
            int a = left->template solve<wide>(stats);
            if (a < best) best = std::min(best,a+right->template solve<wide>(stats));
        };
        // Walk the common directions in Gray order. The wide path has
        // no assumption that a boundary fits into one machine word.
        if constexpr (wide) {
            std::vector<unsigned char> counter(free);
            for (;;) {
                pair();
                if (!best) break;
                int k = 0;
                while (k < free && counter[k]) counter[k++] = 0;
                if (k == free) break;
                counter[k] = 1;
                toggle<wide>(ports+k);
            }
        } else {
            pair();
            for (uint64_t i = 1; best && i < (uint64_t(1)<<free); ++i) {
                toggle<wide>(ports+std::countr_zero(i));
                pair();
            }
        }
        if (!table.empty()) table[low] = Cost(best);
        return best;
    }
};
} // namespace sep

int main(int argc,char** argv) {
    using namespace sep;
    if (argc < 4 || argc > 6) {
        std::fprintf(stderr,"usage: separator d normal|ctrl cache_bits [tile_limit] [run|plan|wide]\n");
        return 2;
    }
    int d = std::stoi(argv[1]), cap = std::stoi(argv[3]);
    int limit = argc > 4 ? std::stoi(argv[4]) : 128;
    std::string test = argv[2], mode = argc > 5 ? argv[5] : "run";
    require(test == "normal" || test == "ctrl","unknown test");
    require(limit >= 1 && limit <= 128,"tile_limit must be 1..128");
    require(mode == "run" || mode == "plan" || mode == "wide","unknown mode");
    require(cap >= 0 && cap <= 27,"cache_bits must be 0..27");
    auto start = std::chrono::steady_clock::now();
    auto sites = make_sites(dd::Geometry(d),test == "ctrl");
    std::vector<const Site*> ptrs;
    for (const auto& v : sites) ptrs.push_back(&v);
    Stats s;
    auto run = [&]<class Cost>(Cost) {
        Node<Cost> tree(std::move(ptrs),limit,s);
        tree.connect({},cap,s,mode == "plan",mode == "run");
        if (mode == "plan") return -1;
        return mode == "wide" || s.max_port > 64 || s.max_join >= 64
            ? tree.template solve<true>(s) : tree.template solve<false>(s);
    };
    // Reserve the maximum value of each storage type as the missing
    // marker. Every finite table entry is bounded by this sum.
    int bound = 0;
    for (const auto& v : sites) bound += *std::max_element(v.cost.begin(),v.cost.end());
    int value = bound < 255 ? run(std::uint8_t{})
                           : bound < 65535 ? run(std::uint16_t{}) : run(int{});
    if (mode != "plan") require(value == d - (test == "ctrl"),"distance mismatch");
    double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    rusage u{}; getrusage(RUSAGE_SELF,&u);
    long kib = u.ru_maxrss;
#ifdef __APPLE__
    kib /= 1024;
#endif
    std::printf("{\"d\":%d,\"control\":%d,\"cache_bits\":%d,\"tile_limit\":%d,\"geometric_cuts\":%zu,\"sites\":%zu,"
                "\"max_port\":%d,\"max_join\":%d,\"max_sum\":%d,\"entries\":%zu,\"uncached\":%zu,"
                "\"calls\":%zu,\"terms\":%zu,\"misses\":%zu,\"value\":%d,\"seconds\":%.7f,\"rss_KiB\":%ld}\n",
                d,int(test == "ctrl"),cap,limit,size_t(s.cuts),sites.size(),s.max_port,s.max_join,s.max_sum,
                size_t(s.entries),size_t(s.uncached),size_t(s.calls),size_t(s.terms),size_t(s.misses),value,elapsed,kib);
}
