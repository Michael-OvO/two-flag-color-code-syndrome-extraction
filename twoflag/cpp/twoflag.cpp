// twoflag.cpp -- dependency-free fast path of the two-flag distance verifier.
//
// The question.  A schedule S = (pi, placement) says how every weight-8 check of
// a 4.8.8 colour code is measured with two flag qubits:
//   placement  12 characters over 'D', '1', '2': the time order of the 8 data
//              CNOTs and of the two CNOTs of flag 1 and of flag 2;
//   pi         the g-th data CNOT acts on local qubit pi[g] of the check (local
//              qubit i is the i-th qubit of the check's listed support).
// Weight-4 checks always run the one-flag gadget d0 F d1 d2 F d3.  A bad set is
// a set of single faults with zero syndrome, zero flags and odd data parity (an
// undetected logical error).  S preserves distance d iff every bad set has at
// least d faults.
//
// The method (same mathematics as the Python package, see twoflag/verify.py).
// The minimum size of a bad set is
//     min over (E_b)  sum_b kappa_S(E_b)  +  M_d(LOGICAL_KEY ^ XOR_b key_b(E_b)),
// where b runs over the weight-8 checks, E_b is a data pattern on check b,
// kappa_S(E) is the least number of faults in one weight-8 gadget that leave
// data pattern E and no flag, and M_d(key) is the least number of the remaining
// ("fixed") faults whose data error has that key.  Both tables are capped at d.
// The verdict depends on S only through its table, and
// kappa_{pi,P} = kappa_{id,P} read through pi, so equal tables are checked once.
//
// Modes:
//   twoflag --distance d [--placements all|legacy714] [--out valid.csv] [--counts counts.csv]
//       sweep: the verdict of every schedule, 954 placements x 8! permutations.
//   twoflag --distance d --schedules FILE [--verdict-only] [--out results.csv]
//       minimum bad-set weight, capped at d, of each listed schedule.  Lines are
//       "placement_id,pi" or "placement_id,<anything>,pi"; '#' starts a comment.
//   twoflag --distance d --witness-stream [--witness-min|--witness-dp-only] [--out FILE]
//       for EVERY schedule of the 954 x 8! space one line "<placement> <pi> V"
//       (valid) or "<placement> <pi> W <faults>" with an explicit bad set of
//       fewer than d faults, for the independent checker certify/certcheck.
//   twoflag --list-placements          "id,placement,legacy pair" per placement
//   twoflag --dump-code --distance d   "n r", then one check support per line
// The first three modes take --threads N and print a one-line JSON summary: the
// sweep on stdout, the other two on stderr (without --out their results go to
// stdout).
//
// Fault names of the witness stream (defined in certify/certcheck.cpp):
//   q<qubit>      X error on a data qubit;
//   f<row>.<k>    flipped flag measurement of check `row` (k = 0 for a weight-4
//                 check, k = 0/1 for the flag labelled '1'/'2' of a weight-8 check);
//   g<row>.<pos>  X on the syndrome ancilla of check `row` just before its
//                 event `pos`.
//
// Conventions shared with Python: a placement is canonical if its first flag
// character is '1'; its id is its index in the ASCII-sorted list of the 954;
// pi is written as 8 digits and ranked lexicographically (Lehmer rank).
//
// Build: clang++ -std=c++20 -O3 -o twoflag twoflag.cpp
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <compare>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

using u8 = uint8_t;
using u16 = uint16_t;
using u32 = uint32_t;
using u64 = uint64_t;

static constexpr int N_DATA = 8;              // data CNOTs of a weight-8 gadget
static constexpr int N_PATTERNS = 1 << N_DATA;  // data patterns on a weight-8 check (bit i = local qubit i)
static constexpr int N_PERMS = 40320;         // 8!
static constexpr int MAX_CHECKS = 24;         // distance 9
static constexpr int MAX_WEIGHT8_CHECKS = 6;  // distance 9

using Perm = std::array<u8, N_DATA>;       // pi[g] = local qubit of the g-th data CNOT
using Table = std::array<u8, N_PATTERNS>;  // a cost for every data pattern of a weight-8 check
using LocationSet = u16;                   // fault locations of one gadget (bit k = location k)

static const Perm IDENTITY = {0, 1, 2, 3, 4, 5, 6, 7};

// The state of a data error is its key = (syndrome << 1) | (weight mod 2).  The
// codes have one logical qubit, an odd number of qubits and even-weight checks,
// so an undetected error is a logical operator iff its key is LOGICAL_KEY.
static constexpr u32 LOGICAL_KEY = 1;

// ------------------------------------------------------------------ utilities
enum ExitCode { EXIT_BAD_INPUT = 2, EXIT_INTERNAL_ERROR = 3 };

__attribute__((noreturn, format(printf, 2, 3)))
static void die(ExitCode code, const char* format, ...) {
    va_list args;
    va_start(args, format);
    vfprintf(stderr, format, args);
    va_end(args);
    exit(code);
}

// Calls f(i, thread) for every i in [0, n); the threads take the next free i.
template <class F> static void parallel_for(int n, int threads, F f) {
    std::atomic<int> next{0};
    std::vector<std::thread> pool;
    for (int thread = 0; thread < threads; ++thread)
        pool.emplace_back([&, thread] { for (int i; (i = next++) < n;) f(i, thread); });
    for (auto& worker : pool) worker.join();
}

static double now_s() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

struct Stopwatch {
    double start = now_s(), last = start;
    double lap() { double t = now_s(), dt = t - last; last = t; return dt; }  // seconds since the last lap
    double total() const { return now_s() - start; }
};

// ------------------------------------------------------------------ codes
struct Code {
    int n_qubits = 0;
    std::vector<std::vector<int>> checks;  // support of each check, in local-qubit order
    std::vector<u64> check_masks;
    std::vector<int> weight8_rows, weight4_rows;

    int n_checks() const { return int(checks.size()); }
    size_t n_keys() const { return size_t(1) << (n_checks() + 1); }
    u32 syndrome(u64 error) const {
        u32 s = 0;
        for (int row = 0; row < n_checks(); ++row)
            s |= u32(__builtin_popcountll(error & check_masks[row]) & 1) << row;
        return s;
    }
    u32 key(u64 error) const { return (syndrome(error) << 1) | u32(__builtin_popcountll(error) & 1); }
    // The data error with local pattern `pattern` on check `row`.
    u64 embed(int row, u32 pattern) const {
        u64 error = 0;
        for (size_t i = 0; i < checks[row].size(); ++i)
            if (pattern >> i & 1) error |= u64(1) << checks[row][i];
        return error;
    }
};

static Code make_code(int distance) {
    using Supports = std::vector<std::vector<int>>;
    const Supports d3 = {{0,1,2,3}, {0,2,4,5}, {2,3,5,6}};
    const Supports d5 = {{0,1,2,3}, {0,2,4,5}, {4,5,8,9}, {8,9,12,13}, {7,11,15,16}, {6,7,10,11},
                         {10,11,14,15}, {2,3,5,6,9,10,13,14}};
    const Supports d7 = {{0,1,2,3}, {0,2,4,5}, {2,3,5,6,9,10,14,15}, {4,5,8,9},
                         {8,9,13,14,19,20,26,27}, {6,7,10,11}, {10,11,15,16,21,22,28,29},
                         {7,11,16,17}, {14,15,20,21}, {12,13,18,19}, {12,18,24,25}, {16,17,22,23},
                         {18,19,25,26}, {20,21,27,28}, {22,23,29,30}};
    // Distance 9 keeps the first 12 checks of distance 7 and adds these.
    const Supports d9_added = {{18,19,25,26,33,34,41,42}, {20,21,27,28,35,36,43,44},
                               {22,23,29,30,37,38,45,46}, {24,25,32,33}, {28,29,36,37}, {26,27,34,35},
                               {30,31,38,39}, {32,33,40,41}, {36,37,44,45}, {34,35,42,43},
                               {38,39,46,47}, {31,39,47,48}};
    Code code;
    switch (distance) {
        case 3: code.n_qubits = 7; code.checks = d3; break;
        case 5: code.n_qubits = 17; code.checks = d5; break;
        case 7: code.n_qubits = 31; code.checks = d7; break;
        case 9:
            code.n_qubits = 49;
            code.checks.assign(d7.begin(), d7.begin() + 12);
            code.checks.insert(code.checks.end(), d9_added.begin(), d9_added.end());
            break;
        default: die(EXIT_BAD_INPUT, "unsupported distance %d\n", distance);
    }
    for (int row = 0; row < code.n_checks(); ++row) {
        u64 mask = 0;
        for (int q : code.checks[row]) mask |= u64(1) << q;
        code.check_masks.push_back(mask);
        (code.checks[row].size() == N_DATA ? code.weight8_rows : code.weight4_rows).push_back(row);
    }
    if (code.n_checks() > MAX_CHECKS || code.weight8_rows.size() > MAX_WEIGHT8_CHECKS)
        die(EXIT_INTERNAL_ERROR, "internal error: code exceeds MAX_CHECKS or MAX_WEIGHT8_CHECKS\n");
    return code;
}

