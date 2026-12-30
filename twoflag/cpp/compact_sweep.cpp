// Compact all-distance search from the 21 switch sets and safe triples.
// Build next to fast_sweep.cpp, or use -Itwoflag/cpp. No stored answers.
// --out and --counts have the frontier formats. --counts or --metadata
// also builds the full toll tables to recover the historical orbit labels.
// Listed schedules require --verdict-only. A failed schedule gets the
// first local witness bound, which need not be the global minimum.
#define TWOFLAG_SWEEP_LIBRARY
#include "fast_sweep.cpp"

namespace compact {

// One bit per triple of time slots. A triple B is forbidden if some
// fourth point x outside B gives |2 |E intersect (B+x)| - |E|| > c.
// Such an x can lie inside E iff |E-B|>0 and outside E iff |E-B|<5.
constexpr auto triples = [] {
    std::array<unsigned,56> masks{};
    int i = 0;
    for (unsigned m = 0; m < 256; ++m) if (std::popcount(m) == 3) masks[i++] = m;
    return masks;
}();

constexpr auto present = [] {
    std::array<u64,256> bits{};
    for (unsigned i = 0; i < triples.size(); ++i) bits[triples[i]] = u64(1) << i;
    return bits;
}();

constexpr u64 full = (u64(1) << triples.size()) - 1;

constexpr auto thresholds = [] {
    std::array<std::array<u64,256>,4> result{};
    for (unsigned e = 0; e < 256; ++e) {
        int w = std::popcount(e);
        for (unsigned i = 0; i < triples.size(); ++i) {
            int n = std::popcount(e & triples[i]);
            int outside = w-n;
            auto magnitude = [](int x) { return x < 0 ? -x : x; };
            int need = std::max(outside < 5 ? magnitude(2*n-w) : 0,
                                outside ? magnitude(2*n+2-w) : 0);
            for (int c = std::max(need,1); c < 4; ++c) result[c][e] |= u64(1) << i;
        }
    }
    return result;
}();

struct Switches { int a, b, c, size; };

constexpr auto switches = [] {
    std::array<Switches,21> sets{};
    int n = 0;
    for (int size = 1; size <= 3; ++size) {
        for (unsigned m = 1; m < 512; ++m) {
            // Slots 2..10, gap >= 3. sum(J)-|J| is odd exactly when
            // an odd number of even-numbered slots switch.
            if (std::popcount(m) != size || (m & ((m<<1) | (m<<2))) ||
                !(std::popcount(m & 0x155u) & 1)) continue;
            auto pop = [](unsigned& bits) {
                if (!bits) return 12; // unused entry points to empty suffix
                int j = 2 + std::countr_zero(bits);
                bits &= bits-1;
                return j;
            };
            unsigned bits = m;
            sets[n++] = {pop(bits),pop(bits),pop(bits),size};
        }
    }
    if (n != int(sets.size())) throw "switch count";
    return sets;
}();

constexpr auto masks = [] {
    std::array<std::array<u64,1024>,4> result{};
    for (int n = 1; n <= 3; ++n) for (unsigned m = 0; m < 1024; ++m) {
        int price = n + std::popcount(m >> 8); // restore raised flags
        result[n][m] = price >= 4 ? full : thresholds[price][m & 255];
    }
    return result;
}();

// Generate only the problem inputs at compile time, not a single verdict.
// For an event j, suffix[j] is its data/flag fault column. The twelve
// events have total XOR 255 so the suffix is 255 XOR the prefix.
static_assert(N_DATA == 8 && N_PERMS == 40320);
struct Placement {
    char name[12]{};
    u16 suffix[13]{};
    int pair = NOT_LEGACY;
};

constexpr auto placements = [] {
    // Same lexicographic gap intervals and 84 twisted pairs as legacy714.
    int pair_of[3*9*9*9*9]{};
    int pair = 0;
    auto record = [&](int a, int b, int c, int d, bool twist) {
        int end = b <= c && !twist ? 1 : (b <= d ? 2 : 3);
        int code = ((a*9+std::min(b,c))*9+std::min(std::max(b,c),d))*9+std::max(b,d);
        pair_of[3*code + end-1] = ++pair;
    };
    for (int a = 0; a < 8; ++a) for (int b = a+1; b <= 8; ++b)
        for (int c = a; c < 8; ++c) for (int d = c+1; d <= 8; ++d)
            if (a < c || b < d) record(a,b,c,d,false);
    for (int a = 0; a < 8; ++a) for (int b = a+1; b <= 8; ++b)
        for (int c = b+1; c <= 8; ++c) record(a,b,b,c,true);

    std::array<Placement,954> space{};
    int n = 0, legacy = 0;
    Placement p{};
    auto visit = [&](auto&& self, int i, int data, int first, int second,
                     int code, int end, unsigned suffix) -> void {
        if (i == 12) {
            p.pair = pair_of[3*code + end-1] - 1;
            legacy += p.pair != NOT_LEGACY;
            space[n++] = p;
            return;
        }
        p.suffix[i] = u16(suffix);
        if (first == -1 || data > first) {
            p.name[i] = '1';
            self(self,i+1,data,first == -1 ? data : 9,second,9*code+data,i-data,suffix^256);
        }
        if (first != -1 && (second == -1 || data > second)) {
            p.name[i] = '2';
            self(self,i+1,data,first,second == -1 ? data : 9,9*code+data,end,suffix^512);
        }
        if (data < 8) {
            p.name[i] = 'D';
            self(self,i+1,data+1,first,second,code,end,suffix^(1u<<data));
        }
    };
    visit(visit,0,0,-1,-1,0,0,255);
    if (n != int(space.size()) || legacy != 714 || pair != legacy) throw "placement count";
    return space;
}();

template<size_t... I> static u64 safe(const Placement& p, std::index_sequence<I...>) {
    auto test = [&](Switches s) {
        return masks[s.size][p.suffix[s.a] ^ p.suffix[s.b] ^ p.suffix[s.c]];
    };
    return (test(switches[I]) & ...);
}

static u64 safe(const Placement& p) {
    return safe(p,std::make_index_sequence<switches.size()>{});
}

// See experiments/sweep/MOTIFS.md. Qr and Qt form an oriented edge.
// The remaining four slots split into P and S. From d=9 both orientations
// must work. Each assignment gives 2^3 label permutations inside S,P,Q.
template<class Visit>
static int layouts(u64 good, int d, Visit visit) {
    if (d == 5) return 720 * std::popcount(good);
    int count = 0;
    for (u64 left = good; left; left &= left-1) {
        unsigned a = triples[std::countr_zero(left)];
        for (u64 right = left & (left-1); right; right &= right-1) {
            unsigned b = triples[std::countr_zero(right)], q = a & b;
            if (std::popcount(q) != 2) continue;
            unsigned r = a ^ q, t = b ^ q, free = 255 ^ (a | b);
            for (unsigned i = free; i; i &= i-1)
                for (unsigned j = i & (i-1); j; j &= j-1) {
                    unsigned p = (i & -i) | (j & -j);
                    bool pr = good & present[p | r], pt = good & present[p | t];
                    if (d >= 9 && !(pr && pt)) continue;
                    if (pr) { visit(free^p,p,q,r,t); count += 8; }
                    if (pt) { visit(free^p,p,q,t,r); count += 8; }
                }
        }
    }
    return count;
}

struct Group {
    u64 safe;
    int count;
    std::vector<u16> order;
};

struct Census {
    std::array<int,placements.size()> index{};
    std::vector<Group> groups;
    long total = 0, legacy = 0;
    size_t selected = 0;

