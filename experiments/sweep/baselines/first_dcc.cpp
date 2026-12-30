// Exact all-schedule verdicts by a finite, runtime-checked single-octagon criterion.
// Reuse the placement, legacy index and permutation conventions without changing a
// byte of the certificate's hash-pinned generator. Its main is never called here.
#define main twoflag_reference_main
#include "twoflag.cpp"
#undef main

#include <bit>
#include <charconv>

namespace fast {

using Rows = std::vector<std::vector<int>>;

struct Patch {
    int d, n;
    Rows rows;
    std::vector<int> order;  // along the hypotenuse, as in beyond_d9/r5/frontier2.py
    std::vector<u64> data;   // XOR contribution of each qubit (bit 0 is parity)
    struct Block {
        int row, after;
        u64 touch;
        std::array<u64, N_PATTERNS> key;
    };
    std::vector<Block> blocks;

    explicit Patch(int distance) : d(distance), n((d*d + 2*d - 1)/2), rows(make_code(std::min(d, 9)).checks) {
        if (d == 11) {
            // Same extension of the first 12 checks as in twoflag/codes.py.
            rows.resize(12);
            rows.insert(rows.end(), {
                {18,19,25,26,33,34,42,43}, {20,21,27,28,35,36,44,45}, {22,23,29,30,37,38,46,47},
                {24,25,32,33}, {28,29,36,37}, {26,27,34,35}, {30,31,38,39},
                {32,33,41,42,51,52,62,63}, {36,37,45,46,55,56,66,67},
                {34,35,43,44,53,54,64,65}, {38,39,47,48,57,58,68,69},
                {31,39,48,49}, {40,41,50,51}, {42,43,52,53}, {44,45,54,55}, {46,47,56,57},
                {48,49,58,59}, {40,50,60,61}, {50,51,61,62}, {52,53,63,64}, {54,55,65,66}, {56,57,67,68}, {58,59,69,70}
            });
        }
        // x-y in the layer numbering of twoflag/family.py. Order affects only
        // the frontier width. Every qubit and every block is processed once.
        std::vector<int> coord;
        const int t = (d - 1) / 2;
        for (int k = 0; k <= t; ++k)
            for (int half = 0; half < (k == t ? 1 : 2); ++half)
                for (int j = 0; j <= k; ++j)
                    for (int sign : {1, -1}) {
                        if (k == t && (t%2 ? j == t && sign == -1 : j == 0 && sign == 1)) continue;
                        coord.push_back(10*(k - 2*j) + 3*sign);
                    }
        if (int(coord.size()) != n || int(rows.size()) != (n - 1)/2)
            die(EXIT_INTERNAL_ERROR, "patch size mismatch\n");
        order.resize(n);
        std::iota(order.begin(), order.end(), 0);
        std::stable_sort(order.begin(), order.end(), [&](int i, int j) { return coord[i] < coord[j]; });
        std::vector<int> rank(n);
        for (int i = 0; i < n; ++i) rank[order[i]] = i;
        data.assign(n, LOGICAL_KEY);
        for (int i = 0; i < int(rows.size()); ++i)
            for (int q : rows[i]) data.at(q) |= u64(1) << (i + 1);
        for (int i = 0; i < int(rows.size()); ++i) {
            const auto& row = rows[i];
            if (row.size() != N_DATA) continue;
            auto support = row;
            std::sort(support.begin(), support.end(), [&](int a, int b) { return rank[a] < rank[b]; });
            Block b{i, support[4], 0, {}};
            for (int e = 1; e < N_PATTERNS; ++e) {
                b.key[e] = b.key[e & (e - 1)] ^ data[row[std::countr_zero(unsigned(e))]];
                b.touch |= b.key[e];
            }
            if (b.key.back()) die(EXIT_INTERNAL_ERROR, "octagon has nonzero key\n");
            blocks.push_back(b);
        }
    }
};

// An item toggles some open syndrome bits and parity. At the last item
// touching a check we keep only states with that check satisfied. 'keep'
// postpones this step for the checks of a requested terminal key. Thus a
// single pass can return all 256 completion costs for a given octagon.
struct Frontier {
    static constexpr u8 INF = 100;  // larger than the number of data qubits
    std::vector<u8> cost{0, INF}, next;
    std::vector<u64> bits{LOGICAL_KEY};
    u64 active = LOGICAL_KEY;
    size_t peak = 2;
    u64 ops = 0;