// ------------------------------------------------------------------ placements
// Admissible: the two CNOTs of each flag enclose at least one data CNOT.
static bool is_admissible(const std::string& placement) {
    for (char flag : {'1', '2'}) {
        size_t first = placement.find(flag), second = placement.find(flag, first + 1);
        if (placement.substr(first, second - first).find('D') == std::string::npos) return false;
    }
    return true;
}

// Swapping the names of the two flags gives the same circuit; the canonical
// string is the one whose first flag character is '1'.
static std::string canonical(std::string placement) {
    size_t first_flag = placement.find_first_of("12");
    if (first_flag != std::string::npos && placement[first_flag] == '2')
        for (char& ch : placement) ch = (ch == '1') ? '2' : (ch == '2') ? '1' : ch;
    return placement;
}

// The 954 canonical admissible placements, sorted; a placement's id is its index.
static std::vector<std::string> all_placements() {
    const int n_events = N_DATA + 4;
    std::set<std::string> found;
    for (int flag_positions = 0; flag_positions < (1 << n_events); ++flag_positions) {
        if (__builtin_popcount(flag_positions) != 4) continue;
        std::string labels = "1122";
        do {
            std::string placement(n_events, 'D');
            for (int pos = 0, k = 0; pos < n_events; ++pos)
                if (flag_positions >> pos & 1) placement[pos] = labels[k++];
            if (is_admissible(placement)) found.insert(canonical(placement));
        } while (std::next_permutation(labels.begin(), labels.end()));
    }
    return {found.begin(), found.end()};
}

// ------------------------------------------------------------------ legacy 714
// The 714 placements of the earlier search and its numbering of schedules, kept
// only for comparison with its results: `--placements legacy714`, the CSV column
// `legacy_config_index` (= pair * 8! + Lehmer rank of pi), the legacy pair in
// `--list-placements` and `--counts`, and `n_valid_legacy714` in the summary.
//
// A legacy pair gives each flag an interval of gaps (gap g = just before data
// CNOT g, gap 8 = after the last one).  Inside a gap the order is start 1, end 1,
// start 2, end 2, except in the 84 twisted pairs, where flag 1 ends in the gap in
// which flag 2 starts and the order in that gap is start 1, start 2, end 2, end 1.
static constexpr int NOT_LEGACY = -1;

struct LegacyPair { int start1, end1, start2, end2, twist_gap; };

static std::vector<LegacyPair> legacy_pairs() {
    const int n_gaps = N_DATA + 1;
    std::vector<std::pair<int,int>> intervals;
    for (int a = 0; a < n_gaps; ++a)
        for (int b = a + 1; b < n_gaps; ++b) intervals.push_back({a, b});
    std::vector<LegacyPair> pairs;
    for (size_t i = 0; i < intervals.size(); ++i)
        for (size_t j = i + 1; j < intervals.size(); ++j)
            pairs.push_back({intervals[i].first, intervals[i].second, intervals[j].first, intervals[j].second, -1});
    for (int a = 0; a < n_gaps; ++a)
        for (int b = a + 1; b < n_gaps; ++b)
            for (int c = b + 1; c < n_gaps; ++c) pairs.push_back({a, b, b, c, b});
    return pairs;
}

// The placement string of a legacy pair (not canonicalised).
static std::string legacy_sequence(const LegacyPair& p) {
    using FlagCnots = std::array<std::pair<int,char>, 4>;  // (gap, flag) in the order used inside a gap
    const FlagCnots plain = {{{p.start1, '1'}, {p.end1, '1'}, {p.start2, '2'}, {p.end2, '2'}}};
    const FlagCnots twisted = {{{p.start1, '1'}, {p.start2, '2'}, {p.end2, '2'}, {p.end1, '1'}}};
    std::string placement;
    for (int g = 0; g <= N_DATA; ++g) {
        for (const auto& [gap, flag] : (g == p.twist_gap ? twisted : plain))
            if (gap == g) placement += flag;
        if (g < N_DATA) placement += 'D';
    }
    return placement;
}

// For every placement id, the index of its legacy pair, or NOT_LEGACY.
static std::vector<int> legacy_pair_of_placement(const std::vector<std::string>& placements) {
    std::map<std::string,int> id_of;
    for (size_t id = 0; id < placements.size(); ++id) id_of[placements[id]] = int(id);
    const std::vector<LegacyPair> pairs = legacy_pairs();
    std::vector<int> pair_of(placements.size(), NOT_LEGACY);
    for (size_t p = 0; p < pairs.size(); ++p) pair_of[id_of.at(canonical(legacy_sequence(pairs[p])))] = int(p);
    return pair_of;
}

// ------------------------------------------------------------------ permutations
static int factorial(int k) {
    int f = 1;
    for (int i = 2; i <= k; ++i) f *= i;
    return f;
}

// Rank of p among the permutations of 0..7 in lexicographic order.
static int lehmer_rank(const Perm& p) {
    int rank = 0;
    for (int i = 0; i < N_DATA; ++i) {
        int smaller_later = 0;
        for (int j = i + 1; j < N_DATA; ++j) smaller_later += p[j] < p[i];
        rank += smaller_later * factorial(N_DATA - 1 - i);
    }
    return rank;
}

static Perm lehmer_unrank(int rank) {
    std::vector<int> unused = {0, 1, 2, 3, 4, 5, 6, 7};
    Perm p{};
    for (int i = 0; i < N_DATA; ++i) {
        int f = factorial(N_DATA - 1 - i), choice = rank / f;
        rank %= f;
        p[i] = u8(unused[choice]);
        unused.erase(unused.begin() + choice);
    }
    return p;
}

// All 8! permutations; the index is the Lehmer rank.
static std::vector<Perm> all_permutations() {
    std::vector<Perm> perms(N_PERMS);
    for (int rank = 0; rank < N_PERMS; ++rank) perms[rank] = lehmer_unrank(rank);
    return perms;
}

// (a o b)[g] = a[b[g]].
static Perm compose(const Perm& a, const Perm& b) {
    Perm c{};
    for (int g = 0; g < N_DATA; ++g) c[g] = a[b[g]];
    return c;
}

static Perm inverse(const Perm& a) {
    Perm c{};
    for (int g = 0; g < N_DATA; ++g) c[a[g]] = u8(g);
    return c;
}

static std::string perm_digits(const Perm& p) {
    std::string s;
    for (u8 x : p) s += char('0' + x);
    return s;
}