    Census(bool historical, int d) {
        groups.reserve(64);
        fast::Index classes(placements.size());
        for (size_t id = 0; id < placements.size(); ++id) {
            const auto& p = placements[id];
            if (historical && p.pair == NOT_LEGACY) continue;
            ++selected;
            u64 key = safe(p);
            int j = classes.insert(int(groups.size()),key*0x9e3779b97f4a7c15ULL,
                                   [&](int i) { return groups[i].safe == key; });
            if (j == int(groups.size())) {
                int count = layouts(key,d,[](auto...){});
                groups.push_back({key,count,{}});
            }
            index[id] = j;
            total += groups[j].count;
            if (p.pair != NOT_LEGACY) legacy += groups[j].count;
        }
    }
};

struct Expansion {
    std::unique_ptr<Perm[]> digits{new Perm[N_PERMS]};
    using Set = std::array<u64,N_PERMS/64>;
    std::array<std::unique_ptr<Set>,56> qt;

    void put(Set& set, Perm pi) {
        int r = lehmer_rank(pi);
        set[r/64] |= u64(1) << (r%64);
        for (auto& v : pi) v += '0';
        digits[r] = pi;
    }

    // At d=5 only Qt is constrained. Fill its three slots with 3,5,7
    // and the other five with 0,1,2,4,6. Share the expanded class.
    const Set& vertex(int k) {
        if (qt[k]) return *qt[k];
        auto& set = *(qt[k] = std::make_unique<Set>());
        Perm pi;
        std::array<u8,3> q{3,5,7};
        std::array<u8,5> others{0,1,2,4,6};
        do {
            unsigned slots = triples[k];
            for (auto v : q) { pi[std::countr_zero(slots)] = v; slots &= slots-1; }
            do {
                slots = triples[k] ^ 255;
                for (auto v : others) { pi[std::countr_zero(slots)] = v; slots &= slots-1; }
                put(set,pi);
            } while (std::next_permutation(others.begin(),others.end()));
        } while (std::next_permutation(q.begin(),q.end()));
        return set;
    }