    size_t pack(u64 key) const {
        if (key & ~active) die(EXIT_INTERNAL_ERROR, "unrepresented check\n");
        size_t mask = 0;
        for (size_t i = 0; i < bits.size(); ++i)
            if (key & bits[i]) mask |= size_t(1) << i;
        return mask;
    }
    void open(u64 touch) {
        for (u64 add = touch & ~active; add; add &= add - 1) bits.push_back(add & -add);
        active |= touch;
        cost.resize(size_t(1) << bits.size(), INF);
        peak = std::max(peak, cost.size());
    }
    void close(u64 future) {
        for (int i = int(bits.size()) - 1; i > 0; --i) {
            if (future & bits[i]) continue;
            const size_t step = size_t(1) << i;
            cost.resize(compact(step));
            active ^= bits[i];
            bits.erase(bits.begin() + i);
        }
    }
    // Delete one check bit by copying just the halves in which it is zero.
    size_t compact(size_t step) {
        const size_t half = cost.size() / 2;
        for (size_t i = step; i < half; i += step)
            std::memcpy(cost.data() + i, cost.data() + 2*i, step);
        return half;
    }
    void qubit(u64 key) {
        const size_t mask = pack(key);
        // Every pair has exactly one even state because a qubit flips parity.
        for (size_t i = 0; i < cost.size(); i += 2) {
            u8& a = cost[i];
            u8& b = cost[i ^ mask];
            const u8 x = a, y = b;
            a = std::min(x, u8(y + 1));
            b = std::min(y, u8(x + 1));
        }
        ops += cost.size();
    }
    void block(const Patch::Block& b, const Table& toll) {
        next = cost;  // take at most one pattern on this block
        for (int e = 1; e < N_PATTERNS / 2; ++e) {
            const int w = std::popcount(unsigned(e));
            // E and its complement have the same key. Data errors can supply
            // that key independently, so tied or dearer patterns are redundant.
            const int price = std::min(toll[e], toll[255 ^ e]);
            if (price >= std::min(w, N_DATA - w)) continue;
            const size_t mask = pack(b.key[e]);
            for (size_t i = 0; i < cost.size(); ++i)
                next[i] = std::min(next[i], u8(cost[i ^ mask] + price));
            ops += cost.size();
        }
        cost.swap(next);
    }
};

static Frontier evaluate(const Patch& p, u64 keep, const Table* toll = nullptr, bool reverse = false) {
    struct Item { u64 touch; const Patch::Block* block; };
    std::vector<Item> items;
    for (int q : p.order) {
        items.push_back({p.data[q], nullptr});
        if (toll)
            for (const auto& b : p.blocks)
                if (b.after == q) items.push_back({b.touch, &b});
    }
    if (reverse) std::reverse(items.begin(), items.end());
    std::vector<u64> future(items.size() + 1, keep | LOGICAL_KEY);
    for (size_t i = items.size(); i-- > 0;) future[i] = future[i+1] | items[i].touch;
    Frontier f;
    for (size_t i = 0; i < items.size(); ++i) {
        const auto& item = items[i];
        f.open(item.touch);
        if (item.block) f.block(*item.block, *toll);
        else f.qubit(item.touch);
        f.close(future[i+1]);
    }
    return f;
}

struct Criterion {
    Table required{};
    size_t peak = 0;
    u64 ops = 0;
    int lower_bound = 0;
};

// The flag-neutral weight-4 gadget is dominated by ordinary data errors
// (Lemma w4 in the proof). Check this assumption before dropping it.
static Criterion criterion(const Patch& p) {
    const Table square = make_gadget(WEIGHT4_EVENTS, p.d).kappa;
    for (unsigned e = 0; e < N_WEIGHT4_PATTERNS; ++e) {
        int w = std::popcount(e);
        if (square[e] < std::min(w, 4 - w)) die(EXIT_INTERNAL_ERROR, "unexpected square toll\n");
    }
    Criterion result;
    for (const auto& b : p.blocks) {
        // Process the qubits near b last, so fewer bits need to stay open.
        bool reverse = std::find(p.order.begin(), p.order.end(), b.after) - p.order.begin() < p.n/2;
        const Frontier f = evaluate(p, b.touch, nullptr, reverse);
        result.peak = std::max(result.peak, f.peak);
        result.ops += f.ops;
        for (int e = 0; e < N_PATTERNS; ++e) {
            const int eta = f.cost[f.pack(b.key[e] ^ LOGICAL_KEY)];
            if (e == 0 && eta != p.d) die(EXIT_INTERNAL_ERROR, "wrong bare distance\n");
            result.required[e] = u8(std::max<int>(result.required[e], p.d - eta));
        }
    }
    // Every passing table dominates 'required' entrywise. Check the cheapest
    // possible combination of *all* blocks once, including the data qubits.
    // No empirical equality of valid sets or assumption of SUB is needed.
    const Frontier f = evaluate(p, 0, &result.required);
    result.lower_bound = f.cost[LOGICAL_KEY];
    result.peak = std::max(result.peak, f.peak);
    result.ops += f.ops;
    if (result.lower_bound != p.d)
        die(EXIT_INTERNAL_ERROR, "single-octagon test insufficient at d=%d (lower bound %d)\n", p.d, result.lower_bound);
    return result;
}

// Write down whether the syndrome ancilla carries X at each CNOT. A fault
// is a change of this bit, starting at 0. Eight of the twelve bits are the
// specified data pattern, leaving just 16 assignments at the flag CNOTs.
// Precompute the transition count along each run of data between two flags,
// including the edges to those flags. There is no trailing edge after the
// last event. Each Table evaluates a whole run for all 256 patterns.
struct Runs {
    Table path[9][9][2][3];  // [begin, end) of data, left bit, right bit (2 = absent)
    Runs() {
        for (int begin = 0; begin <= N_DATA; ++begin)
            for (int end = begin; end <= N_DATA; ++end)
                for (int left = 0; left < 2; ++left)
                    for (int right = 0; right <= 2; ++right)
                        for (int e = 0; e < N_PATTERNS; ++e) {
                            int last = left, changes = 0;
                            for (int k = begin; k < end; ++k) {
                                int bit = (e >> k) & 1;
                                changes += last != bit;
                                last = bit;
                            }
                            changes += right != 2 && last != right;
                            path[begin][end][left][right][e] = u8(changes);
                        }
    }

