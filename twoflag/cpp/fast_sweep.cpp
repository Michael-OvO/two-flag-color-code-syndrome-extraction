// Exact all-schedule verdicts. Keep the hash-pinned per-table verifier
// unchanged for witness generation, certification and reproduction.
#define main twoflag_reference_main
#include "twoflag.cpp"
#undef main

#include "chain_bound.hpp"
#include "row_frontier.hpp"
#include "extra_weight_bounds.hpp"
#include <charconv>
#include <exception>
#include <memory>

namespace fast {

// On small distances the single-item update costs less than initializing
// a second set of caches. Both paths consume exactly the same packed plan.
static dd::BoundedResult joint(int d, const dd::Geometry& g, const dd::Plan& plan, bool& rows) {
    rows = false;
    if (d < 31) return dd::bounded(plan,g);
    return dd::row_bounded(plan,g,1024,&rows);
}

// The family generator numbers the qubits by decreasing x+y, then x.
// Keep the geometric vertex order within each octagon.
static void dump_geometry(const dd::Geometry& g) {
    std::vector<int> order(g.xy.size()), id(g.xy.size());
    std::iota(order.begin(),order.end(),0);
    auto coord = [&](int q) {
        auto [x,y] = g.xy[q];
        return std::pair{x+y,x};
    };
    std::sort(order.begin(), order.end(), [&](int a, int b) { return coord(a) > coord(b); });
    for (int i = 0; i < int(order.size()); ++i) id[order[i]] = i;
    std::cout << g.xy.size() << ' ' << g.faces.size() << '\n';
    for (const auto& f : g.faces) {
        auto row = f.q;
        for (int& q : row) q = id[q];
        if (f.type < 0) std::sort(row.begin(),row.end());
        for (int q : row) std::cout << q << ' ';
        std::cout << '\n';
    }
}

// For a time pattern E, the bare toll counts changes on the data path
// starting at 0. At a gap with equal endpoints, giving a flag a different
// value costs two extra changes and can never save more than two mismatches.
// At unequal endpoints, either endpoint value is free for a single flag.
// The trailing gap prefers the last data bit, with a unit change cost.
struct Runs {
    Table bare, fixed[9][2], rise[8], fall[8], conflict[9][9];
    Runs() {
        for (unsigned e = 0; e < N_PATTERNS; ++e) {
            bare[e] = u8(std::popcount((e ^ (e << 1)) & 255u));
            for (int g = 0; g <= 8; ++g) {
                int l = ((e << 1) >> g) & 1, r = g == 8 ? l : (e >> g) & 1;

                if (g != 8) {
                    rise[g][e] = u8(l < r);
                    fall[g][e] = u8(l > r);
                }
                fixed[g][0][e] = u8(!(l | r));
                fixed[g][1][e] = u8(l & r);
            }
        }
        for (int a = 0; a < 8; ++a)
            for (int b = a+1; b <= 8; ++b)
                for (int e = 0; e < N_PATTERNS; ++e)
                    conflict[a][b][e] = (fixed[a][0][e] & fixed[b][1][e])
                                      | (fixed[a][1][e] & fixed[b][0][e]);
    }

    Table tolls(const std::string& s, int cap) const {
        int gap[4], end = 0;
        for (int i = 0, j = 0; i < 12; ++i)
            if (s[i] != 'D') {
                if (s[i] == '1') end = j;
                gap[j] = i-j;
                ++j;
            }
        // For 1122, 1212, 1221 the partner index of j is j XOR end.
        const int other = end == 1 ? 2 : 1;
        const Table& cost1 = conflict[gap[0]][gap[end]];
        const Table& cost2 = conflict[gap[other]][gap[end == 3 ? 2 : 3]];
        Table toll;
        for (int e = 0; e < N_PATTERNS; ++e)
            toll[e] = bare[e] + cost1[e] + cost2[e];
        // When two flag events share an interior gap L->R, the free pair
        // must be monotone. An extra mismatch is needed exactly when their
        // other ends force R,L. Two shared gaps need no such correction:
        // choose equal bits on each. At g=8 one trailing change can pay
        // for both flips instead of two.
        if (gap[2] == gap[3] && gap[2] == 8) {
            for (int e = 0; e < N_PATTERNS; ++e)
                toll[e] -= cost1[e] & cost2[e];
        }
        if (!(gap[0] == gap[1] && gap[2] == gap[3])) {
            for (int j = 0; j < 3; ++j) if (gap[j] == gap[j+1] && gap[j] < 8) {
                const int g = gap[j], a = gap[j ^ end], b = gap[(j+1) ^ end];
                for (int e = 0; e < N_PATTERNS; ++e)
                    toll[e] += (rise[g][e] & fixed[a][1][e] & fixed[b][0][e])
                             | (fall[g][e] & fixed[a][0][e] & fixed[b][1][e]);
            }
        }
        const u8 limit = u8(std::min(cap,14));  // 12 locations plus two flag flips
        for (auto& v : toll) v = std::min(v,limit);
        return toll;
    }
};

// The cost-weight histogram of subsets incident to a bit is equivariant.
// Label the bits by a signature of that histogram. Isomorphisms preserve
// signature order, so only permutations inside tied groups need testing.
struct Labelling {
    Perm pi = IDENTITY;
    std::array<u8, N_DATA> end{};
    u64 key = 0;
    bool unique = true;