// Strict: exactly the 8 digits of a permutation of 0..7 (surrounding blanks allowed).
static Perm parse_perm(const std::string& raw) {
    const char* blanks = " \t\r";
    size_t first = raw.find_first_not_of(blanks), last = raw.find_last_not_of(blanks);
    std::string digits = first == std::string::npos ? "" : raw.substr(first, last - first + 1);
    Perm p{};
    unsigned seen = 0;
    bool ok = digits.size() == N_DATA;
    for (int g = 0; ok && g < N_DATA; ++g) {
        int value = digits[g] - '0';
        ok = value >= 0 && value < N_DATA && !(seen >> value & 1);
        if (ok) { p[g] = u8(value); seen |= 1u << value; }
    }
    if (!ok) die(EXIT_BAD_INPUT, "bad permutation '%s' (need 8 distinct digits 0..7)\n", raw.c_str());
    return p;
}

// ------------------------------------------------------------------ gadgets and kappa tables
// One CNOT of a gadget, controlled by the syndrome ancilla: onto local data
// qubit `index`, or onto flag qubit `index`.
struct GadgetEvent { bool is_flag; int index; };

static const std::vector<GadgetEvent> WEIGHT4_EVENTS = {
    {false, 0}, {true, 0}, {false, 1}, {false, 2}, {true, 0}, {false, 3}};  // d0 F d1 d2 F d3
static constexpr int N_WEIGHT4_PATTERNS = 1 << 4;

static std::vector<GadgetEvent> weight8_events(const std::string& placement, const Perm& pi) {
    std::vector<GadgetEvent> events;
    int g = 0;
    for (char ch : placement) {
        if (ch == 'D') events.push_back({false, pi[g++]});
        else events.push_back({true, ch - '1'});
    }
    return events;
}

// Fault location k of a gadget is an X error on the syndrome ancilla just before
// event k.  The ancilla controls every CNOT, so the error is copied onto the
// targets of events k, k+1, ...: `data` and `flags` are the local data qubits and
// the flags that receive it an odd number of times.
struct LocationEffect { u32 data, flags; };

struct Gadget {
    std::vector<LocationEffect> effect;            // per fault location
    // kappa[E] = least number of faults of the gadget that leave data pattern E
    // and no flag, capped.  The faults are a set of locations plus one flipped
    // flag measurement for every flag which that set leaves raised.
    Table kappa;
    std::array<LocationSet, N_PATTERNS> argmin{};  // a location set attaining kappa[E], if kappa[E] < cap
};

static Gadget make_gadget(const std::vector<GadgetEvent>& events, int cap) {
    const int n_locations = int(events.size());
    Gadget gadget;
    gadget.effect.resize(n_locations);
    LocationEffect effect{0, 0};
    for (int k = n_locations - 1; k >= 0; --k) {
        (events[k].is_flag ? effect.flags : effect.data) ^= 1u << events[k].index;
        gadget.effect[k] = effect;
    }
    gadget.kappa.fill(u8(cap));
    for (u32 locations = 0; locations < (1u << n_locations); ++locations) {
        u32 data = 0, flags = 0;
        for (int k = 0; k < n_locations; ++k)
            if (locations >> k & 1) { data ^= gadget.effect[k].data; flags ^= gadget.effect[k].flags; }
        const int cost = __builtin_popcount(locations) + __builtin_popcount(flags);
        if (cost >= gadget.kappa[data]) continue;
        gadget.kappa[data] = u8(cost);
        gadget.argmin[data] = LocationSet(locations);
    }
    return gadget;
}

// kappa of placement P with pi = identity: the "base table" of P.  With the
// identity, local qubit g is the one hit by the g-th data CNOT, so the table is
// indexed by sets of CNOT times.
static Gadget base_gadget(const std::string& placement, int cap) {
    return make_gadget(weight8_events(placement, IDENTITY), cap);
}

// The times at which the qubits of a local pattern are hit: bit g set iff pi[g] is in the pattern.
static u32 time_pattern(u32 pattern, const Perm& pi) {
    u32 times = 0;
    for (int g = 0; g < N_DATA; ++g)
        if (pattern >> pi[g] & 1) times |= 1u << g;
    return times;
}

// The table of schedule (pi, P) from the base table of P:
// kappa_{pi,P}[E] = kappa_{id,P}[time_pattern(E, pi)].
static void permute_table(const Table& base, const Perm& pi, Table& out) {
    const Perm time_of = inverse(pi);  // local qubit q is hit by data CNOT time_of[q]
    u8 times[N_PATTERNS];              // times[E] = time_pattern(E, pi)
    times[0] = 0;
    for (int q = 0; q < N_DATA; ++q) {  // fills in the patterns whose highest qubit is q
        const int with_q = 1 << q;
        const u8 time_bit = u8(1u << time_of[q]);
        for (int E = 0; E < with_q; ++E) times[with_q | E] = times[E] | time_bit;
    }
    for (int E = 0; E < N_PATTERNS; ++E) out[E] = base[times[E]];
}

// Equal tables give equal answers, so every mode evaluates one table per class.
// The numbering of the classes and the choice of representative carry no
// meaning: no output depends on them.
struct TableClasses {
    std::vector<int> representative;  // per class: the index of one of its tables
    std::vector<int> class_of;        // per table: its class
    int size() const { return int(representative.size()); }
};

// A hash of the table.  Sorting by (fingerprint, table) puts equal tables side by
// side like sorting by table, but nearly every comparison is of two integers.
static u64 fingerprint(const Table& table) {
    const u64 odd_multiplier = 0x9E3779B97F4A7C15ull;  // 2^64 / golden ratio
    u64 hash = 0;
    for (int i = 0; i < N_PATTERNS; i += sizeof(u64)) {
        u64 word;
        memcpy(&word, &table[i], sizeof word);
        hash = (hash ^ word) * odd_multiplier;
    }
    return hash;
}

static TableClasses group_equal_tables(const std::vector<Table>& tables) {
    struct Entry { u64 fingerprint; int index; };
    std::vector<Entry> sorted(tables.size());
    for (size_t i = 0; i < tables.size(); ++i) sorted[i] = {fingerprint(tables[i]), int(i)};
    std::sort(sorted.begin(), sorted.end(), [&](const Entry& a, const Entry& b) {
        if (a.fingerprint != b.fingerprint) return a.fingerprint < b.fingerprint;
        return tables[a.index] < tables[b.index];
    });
    TableClasses classes;
    classes.class_of.resize(tables.size());
    for (size_t i = 0; i < sorted.size(); ++i) {
        const int index = sorted[i].index;
        if (i == 0 || tables[index] != tables[sorted[i - 1].index]) classes.representative.push_back(index);
        classes.class_of[index] = classes.size() - 1;
    }
    return classes;
}

// ------------------------------------------------------------------ fixed part
// The fixed part is everything outside the weight-8 gadgets: single data errors
// and the faults of the weight-4 gadgets.  Its table M_d, here `cost[key]`, is
// the least number of fixed faults whose data error has that key and which raise
// no flag, capped at d.  It is the shortest-path distance from key 0 in the graph
// whose edges are the fixed moves below.

// One edge: a data error on one qubit (check_row = DATA_ERROR, operand = the
// qubit, cost 1), or the cheapest faults of the weight-4 gadget of `check_row`
// that leave local data pattern `operand` (cost = its kappa).
struct FixedMove { u32 key; int cost, check_row, operand; };
static constexpr int DATA_ERROR = -1;
static constexpr u16 NO_MOVE = 0xFFFF;

struct FixedPart {
    Code code;
    int d = 0;
    std::vector<u8> cost;  // M_d, indexed by key
    // Per weight-8 check ("block"), for each of its local patterns: the key of
    // the pattern, and cost[that key] (a copy that is read in pattern order).
    std::vector<std::array<u32, N_PATTERNS>> block_key;
    std::vector<Table> block_fixed_cost;
    // What a witness needs to turn cost[key] into explicit faults.
    Gadget weight4;
    std::vector<FixedMove> moves;  // the cheapest move of each key, sorted by key
    std::vector<u16> last_move;    // per key: last move of a cheapest path, or NO_MOVE
};