    Table tolls(const std::string& placement, int cap) const {
        int gap[4], flag[4];
        for (int i = 0, j = 0; i < 12; ++i)
            if (placement[i] != 'D') {
                gap[j] = i - j;
                flag[j++] = placement[i] - '1';
            }
        Table result;
        result.fill(u8(cap));
        for (int f = 0; f < 16; ++f) {
            int a = f & 1, b = (f >> 1) & 1, c = (f >> 2) & 1, d = f >> 3;
            int parity = (a << flag[0]) ^ (b << flag[1]) ^ (c << flag[2]) ^ (d << flag[3]);
            int flips = std::popcount(unsigned(parity));
            auto& p0 = path[0][gap[0]][0][a];
            auto& p1 = path[gap[0]][gap[1]][a][b];
            auto& p2 = path[gap[1]][gap[2]][b][c];
            auto& p3 = path[gap[2]][gap[3]][c][d];
            auto& p4 = path[gap[3]][N_DATA][d][2];
            for (int e = 0; e < N_PATTERNS; ++e) {
                int cost = flips + p0[e] + p1[e] + p2[e] + p3[e] + p4[e];
                result[e] = std::min(result[e], u8(cost));
            }
        }
        return result;
    }
};

// The size-weighted toll histogram over subsets containing a given bit is equivariant
// under relabelling. Order bits by a function of this histogram, trying
// every order within ties. Collisions can only add work. The minimum full
// table is canonical, and the number of minimisers is its stabilizer size.
struct Canonical {
    Table best;
    int ties = 0;

