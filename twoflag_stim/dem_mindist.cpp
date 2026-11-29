// Exact minimum-weight undetectable logical error of a detector error model (DEM).
//
// Input (stdin):  line 1: num_detectors num_mechanisms max_weight
//                 then one line per mechanism: obs k det_1 ... det_k   (obs in {0,1})
// Output (stdout): "distance W" followed by "witness i1 i2 ..." (mechanism indices),
//                  or "none" if no undetectable logical of weight <= max_weight exists.
//
// A "logical" is a set L of mechanisms whose detector symptoms XOR to zero and whose
// observable bits XOR to one.  We return the minimum |L| (up to max_weight).
//
// Algorithm: iterative deepening on the weight bound B = 1..max_weight.  When bound B is
// searched, every bound < B has already been refuted, so any logical found at bound B has
// minimum weight and is therefore *minimal* (no proper nonempty subset is a stabilizer,
// i.e. has zero symptom and even observable parity).
//  * Root: a minimal logical contains an odd number of observable-flipping mechanisms; the
//    search starts from its smallest-index one (m0) and forbids observable mechanisms with
//    a smaller index below that root.
//  * Branching: for a partial set P of L with symptom S != 0, every detector in S is
//    covered by a mechanism of L \ P, so branching over the mechanisms covering one
//    (the least-covered) detector of S is complete.
//  * If P has empty symptom and even observable parity then L \ P is a smaller logical,
//    contradicting minimality: prune.
//  * Symptom-count bound: |S| <= remaining * max_degree.
//  * Leaf table: for every symptom reachable with <= T mechanisms, the minimal weight for
//    each observable parity plus a representative subset.  When the remaining budget is
//    <= T the node is resolved by one exact lookup.
//  * Transposition table on (S, obs) -> largest remaining budget already refuted.  Reuse
//    across different partial sets with the same (S, obs) is sound: if P1 was refuted with
//    budget b1 >= b2 = B - |P2| and P2 u R were a logical of weight B, then P1 xor R is a
//    logical of weight <= B, either strictly smaller (contradiction) or a minimum one that
//    the refuted P1 subtree would have found.
//
// Exactness of the tables: both tables identify symptoms by their *full* detector bit
// words.  A 64-bit hash is used only to pick a probe position; every probe compares the
// stored words with the query words, so hash collisions can cost time but never change
// the answer.  Every reported witness is re-verified (empty symptom, odd parity, size B).
//
// Compile: clang++ -std=c++20 -O3 dem_mindist.cpp -o dem_mindist
// (-DDEM_MINDIST_WEAK_HASH builds a test variant whose hash has only 4096 values, used by
// the tests to show that answers do not depend on the hash.)
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <vector>

using u64 = uint64_t;
using u32 = uint32_t;

static int ND, M, MAXW, W;                   // detectors, mechanisms, weight cap, words/symptom
static std::vector<u64> sig;                 // M * W symptom words
static std::vector<int> obsb;                // M observable bits
static std::vector<std::vector<int>> cover;  // detector -> mechanisms touching it
static int maxdeg = 1;

static inline u64 mix(u64 x) {
    x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33;
    return x;
}
static inline u64 hash_words(const u64* s) {
    u64 h = 0x9e3779b97f4a7c15ULL;
    for (int i = 0; i < W; i++) h = mix(h ^ (s[i] + 0x632be59bd9b4e019ULL * (i + 1)));
#ifdef DEM_MINDIST_WEAK_HASH
    h &= 0xFFF;  // test build: massive collisions, tags all zero -> word compares decide
#endif
    return h;
}
static inline bool words_equal(const u64* a, const u64* b) {
    for (int i = 0; i < W; i++)
        if (a[i] != b[i]) return false;
    return true;
}