    explicit Labelling(const Table& t) {
        // Fold away one bit at a time. Wraparound and collisions can only
        // add work. Actual matches are always checked over the full table.
        std::array<u16, N_DATA> signature{};
        constexpr auto weights = [] {
            std::array<u16,N_PATTERNS> w{};
            for (unsigned e = 0; e < N_PATTERNS; ++e) w[e] = u16(std::popcount(e));
            return w;
        }();
        u16 value[N_PATTERNS];
        for (unsigned e = 0; e < N_PATTERNS; ++e)
            value[e] = u16(weights[e] << t[e]);
        for (int i = 7; i >= 0; --i) {
            int n = 1 << i;
            u16 sum = 0;
            for (int j = 0; j < n; ++j) {
                sum += value[n+j];
                value[j] += value[n+j];
            }
            signature[i] = sum;
        }
        std::sort(pi.begin(), pi.end(), [&](u8 a, u8 b) {
            if (signature[a] != signature[b]) return signature[a] < signature[b];
            return a < b;
        });
        for (int i = 0; i < N_DATA; i = end[i]) {
            end[i] = i + 1;
            while (end[i] < N_DATA && signature[pi[i]] == signature[pi[end[i]]]) {
                unique = false;
                ++end[i];
            }
            key = (key ^ signature[pi[i]]) * 0x9e3779b97f4a7c15ULL + end[i];
        }
    }

    static bool matches(const Table& t, const Table& u, const Perm& map) {
        u8 image[N_PATTERNS];
        image[0] = 0;
        if (t[0] != u[0]) return false;
        for (int i = 0; i < N_DATA; ++i) {
            const int bit = 1 << map[i], step = 1 << i;
            for (int e = 0; e < step; ++e) {
                image[step+e] = u8(image[e] | bit);
                if (t[image[step+e]] != u[step+e]) return false;
            }
        }
        return true;
    }
    // Enumerate isomorphisms from u to t. For distinct tables stop at
    // the first match. For u=t count or collect the full stabilizer.
    int count(const Table& t, const Table& u, const Labelling& other,
              std::vector<Perm>* sym = nullptr) const {
        const bool self = &t == &u;
        if (self && unique && !sym) return 1;
        if (key != other.key) return 0;
        // Adjacent swaps generate all permutations of a tied group.
        // When collecting the symmetry group, a successful generator
        // test saves an equality check for every product (720 at d=5).
        bool all = self && sym;
        for (int i = 0; all && i < N_DATA; i = end[i])
            for (int j = i+1; j < end[i]; ++j) {
                Perm swap = IDENTITY;
                std::swap(swap[pi[j-1]],swap[pi[j]]);
                if (!matches(t,t,swap)) { all = false; break; }
            }
        Perm order = pi;
        Perm undo = inverse(other.pi);
        int n = 0;
        for (;;) {
            Perm map = compose(order,undo);
            if (all || (self && map == IDENTITY) || matches(t,u,map)) {
                if (!self) return 1;
                ++n;
                if (sym) sym->push_back(map);
            }
            int i = 0;
            while (i < N_DATA && !std::next_permutation(order.begin()+i,order.begin()+end[i])) i = end[i];
            if (i == N_DATA) return n;
        }
    }
};

// A relabelling and its left composition with any symmetry of the
// requirement table give identical conditions. Generate only the first
// member of each such class, and restore the other ranks only for output.
struct Requirements {
    using Mask = std::vector<u64>;
    std::vector<Perm> representatives, sym;
    int multiplicity;
    struct Condition {
        int pattern, floor, ceiling;
        Mask reject;
    };
    std::vector<Condition> conditions;