    explicit Canonical(const Table& t, std::vector<Perm>* minimizers = nullptr) {
        std::array<u64, N_DATA> signature{};
        for (unsigned e = 1; e < N_PATTERNS; ++e) {
            u64 value = u64(std::popcount(e)) << (5 * t[e]);
            for (unsigned m = e; m; m &= m - 1) signature[std::countr_zero(m)] += value;
        }
        Perm pi = IDENTITY;
        std::sort(pi.begin(), pi.end(), [&](u8 a, u8 b) {
            if (signature[a] != signature[b]) return signature[a] < signature[b];
            return a < b;
        });
        int end[N_DATA];
        for (int i = 0; i < N_DATA; i = end[i]) {
            end[i] = i + 1;
            while (end[i] < N_DATA && signature[pi[i]] == signature[pi[end[i]]]) ++end[i];
        }
        best.fill(255);
        for (;;) {
            Table current;
            permute_table(t, inverse(pi), current);
            if (current <= best) {
                if (current < best) {
                    best = current;
                    ties = 0;
                    if (minimizers) minimizers->clear();
                }
                ++ties;
                if (minimizers) minimizers->push_back(pi);
            }
            int i = 0;
            while (i < N_DATA && !std::next_permutation(pi.begin() + i, pi.begin() + end[i])) i = end[i];
            if (i == N_DATA) break;
        }
    }
};

static std::vector<Perm> permutations() {
    Perm pi = IDENTITY;
    std::vector<Perm> perms;
    perms.reserve(N_PERMS);
    do { perms.push_back(pi); } while (std::next_permutation(pi.begin(), pi.end()));
    return perms;
}

// Two orders pi give the same set of inequalities precisely when they
// differ by left composition with a symmetry of the requirement table.
// Build one bit per *distinct* relabelling, plus a map back to the ranks.
struct Requirements {
    int multiplicity;
    std::vector<u16> ranks;  // consecutive groups of multiplicity orders
    std::vector<int> representatives;
    // reject[A][c] marks all orders with required[pi(A)] > c.
    using Mask = std::vector<u64>;
    std::array<std::array<Mask, 4>, 128> reject;