// ------------------------------------------------------------------ exact symptom map
// Open-addressing hash map from a symptom (W words, compared in full) to a dense entry id.
// Entry ids index caller-owned payload vectors.
class SymptomMap {
public:
    void reset(size_t expected) {
        size_t slots = 16;
        while (slots < 2 * expected + 2) slots <<= 1;
        slot_.assign(slots, Slot{0, 0});
        mask_ = slots - 1;
        count_ = 0;
        words_.clear();
        if (expected) words_.reserve(expected * W);
    }
    size_t size() const { return count_; }
    // Returns entry id or -1.
    long find(const u64* s) const {
        u64 h = hash_words(s);
        for (size_t i = h & mask_;; i = (i + 1) & mask_) {
            const Slot& e = slot_[i];
            if (e.id1 == 0) return -1;
            if (e.tag == (u32)(h >> 32) && words_equal(&words_[(size_t)(e.id1 - 1) * W], s)) return e.id1 - 1;
        }
    }
    // Returns (entry id, inserted?).
    std::pair<size_t, bool> insert(const u64* s) {
        if (2 * (count_ + 1) > slot_.size()) grow();
        u64 h = hash_words(s);
        for (size_t i = h & mask_;; i = (i + 1) & mask_) {
            Slot& e = slot_[i];
            if (e.id1 == 0) {
                words_.insert(words_.end(), s, s + W);
                e.tag = (u32)(h >> 32);
                e.id1 = (u32)++count_;
                return {count_ - 1, true};
            }
            if (e.tag == (u32)(h >> 32) && words_equal(&words_[(size_t)(e.id1 - 1) * W], s))
                return {e.id1 - 1, false};
        }
    }

private:
    // tag = high hash bits (a filter only); id1 = 0: empty, else entry id + 1
    struct Slot { u32 tag; u32 id1; };
    void grow() {
        std::vector<Slot> old;
        old.swap(slot_);
        slot_.assign(old.size() * 2, Slot{0, 0});
        mask_ = slot_.size() - 1;
        for (const Slot& e : old) {
            if (!e.id1) continue;
            size_t i = hash_words(&words_[(size_t)(e.id1 - 1) * W]) & mask_;
            while (slot_[i].id1) i = (i + 1) & mask_;
            slot_[i] = e;
        }
    }
    std::vector<Slot> slot_;
    size_t mask_ = 0, count_ = 0;
    std::vector<u64> words_;  // full symptom words of entry id at [id * W, (id + 1) * W)
};

// ------------------------------------------------------------------ leaf table
constexpr uint16_t NONE = 0xFFFF;  // empty representative slot (hence M <= 65535)
struct LeafPayload { uint8_t w[2]; uint16_t rep[2][3]; };
static SymptomMap leaf_map;
static std::vector<LeafPayload> leaf;
static int T = 0;

static void build_leaf_table() {
    // T = 2 whenever the pair table fits (<= 8e6 subsets, <= 3e7 stored words).  T = 3 is
    // used only for tiny DEMs: benchmarks on D5-D9 circuits showed that building a large
    // triple table costs far more than the search it saves.
    double c1 = M, c2 = (double)M * (M - 1) / 2, c3 = c2 * (M - 2) / 3;
    auto ok = [&](double subsets, double cap) { return subsets <= cap && subsets * W <= 3e7; };
    T = 1;
    if (ok(c1 + c2, 8e6)) T = 2;
    if (ok(c1 + c2 + c3, 2e5)) T = 3;
    double tot = c1 + (T >= 2 ? c2 : 0) + (T >= 3 ? c3 : 0);
    leaf_map.reset((size_t)std::min(tot, 8e6));
    leaf.clear();
    leaf.reserve((size_t)std::min(tot, 8e6));
    std::vector<u64> s(W);
    auto put = [&](int w, int o, int a, int b, int c) {
        auto [id, fresh] = leaf_map.insert(s.data());
        if (fresh) leaf.push_back(LeafPayload{{255, 255}, {{NONE, NONE, NONE}, {NONE, NONE, NONE}}});
        LeafPayload& e = leaf[id];
        if (e.w[o] > w) {
            e.w[o] = (uint8_t)w;
            e.rep[o][0] = (uint16_t)a; e.rep[o][1] = (uint16_t)b; e.rep[o][2] = (uint16_t)c;
        }
    };
    for (int a = 0; a < M; a++) {
        for (int i = 0; i < W; i++) s[i] = sig[(size_t)a * W + i];
        put(1, obsb[a], a, -1, -1);
        if (T < 2) continue;
        for (int b = a + 1; b < M; b++) {
            for (int i = 0; i < W; i++) s[i] = sig[(size_t)a * W + i] ^ sig[(size_t)b * W + i];
            put(2, obsb[a] ^ obsb[b], a, b, -1);
            if (T < 3) continue;
            for (int c = b + 1; c < M; c++) {
                for (int i = 0; i < W; i++)
                    s[i] = sig[(size_t)a * W + i] ^ sig[(size_t)b * W + i] ^ sig[(size_t)c * W + i];
                put(3, obsb[a] ^ obsb[b] ^ obsb[c], a, b, c);
            }
        }
    }
}

// ------------------------------------------------------------------ transposition table
static SymptomMap memo_map;
static std::vector<std::array<int8_t, 2>> memo;  // refuted budget per observable parity

// ------------------------------------------------------------------ search
static std::vector<int> chosen;
static std::vector<char> inset;
static std::vector<int> found;
static int m0_global;