    Requirements(const Table& required) {
        const Labelling labels(required);
        multiplicity = labels.count(required,required,labels,&sym);
        // After prefix U, choose only the least element of each orbit
        // under the subgroup fixing U pointwise. This is the lexicographic
        // minimum condition at the first slot where s*pi differs from pi.
        unsigned allowed[256];
        for (int m = 0; m < 256; ++m) allowed[m] = 255 ^ m;
        for (const Perm& s : sym) {
            int fixed = 0, exclude = 0;
            for (int i = 0; i < 8; ++i) {
                if (s[i] == i) fixed |= 1 << i;
                if (s[i] < i) exclude |= 1 << i;
            }
            if (!exclude) continue;
            for (int m = fixed;; m = (m-1) & fixed) {
                allowed[m] &= ~exclude;
                if (!m) break;
            }
        }
        representatives.reserve(N_PERMS / multiplicity);
        Perm pi;
        auto visit = [&](auto&& self, int i, unsigned used) -> void {
            if (i == N_DATA) {
                representatives.push_back(pi);
                return;
            }
            for (unsigned m = allowed[used]; m; m &= m - 1) {
                pi[i] = u8(std::countr_zero(m));
                self(self, i+1, used | (m & -m));
            }
        };
        visit(visit, 0, 0);
        if (representatives.size() * multiplicity != N_PERMS)
            die(EXIT_INTERNAL_ERROR, "requirement classes do not cover S8\n");

        // For weight w modulo complement, derive the possible thresholds.
        // There are at most two per w on the supported patches. The
        // boundary between adjacent data events already pays one unit for
        // every change, even if flags occur between those data events.
        int lo[5] = {5,5,5,5,5}, hi[5] = {};
        for (unsigned a = 0; a < 128; ++a) {
            const int k = std::popcount(a), w = std::min(k, 8-k);
            const int t = required[a];
            if (t > w || t != required[255 ^ a])
                die(EXIT_INTERNAL_ERROR, "invalid requirement table\n");
            lo[w] = std::min(lo[w], t);
            hi[w] = std::max(hi[w], t);
        }
        size_t words = (representatives.size() + 63) / 64;
        for (unsigned a = 1; a < 128; ++a) {
            const int k = std::popcount(a), w = std::min(k, 8-k);
            if (required[a] != lo[w] && required[a] != hi[w])
                die(EXIT_INTERNAL_ERROR, "unexpected intermediate threshold\n");
            if (std::popcount(a ^ (a >> 1)) >= hi[w]) continue;
            conditions.push_back({int(a), lo[w], hi[w], Mask(words)});
        }

        std::vector<std::array<u8,9>> prefix(representatives.size());
        for (size_t i = 0; i < representatives.size(); ++i) {
            unsigned image = 0;
            for (int j = 0; j < 8; ++j) prefix[i][j] = u8(image |= 1 << representatives[i][j]);
        }
        for (auto& c : conditions) {
            // Each surviving pattern is the XOR of at most three prefixes.
            // Slot 8 represents the empty prefix.
            std::array<int,3> ends{8,8,8};
            unsigned changes = c.pattern ^ (c.pattern >> 1);
            for (int i = 0; changes; changes &= changes-1)
                ends[i++] = std::countr_zero(changes);
            for (size_t word = 0; word < words; ++word) {
                size_t n = std::min<size_t>(64, representatives.size()-64*word);
                u64 bits = 0;
                for (size_t i = 0; i < n; ++i) {
                    const auto& p = prefix[64*word+i];
                    int e = p[ends[0]] ^ p[ends[1]] ^ p[ends[2]];
                    bits |= u64(required[e] == c.ceiling) << i;
                }
                c.reject[word] = bits;
            }
        }
    }

    Mask valid(const Table& toll) const {
        for (const auto& c : conditions)
            if (std::min(toll[c.pattern], toll[255 ^ c.pattern]) < c.floor) return {};
        Mask good((representatives.size() + 63) / 64, ~u64(0));
        if (size_t extra = representatives.size() % 64) good.back() = (u64(1) << extra) - 1;
        for (const auto& c : conditions) {
            if (std::min(toll[c.pattern], toll[255 ^ c.pattern]) >= c.ceiling) continue;
            for (size_t i = 0; i < good.size(); ++i) good[i] &= ~c.reject[i];
        }
        return good;
    }