    void expand(Group& group, int d) {
        Set set{};
        if (d == 5) {
            for (u64 w = group.safe; w; w &= w-1) {
                const auto& add = vertex(std::countr_zero(w));
                for (size_t i = 0; i < set.size(); ++i) set[i] |= add[i];
            }
        } else {
            layouts(group.safe,d,[&](unsigned s, unsigned p, unsigned q, unsigned r, unsigned t) {
                Perm pi;
                pi[std::countr_zero(r)] = 6;
                pi[std::countr_zero(t)] = 7;
                auto pair = [&](unsigned slots, int a, int b, bool rev) {
                    pi[std::countr_zero(slots)] = u8(rev ? b : a);
                    pi[std::bit_width(slots)-1] = u8(rev ? a : b);
                };
                for (int k = 0; k < 8; ++k) {
                    pair(s,0,1,k&1);
                    pair(p,2,4,k&2);
                    pair(q,3,5,k&4);
                    put(set,pi);
                }
            });
        }
        group.order.reserve(group.count);
        for (int i = 0; i < int(set.size()); ++i)
            for (u64 w = set[i]; w; w &= w-1)
                group.order.push_back(u16(64*i + std::countr_zero(w)));
        if (int(group.order.size()) != group.count) die(EXIT_INTERNAL_ERROR,"rank count mismatch\n");
    }
};

static void write_schedules(const std::string& path, bool text, bool historical,
                            Census& census, int d) {
    std::ofstream file(path, std::ios::binary);
    if (!file) die(EXIT_BAD_INPUT, "cannot write %s\n", path.c_str());
    if (!text) file << "placement_id,legacy_config_index,pi\n";

    Expansion expansion;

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
    for (int id = 0; id < int(placements.size()); ++id) {
        const int pair = placements[id].pair, j = census.index[id];
        if (historical && pair == NOT_LEGACY) continue;
        auto& group = census.groups[j];
        if (!group.count) continue;
        if (group.order.empty()) expansion.expand(group,d);
        const auto& order = group.order;
        if (cur - storage.get() + max_line * order.size() > capacity) flush();
        char prefix[4]{};
        auto end = std::to_chars(prefix, prefix+3, id).ptr;
        *end++ = ',';
        for (u16 r : order) {
            if (text) {
                std::memcpy(cur, placements[id].name, 12);
                cur[12] = ' ';
                cur += 13;
            } else {
                std::memcpy(cur, prefix, 4);
                cur += end - prefix;
                if (pair != NOT_LEGACY) cur = fast::append_index(cur, unsigned(pair*N_PERMS + r));
                *cur++ = ',';
            }
            std::memcpy(cur, expansion.digits[r].data(), N_DATA);
            cur[N_DATA] = '\n';
            cur += N_DATA + 1;
        }
    }
    flush();
    file.close();
    if (!file) die(EXIT_BAD_INPUT, "cannot write %s\n", path.c_str());
}

// Orbit ids describe entire toll tables, not just the 21 inequalities.
// Build these extra statistics only when their output is requested.
static std::string metadata(const Options& opt, const SweepResult& space, const Census& census) {
    fast::Tables tables(space,opt.d,opt.threads);
    std::string counts;
    if (!opt.counts.empty()) {
        counts.reserve(32*space.selected.size()+64);
        counts = "placement_id,placement,legacy_pair,orbit,valid_count\n";
    }
    long distinct = 0, valid = 0;
    std::vector<int> seen(tables.n_orbits,-1);
    for (size_t i = 0; i < space.selected.size(); ++i) {
        int id = space.selected[i], j = tables.index[i], orbit = tables.orbit[j];
        int n = census.groups[census.index[id]].count;
        int stabilizer = tables.stabilizer[j];
        if (N_PERMS % stabilizer || n % stabilizer || (seen[orbit] >= 0 && seen[orbit] != n))
            die(EXIT_INTERNAL_ERROR,"inconsistent orbit counts\n");
        if (seen[orbit] < 0) {
            seen[orbit] = n;
            distinct += N_PERMS / stabilizer;
            valid += n / stabilizer;
        }
        if (!opt.counts.empty()) {
            char row[32];
            char* cur = std::to_chars(row,row+3,id).ptr;
            *cur++ = ',';
            std::memcpy(cur,space.placements[id].data(),12);
            cur += 12;
            for (int value : {space.legacy_pair[id],orbit,n}) {
                *cur++ = ',';
                cur = std::to_chars(cur,row+sizeof row,value).ptr;
            }
            *cur++ = '\n';
            counts.append(row,cur);
        }
    }
    if (!opt.counts.empty()) fast::write_output(opt.counts,counts);
    char buf[256];
    std::snprintf(buf,sizeof buf,"\"distinct_base_tables\":%zu,\"orbits\":%d,\"distinct_capped_tables\":%ld,\"distinct_valid_tables\":%ld,",
                tables.distinct.size(),tables.n_orbits,distinct,valid);
    return buf;
}

// Switches are ordered by size, then increasing bit mask. A violation
// gives a cost-c gadget fault and a completion with d - required[e] data
// faults. Other blocks might do better, so this is only an upper bound.
static int verdict_bound(const ListedSchedule& schedule, int d, const Table& required) {
    const auto& p = placements[schedule.placement_id];
    for (auto [a,b,c,n] : switches) {
        unsigned sigma = p.suffix[a] ^ p.suffix[b] ^ p.suffix[c];
        int cost = n + std::popcount(sigma >> 8);
        if (cost >= 4) continue;
        unsigned e = 0;
        for (unsigned times = sigma & 255; times; times &= times-1)
            e |= 1u << schedule.pi[std::countr_zero(times)];
        int gap = int(required[e]) - cost;
        if (gap > 0) return d - gap;
    }
    return d;
}

static int listed(const Options& opt, const Table& required, Stopwatch& watch, double model) {
    auto schedules = read_schedules(opt.schedules,placements.size());
    const double read = watch.lap();
    std::vector<int> bounds(schedules.size());
    // Chunk large inputs. Small lists take less time than starting workers.
    const int workers = std::min<size_t>(opt.threads,1 + schedules.size()/4096);
    fast::for_tables(workers,workers,[&](int part, int) {
        for (size_t i = schedules.size()*part/workers; i < schedules.size()*(part+1)/workers; ++i)
            bounds[i] = verdict_bound(schedules[i],opt.d,required);
    });
    const double check = watch.lap();
    size_t valid = 0;
    std::ofstream file;
    if (!opt.out.empty()) file.open(opt.out,std::ios::binary);
    auto& output = opt.out.empty() ? std::cout : file;
    output << "placement_id,pi,min_weight,preserves\n";
    for (size_t i = 0; i < schedules.size(); ++i) {
        const auto& s = schedules[i];
        bool ok = bounds[i] == opt.d;
        valid += ok;
        char row[32]; // three id digits, eight data labels, ten weight digits, verdict and delimiters
        char* cur = std::to_chars(row,row+3,s.placement_id).ptr;
        *cur++ = ',';
        for (auto v : s.pi) *cur++ = char('0'+v);
        *cur++ = ',';
        cur = std::to_chars(cur,cur+10,bounds[i]).ptr;
        *cur++ = ',';
        *cur++ = char('0'+ok);
        *cur++ = '\n';
        output.write(row,cur-row);
    }
    if (!opt.out.empty()) file.close();
    else output.flush();
    if (!output) die(EXIT_BAD_INPUT,"cannot write %s\n",opt.out.c_str());
    const double expand = watch.lap();
    std::fprintf(stderr,"{\"engine\":\"compact\",\"distance\":%d,\"n_schedules\":%zu,\"n_valid\":%zu,"
                 "\"exact_minimum\":false,\"threads\":%d,\"bound_method\":\"chain\",\"switch_sets\":%zu,"
                 "\"time_model_s\":%.9f,\"time_read_s\":%.9f,\"time_check_s\":%.9f,"
                 "\"time_expand_s\":%.9f,\"time_total_s\":%.9f}\n",
                 opt.d,schedules.size(),valid,workers,switches.size(),model,read,check,expand,watch.total());
    return 0;
}

[[maybe_unused]] static int sweep(const Options& opt, bool text, bool stats) {
    if (opt.placements != "all" && opt.placements != "legacy714")
        die(EXIT_BAD_INPUT,"--placements all|legacy714\n");
    Stopwatch watch;
    const auto cert = chain::verify(opt.d);
    const auto square = make_gadget(WEIGHT4_EVENTS, 4).kappa;
    for (unsigned e = 0; e < N_WEIGHT4_PATTERNS; ++e) {
        int w = std::popcount(e);
        if (square[e] < std::min(w,4-w)) die(EXIT_INTERNAL_ERROR,"unexpected square toll\n");
    }
    const double model = watch.lap();
    if (!opt.schedules.empty()) return listed(opt,cert.required,watch,model);
    const bool historical = opt.placements == "legacy714";
    Census census(historical,opt.d);
    const double check = watch.lap();
    if (!opt.out.empty()) write_schedules(opt.out,text,historical,census,opt.d);
    const double expand = watch.lap();
    std::string extra_fields;
    if (stats || !opt.counts.empty()) {
        SweepResult space;
        fast::make_space(space,opt.placements);
        extra_fields = metadata(opt,space,census);
    }
    const double extra = watch.lap();
    std::printf("{%s\"engine\":\"compact\",\"distance\":%d,\"placements\":\"%s\",\"n_placements\":%zu,"
                "\"n_schedules\":%zu,\"n_valid\":%ld,\"n_valid_legacy714\":%ld,"
                "\"switch_sets\":%zu,\"safe_masks\":%zu,\"lower_bound\":%d,\"bound_method\":\"chain\","
                "\"chain_cases\":%d,\"chain_states\":%d,\"threads\":%d,\"time_model_s\":%.9f,"
                "\"time_check_s\":%.9f,\"time_expand_s\":%.9f,"
                "\"time_metadata_s\":%.9f,\"time_total_s\":%.9f}\n",
                extra_fields.c_str(),opt.d,opt.placements.c_str(),census.selected,census.selected*N_PERMS,
                census.total,census.legacy,switches.size(),census.groups.size(),opt.d,
                cert.cases,cert.states,stats || !opt.counts.empty() ? opt.threads : 1,
                model,check,expand,extra,watch.total());
    return 0;
}
} // namespace compact

