// Exact minimum-weight undetectable logical error of a detector error model (DEM).
//
// Input (stdin):   line 1: num_detectors num_mechanisms max_weight
//                  then one line per mechanism: obs k det_1 ... det_k      (obs in {0, 1})
// Output (stdout): "distance B" and "witness i_1 ... i_B" (mechanism indices, ascending),
//                  or "none" if no logical of weight <= max_weight exists.
// Exit status:     0 on success, 2 on malformed input (reason on stderr), 3 if a witness fails
//                  re-verification.
// Limits:          max_weight <= 120, at most 65534 mechanisms.
//
// DEFINITIONS
//   Mechanism m has a symptom s_m (a set of detectors) and an observable bit o_m.  For a set P
//   of mechanisms, S(P) is the XOR of its symptoms and o(P) the XOR of its observable bits.
//   A *logical* is a set L with S(L) = 0 and o(L) = 1; its weight is |L|.  The program returns
//   the minimum weight of a logical.  A detector listed twice in one mechanism cancels, and
//   duplicate mechanisms are allowed.
//
// ALGORITHM
//   For B = 1, 2, ..., max_weight the program searches for a logical of weight exactly B,
//   knowing that none of weight < B exists (hypothesis H_B; H_1 holds because o(empty) = 0).
//   The first B with a hit is the minimum weight.
//
//   Roots.  A logical contains an odd number of observable mechanisms (o_m = 1).  For each
//   observable mechanism r, in increasing index order, the search starts from P = {r} and
//   does not use observable mechanisms with index < r: under root r it looks only for
//   logicals whose smallest observable mechanism is r.
//
//   search(P), with S = S(P), o = o(P) and budget left = B - |P|, handles a node as follows.
//     (1) S = 0: if o = 1, P is a logical: report it.  If o = 0: fail.
//     (2) left = 0: fail.
//     (3) |S| > left * (largest symptom size): fail.
//     (4) left <= leaf_depth: look S up in the leaf table, which holds, for every symptom of
//         1..leaf_depth mechanisms and each observable parity, a smallest set producing it.
//         If a set R of at most `left` mechanisms with S(R) = S and o(R) = o + 1 is listed,
//         report P + R; otherwise fail.
//     (5) The refutation table holds (S, o) with a budget >= left: fail.
//     (6) Take the detector of S that the fewest mechanisms cover and recurse on P + {m} for
//         every mechanism m covering it that is not in P and is allowed under the root.  If
//         every child fails, store (S, o) -> left in the refutation table and fail.
//
// CORRECTNESS
//   Let A_r be the family of sets whose observable mechanisms all have index >= r.
//
//   Invariant.  Assume H_B.  If search(P) fails under root r, then no set R in A_r with
//   |R| <= left has S(R) = S and o(R) = o + 1.
//
//   Such an R would make P xor R a logical of weight <= |P| + |R| <= B, so by H_B it would
//   be disjoint from P and have exactly `left` elements.  The invariant mentions P only
//   through (S, o, left); this is why the refutation table may be keyed by (S, o).
//   Proof, by induction over the order in which calls return, one case per failing step:
//     (1) R would be a logical of weight <= left < B, which H_B excludes.
//     (2) R is empty, but S != 0.
//     (3) `left` mechanisms flip at most left * (largest symptom size) detectors.
//     (4) The leaf table is exhaustive over all sets of at most leaf_depth mechanisms.
//     (5) The entry was stored, for the same B, by a failed call with the same (S, o), a
//         budget left' >= left and a root r' <= r.  Since A_r is contained in A_r', the
//         invariant of that call implies the invariant of this one.
//     (6) R contains a mechanism m covering the chosen detector.  m is not in P and is
//         allowed under r, so the loop tried it; R - {m} contradicts the invariant of that
//         failed child.
//
//   Completeness.  Let L be a logical of weight B and r its smallest observable mechanism.
//   R = L - {r} lies in A_r and has |R| = B - 1, S(R) = s_r, o(R) = 0, so by the invariant
//   the root call for r does not fail.  Hence, if every root fails, no logical of weight B
//   exists, which together with H_B is H_{B+1}.
//
//   Soundness.  main re-verifies every reported set (distinct mechanisms, |L| = B, S(L) = 0,
//   o(L) = 1) before printing it, so a printed witness is a logical whatever the search did.
//   It has minimum weight because bound B is reached only after all smaller bounds failed.
//
//   Exact tables.  Both tables identify a symptom by its full detector words.  The 64-bit
//   hash only selects a probe position and a 32-bit tag used as a filter; every probe
//   compares all stored words with the query, so a hash collision costs time but cannot
//   change an answer.
//
// BUILD
//   clang++ -std=c++20 -O3 dem_mindist.cpp -o dem_mindist
//   Test variants (never used for results):
//     -DDEM_MINDIST_WEAK_HASH      the hash takes only 4096 values, so collisions are massive
//     -DDEM_MINDIST_LEAF_DEPTH=n   fixed leaf-table depth n in {1, 2, 3}
#include <algorithm>
#include <array>
#include <cstdint>
#include <initializer_list>
#include <iostream>
#include <utility>
#include <vector>