    Requirements(const Table& required, const std::vector<Perm>& perms) {
        std::vector<u8> assigned(N_PERMS);
        ranks.reserve(N_PERMS);
        for (int i = 0; i < N_PATTERNS; ++i)
            if (required[i] > 4 || required[i] != required[255 ^ i])
                die(EXIT_INTERNAL_ERROR, "invalid requirement table\n");
        std::vector<Perm> sym;
        Canonical canonical(required, &sym);
        // All minimisers map the canonical table to the input in the same
        // direction. Divide by one of them to get the automorphisms.
        Perm undo = inverse(sym.front());
        for (Perm& s : sym) s = compose(s, undo);
        multiplicity = int(sym.size());
        for (int r = 0; r < N_PERMS; ++r) {
            if (assigned[r]) continue;
            representatives.push_back(r);
            for (const Perm& s : sym) {
                int j = lehmer_rank(compose(s, perms[r]));
                if (assigned[j]) die(EXIT_INTERNAL_ERROR, "overlapping requirement classes\n");
                assigned[j] = 1;
                ranks.push_back(u16(j));
            }
        }
        size_t words = (representatives.size() + 63) / 64;
        for (auto& row : reject)
            for (Mask& m : row) m.resize(words);
        for (size_t i = 0; i < representatives.size(); ++i) {
            const Perm& pi = perms[representatives[i]];
            std::array<u8, 128> image;
            image[0] = 0;
            for (unsigned a = 1; a < 128; ++a) {
                image[a] = u8(image[a & (a - 1)] | (1u << pi[std::countr_zero(a)]));
                const int need = required[image[a]];
                if (need) reject[a][need - 1][i / 64] |= u64(1) << (i % 64);
            }
        }
        for (auto& row : reject)
            for (int c = 2; c >= 0; --c)
                for (size_t i = 0; i < words; ++i) row[c][i] |= row[c+1][i];
    }
    // Extract sorted ranks without a scan of S8 per placement.
    std::vector<int> expand(const Mask& good) const {
        std::array<u64, N_PERMS/64> set{};
        for (size_t i = 0; i < good.size(); ++i)
            for (u64 w = good[i]; w; w &= w - 1) {
                size_t base = (64*i + std::countr_zero(w)) * multiplicity;
                for (int k = 0; k < multiplicity; ++k) {
                    unsigned r = ranks[base + k];
                    set[r/64] |= u64(1) << (r%64);
                }
            }
        std::vector<int> sorted;
        for (int i = 0; i < int(set.size()); ++i)
            for (u64 w = set[i]; w; w &= w - 1) sorted.push_back(64*i + std::countr_zero(w));
        return sorted;
    }
    Mask valid(const Table& toll) const {
        Mask good((representatives.size() + 63) / 64, ~u64(0));
        if (size_t extra = representatives.size() % 64) good.back() = (u64(1) << extra) - 1;
        for (int a = 1; a < 128; ++a) {
            int c = std::min(toll[a], toll[255 ^ a]);
            if (c >= 4) continue;
            const auto& bad = reject[a][c];
            for (size_t i = 0; i < good.size(); ++i) good[i] &= ~bad[i];
        }
        return good;
    }
};

struct Tables {
    std::vector<Table> distinct;
    std::vector<int> index, orbit, stabilizer;
    int n_orbits = 0;