static int popc(const u64* s) {
    int c = 0;
    for (int i = 0; i < W; i++) c += __builtin_popcountll(s[i]);
    return c;
}

static bool dfs(std::vector<u64>& S, int obs, int left) {
    int pc = popc(S.data());
    if (pc == 0) {
        if (obs == 1) { found = chosen; return true; }
        return false;  // stabilizer subset: prune (minimality)
    }
    if (left == 0) return false;
    if (pc > left * maxdeg) return false;
    if (left <= T) {
        long id = leaf_map.find(S.data());
        int need = obs ^ 1;
        if (id >= 0 && leaf[id].w[need] <= left) {
            found = chosen;
            for (uint16_t r : leaf[id].rep[need]) if (r != NONE) found.push_back(r);
            return true;  // re-verified by the caller
        }
        return false;
    }
    long id = memo_map.find(S.data());
    if (id >= 0 && memo[id][obs] >= left) return false;
    // least-covered detector of S
    int best = -1;
    size_t bc = SIZE_MAX;
    for (int i = 0; i < W; i++) {
        u64 w = S[i];
        while (w) {
            int b = __builtin_ctzll(w);
            w &= w - 1;
            int dd = i * 64 + b;
            if (cover[dd].size() < bc) { bc = cover[dd].size(); best = dd; }
        }
    }
    for (int m : cover[best]) {
        if (inset[m]) continue;
        if (obsb[m] && m < m0_global) continue;
        inset[m] = 1; chosen.push_back(m);
        for (int i = 0; i < W; i++) S[i] ^= sig[(size_t)m * W + i];
        bool r = dfs(S, obs ^ obsb[m], left - 1);
        for (int i = 0; i < W; i++) S[i] ^= sig[(size_t)m * W + i];
        inset[m] = 0; chosen.pop_back();
        if (r) return true;
    }
    auto [mid, fresh] = memo_map.insert(S.data());
    if (fresh) memo.push_back({-1, -1});
    memo[mid][obs] = (int8_t)std::max<int>(memo[mid][obs], left);
    return false;
}

int main() {
    std::ios::sync_with_stdio(false);
    if (!(std::cin >> ND >> M >> MAXW)) return 2;
    if (MAXW > 120) { std::cerr << "max_weight too large\n"; return 2; }
    W = std::max(1, (ND + 63) / 64);
    sig.assign((size_t)M * W, 0);
    obsb.assign(M, 0);
    cover.assign(std::max(ND, 1), {});
    for (int m = 0; m < M; m++) {
        int o, k;
        std::cin >> o >> k;
        obsb[m] = o & 1;
        for (int j = 0; j < k; j++) {
            int dd;
            std::cin >> dd;
            if (dd < 0 || dd >= ND) { std::cerr << "detector index out of range\n"; return 2; }
            sig[(size_t)m * W + dd / 64] ^= (1ULL << (dd % 64));
        }
        maxdeg = std::max(maxdeg, popc(&sig[(size_t)m * W]));
        for (int dd = 0; dd < ND; dd++)
            if (sig[(size_t)m * W + dd / 64] >> (dd % 64) & 1) cover[dd].push_back(m);
    }
    if (!std::cin) { std::cerr << "truncated input\n"; return 2; }
    if (M >= NONE) { std::cerr << "too many mechanisms\n"; return 2; }
    build_leaf_table();
    inset.assign(M, 0);
    std::vector<u64> S(W);
    for (int B = 1; B <= MAXW; B++) {
        memo_map.reset(1024);
        memo.clear();
        for (int m0 = 0; m0 < M; m0++) {
            if (!obsb[m0]) continue;
            m0_global = m0;
            for (int i = 0; i < W; i++) S[i] = sig[(size_t)m0 * W + i];
            inset[m0] = 1; chosen = {m0};
            bool r = dfs(S, 1, B - 1);
            inset[m0] = 0;
            if (r) {
                std::vector<u64> x(W, 0);
                int o = 0;
                std::sort(found.begin(), found.end());
                bool distinct = std::adjacent_find(found.begin(), found.end()) == found.end();
                for (int f : found) { for (int i = 0; i < W; i++) x[i] ^= sig[(size_t)f * W + i]; o ^= obsb[f]; }
                bool ok = distinct && o == 1 && (int)found.size() == B;
                for (int i = 0; i < W; i++) ok = ok && x[i] == 0;
                if (!ok) { std::cerr << "internal verification failed\n"; return 3; }
                std::cout << "distance " << B << "\nwitness";
                for (int f : found) std::cout << " " << f;
                std::cout << "\n";
                return 0;
            }
        }
    }
    std::cout << "none\n";
    return 0;
}