static std::vector<FixedMove> fixed_moves(const Code& code, const Gadget& weight4, int d) {
    std::map<u32,FixedMove> cheapest;  // per key; of equally cheap moves the first one offered stays
    auto offer = [&](FixedMove move) {
        if (move.key == 0 || move.cost >= d) return;
        auto it = cheapest.find(move.key);
        if (it == cheapest.end() || it->second.cost > move.cost) cheapest[move.key] = move;
    };
    for (int q = 0; q < code.n_qubits; ++q) offer({code.key(u64(1) << q), 1, DATA_ERROR, q});
    for (int row : code.weight4_rows)
        for (int E = 1; E < N_WEIGHT4_PATTERNS; ++E)
            offer({code.key(code.embed(row, u32(E))), weight4.kappa[E], row, E});
    std::vector<FixedMove> moves;
    for (const auto& [key, move] : cheapest) moves.push_back(move);
    return moves;
}

static FixedPart make_fixed_part(int d, bool record_paths = false) {
    FixedPart fp;
    fp.code = make_code(d);
    fp.d = d;
    fp.weight4 = make_gadget(WEIGHT4_EVENTS, d);
    fp.moves = fixed_moves(fp.code, fp.weight4, d);
    if (fp.moves.size() >= NO_MOVE) die(EXIT_INTERNAL_ERROR, "internal error: too many fixed moves\n");

    // Dial's shortest-path algorithm.  Every move costs at least 1, so the keys of
    // cost `level` are final when that level is expanded, and the move recorded
    // for a key is the last one of a cheapest path to it.
    fp.cost.assign(fp.code.n_keys(), u8(d));
    fp.cost[0] = 0;
    if (record_paths) fp.last_move.assign(fp.code.n_keys(), NO_MOVE);
    std::vector<u32> level_keys;
    for (int level = 0; level < d - 1; ++level) {
        level_keys.clear();
        for (size_t key = 0; key < fp.cost.size(); ++key)
            if (fp.cost[key] == level) level_keys.push_back(u32(key));
        for (size_t m = 0; m < fp.moves.size(); ++m) {
            const int cost = level + fp.moves[m].cost;
            if (cost >= d) continue;
            for (u32 key : level_keys) {
                u32 next = key ^ fp.moves[m].key;
                if (fp.cost[next] <= cost) continue;
                fp.cost[next] = u8(cost);
                if (record_paths) fp.last_move[next] = u16(m);
            }
        }
    }

    for (int row : fp.code.weight8_rows) {
        std::array<u32, N_PATTERNS> key{};
        Table fixed_cost{};
        for (u32 E = 0; E < N_PATTERNS; ++E) {
            key[E] = fp.code.key(fp.code.embed(row, E));
            fixed_cost[E] = fp.cost[key[E]];
        }
        fp.block_key.push_back(key);
        fp.block_fixed_cost.push_back(fixed_cost);
    }
    return fp;
}

// ------------------------------------------------------------------ bad-set search
enum class SearchMode {
    First,        // stop at the first bad set of fewer than d faults
    FirstFromDp,  // testing: the same, without the single-gadget shortcut
    Minimum,      // a minimum-weight bad set
};

// A move of one weight-8 check: data pattern `pattern` on it, at kappa cost
// `cost`, changes the state by `key`.  Ordered by key, then cost, then pattern.
struct BlockMove {
    u32 key;
    u8 cost, pattern;
    auto operator<=>(const BlockMove&) const = default;
};

// The useful moves of weight-8 check `block`: per key the cheapest pattern (of
// equally cheap ones the smallest), sorted by key.  A pattern with
// kappa >= M_d(its key) is dominated: no fault in the gadget plus the cheapest
// fixed faults for the same key is never worse.  M_d <= d, so this also drops
// the capped patterns.
static void build_block_moves(const FixedPart& fp, const Table& kappa, int block, std::vector<BlockMove>& moves) {
    const std::array<u32, N_PATTERNS>& key = fp.block_key[block];
    const Table& fixed_cost = fp.block_fixed_cost[block];
    moves.clear();
    for (int E = 1; E < N_PATTERNS; ++E)
        if (kappa[E] < fixed_cost[E]) moves.push_back({key[E], kappa[E], u8(E)});
    std::sort(moves.begin(), moves.end());
    auto same_key = [](const BlockMove& a, const BlockMove& b) { return a.key == b.key; };
    moves.erase(std::unique(moves.begin(), moves.end(), same_key), moves.end());
}

// A bad set at the level of data patterns: pattern[i] on weight-8 check block[i]
// (distinct checks) plus cheapest fixed faults for `fixed_key`, which is
// LOGICAL_KEY ^ (the keys of the patterns).  It depends on the schedule only
// through its kappa table.
struct PatternViolation {
    int n_blocks = 0;
    std::array<u8, MAX_WEIGHT8_CHECKS> block{}, pattern{};
    u32 fixed_key = 0;
};

static constexpr u8 UNREACHED = 255;  // above every cost (costs are below d <= 9)
static constexpr u32 NO_NODE = 0xFFFFFFFFu;

// Working memory of search_bad_set, one per thread, reused from call to call.
struct SearchScratch {
    struct ReachedState { u32 state, node; u8 cost; };
    // How a state was produced: `pattern` on check `block`, on top of the state of node `parent`.
    struct Node { u32 parent; u8 block, pattern; };

    std::vector<std::vector<BlockMove>> moves;  // per weight-8 check
    std::vector<u8> cost;                       // per state: cheapest cost so far; UNREACHED between calls
    std::vector<u32> reached;                   // the states with cost != UNREACHED, in the order they were reached
    std::vector<ReachedState> snapshot;         // the reached states as they were before the current check
    // Only when a search records patterns (node_of takes 4 bytes per key, so it is allocated on first use).
    bool recording = false;
    std::vector<Node> nodes;
    std::vector<u32> node_of;                   // per reached state: the node that produced its cost

    explicit SearchScratch(const FixedPart& fp) : moves(fp.block_key.size()), cost(fp.code.n_keys(), UNREACHED) {}

    void begin_search(bool record_patterns) {
        recording = record_patterns;
        nodes.clear();
        if (recording && node_of.empty()) node_of.resize(cost.size());
    }
    u32 add_node(u32 parent, int block, u8 pattern) {
        if (!recording) return NO_NODE;
        nodes.push_back({parent, u8(block), pattern});
        return u32(nodes.size() - 1);
    }
    void reach(u32 state, int new_cost, u32 node) {
        if (cost[state] == UNREACHED) reached.push_back(state);
        cost[state] = u8(new_cost);
        if (recording) node_of[state] = node;
    }
    void take_snapshot() {
        snapshot.clear();
        for (u32 state : reached) snapshot.push_back({state, recording ? node_of[state] : NO_NODE, cost[state]});
    }
    void forget_reached() {
        for (u32 state : reached) cost[state] = UNREACHED;
        reached.clear();
    }
};

// The best bad set found so far: patterns with combined key `state` (the chain
// ending in `node`), completed by cheapest fixed faults.
struct BestBadSet { int weight; u32 state, node; };