using u64 = uint64_t;
using u32 = uint32_t;

// ------------------------------------------------------------------ the DEM
static int num_detectors, num_mechanisms, max_weight;
static int num_words;                            // 64-bit words per symptom
static std::vector<u64> symptom_words;           // num_mechanisms * num_words
static std::vector<int> observable_bit;          // per mechanism
static std::vector<std::vector<int>> covering;   // detector -> mechanisms whose symptom contains it
static int max_symptom_size = 1;

static inline const u64* symptom(int mechanism) { return &symptom_words[(size_t)mechanism * num_words]; }

static int popcount(const u64* s) {
    int count = 0;
    for (int i = 0; i < num_words; i++) count += __builtin_popcountll(s[i]);
    return count;
}

static inline bool words_equal(const u64* a, const u64* b) {
    for (int i = 0; i < num_words; i++)
        if (a[i] != b[i]) return false;
    return true;
}

// ------------------------------------------------------------------ hash (probe position only)
// MurmurHash3 64-bit finalizer.
static inline u64 mix(u64 x) {
    x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33;
    return x;
}

static inline u64 hash_words(const u64* s) {
    u64 h = 0x9e3779b97f4a7c15ULL;
    for (int i = 0; i < num_words; i++) h = mix(h ^ (s[i] + 0x632be59bd9b4e019ULL * (i + 1)));
#ifdef DEM_MINDIST_WEAK_HASH
    h &= 0xFFF;  // 4096 hash values; all 32-bit tags are zero, so word comparison decides every hit
#endif
    return h;
}

// ------------------------------------------------------------------ exact symptom map
// Open-addressing hash map from a symptom (compared word by word) to a dense entry id
// 0, 1, 2, ... in insertion order.  Entry ids index payload vectors owned by the caller.
class SymptomMap {
public:
    void reset(size_t expected_entries) {
        size_t slots = MIN_SLOTS;
        while (slots < 2 * expected_entries + 2) slots <<= 1;
        slots_.assign(slots, Slot{0, 0});
        mask_ = slots - 1;
        count_ = 0;
        words_.clear();
        if (expected_entries) words_.reserve(expected_entries * num_words);
    }

    // Returns the entry id of `s`, or -1 if it is absent.
    long find(const u64* s) const {
        u64 h = hash_words(s);
        for (size_t i = h & mask_;; i = (i + 1) & mask_) {
            const Slot& slot = slots_[i];
            if (slot.id_plus_one == 0) return -1;
            if (slot.tag == tag_of(h) && words_equal(entry_words(slot), s)) return slot.id_plus_one - 1;
        }
    }

    // Returns (entry id of `s`, whether it was inserted by this call).
    std::pair<size_t, bool> insert(const u64* s) {
        if (2 * (count_ + 1) > slots_.size()) grow();
        u64 h = hash_words(s);
        for (size_t i = h & mask_;; i = (i + 1) & mask_) {
            Slot& slot = slots_[i];
            if (slot.id_plus_one == 0) {
                words_.insert(words_.end(), s, s + num_words);
                slot.tag = tag_of(h);
                slot.id_plus_one = (u32)++count_;
                return {count_ - 1, true};
            }
            if (slot.tag == tag_of(h) && words_equal(entry_words(slot), s)) return {slot.id_plus_one - 1, false};
        }
    }

private:
    static constexpr size_t MIN_SLOTS = 16;
    // tag: high hash bits, a filter that saves most word comparisons.  id_plus_one = 0: empty slot.
    struct Slot { u32 tag; u32 id_plus_one; };