    // Relabel just the classes that survive. Each rank and its eight
    // printable digits are computed once per run, on the first occurrence.
    std::vector<u16> expand(const Mask& good, std::vector<std::vector<u16>>& ranks, Perm* digits) const {
        std::array<u64, N_PERMS/64> set{};
        int n = 0;
        for (size_t i = 0; i < good.size(); ++i)
            for (u64 w = good[i]; w; w &= w - 1) {
                size_t g = 64*i + std::countr_zero(w);
                auto& group = ranks[g];
                if (group.empty()) {
                    group.reserve(multiplicity);
                    for (const Perm& s : sym) {
                        auto p = compose(s, representatives[g]);
                        int r = lehmer_rank(p);
                        group.push_back(u16(r));
                        for (auto& c : p) c += '0';
                        digits[r] = p;
                    }
                }
                for (u16 r : group) set[r/64] |= u64(1) << (r%64);
                n += multiplicity;
            }
        std::vector<u16> sorted;
        sorted.reserve(n);
        for (int i = 0; i < int(set.size()); ++i)
            for (u64 w = set[i]; w; w &= w - 1) sorted.push_back(u16(64*i + std::countr_zero(w)));
        return sorted;
    }
};

// Enumerate admissible placements directly in lexicographic order. A
// placement is uniquely encoded by four base-9 gaps and the position of
// the second 1 in the flag string 1122, 1212 or 1221.
static void make_space(SweepResult& space, const std::string& which) {
    std::array<int, 3*9*9*9*9> pair_of;
    pair_of.fill(NOT_LEGACY);
    auto pairs = legacy_pairs();
    for (int i = 0; i < int(pairs.size()); ++i) {
        auto [a,b,c,d,twist] = pairs[i];
        // A twist exchanges the middle two events at b == c.
        int end = b <= c && twist < 0 ? 1 : (b <= d ? 2 : 3);
        int code = ((a*9+std::min(b,c))*9+std::min(std::max(b,c),d))*9+std::max(b,d);
        pair_of[3*code + end-1] = i;
    }
    std::string p(12, 'D');
    space.placements.reserve(1024);
    space.legacy_pair.reserve(1024);
    auto add = [&](auto&& self, int i, int data, int first, int second, int code, int end) -> void {
        if (i == 12) {
            space.placements.push_back(p);
            space.legacy_pair.push_back(pair_of[3*code + end-1]);
            return;
        }
        if (first == -1 || data > first) {
            p[i] = '1';
            self(self,i+1,data,first == -1 ? data : 9,second,9*code+data,i-data);
        }
        if (first != -1 && (second == -1 || data > second)) {
            p[i] = '2';
            self(self,i+1,data,first,second == -1 ? data : 9,9*code+data,end);
        }
        if (data < 8) {
            p[i] = 'D';
            self(self,i+1,data+1,first,second,code,end);
        }
    };
    add(add,0,0,-1,-1,0,0);
    space.selected = select_placements(which,space.legacy_pair);
}

// Hashes select candidate matches only. Store the index of the first
// equal table in a flat array with at least twice as many slots as inputs.
struct Index {
    std::vector<int> slot;
    explicit Index(size_t n) : slot(std::bit_ceil(2*n), -1) {}

    template<typename Equal>
    int insert(int i, u64 hash, Equal equal) {
        size_t mask = slot.size()-1;
        for (size_t p = (hash ^ (hash >> 32)) & mask;; p = (p+1) & mask) {
            if (slot[p] < 0) return slot[p] = i;
            if (equal(slot[p])) return slot[p];
        }
    }
};

static u64 table_hash(const Table& t) {
    u64 h = 0;
    for (size_t i = 0; i < t.size(); i += 32) {
        u64 x;
        std::memcpy(&x,t.data()+i,sizeof x);
        h = (h ^ x) * 0x9e3779b97f4a7c15ULL;
    }
    return h;
}

template<typename F> static void for_tables(int n, int threads, F f) {
    if (threads == 1) {
        for (int i = 0; i < n; ++i) f(i,0);
    } else parallel_for(n, threads, f);
}


struct Tables {
    std::vector<Table> distinct;
    std::vector<int> index, orbit, stabilizer;
    int n_orbits = 0;