// Min-plus dynamic programme over the weight-8 checks.  A state is the XOR of the
// keys of the patterns chosen so far, its cost the sum of their kappa; completing
// it with fixed faults gives a bad set of cost + M_d(state ^ LOGICAL_KEY) faults.
// Each check extends a snapshot of the states reached before it, so no check is
// used twice.
//
// A state is kept only if its cost is below a bound.  The bound is d, except in
// the last check, whose states are not extended any more: there a state costing
// at least the best weight so far is dropped.  It cannot give a lighter bad set,
// and the states it would have kept out cost no less.  (In an earlier check the
// same rule would change the order in which the next check visits the states,
// and with it which of several equally light bad sets is found first.)
static void block_dp(const FixedPart& fp, SearchScratch& scratch, bool stop_at_first, BestBadSet& best, u64& ops) {
    const int d = fp.d, n_blocks = int(scratch.moves.size());
    scratch.reach(0, 0, NO_NODE);
    for (int block = 0; block < n_blocks; ++block) {
        const std::vector<BlockMove>& moves = scratch.moves[block];
        const bool is_last = block == n_blocks - 1;
        auto bound = [&] { return is_last ? best.weight : d; };
        int cheapest_move = d;
        for (const BlockMove& move : moves) cheapest_move = std::min<int>(cheapest_move, move.cost);
        scratch.take_snapshot();
        for (const auto& from : scratch.snapshot) {
            if (from.cost + cheapest_move >= bound()) continue;  // no move of this check passes the bound
            for (const BlockMove& move : moves) {
                const int cost = from.cost + move.cost;
                if (cost >= bound()) continue;
                const u32 state = from.state ^ move.key;
                ++ops;
                if (cost >= scratch.cost[state]) continue;
                const u32 node = scratch.add_node(from.node, block, move.pattern);
                scratch.reach(state, cost, node);
                const int weight = cost + fp.cost[state ^ LOGICAL_KEY];
                if (weight >= best.weight) continue;
                best = {weight, state, node};
                if (stop_at_first) return;
            }
        }
    }
}

// The weight of a bad set of the schedule with table `kappa`, or d if it has none
// of fewer than d faults: the minimum weight in mode Minimum, the weight of the
// first one found otherwise.  If `violation` is given and the result is below d,
// it receives that bad set.  `dp_ops` counts the state updates tried by the DP.
static int search_bad_set(const FixedPart& fp, const Table& kappa, SearchScratch& scratch, SearchMode mode,
                          PatternViolation* violation = nullptr, u64* dp_ops = nullptr) {
    const int d = fp.d;
    const bool stop_at_first = mode != SearchMode::Minimum;
    scratch.begin_search(violation != nullptr);
    BestBadSet best{d, 0, NO_NODE};

    // No fault in any weight-8 gadget: a logical error made of fixed faults.
    if (fp.cost[LOGICAL_KEY] < d) best.weight = fp.cost[LOGICAL_KEY];
    bool finished = stop_at_first && best.weight < d;

    // Faults in a single weight-8 gadget.  The DP would find these too; trying
    // them first settles nearly every invalid schedule without it.
    for (int block = 0; block < int(scratch.moves.size()) && !finished; ++block) {
        build_block_moves(fp, kappa, block, scratch.moves[block]);
        if (mode == SearchMode::FirstFromDp) continue;
        for (const BlockMove& move : scratch.moves[block]) {
            const int weight = move.cost + fp.cost[move.key ^ LOGICAL_KEY];
            if (weight >= best.weight) continue;
            best = {weight, move.key, scratch.add_node(NO_NODE, block, move.pattern)};
            finished = stop_at_first;
            if (finished) break;
        }
    }

    if (!finished) {
        u64 ops = 0;
        block_dp(fp, scratch, stop_at_first, best, ops);
        scratch.forget_reached();
        if (dp_ops) *dp_ops += ops;
    }

    if (violation && best.weight < d) {
        violation->n_blocks = 0;
        for (u32 node = best.node; node != NO_NODE; node = scratch.nodes[node].parent) {
            violation->block[violation->n_blocks] = scratch.nodes[node].block;
            violation->pattern[violation->n_blocks] = scratch.nodes[node].pattern;
            ++violation->n_blocks;
        }
        violation->fixed_key = best.state ^ LOGICAL_KEY;
    }
    return best.weight;
}

// ------------------------------------------------------------------ command line
struct Options {
    int d = 5;
    int threads = int(std::max(1u, std::thread::hardware_concurrency()));
    std::string placements = "all", out, counts, schedules;
    bool list_placements = false, dump_code = false, verdict_only = false, witness_stream = false;
    SearchMode witness_mode = SearchMode::First;
};

static void usage() {
    fprintf(stderr,
        "usage: twoflag --distance d [--placements all|legacy714] [--threads N] [--out valid.csv] [--counts counts.csv]\n"
        "       twoflag --distance d --schedules FILE [--verdict-only] [--threads N] [--out results.csv]\n"
        "       twoflag --distance d --witness-stream [--witness-min|--witness-dp-only] [--threads N] [--out FILE]\n"
        "       twoflag --list-placements | --dump-code --distance d\n");
}

static Options parse_options(int argc, char** argv) {
    Options opt;
    for (int i = 1; i < argc; ++i) {
        const std::string flag = argv[i];
        auto value = [&]() -> std::string {
            if (i + 1 >= argc) { usage(); exit(EXIT_BAD_INPUT); }
            return argv[++i];
        };
        if (flag == "--distance") opt.d = std::stoi(value());
        else if (flag == "--placements") opt.placements = value();
        else if (flag == "--threads") opt.threads = std::max(1, std::stoi(value()));
        else if (flag == "--out") opt.out = value();
        else if (flag == "--counts") opt.counts = value();
        else if (flag == "--schedules") opt.schedules = value();
        else if (flag == "--verdict-only") opt.verdict_only = true;
        else if (flag == "--witness-stream") opt.witness_stream = true;
        else if (flag == "--witness-dp-only") opt.witness_mode = SearchMode::FirstFromDp;
        else if (flag == "--witness-min") opt.witness_mode = SearchMode::Minimum;
        else if (flag == "--list-placements") opt.list_placements = true;
        else if (flag == "--dump-code") opt.dump_code = true;
        else { usage(); exit(EXIT_BAD_INPUT); }
    }
    return opt;
}

// ------------------------------------------------------------------ sweep
// The verdict of every schedule of the selected placements, in four phases.
// Write perm(T, pi) for the table that permute_table makes of T and pi.
//   1. the base table of each placement, and the distinct ones among them;
//   2. the orbits of the distinct base tables under permutations of the 8 qubits
//      (two tables are in one orbit iff their lexicographically smallest
//      permuted tables agree);
//   3. per orbit, with representative R: the verdict of perm(R, pi) for all pi;
//   4. per placement P with base table perm(R, tau): the table of (pi, P) is
//      perm(R, pi o tau), so its verdict is read off phase 3.

static std::vector<int> select_placements(const std::string& which, const std::vector<int>& legacy_pair) {
    std::vector<int> selected;
    for (size_t id = 0; id < legacy_pair.size(); ++id)
        if (which == "all" || legacy_pair[id] != NOT_LEGACY) selected.push_back(int(id));
    return selected;
}

// Phase 1.
struct BaseTables {
    std::vector<Table> of_selected;  // per selected placement
    std::vector<Table> distinct;     // in order of first occurrence
    std::vector<int> distinct_of;    // per selected placement: index into `distinct`
};

static BaseTables distinct_base_tables(const std::vector<std::string>& placements, const std::vector<int>& selected,
                                       int d) {
    BaseTables base;
    std::map<Table,int> index_of;
    for (int id : selected) {
        const Table table = base_gadget(placements[id], d).kappa;
        auto [it, is_new] = index_of.emplace(table, int(base.distinct.size()));
        if (is_new) base.distinct.push_back(table);
        base.of_selected.push_back(table);
        base.distinct_of.push_back(it->second);
    }
    return base;
}

// Phase 2.
struct Orbits {
    std::vector<int> canonical_rank;  // per distinct table: rank of the first pi giving its smallest permuted table
    std::vector<int> orbit_of;        // per distinct table
    std::vector<int> representative;  // per orbit: its first distinct table
    int size() const { return int(representative.size()); }
};

static Orbits group_into_orbits(const std::vector<Table>& tables, const std::vector<Perm>& perms, int threads) {
    Orbits orbits;
    orbits.canonical_rank.resize(tables.size());
    std::vector<Table> canonical_table(tables.size());
    parallel_for(int(tables.size()), threads, [&](int t, int) {
        Table smallest = tables[t], permuted;  // rank 0 is the identity
        orbits.canonical_rank[t] = 0;
        for (int rank = 1; rank < N_PERMS; ++rank) {
            permute_table(tables[t], perms[rank], permuted);
            if (permuted < smallest) { smallest = permuted; orbits.canonical_rank[t] = rank; }
        }
        canonical_table[t] = smallest;
    });
    std::map<Table,int> index_of;
    for (size_t t = 0; t < tables.size(); ++t) {
        auto [it, is_new] = index_of.emplace(canonical_table[t], orbits.size());
        if (is_new) orbits.representative.push_back(int(t));
        orbits.orbit_of.push_back(it->second);
    }
    return orbits;
}