    static u32 tag_of(u64 hash) { return (u32)(hash >> 32); }
    const u64* entry_words(const Slot& slot) const { return &words_[(size_t)(slot.id_plus_one - 1) * num_words]; }

    void grow() {
        std::vector<Slot> old;
        old.swap(slots_);
        slots_.assign(old.size() * 2, Slot{0, 0});
        mask_ = slots_.size() - 1;
        for (const Slot& slot : old) {
            if (!slot.id_plus_one) continue;
            size_t i = hash_words(entry_words(slot)) & mask_;
            while (slots_[i].id_plus_one) i = (i + 1) & mask_;
            slots_[i] = slot;
        }
    }

    std::vector<Slot> slots_;
    size_t mask_ = 0, count_ = 0;
    std::vector<u64> words_;  // symptom of entry id at [id * num_words, (id + 1) * num_words)
};

// ------------------------------------------------------------------ leaf table
// For every symptom of 1..leaf_depth mechanisms and each observable parity: one smallest
// set of mechanisms producing it.
constexpr int MAX_LEAF_DEPTH = 3;
constexpr int MAX_MECHANISMS = 0xFFFE;  // set members are stored as uint16_t
constexpr uint8_t NO_SET = 255;         // size meaning "no set with this symptom and parity"
struct LeafEntry {
    uint8_t size[2] = {NO_SET, NO_SET};   // per observable parity
    uint16_t members[2][MAX_LEAF_DEPTH];  // per observable parity; the first `size` are valid
};
static SymptomMap leaf_map;
static std::vector<LeafEntry> leaf_entries;
static int leaf_depth = 0;

// Table size limits.  A pair table is built whenever it fits.  A triple table is built only
// for tiny DEMs: on the D5-D9 circuits a large one costs far more to build than the search
// it saves.
constexpr double MAX_PAIR_TABLE_SETS = 8e6;
constexpr double MAX_TRIPLE_TABLE_SETS = 2e5;
constexpr double MAX_TABLE_WORDS = 3e7;

// The deepest table within the size limits, given the number of sets of each size.
static int choose_leaf_depth(double singles, double pairs, double triples) {
    auto fits = [](double sets, double max_sets) {
        return sets <= max_sets && sets * num_words <= MAX_TABLE_WORDS;
    };
    int depth = 1;
    if (fits(singles + pairs, MAX_PAIR_TABLE_SETS)) depth = 2;
    if (fits(singles + pairs + triples, MAX_TRIPLE_TABLE_SETS)) depth = 3;
#ifdef DEM_MINDIST_LEAF_DEPTH
    depth = DEM_MINDIST_LEAF_DEPTH;  // test builds only
#endif
    return depth;
}

// Lists the set `members`, whose symptom is `s`, unless a set at most as large is already
// listed for the same symptom and observable parity.
static void record_leaf_set(const u64* s, std::initializer_list<int> members) {
    int parity = 0;
    for (int m : members) parity ^= observable_bit[m];
    auto [id, inserted] = leaf_map.insert(s);
    if (inserted) leaf_entries.push_back(LeafEntry{});
    LeafEntry& entry = leaf_entries[id];
    if (entry.size[parity] <= members.size()) return;
    entry.size[parity] = (uint8_t)members.size();
    std::copy(members.begin(), members.end(), entry.members[parity]);
}