    Tables(const SweepResult& sweep, int d, int threads) {
        const Runs runs;
        distinct.resize(sweep.selected.size());
        for_tables(int(distinct.size()), threads, [&](int i, int) {
            distinct[i] = runs.tolls(sweep.placements[sweep.selected[i]],d);
        });
        Index values(distinct.size());
        index.reserve(distinct.size());
        int n = 0;
        for (int i = 0; i < int(distinct.size()); ++i) {
            int j = values.insert(n,table_hash(distinct[i]),[&](int k) { return distinct[k] == distinct[i]; });
            if (j == n) {
                if (i != n) distinct[n] = distinct[i];
                ++n;
            }
            index.push_back(j);
        }
        distinct.resize(n);
        std::vector<Labelling> labels;
        labels.reserve(n);
        for (const Table& t : distinct) labels.emplace_back(t);
        stabilizer.resize(n);
        orbit.resize(n);
        Index classes(n);
        for (int i = 0; i < n; ++i) {
            const auto& label = labels[i];
            int j = classes.insert(i,label.key,[&](int k) {
                return label.count(distinct[i],distinct[k],labels[k]) != 0;
            });
            if (j == i) {
                orbit[i] = n_orbits++;
                stabilizer[i] = label.count(distinct[i],distinct[i],label);
            } else {
                orbit[i] = orbit[j];
                stabilizer[i] = stabilizer[j];
            }
        }
    }
};

static void write_output(const std::string& path, const std::string& data) {
    std::ofstream file(path, std::ios::binary);
    file.write(data.data(), std::streamsize(data.size()));
    file.close();
    if (!file) die(EXIT_BAD_INPUT, "cannot write %s\n", path.c_str());
}

// Legacy configuration indices have at most eight digits. Emit the two
// groups of four directly on the common seven- and eight-digit paths.
static char* append_index(char* out, unsigned index) {
    static constexpr auto four = [] {
        std::array<std::array<char, 4>, 10000> table{};
        for (int i = 0; i < 10000; ++i)
            for (int x = i, j = 3; j >= 0; --j, x /= 10) table[i][j] = char('0' + x%10);
        return table;
    }();
    if (index < 1000000) return std::to_chars(out, out + 8, index).ptr;
    unsigned high = index / 10000;
    if (high < 1000) {
        std::memcpy(out, four[high].data()+1, 3);
        out += 3;
    } else {
        std::memcpy(out, four[high].data(), 4);
        out += 4;
    }
    std::memcpy(out, four[index%10000].data(), 4);
    return out + 4;
}

static void write_schedules(const std::string& path, bool text, const SweepResult& space,
                            const Tables& tables, const Requirements& masks,
                            const std::vector<Requirements::Mask>& good, const std::vector<int>& count) {
    std::ofstream file(path, std::ios::binary);
    if (!file) die(EXIT_BAD_INPUT, "cannot write %s\n", path.c_str());
    if (!text) file << "placement_id,legacy_config_index,pi\n";

    // Different toll tables can have exactly the same surviving classes.
    // Expand each such mask once, retaining the original sorted rank order.
    std::unique_ptr<Perm[]> digits(new Perm[N_PERMS]);
    std::vector<std::vector<u16>> ranks(masks.representatives.size());
    std::map<Requirements::Mask, std::vector<u16>> sorted;

    // Each line has at most 22 bytes (3 + 8 + 8 digits, two commas and LF,
    // or 12 placement bytes, a space, 8 digits and LF). Keep enough space
    // for any single placement so no per-row capacity check is necessary.
    constexpr size_t max_line = 22, capacity = max_line * N_PERMS;
    std::unique_ptr<char[]> storage(new char[capacity]);
    char* cur = storage.get();
    auto flush = [&] {
        file.write(storage.get(), cur - storage.get());
        cur = storage.get();
    };
    for (size_t i = 0; i < space.selected.size(); ++i) {
        const int id = space.selected[i], pair = space.legacy_pair[id], j = tables.index[i];
        if (!count[j]) continue;
        auto& order = sorted[good[j]];
        if (order.empty()) order = masks.expand(good[j], ranks, digits.get());
        if (cur - storage.get() + max_line * order.size() > capacity) flush();
        char prefix[4]{};
        auto end = std::to_chars(prefix, prefix+3, id).ptr;
        *end++ = ',';
        for (u16 r : order) {
            if (text) {
                std::memcpy(cur, space.placements[id].data(), 12);
                cur[12] = ' ';
                cur += 13;
            } else {
                std::memcpy(cur, prefix, 4);
                cur += end - prefix;
                if (pair != NOT_LEGACY) cur = append_index(cur, unsigned(pair*N_PERMS + r));
                *cur++ = ',';
            }
            std::memcpy(cur, digits[r].data(), N_DATA);
            cur[N_DATA] = '\n';
            cur += N_DATA + 1;
        }
    }
    flush();
    file.close();
    if (!file) die(EXIT_BAD_INPUT, "cannot write %s\n", path.c_str());
}

// Listed schedules ask for a different quantity. For the exact minimum,
// charge the actual permuted table on EVERY block. A single-block witness
// alone can overestimate the minimum on a failing schedule.
static int weights(const Options& opt, bool chains) {
    if (!opt.counts.empty() || opt.placements != "all" || opt.dump_code)
        die(EXIT_BAD_INPUT,"--schedules takes --out, --threads and --verdict-only\n");
    if (chains && !opt.verdict_only)
        die(EXIT_BAD_INPUT,"--chain requires --verdict-only for listed schedules\n");
    Stopwatch watch;
    SweepResult space;
    make_space(space,"all");
    const auto schedules = read_schedules(opt.schedules,space.placements.size());
    const Runs runs;
    std::vector<Table> base(space.placements.size()), tables(schedules.size());
    std::vector<bool> seen(space.placements.size());
    for (size_t i = 0; i < schedules.size(); ++i) {
        const int id = schedules[i].placement_id;
        if (!seen[id]) {
            base[id] = runs.tolls(space.placements[id],opt.d);
            seen[id] = true;
        }
        permute_table(base[id],schedules[i].pi,tables[i]);
    }
    const auto classes = group_equal_tables(tables);
    std::unique_ptr<dd::Geometry> patch;
    Table needed{};
    // For small patches direct evaluation is cheaper than a separate proof.
    const bool try_bounds = !opt.verdict_only && opt.d >= 31;
    if (chains) {
        needed = chain::verify(opt.d).required;
    } else {
        patch = std::make_unique<dd::Geometry>(opt.d);
        if (opt.verdict_only || try_bounds) {
            const dd::Plan plan(*patch);
            bool rows;
            dd::require(joint(opt.d,*patch,plan,rows).distance == opt.d,"joint threshold failed");
            needed = plan.required;
        }
    }
    std::unique_ptr<const optional_bounds::Context> proof;
    std::vector<int> deficits(classes.size());
    if (opt.verdict_only || try_bounds) {
        for (int i = 0; i < classes.size(); ++i) {
            const auto& t = tables[classes.representative[i]];
            for (int e = 0; e < N_PATTERNS; ++e)
                deficits[i] = std::max(deficits[i],int(needed[e])-t[e]);
        }
        if (try_bounds && std::any_of(deficits.begin(),deficits.end(),[](int gap){ return gap > 0; }))
            proof = std::make_unique<optional_bounds::Context>(*patch);
    }
    const double model = watch.lap();
    const int workers = std::max(1,std::min(classes.size(),opt.threads));
    std::vector<dd::BoundedResult> answers(classes.size());
    std::vector<std::exception_ptr> errors(workers);
    std::vector<u8> by_bound(classes.size());
    for_tables(classes.size(), workers, [&](int i, int thread) {
        if (errors[thread]) return;
        try {
            const auto& t = tables[classes.representative[i]];
            if (opt.verdict_only || (try_bounds && !deficits[i])) {
                answers[i].distance = opt.d-deficits[i];
                by_bound[i] = 4;  // shared threshold alone
                return;
            }
            if (proof) {
                // A valid restricted upper bound must meet a certified lower
                // bound. Otherwise use every block of the unrestricted patch.
                const auto r = proof->try_exact(t,opt.d,opt.d <= 51 ? 50000 : 2000000);
                if (r) {
                    answers[i] = r.result;
                    by_bound[i] = u8(r.method);
                    return;
                }
            }
            answers[i] = dd::schedule_minimum(*patch,t);
        } catch (...) {
            errors[thread] = std::current_exception();
        }
    });
    for (const auto& error : errors) if (error) std::rethrow_exception(error);
    const double check = watch.lap();
    std::array<size_t,5> methods{};
    for (u8 m : by_bound) ++methods[m];
    size_t valid = 0, peak = 0, fallbacks = 0;
    for (const auto& a : answers) {
        peak = std::max(peak,a.peak_nodes);
        fallbacks += a.fallback;
    }
    std::ostringstream csv;
    csv << "placement_id,pi,min_weight,preserves\n";
    for (size_t i = 0; i < schedules.size(); ++i) {
        const auto& entry = schedules[i];
        const int w = answers[classes.class_of[i]].distance;
        dd::require(w > 0 && w <= opt.d,"invalid weight");
        valid += w == opt.d;
        csv << entry.placement_id << ',' << perm_digits(entry.pi) << ',' << w << ',' << (w == opt.d) << '\n';
    }
    if (opt.out.empty()) std::cout << csv.str();
    else write_output(opt.out,csv.str());
    std::fprintf(stderr,"{\"engine\":\"%s\",\"distance\":%d,\"n_schedules\":%zu,\"distinct_tables\":%d,"
                 "\"n_valid\":%zu,\"exact_minimum\":%s,\"threads\":%d,\"peak_nodes\":%zu,"
                 "\"fallbacks\":%zu,\"bounded_tables\":%zu,"
                 "\"by_chain_bound\":%zu,\"by_label_bound\":%zu,\"by_slack\":%zu,\"by_threshold\":%zu,"
                 "\"time_model_s\":%.9f,\"time_check_s\":%.9f,"
                 "\"check_time_per_distinct_table_ms\":%.6f}\n",
                 chains ? "chain" : "frontier",opt.d,schedules.size(),classes.size(),valid,
                 opt.verdict_only ? "false" : "true",workers,peak,fallbacks,
                 by_bound.size()-methods[0],methods[1],methods[2],methods[3],methods[4],model,check,
                 classes.size() ? 1e3 * check * workers / classes.size() : 0.0);
    return 0;
}

[[maybe_unused]] static int sweep(const Options& opt, bool text, bool chains) {
    if (opt.placements != "all" && opt.placements != "legacy714")
        die(EXIT_BAD_INPUT, "--placements all|legacy714\n");
    Stopwatch watch;
    if (opt.dump_code) {
        dump_geometry(dd::Geometry(opt.d));
        return 0;
    }
    // The flag-neutral weight-4 gadget is dominated by data errors
    // (Lemma w4). Check the premise before dropping those moves.
    const auto square = make_gadget(WEIGHT4_EVENTS, 4).kappa;
    for (unsigned e = 0; e < N_WEIGHT4_PATTERNS; ++e) {
        int w = std::popcount(e);
        if (square[e] < std::min(w, 4-w))
            die(EXIT_INTERNAL_ERROR, "unexpected square toll\n");
    }
    if (!opt.schedules.empty()) {
        if (text) die(EXIT_BAD_INPUT,"--schedules outputs CSV only\n");
        return weights(opt,chains);
    }
    // By T9 a valid schedule must dominate each individual threshold.
    // Check sufficiency either by solving the joint minimum or by proving
    // that a defect-free chain of any length cannot reach the boundary.
    dd::BoundedResult test{};
    chain::Certificate cert{};
    bool rows = false;
    int width = 0;
    if (chains) {
        cert = chain::verify(opt.d);
        test.distance = 1 + 2*((opt.d-3)/2+1);
    } else {
        const dd::Geometry patch(opt.d);
        const dd::Plan plan(patch);
        width = plan.width;
        cert.required = plan.required;
        test = joint(opt.d,patch,plan,rows);
        if (test.distance != opt.d)
            die(EXIT_INTERNAL_ERROR, "octagon criterion insufficient at d=%d (lower bound %d)\n", opt.d, test.distance);
    }
    double model = watch.lap();

    SweepResult space;
    make_space(space, opt.placements);
    const Tables tables(space, opt.d, opt.threads);
    double build = watch.lap();
    const Requirements masks(cert.required);
    double group = watch.lap();

    std::vector<Requirements::Mask> good;
    std::vector<int> count;
    long distinct = 0, valid_distinct = 0;
    std::vector<int> seen(tables.n_orbits, -1);
    for (int j = 0; j < int(tables.distinct.size()); ++j) {
        good.push_back(masks.valid(tables.distinct[j]));
        int n = 0;
        for (u64 bits : good.back()) n += std::popcount(bits);
        n *= masks.multiplicity;
        count.push_back(n);
        // Each orbit's orders map onto its tables with equal multiplicity.
        int& previous = seen[tables.orbit[j]];
        const int stabilizer = tables.stabilizer[j];
        if (N_PERMS % stabilizer || n % stabilizer || (previous >= 0 && previous != n))
            die(EXIT_INTERNAL_ERROR, "inconsistent orbit counts\n");
        if (previous >= 0) continue;
        previous = n;
        distinct += N_PERMS / stabilizer;
        valid_distinct += n / stabilizer;
    }
    long total = 0, legacy = 0;
    std::string counts;
    if (!opt.counts.empty()) {
        counts.reserve(32*space.selected.size()+64);
        counts = "placement_id,placement,legacy_pair,orbit,valid_count\n";
    }
    for (size_t i = 0; i < space.selected.size(); ++i) {
        const int id = space.selected[i], pair = space.legacy_pair[id], j = tables.index[i];
        total += count[j];
        if (pair != NOT_LEGACY) legacy += count[j];
        if (!opt.counts.empty()) {
            char row[32];  // 3+12+3+3+5 field bytes, four commas and LF
            auto cur = std::to_chars(row, row+3, id).ptr;
            *cur++ = ',';
            std::memcpy(cur, space.placements[id].data(), 12);
            cur += 12;
            for (int value : {pair, tables.orbit[j], count[j]}) {
                *cur++ = ',';
                cur = std::to_chars(cur, row+sizeof row, value).ptr;
            }
            *cur++ = '\n';
            counts.append(row, cur);
        }
    }
    double check = watch.lap();
    if (!opt.counts.empty()) write_output(opt.counts, counts);
    if (!opt.out.empty()) write_schedules(opt.out, text, space, tables, masks, good, count);
    double expand = watch.lap();
    printf("{\"engine\":\"%s\",\"distance\":%d,\"placements\":\"%s\",\"n_placements\":%zu,"
           "\"n_schedules\":%zu,\"n_valid\":%ld,\"n_valid_legacy714\":%ld,"
           "\"distinct_base_tables\":%zu,\"orbits\":%d,\"distinct_capped_tables\":%ld,"
           "\"distinct_valid_tables\":%ld,\"requirement_classes\":%zu,\"lower_bound\":%d,"
           "\"bound_method\":\"%s\",\"frontier_bits\":%d,\"peak_nodes\":%zu,"
           "\"chain_cases\":%d,\"chain_states\":%d,\"peak_subproblems\":%zu,\"index_limit\":%zu,\"dp_ops\":%zu,\"threads\":%d,\"time_model_s\":%.9f,"
           "\"time_tables_s\":%.9f,\"time_group_s\":%.9f,\"time_check_s\":%.9f,"
           "\"time_expand_s\":%.9f,\"time_total_s\":%.9f}\n",
           chains ? "chain" : "frontier", opt.d, opt.placements.c_str(), space.selected.size(), space.selected.size() * N_PERMS,
           total, legacy, tables.distinct.size(), tables.n_orbits, distinct, valid_distinct,
           masks.representatives.size(), test.distance, chains ? "chain" : rows ? "rows" : test.fallback ? "local" : "diagram",
           width, test.peak_nodes, cert.cases, cert.states, test.peak_calls, test.limit, test.calls,
           opt.threads, model, build, group, check, expand, watch.total());
    return 0;
}

}  // namespace fast