// Phase 3.
struct OrbitVerdicts {
    std::vector<u8> valid;                      // by Lehmer rank of pi: does perm(R, pi) preserve the distance?
    long n_distinct = 0, n_distinct_valid = 0;  // distinct tables among the perm(R, pi), and the valid ones
    double seconds = 0;
};

static OrbitVerdicts check_orbit(const FixedPart& fp, const Table& representative, const std::vector<Perm>& perms,
                                 SearchScratch& scratch, u64& dp_ops) {
    const double start = now_s();
    std::vector<Table> tables(N_PERMS);
    for (int rank = 0; rank < N_PERMS; ++rank) permute_table(representative, perms[rank], tables[rank]);
    const TableClasses classes = group_equal_tables(tables);
    std::vector<u8> class_valid(classes.size());
    OrbitVerdicts verdicts;
    for (int c = 0; c < classes.size(); ++c) {
        const Table& table = tables[classes.representative[c]];
        class_valid[c] = search_bad_set(fp, table, scratch, SearchMode::First, nullptr, &dp_ops) >= fp.d;
        verdicts.n_distinct_valid += class_valid[c];
    }
    verdicts.n_distinct = classes.size();
    verdicts.valid.resize(N_PERMS);
    for (int rank = 0; rank < N_PERMS; ++rank) verdicts.valid[rank] = class_valid[classes.class_of[rank]];
    verdicts.seconds = now_s() - start;
    return verdicts;
}

// All orbits, in parallel.  `dp_ops` receives the number of DP updates tried.
static std::vector<OrbitVerdicts> check_orbits(const FixedPart& fp, const BaseTables& base, const Orbits& orbits,
                                               const std::vector<Perm>& perms, int threads, u64& dp_ops) {
    std::vector<OrbitVerdicts> verdicts(orbits.size());
    std::vector<SearchScratch> scratch(threads, SearchScratch(fp));
    std::vector<u64> dp_ops_of_thread(threads, 0);
    parallel_for(orbits.size(), threads, [&](int orbit, int thread) {
        const Table& representative = base.distinct[orbits.representative[orbit]];
        verdicts[orbit] = check_orbit(fp, representative, perms, scratch[thread], dp_ops_of_thread[thread]);
    });
    dp_ops = std::accumulate(dp_ops_of_thread.begin(), dp_ops_of_thread.end(), u64(0));
    return verdicts;
}

// Phase 4.  `tau` is the permutation with: base table of P = perm(R, tau).
// The ranks of the pi for which schedule (pi, P) is valid.
static std::vector<int> valid_ranks(const std::vector<u8>& valid_for_representative, const Perm& tau,
                                    const std::vector<Perm>& perms) {
    std::vector<int> ranks;
    for (int rank = 0; rank < N_PERMS; ++rank)
        if (valid_for_representative[lehmer_rank(compose(perms[rank], tau))]) ranks.push_back(rank);
    return ranks;
}

// Self-check of the orbit bookkeeping: for a few pi, the table of (pi, P)
// computed directly must equal perm(R, pi o tau).  Returns the number of failures.
static constexpr int BOOKKEEPING_CHECK_RANKS[] = {0, 1, 777, N_PERMS - 1};

static int bookkeeping_errors(const Table& base, const Table& representative, const Perm& tau,
                              const std::vector<Perm>& perms) {
    int errors = 0;
    for (int rank : BOOKKEEPING_CHECK_RANKS) {
        Table direct, via_orbit;
        permute_table(base, perms[rank], direct);
        permute_table(representative, compose(perms[rank], tau), via_orbit);
        errors += direct != via_orbit;
    }
    return errors;
}

struct SweepResult {
    std::vector<std::string> placements;        // all 954
    std::vector<int> legacy_pair;               // per placement id
    std::vector<int> selected;                  // ids of the swept placements
    std::vector<int> orbit;                     // per selected placement
    std::vector<std::vector<int>> valid_ranks;  // per selected placement
};

// All selected placements, in parallel: fills in sweep.orbit and sweep.valid_ranks.
static void expand_to_schedules(const BaseTables& base, const Orbits& orbits,
                                const std::vector<OrbitVerdicts>& verdicts, const std::vector<Perm>& perms,
                                int threads, SweepResult& sweep) {
    const int n_selected = int(sweep.selected.size());
    sweep.orbit.resize(n_selected);
    sweep.valid_ranks.resize(n_selected);
    std::vector<int> errors(n_selected);
    parallel_for(n_selected, threads, [&](int i, int) {
        const int table = base.distinct_of[i], orbit = orbits.orbit_of[table];
        const int representative = orbits.representative[orbit];
        // Both tables have the same smallest permuted table, which gives tau.
        const Perm tau = compose(inverse(perms[orbits.canonical_rank[table]]),
                                 perms[orbits.canonical_rank[representative]]);
        errors[i] = bookkeeping_errors(base.of_selected[i], base.distinct[representative], tau, perms);
        sweep.orbit[i] = orbit;
        sweep.valid_ranks[i] = valid_ranks(verdicts[orbit].valid, tau, perms);
    });
    const int n_errors = std::accumulate(errors.begin(), errors.end(), 0);
    if (n_errors) die(EXIT_INTERNAL_ERROR, "internal error: orbit bookkeeping mismatch (%d)\n", n_errors);
}

static void write_valid_csv(const std::string& path, const SweepResult& sweep, const std::vector<Perm>& perms) {
    std::ofstream csv(path);
    csv << "placement_id,legacy_config_index,pi\n";
    for (size_t i = 0; i < sweep.selected.size(); ++i) {
        const int id = sweep.selected[i], pair = sweep.legacy_pair[id];
        for (int rank : sweep.valid_ranks[i]) {
            csv << id << ',';
            if (pair != NOT_LEGACY) csv << long(pair) * N_PERMS + rank;
            csv << ',' << perm_digits(perms[rank]) << '\n';
        }
    }
}

static void write_counts_csv(const std::string& path, const SweepResult& sweep) {
    std::ofstream csv(path);
    csv << "placement_id,placement,legacy_pair,orbit,valid_count\n";
    for (size_t i = 0; i < sweep.selected.size(); ++i) {
        const int id = sweep.selected[i];
        csv << id << ',' << sweep.placements[id] << ',' << sweep.legacy_pair[id] << ',' << sweep.orbit[i] << ','
            << sweep.valid_ranks[i].size() << '\n';
    }
}

struct SweepTimes { double model = 0, tables = 0, check = 0, expand = 0, total = 0; };  // seconds

static void print_sweep_summary(const Options& opt, const SweepResult& sweep, size_t n_distinct_base_tables,
                                const std::vector<OrbitVerdicts>& verdicts, u64 dp_ops, const SweepTimes& time) {
    const int n_selected = int(sweep.selected.size());
    long n_valid = 0, n_valid_legacy = 0;
    for (int i = 0; i < n_selected; ++i) {
        const long count = long(sweep.valid_ranks[i].size());
        n_valid += count;
        if (sweep.legacy_pair[sweep.selected[i]] != NOT_LEGACY) n_valid_legacy += count;
    }
    long n_distinct = 0, n_distinct_valid = 0;
    double max_orbit_time = 0;
    for (const OrbitVerdicts& v : verdicts) {
        n_distinct += v.n_distinct;
        n_distinct_valid += v.n_distinct_valid;
        max_orbit_time = std::max(max_orbit_time, v.seconds);
    }
    printf("{\"distance\": %d, \"placements\": \"%s\", \"n_placements\": %d, \"n_schedules\": %ld, "
           "\"n_valid\": %ld, \"n_valid_legacy714\": %ld, \"distinct_base_tables\": %zu, \"orbits\": %zu, "
           "\"distinct_capped_tables\": %ld, \"distinct_valid_tables\": %ld, \"dp_ops\": %llu, "
           "\"threads\": %d, \"time_model_s\": %.3f, \"time_tables_s\": %.3f, \"time_check_s\": %.3f, "
           "\"time_expand_s\": %.3f, \"time_total_s\": %.3f, \"max_orbit_time_s\": %.3f, "
           "\"check_time_per_distinct_table_us\": %.3f}\n",
           opt.d, opt.placements.c_str(), n_selected, long(n_selected) * N_PERMS, n_valid, n_valid_legacy,
           n_distinct_base_tables, verdicts.size(), n_distinct, n_distinct_valid, (unsigned long long)dp_ops,
           opt.threads, time.model, time.tables, time.check, time.expand, time.total, max_orbit_time,
           n_distinct ? 1e6 * time.check * opt.threads / double(n_distinct) : 0.0);
}