#ifndef TWOFLAG_COMPACT_LIBRARY
int main(int argc, char** argv) {
    bool text = false, metadata = false, explicit_threads = false;
    int count = 1;
    for (int i = 1; i < argc; ++i) {
        std::string arg(argv[i]);
        if (arg == "--text") text = true;
        else if (arg == "--metadata") metadata = true;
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
        die(EXIT_BAD_INPUT,"invalid numeric argument\n");
    }
    if (!explicit_threads) opt.threads = 1;
    if (opt.d < 5 || !(opt.d & 1)) die(EXIT_BAD_INPUT,"expected odd d >= 5\n");
    if (opt.list_placements || opt.dump_code || opt.witness_stream ||
        opt.witness_mode != SearchMode::First || (opt.verdict_only && opt.schedules.empty()))
        die(EXIT_BAD_INPUT,"incompatible compact_sweep options\n");
    if (!opt.schedules.empty() && (!opt.verdict_only || text || metadata ||
                                   !opt.counts.empty() || opt.placements != "all"))
        die(EXIT_BAD_INPUT,"compact --schedules requires --verdict-only and accepts --threads and --out\n");
    try {
        return compact::sweep(opt,text,metadata);
    } catch (const std::exception& e) {
        die(EXIT_INTERNAL_ERROR,"compact sweep failed: %s\n",e.what());
    }
}
#endif