    Tables(const SweepResult& sweep, int d, int threads) {
        const Runs runs;
        std::vector<Table> tables(sweep.selected.size());
        parallel_for(int(tables.size()), threads, [&](int i, int) {
            tables[i] = runs.tolls(sweep.placements[sweep.selected[i]], d);
        });
        std::map<Table, int> by_value;
        for (const Table& table : tables) {
            auto [it, fresh] = by_value.emplace(table, int(distinct.size()));
            if (fresh) distinct.push_back(table);
            index.push_back(it->second);
        }
        std::vector<Table> canonical(distinct.size());
        stabilizer.resize(distinct.size());
        parallel_for(int(distinct.size()), threads, [&](int i, int) {
            Canonical c(distinct[i]);
            canonical[i] = c.best;
            stabilizer[i] = c.ties;
        });
        std::map<Table, int> by_orbit;
        for (const Table& key : canonical) {
            auto [it, fresh] = by_orbit.emplace(key, n_orbits);
            if (fresh) ++n_orbits;
            orbit.push_back(it->second);
        }
    }
};

static void write_output(const std::string& path, const std::string& data) {
    std::ofstream file(path, std::ios::binary);
    file.write(data.data(), std::streamsize(data.size()));
    file.close();
    if (!file) die(EXIT_BAD_INPUT, "cannot write %s\n", path.c_str());
}

static int sweep(const Options& opt, bool text) {
    if (opt.placements != "all" && opt.placements != "legacy714")
        die(EXIT_BAD_INPUT, "--placements all|legacy714\n");
    Stopwatch watch;
    const Patch patch(opt.d);
    if (opt.dump_code) {
        std::cout << patch.n << ' ' << patch.rows.size() << '\n';
        for (const auto& row : patch.rows) {
            for (int q : row) std::cout << q << ' ';
            std::cout << '\n';
        }
        return 0;
    }
    const Criterion test = criterion(patch);
    double model = watch.lap();

    SweepResult space;
    space.placements = all_placements();
    space.legacy_pair = legacy_pair_of_placement(space.placements);
    space.selected = select_placements(opt.placements, space.legacy_pair);
    const Tables tables(space, opt.d, opt.threads);
    double build = watch.lap();
    const auto perms = permutations();
    const Requirements masks(test.required, perms);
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
    std::ostringstream counts;
    if (!opt.counts.empty()) counts << "placement_id,placement,legacy_pair,orbit,valid_count\n";
    for (size_t i = 0; i < space.selected.size(); ++i) {
        const int id = space.selected[i], pair = space.legacy_pair[id], j = tables.index[i];
        total += count[j];
        if (pair != NOT_LEGACY) legacy += count[j];
        if (!opt.counts.empty()) counts << id << ',' << space.placements[id] << ',' << pair << ','
                                        << tables.orbit[j] << ',' << count[j] << '\n';
    }
    double check = watch.lap();
    if (!opt.counts.empty()) write_output(opt.counts, counts.str());
    if (!opt.out.empty()) {
        // Expand just the valid classes, in original placement and rank order.
        std::string csv = text ? "" : "placement_id,legacy_config_index,pi\n";
        csv.reserve(24 * total + 64);
        for (size_t i = 0; i < space.selected.size(); ++i) {
            const int id = space.selected[i], pair = space.legacy_pair[id], j = tables.index[i];
            if (!count[j]) continue;
            const std::string prefix = text ? space.placements[id] + " " : std::to_string(id) + ",";
            for (int r : masks.expand(good[j])) {
                csv += prefix;
                if (!text && pair != NOT_LEGACY) {
                    char digits[16];
                    auto end = std::to_chars(digits, digits + sizeof digits, pair * N_PERMS + r).ptr;
                    csv.append(digits, end);
                }
                if (!text) csv += ',';
                char digits[N_DATA];
                for (int k = 0; k < N_DATA; ++k) digits[k] = char('0' + perms[r][k]);
                csv.append(digits, sizeof digits);
                csv += '\n';
            }
        }
        write_output(opt.out, csv);
    }
    double expand = watch.lap();
    printf("{\"engine\":\"frontier\",\"distance\":%d,\"placements\":\"%s\",\"n_placements\":%zu,"
           "\"n_schedules\":%zu,\"n_valid\":%ld,\"n_valid_legacy714\":%ld,"
           "\"distinct_base_tables\":%zu,\"orbits\":%d,\"distinct_capped_tables\":%ld,"
           "\"distinct_valid_tables\":%ld,\"requirement_classes\":%zu,\"lower_bound\":%d,"
           "\"peak_states\":%zu,\"dp_ops\":%llu,\"threads\":%d,\"time_model_s\":%.9f,"
           "\"time_tables_s\":%.9f,\"time_group_s\":%.9f,\"time_check_s\":%.9f,"
           "\"time_expand_s\":%.9f,\"time_total_s\":%.9f}\n",
           opt.d, opt.placements.c_str(), space.selected.size(), space.selected.size() * N_PERMS,
           total, legacy, tables.distinct.size(), tables.n_orbits, distinct, valid_distinct,
           masks.representatives.size(), test.lower_bound, test.peak, (unsigned long long)test.ops,
           opt.threads, model, build, group, check, expand, watch.total());
    return 0;
}

}  // namespace fast

int main(int argc, char** argv) {
    // --text is the certcheck / kdp11 list format, without a CSV header.
    bool text = argc > 1 && std::string(argv[1]) == "--text";
    const Options opt = parse_options(argc - text, argv + text);
    if (opt.d != 5 && opt.d != 7 && opt.d != 9 && opt.d != 11)
        die(EXIT_BAD_INPUT, "--distance must be 5, 7, 9 or 11\n");
    if (opt.list_placements || opt.witness_stream || !opt.schedules.empty() ||
        opt.verdict_only || opt.witness_mode != SearchMode::First)
        die(EXIT_BAD_INPUT, "fast_sweep supports sweeps only\n");
    return fast::sweep(opt, text);
}