static void build_leaf_table() {
    double singles = num_mechanisms;
    double pairs = (double)num_mechanisms * (num_mechanisms - 1) / 2;
    double triples = pairs * (num_mechanisms - 2) / 3;
    leaf_depth = choose_leaf_depth(singles, pairs, triples);
    double sets = singles + (leaf_depth >= 2 ? pairs : 0) + (leaf_depth >= 3 ? triples : 0);
    // The cap can bind only in a fixed-depth test build; the tables grow on demand.
    size_t expected_entries = (size_t)std::min(sets, MAX_PAIR_TABLE_SETS);
    leaf_map.reset(expected_entries);
    leaf_entries.clear();
    leaf_entries.reserve(expected_entries);

    std::vector<u64> s(num_words);  // the symptom of the set being listed
    for (int a = 0; a < num_mechanisms; a++) {
        const u64* sa = symptom(a);
        record_leaf_set(sa, {a});
        if (leaf_depth < 2) continue;
        for (int b = a + 1; b < num_mechanisms; b++) {
            const u64* sb = symptom(b);
            for (int i = 0; i < num_words; i++) s[i] = sa[i] ^ sb[i];
            record_leaf_set(s.data(), {a, b});
            if (leaf_depth < 3) continue;
            for (int c = b + 1; c < num_mechanisms; c++) {
                const u64* sc = symptom(c);
                for (int i = 0; i < num_words; i++) s[i] = sa[i] ^ sb[i] ^ sc[i];
                record_leaf_set(s.data(), {a, b, c});
            }
        }
    }
}

// ------------------------------------------------------------------ refutation table
// (symptom, observable parity) -> largest budget with which the search already failed there,
// during the current bound B.
constexpr int8_t NOTHING_REFUTED = -1;
constexpr int MAX_SUPPORTED_WEIGHT = 120;  // budgets are stored in int8_t
constexpr size_t REFUTATION_TABLE_INITIAL_ENTRIES = 1024;
static SymptomMap refuted_map;
static std::vector<std::array<int8_t, 2>> refuted_budget;

// ------------------------------------------------------------------ search
static int root;                         // the observable mechanism the current search started from
static std::vector<int> partial_set;     // P, in the order the mechanisms were added
static std::vector<char> in_partial_set; // per mechanism
static std::vector<int> witness;         // the set reported by the last successful search

static int least_covered_detector(const std::vector<u64>& s) {
    int best = -1;
    size_t best_cover = SIZE_MAX;
    for (int i = 0; i < num_words; i++) {
        u64 word = s[i];
        while (word) {
            int detector = i * 64 + __builtin_ctzll(word);
            word &= word - 1;
            if (covering[detector].size() < best_cover) {
                best_cover = covering[detector].size();
                best = detector;
            }
        }
    }
    return best;
}

// Steps (1)-(6) of the header.  `s` and `parity` are S(P) and o(P) of the current partial
// set; `left` is the number of mechanisms that may still be added.  Returns true iff a
// candidate logical was stored in `witness`.
static bool search(std::vector<u64>& s, int parity, int left) {
    int symptom_size = popcount(s.data());
    if (symptom_size == 0) {
        if (parity == 1) {
            witness = partial_set;
            return true;
        }
        return false;
    }
    if (left == 0) return false;
    if (symptom_size > left * max_symptom_size) return false;
    if (left <= leaf_depth) {
        long id = leaf_map.find(s.data());
        int needed_parity = parity ^ 1;
        if (id < 0 || leaf_entries[id].size[needed_parity] > left) return false;
        const uint16_t* members = leaf_entries[id].members[needed_parity];
        witness = partial_set;
        witness.insert(witness.end(), members, members + leaf_entries[id].size[needed_parity]);
        return true;
    }
    long id = refuted_map.find(s.data());
    if (id >= 0 && refuted_budget[id][parity] >= left) return false;

    for (int m : covering[least_covered_detector(s)]) {
        if (in_partial_set[m]) continue;
        if (observable_bit[m] && m < root) continue;
        in_partial_set[m] = 1;
        partial_set.push_back(m);
        const u64* sm = symptom(m);
        for (int i = 0; i < num_words; i++) s[i] ^= sm[i];
        bool hit = search(s, parity ^ observable_bit[m], left - 1);
        for (int i = 0; i < num_words; i++) s[i] ^= sm[i];
        in_partial_set[m] = 0;
        partial_set.pop_back();
        if (hit) return true;
    }
    auto [entry, inserted] = refuted_map.insert(s.data());
    if (inserted) refuted_budget.push_back({NOTHING_REFUTED, NOTHING_REFUTED});
    refuted_budget[entry][parity] = (int8_t)std::max<int>(refuted_budget[entry][parity], left);
    return false;
}