static int run_sweep(const Options& opt) {
    if (opt.placements != "all" && opt.placements != "legacy714") die(EXIT_BAD_INPUT, "--placements all|legacy714\n");
    Stopwatch watch;
    SweepTimes time;
    const FixedPart fp = make_fixed_part(opt.d);
    time.model = watch.lap();

    SweepResult sweep;
    sweep.placements = all_placements();
    sweep.legacy_pair = legacy_pair_of_placement(sweep.placements);
    sweep.selected = select_placements(opt.placements, sweep.legacy_pair);
    const std::vector<Perm> perms = all_permutations();
    const BaseTables base = distinct_base_tables(sweep.placements, sweep.selected, opt.d);
    const Orbits orbits = group_into_orbits(base.distinct, perms, opt.threads);
    time.tables = watch.lap();

    u64 dp_ops = 0;
    const std::vector<OrbitVerdicts> verdicts = check_orbits(fp, base, orbits, perms, opt.threads, dp_ops);
    time.check = watch.lap();

    expand_to_schedules(base, orbits, verdicts, perms, opt.threads, sweep);
    time.expand = watch.lap();

    if (!opt.out.empty()) write_valid_csv(opt.out, sweep, perms);
    if (!opt.counts.empty()) write_counts_csv(opt.counts, sweep);
    time.total = watch.total();
    print_sweep_summary(opt, sweep, base.distinct.size(), verdicts, dp_ops, time);
    return 0;
}

// ------------------------------------------------------------------ explicit schedules
struct ListedSchedule { int placement_id; Perm pi; };

static std::vector<ListedSchedule> read_schedules(const std::string& path, size_t n_placements) {
    std::ifstream in(path);
    if (!in) die(EXIT_BAD_INPUT, "cannot open %s\n", path.c_str());
    std::vector<ListedSchedule> schedules;
    std::string line;
    while (std::getline(in, line)) {
        const bool is_header = line.rfind("placement_id", 0) == 0;
        if (line.empty() || line[0] == '#' || is_header) continue;
        std::vector<std::string> fields;
        std::stringstream stream(line);
        for (std::string field; std::getline(stream, field, ',');) fields.push_back(field);
        if (fields.size() < 2 || fields[0].find_first_not_of("0123456789") != std::string::npos)
            die(EXIT_BAD_INPUT, "bad schedule line '%s'\n", line.c_str());
        const long id = std::stol(fields[0]);
        if (id < 0 || id >= long(n_placements))
            die(EXIT_BAD_INPUT, "placement_id %ld out of range [0, %zu)\n", id, n_placements);
        schedules.push_back({int(id), parse_perm(fields.back())});  // pi is the last field
    }
    return schedules;
}

static int run_schedules(const Options& opt) {
    Stopwatch watch;
    const FixedPart fp = make_fixed_part(opt.d);
    const std::vector<std::string> placements = all_placements();
    const std::vector<ListedSchedule> schedules = read_schedules(opt.schedules, placements.size());

    std::vector<Table> base(placements.size());
    std::vector<bool> have_base(placements.size(), false);
    std::vector<Table> tables(schedules.size());
    for (size_t i = 0; i < schedules.size(); ++i) {
        const int id = schedules[i].placement_id;
        if (!have_base[id]) { base[id] = base_gadget(placements[id], opt.d).kappa; have_base[id] = true; }
        permute_table(base[id], schedules[i].pi, tables[i]);
    }
    const TableClasses classes = group_equal_tables(tables);
    std::vector<SearchScratch> scratch(opt.threads, SearchScratch(fp));
    const double time_model = watch.lap();

    // With --verdict-only the weight of an invalid schedule is only an upper bound below d.
    const SearchMode mode = opt.verdict_only ? SearchMode::First : SearchMode::Minimum;
    std::vector<int> class_weight(classes.size());
    parallel_for(classes.size(), opt.threads, [&](int c, int thread) {
        class_weight[c] = search_bad_set(fp, tables[classes.representative[c]], scratch[thread], mode);
    });
    const double time_check = watch.lap();

    std::ofstream file;
    if (!opt.out.empty()) file.open(opt.out);
    std::ostream& csv = opt.out.empty() ? std::cout : file;
    csv << "placement_id,pi,min_weight,preserves\n";
    long n_valid = 0;
    for (size_t i = 0; i < schedules.size(); ++i) {
        const int weight = class_weight[classes.class_of[i]];
        const bool preserves = weight >= opt.d;
        n_valid += preserves;
        csv << schedules[i].placement_id << ',' << perm_digits(schedules[i].pi) << ',' << weight << ',' << preserves
            << '\n';
    }
    fprintf(stderr, "{\"distance\": %d, \"n_schedules\": %zu, \"distinct_tables\": %d, \"n_valid\": %ld, "
            "\"time_model_s\": %.3f, \"time_check_s\": %.3f, \"check_time_per_distinct_table_ms\": %.4f}\n",
            opt.d, schedules.size(), classes.size(), n_valid, time_model, time_check,
            classes.size() ? 1e3 * time_check * opt.threads / double(classes.size()) : 0.0);
    return 0;
}

// ------------------------------------------------------------------ witness stream
static void append_fault(std::string& out, char kind, int row_or_qubit, int index = -1) {
    out += ' ';
    out += kind;
    out += std::to_string(row_or_qubit);
    if (index >= 0) { out += '.'; out += std::to_string(index); }
}

// Appends the explicit faults of a bad set of schedule (pi, P) that realises
// `violation`, and returns their number.  `gadget` is the base gadget of P.
//   * A pattern E on a weight-8 check is the base pattern time_pattern(E, pi);
//     the gadget's argmin gives ancilla fault locations for it.
//   * The fixed key is unrolled along the recorded cheapest path into data errors
//     and weight-4 patterns, the latter again into ancilla fault locations.
//   * Locations are reduced mod 2 per check, and every flag they leave raised
//     gets one flipped flag measurement.
// The result raises no flag, has the claimed key and at most the claimed size.
static int append_fault_list(const FixedPart& fp, const Gadget& gadget, const Perm& pi,
                             const PatternViolation& violation, std::string& out) {
    const Code& code = fp.code;
    u64 data_errors = 0;
    std::array<LocationSet, MAX_CHECKS> locations{};  // per check
    for (int i = 0; i < violation.n_blocks; ++i) {
        const int row = code.weight8_rows[violation.block[i]];
        locations[row] ^= gadget.argmin[time_pattern(violation.pattern[i], pi)];
    }
    for (u32 key = violation.fixed_key; key != 0;) {
        const u16 m = fp.last_move[key];
        if (m == NO_MOVE) die(EXIT_INTERNAL_ERROR, "internal error: no shortest-path parent\n");
        const FixedMove& move = fp.moves[m];
        if (move.check_row == DATA_ERROR) data_errors ^= u64(1) << move.operand;
        else locations[move.check_row] ^= fp.weight4.argmin[move.operand];
        key ^= move.key;
    }

    int n_faults = 0;
    for (int q = 0; q < code.n_qubits; ++q)
        if (data_errors >> q & 1) { append_fault(out, 'q', q); ++n_faults; }
    for (int row = 0; row < code.n_checks(); ++row) {
        if (!locations[row]) continue;
        const auto& effect = code.checks[row].size() == N_DATA ? gadget.effect : fp.weight4.effect;
        u32 raised_flags = 0;
        for (int pos = 0; pos < int(effect.size()); ++pos) {
            if (!(locations[row] >> pos & 1)) continue;
            raised_flags ^= effect[pos].flags;
            append_fault(out, 'g', row, pos);
            ++n_faults;
        }
        for (int flag = 0; flag < 2; ++flag)
            if (raised_flags >> flag & 1) { append_fault(out, 'f', row, flag); ++n_faults; }
    }
    return n_faults;
}