#ifndef TWOFLAG_SWEEP_LIBRARY
int main(int argc, char** argv) {
    // --text writes the certcheck / kdp11 format, without a CSV header.
    bool text = false, chains = false, explicit_threads = false;
    int count = 1;
    for (int i = 1; i < argc; ++i) {
        std::string arg(argv[i]);
        if (arg == "--text") text = true;
        else if (arg == "--chain") chains = true;
        else {
            explicit_threads |= arg == "--threads";
            argv[count++] = argv[i];
            if ((arg == "--out" || arg == "--counts" || arg == "--threads" ||
                 arg == "--placements" || arg == "--distance") && i+1 < argc)
                argv[count++] = argv[++i];
        }
    }
    Options opt;
    try {
        opt = parse_options(count,argv);
    } catch (const std::exception&) {
        die(EXIT_BAD_INPUT, "invalid numeric argument\n");
    }
    if (!explicit_threads) opt.threads = 1;
    if (opt.d < 5 || !(opt.d & 1) || ((!chains || opt.dump_code) && opt.d > 32767))
        die(EXIT_BAD_INPUT, "expected odd d >= 5 (maximum 32767 for explicit patches)\n");
    if (opt.list_placements || opt.witness_stream || opt.witness_mode != SearchMode::First ||
        (opt.verdict_only && opt.schedules.empty()) || (opt.dump_code && !opt.schedules.empty()))
        die(EXIT_BAD_INPUT, "incompatible fast_sweep options\n");
    try {
        return fast::sweep(opt, text, chains);
    } catch (const std::exception& e) {
        die(EXIT_INTERNAL_ERROR, "frontier sweep failed: %s\n", e.what());
    }
}
#endif