// Returns true iff a logical of weight `bound` was stored in `witness`, assuming that no
// logical of smaller weight exists.
static bool search_bound(int bound) {
    refuted_map.reset(REFUTATION_TABLE_INITIAL_ENTRIES);
    refuted_budget.clear();
    std::vector<u64> s(num_words);
    for (root = 0; root < num_mechanisms; root++) {
        if (!observable_bit[root]) continue;
        for (int i = 0; i < num_words; i++) s[i] = symptom(root)[i];
        in_partial_set[root] = 1;
        partial_set = {root};
        bool hit = search(s, 1, bound - 1);
        in_partial_set[root] = 0;
        if (hit) return true;
    }
    return false;
}

// Returns true iff `set` (sorted) consists of `weight` distinct mechanisms with S = 0 and o = 1.
static bool is_logical_of_weight(const std::vector<int>& set, int weight) {
    bool distinct = std::adjacent_find(set.begin(), set.end()) == set.end();
    std::vector<u64> s(num_words, 0);
    int parity = 0;
    for (int m : set) {
        for (int i = 0; i < num_words; i++) s[i] ^= symptom(m)[i];
        parity ^= observable_bit[m];
    }
    return distinct && parity == 1 && (int)set.size() == weight && popcount(s.data()) == 0;
}

// ------------------------------------------------------------------ input and output
constexpr int EXIT_BAD_INPUT = 2, EXIT_VERIFICATION_FAILED = 3;

static int bad_input(const char* message) {
    std::cerr << message << "\n";
    return EXIT_BAD_INPUT;
}

// Reads the DEM from stdin.  Returns 0, or EXIT_BAD_INPUT after printing the reason.
static int read_dem() {
    if (!(std::cin >> num_detectors >> num_mechanisms >> max_weight)) return EXIT_BAD_INPUT;
    if (num_detectors < 0 || num_mechanisms < 0) return bad_input("negative size");
    if (max_weight > MAX_SUPPORTED_WEIGHT) return bad_input("max_weight too large");
    num_words = std::max(1, (num_detectors + 63) / 64);
    symptom_words.assign((size_t)num_mechanisms * num_words, 0);
    observable_bit.assign(num_mechanisms, 0);
    covering.assign(std::max(num_detectors, 1), {});
    for (int m = 0; m < num_mechanisms; m++) {
        int observable, symptom_length;
        if (!(std::cin >> observable >> symptom_length)) return bad_input("truncated input");
        observable_bit[m] = observable & 1;
        u64* sm = &symptom_words[(size_t)m * num_words];
        for (int j = 0; j < symptom_length; j++) {
            int detector;
            if (!(std::cin >> detector)) return bad_input("truncated input");
            if (detector < 0 || detector >= num_detectors) return bad_input("detector index out of range");
            sm[detector / 64] ^= (1ULL << (detector % 64));
        }
        max_symptom_size = std::max(max_symptom_size, popcount(sm));
        for (int detector = 0; detector < num_detectors; detector++)
            if (sm[detector / 64] >> (detector % 64) & 1) covering[detector].push_back(m);
    }
    if (num_mechanisms > MAX_MECHANISMS) return bad_input("too many mechanisms");
    return 0;
}

int main() {
    std::ios::sync_with_stdio(false);
    if (int status = read_dem()) return status;
    build_leaf_table();
    in_partial_set.assign(num_mechanisms, 0);
    for (int bound = 1; bound <= max_weight; bound++) {
        if (!search_bound(bound)) continue;
        std::sort(witness.begin(), witness.end());
        if (!is_logical_of_weight(witness, bound)) {
            std::cerr << "internal verification failed\n";
            return EXIT_VERIFICATION_FAILED;
        }
        std::cout << "distance " << bound << "\nwitness";
        for (int m : witness) std::cout << " " << m;
        std::cout << "\n";
        return 0;
    }
    std::cout << "none\n";
    return 0;
}