// Witness sizes are below d <= 9; anything larger (an internal error) lands in the last bin.
static constexpr int WITNESS_SIZE_BINS = 16;
static constexpr int TYPICAL_LINE_BYTES = 48;

struct StreamStats {
    long n_valid = 0, n_distinct_tables = 0;
    long n_multiblock = 0;  // distinct tables whose bad set has patterns on several weight-8 checks
    std::array<long, WITNESS_SIZE_BINS> size_histogram{};
    int n_errors = 0;       // witnesses of size 0 or >= d

    void add(const StreamStats& other) {
        n_valid += other.n_valid;
        n_distinct_tables += other.n_distinct_tables;
        n_multiblock += other.n_multiblock;
        n_errors += other.n_errors;
        for (int k = 0; k < WITNESS_SIZE_BINS; ++k) size_histogram[k] += other.size_histogram[k];
    }
};

struct StreamPart {  // one placement
    std::string lines;
    StreamStats stats;
};

// The stream lines of one placement, in order of the Lehmer rank of pi: one bad
// set per distinct table, made explicit for every pi with that table.
static StreamPart stream_placement(const FixedPart& fp, const std::string& placement, const std::vector<Perm>& perms,
                                   SearchMode mode, SearchScratch& scratch) {
    const Gadget gadget = base_gadget(placement, fp.d);
    std::vector<Table> tables(N_PERMS);
    for (int rank = 0; rank < N_PERMS; ++rank) permute_table(gadget.kappa, perms[rank], tables[rank]);
    const TableClasses classes = group_equal_tables(tables);

    StreamPart part;
    StreamStats& stats = part.stats;
    stats.n_distinct_tables = classes.size();
    std::vector<PatternViolation> violation(classes.size());
    std::vector<u8> class_valid(classes.size());
    for (int c = 0; c < classes.size(); ++c) {
        const Table& table = tables[classes.representative[c]];
        class_valid[c] = search_bad_set(fp, table, scratch, mode, &violation[c]) >= fp.d;
        stats.n_multiblock += violation[c].n_blocks > 1;
    }

    part.lines.reserve(size_t(N_PERMS) * TYPICAL_LINE_BYTES);
    for (int rank = 0; rank < N_PERMS; ++rank) {
        const int c = classes.class_of[rank];
        part.lines += placement;
        part.lines += ' ';
        part.lines += perm_digits(perms[rank]);
        if (class_valid[c]) {
            part.lines += " V\n";
            ++stats.n_valid;
            continue;
        }
        part.lines += " W";
        const int n_faults = append_fault_list(fp, gadget, perms[rank], violation[c], part.lines);
        part.lines += '\n';
        stats.n_errors += n_faults == 0 || n_faults >= fp.d;
        ++stats.size_histogram[std::min(n_faults, WITNESS_SIZE_BINS - 1)];
    }
    return part;
}

static void print_stream_summary(const Options& opt, long n_schedules, const StreamStats& total, double seconds) {
    fprintf(stderr, "{\"distance\": %d, \"mode\": \"witness-stream\", \"n_schedules\": %ld, \"n_valid\": %ld, "
            "\"n_witnesses\": %ld, \"distinct_tables_per_placement_sum\": %ld, "
            "\"multiblock_pattern_witnesses\": %ld, \"internal_errors\": %d, \"threads\": %d, \"time_s\": %.3f, "
            "\"witness_size_histogram\": {",
            opt.d, n_schedules, total.n_valid, n_schedules - total.n_valid, total.n_distinct_tables,
            total.n_multiblock, total.n_errors, opt.threads, seconds);
    const char* separator = "";
    for (int k = 0; k < WITNESS_SIZE_BINS; ++k) {
        if (!total.size_histogram[k]) continue;
        fprintf(stderr, "%s\"%d\": %ld", separator, k, total.size_histogram[k]);
        separator = ", ";
    }
    fprintf(stderr, "}}\n");
}

static int run_witness_stream(const Options& opt) {
    Stopwatch watch;
    const FixedPart fp = make_fixed_part(opt.d, true);
    const std::vector<std::string> placements = all_placements();
    const std::vector<Perm> perms = all_permutations();
    FILE* out = opt.out.empty() ? stdout : fopen(opt.out.c_str(), "wb");
    if (!out) die(EXIT_BAD_INPUT, "cannot open %s\n", opt.out.c_str());
    std::vector<SearchScratch> scratch(opt.threads, SearchScratch(fp));

    // Placements are computed in parallel but written in order, a batch at a time,
    // so that at most two placements per thread are held in memory.
    const int n_placements = int(placements.size()), batch_size = opt.threads * 2;
    StreamStats total;
    for (int first = 0; first < n_placements; first += batch_size) {
        std::vector<StreamPart> batch(std::min(batch_size, n_placements - first));
        parallel_for(int(batch.size()), opt.threads, [&](int i, int thread) {
            batch[i] = stream_placement(fp, placements[first + i], perms, opt.witness_mode, scratch[thread]);
        });
        for (const StreamPart& part : batch) {
            fwrite(part.lines.data(), 1, part.lines.size(), out);
            total.add(part.stats);
        }
    }
    if (out != stdout) fclose(out); else fflush(stdout);

    print_stream_summary(opt, long(n_placements) * N_PERMS, total, watch.total());
    return total.n_errors ? EXIT_INTERNAL_ERROR : 0;
}

// ------------------------------------------------------------------ small modes and main
static int list_placements() {
    const std::vector<std::string> placements = all_placements();
    const std::vector<int> legacy_pair = legacy_pair_of_placement(placements);
    for (size_t id = 0; id < placements.size(); ++id)
        printf("%zu,%s,%d\n", id, placements[id].c_str(), legacy_pair[id]);
    return 0;
}

static int dump_code(int d) {
    const Code code = make_code(d);
    printf("%d %d\n", code.n_qubits, code.n_checks());
    for (const auto& support : code.checks) {
        for (size_t i = 0; i < support.size(); ++i) printf(i ? " %d" : "%d", support[i]);
        printf("\n");
    }
    return 0;
}

// Distance 3 has no weight-8 check, so no schedule: the answer is M_3(LOGICAL_KEY).
static int report_distance3() {
    const FixedPart fp = make_fixed_part(3);
    SearchScratch scratch(fp);
    const int weight = search_bad_set(fp, Table{}, scratch, SearchMode::Minimum);
    printf("{\"distance\": 3, \"min_weight\": %d, \"preserves\": %s}\n", weight, weight >= 3 ? "true" : "false");
    return 0;
}

int main(int argc, char** argv) {
    const Options opt = parse_options(argc, argv);
    if (opt.list_placements) return list_placements();
    if (opt.dump_code) return dump_code(opt.d);
    if (opt.d == 3) return report_distance3();
    if (opt.d != 5 && opt.d != 7 && opt.d != 9) die(EXIT_BAD_INPUT, "--distance must be 3, 5, 7 or 9\n");
    if (opt.witness_stream) return run_witness_stream(opt);
    if (!opt.schedules.empty()) return run_schedules(opt);
    return run_sweep(opt);
}
