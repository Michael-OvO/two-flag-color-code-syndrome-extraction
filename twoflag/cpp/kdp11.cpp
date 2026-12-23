// UNTRUSTED d = 11 witness-stream generator for certify/ (task R12).  Copied unchanged below this
// header from experiments/d11/src/kdp11.cpp (SHA-256 e5b1cac5e26f4d13f3cbb850faa012f6570cf1792ef933a510f1e89d153658ed), the research program of claim C32.
// certcheck verifies every witness line it writes; nothing here is trusted.  Driven by
// `python -m certify.d11_shards stream`, which runs  kdp11 --distance 11 --sweep --stream | certcheck --defer-exhaustive.

// kdp11.cpp -- METHOD A for d = 5, 7, 9, 11: toll-table reduction (Theorem T1 of report/proof) with an
// exact data-coset oracle that needs no dense 2^(r+1) table.
//
//   w*(S) = min over (E_b) of  sum_b kappa_S(E_b) + mu_d(lambda + sum_b key_b(E_b)),
//
// kappa_S = local toll table of the weight-8 gadget (256 entries), mu_d(v) = least number of data
// qubits whose (syndrome, parity) key is v.  The weight-4 gadgets do not appear (Lemma w4: M_d = mu_d;
// its proof uses only H h_j = 0, |h_j| = 4 and the fixed table kappa_4, so it holds for every code of
// the family).  What is new relative to twoflag/cpp/twoflag.cpp:
//   * keys are 64-bit (1 + r = 36 bits at d = 11) and mu_d is not tabulated densely;
//   * LEADER TABLE: an open-addressing hash of the keys of ALL data subsets of size <= 5 with their
//     minimum size (complete enumeration);
//   * mu_le(v, R): "is mu_d(v) <= R ?" for R <= 10 -- by the table if R <= 5, otherwise by branching
//     on an unsatisfied check (any solution contains a qubit of that check), depth R - 5;
//   * the block search is a depth-first enumeration of at most one non-dominated move per block with
//     an admissible bound (see dfs()).
// Build: clang++ -std=c++20 -O3 -o kdp11 kdp11.cpp
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

using u8 = uint8_t; using u32 = uint32_t; using u64 = uint64_t;
using Table = std::array<u8, 256>;
using Perm = std::array<u8, 8>;
static constexpr int NPERM = 40320;
[[noreturn]] static void die(const std::string& m) { fprintf(stderr, "kdp11: %s\n", m.c_str()); exit(2); }
static double now_s() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

// ------------------------------------------------------------------ codes
struct Code {
    int d = 0, n = 0, r = 0, maxdeg = 0;
    std::vector<std::vector<int>> checks;
    std::vector<int> w8;
    std::vector<u64> qkey;  // key of the single data fault q: parity bit 0, syndrome bits 1..r
    std::vector<int> logical;  // support of one logical operator (odd weight, zero syndrome), or empty
};
static Code make_code(int d, const std::string& file) {
    using V = std::vector<std::vector<int>>;
    Code c; c.d = d;
    if (!file.empty()) {
        std::ifstream in(file); if (!in) die("cannot open " + file);
        int r; in >> c.n >> r; std::string line; std::getline(in, line);
        for (int i = 0; i < r; ++i) { std::getline(in, line); std::stringstream ss(line); std::vector<int> row; int q; while (ss >> q) row.push_back(q); c.checks.push_back(row); }
    } else if (d == 5) { c.n = 17; c.checks = {{0,1,2,3},{0,2,4,5},{4,5,8,9},{8,9,12,13},{7,11,15,16},{6,7,10,11},{10,11,14,15},{2,3,5,6,9,10,13,14}}; }
    else if (d == 7) { c.n = 31; c.checks = {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26},{20,21,27,28},{22,23,29,30}}; }
    else if (d == 9) { c.n = 49; c.checks = {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26,33,34,41,42},{20,21,27,28,35,36,43,44},{22,23,29,30,37,38,45,46},{24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,40,41},{36,37,44,45},{34,35,42,43},{38,39,46,47},{31,39,47,48}}; }
    else if (d == 11) { c.n = 71; c.checks = V{{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26,33,34,42,43},{20,21,27,28,35,36,44,45},{22,23,29,30,37,38,46,47},{24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,41,42,51,52,62,63},{36,37,45,46,55,56,66,67},{34,35,43,44,53,54,64,65},{38,39,47,48,57,58,68,69},{31,39,48,49},{40,41,50,51},{42,43,52,53},{44,45,54,55},{46,47,56,57},{48,49,58,59},{40,50,60,61},{50,51,61,62},{52,53,63,64},{54,55,65,66},{56,57,67,68},{58,59,69,70}}; }
    else die("unsupported distance");
    c.r = int(c.checks.size());
    if (1 + c.r > 52) die("key too wide");  // the leader table packs key << 12 into 64 bits
    c.qkey.assign(c.n, 1);
    std::vector<int> deg(c.n, 0);
    for (int i = 0; i < c.r; ++i) {
        if (c.checks[i].size() != 4 && c.checks[i].size() != 8) die("check weight");
        for (int q : c.checks[i]) { if (q < 0 || q >= c.n) die("bad qubit"); c.qkey[q] ^= u64(1) << (1 + i); ++deg[q]; }
        if (c.checks[i].size() == 8) c.w8.push_back(i);
    }
    for (int q = 0; q < c.n; ++q) c.maxdeg = std::max(c.maxdeg, deg[q]);
    // self-dual CSS sanity: pairwise even overlaps, n odd
    for (int i = 0; i < c.r; ++i) for (int j = 0; j < c.r; ++j) {
        int ov = 0; for (int q : c.checks[i]) for (int p : c.checks[j]) ov += p == q;
        if (ov & 1) die("checks do not commute");
    }
    if (c.n % 2 != 1) die("n must be odd");
    {   // k = n - 2 rank(H) must be 1 (then ker H = rowspace + {0, 1^n} and the logicals are the odd-weight kernel vectors)
        typedef unsigned __int128 u128; std::vector<u128> v;
        for (auto& row : c.checks) { u128 m = 0; for (int q : row) m |= u128(1) << q; v.push_back(m); }
        int rank = 0;
        for (int bit = 0; bit < c.n; ++bit) {
            size_t p = rank; while (p < v.size() && !(v[p] >> bit & 1)) ++p;
            if (p == v.size()) continue;
            std::swap(v[rank], v[p]);
            for (size_t i = 0; i < v.size(); ++i) if (int(i) != rank && (v[i] >> bit & 1)) v[i] ^= v[rank];
            ++rank;
        }
        if (c.n > 127 || c.n - 2 * rank != 1) die("code does not encode exactly one qubit");
    }
    // the last d qubits (the hypotenuse layer of the family) form a logical operator: checked, not assumed
    { u64 k = 0; for (int q = c.n - d; q < c.n; ++q) k ^= c.qkey[q]; if (d % 2 == 1 && k == 1) for (int q = c.n - d; q < c.n; ++q) c.logical.push_back(q); }
    return c;
}
static u64 embed_key(const Code& c, int row, u32 local) {
    u64 k = 0; for (size_t i = 0; i < c.checks[row].size(); ++i) if (local >> i & 1) k ^= c.qkey[c.checks[row][i]];
    return k;
}

// ------------------------------------------------------------------ leader table (data cosets of weight <= cap)
struct Leader {
    int cap = 5; u64 mask = 0; std::vector<u64> slot;  // entry = key << 12 | q << 4 | 8 | w ; 0 = empty
    long entries = 0; int mu1 = 99;                    // mu1 = min(mu(lambda), 99), exact if <= 2 cap
    static u64 h(u64 k) { k *= 0x9E3779B97F4A7C15ull; return k ^ (k >> 29); }
    void insert(u64 key, int w, int q) {
        for (u64 i = h(key) & mask;; i = (i + 1) & mask) {
            u64 e = slot[i];
            if (!e) { slot[i] = key << 12 | u64(q) << 4 | 8 | u64(w); ++entries; return; }
            if ((e >> 12) == key) { if (int(e & 7) > w) slot[i] = key << 12 | u64(q) << 4 | 8 | u64(w); return; }
        }
    }
    // weight of the lightest data set of size <= cap with this key, or 255
    inline int get(u64 key, int* q = nullptr) const {
        for (u64 i = h(key) & mask;; i = (i + 1) & mask) {
            u64 e = slot[i];
            if (!e) return 255;
            if ((e >> 12) == key) { if (q) *q = int(e >> 4 & 127); return int(e & 7); }
        }
    }
    void build(const Code& c, int cap_) {
        cap = cap_;
        u64 total = 0, binom = 1; for (int i = 0; i <= cap; ++i) { total += binom; binom = binom * u64(c.n - i) / u64(i + 1); }
        u64 sz = 1024; while (sz < 2 * total) sz <<= 1;
        slot.assign(sz, 0); mask = sz - 1;
        auto rec = [&](auto&& self, int start, int depth, u64 acc, int last) -> void {
            insert(acc, depth, last < 0 ? 0 : last);
            if (depth == cap) return;
            for (int i = start; i < c.n; ++i) self(self, i + 1, depth + 1, acc ^ c.qkey[i], i);
        };
        rec(rec, 0, 0, 0, -1);
        // mu(lambda): smallest |S1| + |S2| with key(S1) ^ key(S2) = 1 (complete for values <= 2 cap)
        for (u64 e : slot) if (e) { int w2 = get((e >> 12) ^ 1); if (w2 != 255) mu1 = std::min(mu1, int(e & 7) + w2); }
    }
};

struct Oracle {
    const Code* c = nullptr; Leader L;
    mutable std::atomic<long> branch_calls{0};
    // Exact: is there a data set S with key(S) = v and |S| <= R ?   (requires R <= 2 cap)
    bool mu_le(u64 v, int R) const {
        if (R < 0) return false;
        if (v == 0) return true;
        if ((v >> 1) == 0) {                                   // v = lambda
            if (R <= 2 * L.cap || L.mu1 <= R) return L.mu1 <= R;  // exact by the table (pairs of entries)
            // R > 2 cap and no logical of weight <= 2 cap.  Every logical operator x meets the support of a fixed
            // logical operator l0 in an odd number of qubits (self-dual CSS code, k = 1, n odd), so x contains
            // some q in supp(l0) and x + e_q has key lambda + key(q) and weight |x| - 1.
            if (c->logical.empty()) die("oracle: no logical representative for branching");
            for (int q : c->logical) if (mu_le(v ^ c->qkey[q], R - 1)) return true;
            return false;
        }
        const int sw = __builtin_popcountll(v >> 1);
        if (sw > c->maxdeg * R) return false;                 // a qubit flips at most maxdeg checks
        const int w = L.get(v);
        if (w != 255) return w <= R;                          // exact value (w <= cap)
        if (R <= L.cap) return false;
        // mu(v) > cap.  Branch on the unsatisfied check of lowest index: every S with key v meets it.
        const int row = __builtin_ctzll(v >> 1);
        for (int q : c->checks[row]) if (mu_le(v ^ c->qkey[q], R - 1)) return true;
        return false;
    }
    // exact value of mu(v) if <= maxR, else maxR + 1
    int mu_val(u64 v, int maxR) const {
        if (v == 0) return 0;
        int lo = ((v >> 1) == 0) ? 1 : (__builtin_popcountll(v >> 1) + c->maxdeg - 1) / c->maxdeg;
        for (int R = std::max(lo, 1); R <= maxR; ++R) if (mu_le(v, R)) return R;
        return maxR + 1;
    }
    // a data set with key v and size <= R (must exist)
    bool mu_set(u64 v, int R, std::vector<int>& out) const {
        if (R < 0) return false;
        if (v == 0) return true;
        if ((v >> 1) == 0) {  // lambda: split into two table entries
            if (L.mu1 > R) return false;
            for (u64 e : L.slot) if (e) { int w2 = L.get((e >> 12) ^ 1); if (w2 != 255 && int(e & 7) + w2 == L.mu1) {
                std::vector<int> a, b; if (!mu_set(e >> 12, L.cap, a) || !mu_set((e >> 12) ^ 1, L.cap, b)) die("mu_set lambda");
                std::set<int> s(a.begin(), a.end()); for (int q : b) if (!s.erase(q)) s.insert(q);
                out.insert(out.end(), s.begin(), s.end()); return true; } }
            return false;
        }
        int q; const int w = L.get(v, &q);
        if (w != 255) {
            if (w > R) return false;
            u64 x = v; for (int t = w; t > 0; --t) { int qq; if (L.get(x, &qq) != t) die("mu_set descent"); out.push_back(qq); x ^= c->qkey[qq]; }
            if (x) die("mu_set descent end");
            return true;
        }
        if (R <= L.cap) return false;
        const int row = __builtin_ctzll(v >> 1);
        for (int qq : c->checks[row]) {
            size_t mark = out.size();
            if (mu_set(v ^ c->qkey[qq], R - 1, out)) {
                // symmetric difference with {qq}
                auto it = std::find(out.begin() + mark, out.end(), qq);
                if (it != out.end()) out.erase(it); else out.push_back(qq);
                return true;
            }
            out.resize(mark);
        }
        return false;
    }
};

// ------------------------------------------------------------------ placements, permutations, kappa
static bool admissible(const std::string& s) {
    for (char f : {'1', '2'}) { size_t a = s.find(f), b = s.find(f, a + 1); if (s.substr(a, b - a).find('D') == std::string::npos) return false; }
    return true;
}
static std::vector<std::string> all_placements() {
    std::set<std::string> out;
    for (int mask = 0; mask < (1 << 12); ++mask) {
        if (__builtin_popcount(mask) != 4) continue;
        std::vector<int> pos; for (int i = 0; i < 12; ++i) if (mask >> i & 1) pos.push_back(i);
        std::string lab = "1122";
        do {
            std::string s(12, 'D'); for (int k = 0; k < 4; ++k) s[pos[k]] = lab[k];
            if (s[s.find_first_of("12")] != '1') continue;   // canonical: first flag character is '1'
            if (admissible(s)) out.insert(s);
        } while (std::next_permutation(lab.begin(), lab.end()));
    }
    return {out.begin(), out.end()};
}
static Perm lehmer_unrank(int idx) {
    std::vector<int> el = {0,1,2,3,4,5,6,7}; Perm out{}; int f = 5040;
    for (int k = 0; k < 8; ++k) { int q = idx / f; idx %= f; out[k] = u8(el[q]); el.erase(el.begin() + q); if (k < 7) f /= (7 - k); }
    return out;
}
// kappa of placement P with pi = id over TIME patterns (bit g = g-th data CNOT); arg = a minimising location set
static void base_kappa(const std::string& P, Table& t, std::array<uint16_t,256>* arg) {
    u32 dcol[12], fcol[12]; u32 dm = 0, fm = 0; int g = 8;
    for (int k = 11; k >= 0; --k) { if (P[k] == 'D') dm ^= 1u << --g; else fm ^= 1u << (P[k] - '1'); dcol[k] = dm; fcol[k] = fm; }
    t.fill(255);
    for (u32 Y = 0; Y < 4096; ++Y) {
        u32 dd = 0, ff = 0; for (int k = 0; k < 12; ++k) if (Y >> k & 1) { dd ^= dcol[k]; ff ^= fcol[k]; }
        int cst = __builtin_popcount(Y) + __builtin_popcount(ff);
        if (cst < t[dd]) { t[dd] = u8(cst); if (arg) (*arg)[dd] = uint16_t(Y); }
    }
}
// local pattern E -> time pattern T under pi (T bit g set iff E has bit pi[g])
static inline void time_of(const Perm& pi, u8* timeof) {
    Perm inv{}; for (int g = 0; g < 8; ++g) inv[pi[g]] = u8(g);
    timeof[0] = 0; for (int E = 1; E < 256; ++E) timeof[E] = u8(timeof[E & (E - 1)] | (1u << inv[__builtin_ctz(E)]));
}
static void permute_table(const Table& base, const Perm& pi, Table& out) {
    u8 tm[256]; time_of(pi, tm); for (int E = 0; E < 256; ++E) out[E] = base[tm[E]];
}

// ------------------------------------------------------------------ model
struct Model {
    Code code; Oracle orc; int d = 0, nb = 0;
    std::vector<std::array<u64,256>> keys;  // per block: key of local pattern E
    std::vector<std::array<u8,256>> mub;    // mu(key_b(E))          (exact; <= 4)
    std::vector<std::array<u8,256>> eta;    // min(mu(key_b(E) ^ 1), d)  (exact)
};
static void make_model(Model& m, int d, const std::string& file, int threads) {
    m.code = make_code(d, file); m.d = d; m.orc.c = &m.code;
    m.orc.L.build(m.code, 5);
    m.nb = int(m.code.w8.size());
    m.keys.resize(m.nb); m.mub.resize(m.nb); m.eta.resize(m.nb);
    for (int b = 0; b < m.nb; ++b) for (u32 E = 0; E < 256; ++E) m.keys[b][E] = embed_key(m.code, m.code.w8[b], E);
    std::atomic<int> next{0}; std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) pool.emplace_back([&] {
        for (int i; (i = next++) < m.nb * 256;) {
            int b = i / 256, E = i % 256;
            int w = m.orc.L.get(m.keys[b][E]); if (w == 255) die("pattern key not in leader table");
            m.mub[b][E] = u8(w);
            m.eta[b][E] = u8(std::min(m.orc.mu_val(m.keys[b][E] ^ 1, d - 1), d));
        }
    });
    for (auto& th : pool) th.join();
}

// ------------------------------------------------------------------ search
struct Move { u64 key; u8 cost, gain, E; };
struct PatWit { int nb = 0; int block[12]; int E[12]; u64 fixed = 0; int fixed_w = 0; };
struct Scratch { std::vector<std::vector<Move>> moves; std::vector<int> sufG; int chosenB[12], chosenE[12]; long nodes = 0, oracle = 0; };

struct Res { int minw = 0, sb = 0; long nodes = 0; PatWit wit; };

// Exact minimum bad-set weight of a toll table, capped at Wmax + 1 (Wmax = d - 1 by default).
// first_only: stop at the first bad set of size <= Wmax (verdict mode).
static Res check_table(const Model& m, const Table& t, Scratch& sc, int Wmax, bool first_only) {
    Res res; int best = Wmax + 1;
    const Oracle& O = m.orc;
    PatWit& w = res.wit;
    if (O.L.mu1 < best) { best = O.L.mu1; w.nb = 0; w.fixed = 1; w.fixed_w = best; }   // data-only logical
    for (int b = 0; b < m.nb; ++b) for (int E = 1; E < 256; ++E) {
        int v = int(t[E]) + int(m.eta[b][E]);
        if (v < best) { best = v; w.nb = 1; w.block[0] = b; w.E[0] = E; w.fixed = m.keys[b][E] ^ 1; w.fixed_w = m.eta[b][E]; }
    }
    res.sb = best;
    if (first_only && best <= Wmax) { res.minw = best; return res; }
    sc.moves.assign(m.nb, {}); sc.sufG.assign(m.nb + 1, 0);
    for (int b = 0; b < m.nb; ++b) {
        auto& mv = sc.moves[b];
        for (int E = 1; E < 256; ++E) {
            int c = t[E]; if (c >= best) continue;
            if (c >= m.mub[b][E]) continue;               // dominated (Lemma dominance)
            mv.push_back({m.keys[b][E], u8(c), u8(m.mub[b][E] - c), u8(E)});
        }
        std::sort(mv.begin(), mv.end(), [](const Move& a, const Move& b) { return a.key != b.key ? a.key < b.key : a.cost < b.cost; });
        size_t k = 0; for (size_t i = 0; i < mv.size(); ++i) if (k == 0 || mv[k-1].key != mv[i].key) mv[k++] = mv[i];
        mv.resize(k);
    }
    for (int b = m.nb - 1; b >= 0; --b) { int G = 0; for (auto& mv : sc.moves[b]) G = std::max(G, int(mv.gain)); sc.sufG[b] = sc.sufG[b + 1] + G; }
    long nodes = 0; bool stop = false;
    const int maxdeg = m.code.maxdeg, cap = O.L.cap;
    // node: blocks < j decided, chosen moves have key-sum u and cost c, depth = number of chosen moves
    auto dfs = [&](auto&& self, int j, u64 u, int c, int depth) -> void {
        for (int jj = j; jj < m.nb && !stop; ++jj) {
            for (const Move& mv : sc.moves[jj]) {
                const int nc = c + mv.cost;
                if (nc >= best) continue;
                const u64 x = u ^ mv.key, v = x ^ 1;
                ++nodes;
                sc.chosenB[depth] = jj; sc.chosenE[depth] = mv.E;
                // lower bound lb <= mu(v), exact if `exact`
                int lb; bool exact = false;
                if (v == 0) { lb = 0; exact = true; }
                else if ((v >> 1) == 0) {                       // v = lambda: mu1 is exact if <= 2 cap, otherwise mu(lambda) >= 2 cap + 1
                    if (O.L.mu1 <= 2 * cap) { lb = O.L.mu1; exact = true; } else lb = 2 * cap + 1;
                }
                else {
                    lb = (__builtin_popcountll(v >> 1) + maxdeg - 1) / maxdeg;
                    if (lb <= cap) { int wv = O.L.get(v); if (wv != 255) { lb = wv; exact = true; } else lb = cap + 1; }
                }
                const int R = best - 1 - nc;  // an improvement needs mu(v) <= R
                if (lb <= R) {
                    int val = -1;
                    if (exact) val = lb;
                    else { ++sc.oracle; if (O.mu_le(v, R)) val = O.mu_val(v, R); }
                    if (val >= 0 && val <= R) {
                        best = nc + val;
                        w.nb = depth + 1; for (int i = 0; i <= depth; ++i) { w.block[i] = sc.chosenB[i]; w.E[i] = sc.chosenE[i]; }
                        w.fixed = v; w.fixed_w = val;
                        if (first_only) { stop = true; return; }
                    }
                }
                // admissible bound: any extension by moves of later blocks has total
                //   >= nc + mu(v) - sum_{b > jj} G_b   (subadditivity of mu; G_b = largest gain mu(key) - cost in block b)
                if (jj + 1 < m.nb && nc + lb - sc.sufG[jj + 1] < best) self(self, jj + 1, x, nc, depth + 1);
                if (stop) return;
            }
        }
    };
    dfs(dfs, 0, 0, 0, 0);
    res.minw = best; res.nodes = nodes; sc.nodes += nodes;
    return res;
}

// ------------------------------------------------------------------ explicit witness
static std::string concretize(const Model& m, const std::string& P, const Perm& pi, const PatWit& w, int& count) {
    const Code& c = m.code; std::string out; count = 0;
    std::vector<int> S;
    if (!m.orc.mu_set(w.fixed, w.fixed_w, S)) die("witness: data part not found");
    std::sort(S.begin(), S.end());
    for (int q : S) { out += " q" + std::to_string(q); ++count; }
    Table base; std::array<uint16_t,256> arg{}; base_kappa(P, base, &arg);
    u8 tm[256]; time_of(pi, tm);
    for (int i = 0; i < w.nb; ++i) {
        int row = c.w8[w.block[i]]; u32 Y = arg[tm[w.E[i]]]; u32 flags = 0;
        for (int pos = 0; pos < 12; ++pos) if (Y >> pos & 1) {
            for (int k = pos; k < 12; ++k) if (P[k] != 'D') flags ^= 1u << (P[k] - '1');
            out += " g" + std::to_string(row) + "." + std::to_string(pos); ++count;
        }
        for (int k = 0; k < 2; ++k) if (flags >> k & 1) { out += " f" + std::to_string(row) + "." + std::to_string(k); ++count; }
    }
    return out;
}

template <class F> static void parallel_for(long n, int threads, F f) {
    std::atomic<long> next{0}; std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) pool.emplace_back([&, t] { for (long i; (i = next++) < n;) f(i, t); });
    for (auto& th : pool) th.join();
}
static Perm parse_perm(const std::string& s) {
    Perm p{}; int seen = 0; if (s.size() != 8) die("bad pi " + s);
    for (int k = 0; k < 8; ++k) { int v = s[k] - '0'; if (v < 0 || v > 7 || (seen >> v & 1)) die("bad pi " + s); p[k] = u8(v); seen |= 1 << v; }
    return p;
}
static std::string perm_str(const Perm& p) { std::string s; for (u8 x : p) s += char('0' + x); return s; }

int main(int argc, char** argv) {
    int d = 0, threads = 1, Wmax = -1; std::string list, codefile, out, mode = "list"; bool first_only = false, witness = false, stream = false;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i]; auto next = [&]() -> std::string { if (i + 1 >= argc) die("missing value"); return argv[++i]; };
        if (a == "--distance") d = std::stoi(next()); else if (a == "--threads") threads = std::max(1, std::stoi(next()));
        else if (a == "--list") list = next(); else if (a == "--code") codefile = next(); else if (a == "--out") out = next();
        else if (a == "--max-weight") Wmax = std::stoi(next()); else if (a == "--verdict-only") first_only = true;
        else if (a == "--witness") witness = true; else if (a == "--sweep") mode = "sweep"; else if (a == "--profiles") mode = "profiles";
        else if (a == "--dump-code") mode = "dump"; else if (a == "--stream") stream = true; else die("unknown argument " + a);
    }
    if (d != 5 && d != 7 && d != 9 && d != 11 && codefile.empty()) die("--distance 5|7|9|11");
    double t0 = now_s();
    Model m; make_model(m, d, codefile, threads);
    if (Wmax < 0) Wmax = d - 1;
    if (Wmax > 2 * m.orc.L.cap && m.code.logical.empty()) die("--max-weight above 2 cap needs a logical representative");
    double t_model = now_s() - t0;
    const Code& c = m.code;
    fprintf(stderr, "{\"tool\": \"kdp11\", \"distance\": %d, \"n\": %d, \"r\": %d, \"blocks\": %d, \"leader_entries\": %ld, \"mu_lambda\": %d, \"time_model_s\": %.2f}\n",
            d, c.n, c.r, m.nb, m.orc.L.entries, m.orc.L.mu1, t_model);
    if (mode == "dump") { printf("%d %d\n", c.n, c.r); for (auto& row : c.checks) { for (size_t k = 0; k < row.size(); ++k) printf(k ? " %d" : "%d", row[k]); printf("\n"); } return 0; }
    if (mode == "profiles") {  // per block: row, then eta[E] for E = 0..255, then mu(key_b(E))
        for (int b = 0; b < m.nb; ++b) {
            printf("block %d row %d eta", b, c.w8[b]); for (int E = 0; E < 256; ++E) printf(" %d", m.eta[b][E]); printf("\n");
            printf("block %d row %d mu", b, c.w8[b]); for (int E = 0; E < 256; ++E) printf(" %d", m.mub[b][E]); printf("\n");
        }
        return 0;
    }
    auto P = all_placements(); if (P.size() != 954) die("placement count");
    std::map<std::string,int> pid; for (size_t i = 0; i < P.size(); ++i) pid[P[i]] = int(i);
    std::vector<Table> base(P.size()); for (size_t i = 0; i < P.size(); ++i) base_kappa(P[i], base[i], nullptr);
    FILE* fo = out.empty() ? stdout : fopen(out.c_str(), "w"); if (!fo) die("cannot open output");
    if (mode == "list") {
        std::ifstream in(list); if (!in) die("cannot open " + list);
        std::vector<std::pair<int,Perm>> sch; std::string line;
        while (std::getline(in, line)) { if (line.empty()) continue; std::string a = line.substr(0, 12), b = line.substr(13, 8); if (!pid.count(a)) die("bad placement " + a); sch.push_back({pid[a], parse_perm(b)}); }
        std::vector<Table> tabs(sch.size()); for (size_t i = 0; i < sch.size(); ++i) permute_table(base[sch[i].first], sch[i].second, tabs[i]);
        std::vector<int> order(sch.size()); for (size_t i = 0; i < order.size(); ++i) order[i] = int(i);
        std::sort(order.begin(), order.end(), [&](int x, int y) { return tabs[x] < tabs[y]; });
        std::vector<int> uniq; for (size_t i = 0; i < order.size(); ++i) if (i == 0 || tabs[order[i]] != tabs[order[i-1]]) uniq.push_back(int(i));
        std::vector<Res> res(uniq.size()); std::vector<Scratch> scr(threads);
        double t1 = now_s();
        parallel_for(long(uniq.size()), threads, [&](long u, int tid) { res[u] = check_table(m, tabs[order[uniq[u]]], scr[tid], Wmax, first_only); });
        double tcheck = now_s() - t1;
        std::vector<int> ridx(sch.size());
        for (size_t u = 0; u < uniq.size(); ++u) { size_t end = u + 1 < uniq.size() ? size_t(uniq[u + 1]) : order.size(); for (size_t i = uniq[u]; i < end; ++i) ridx[order[i]] = int(u); }
        std::map<int,long> hist, hist_sb, hist_nb; long nvalid = 0, nodes = 0, maxnodes = 0, oracle = 0;
        for (auto& r : res) { nodes += r.nodes; maxnodes = std::max(maxnodes, r.nodes); }
        for (auto& s : scr) oracle += s.oracle;
        for (size_t i = 0; i < sch.size(); ++i) {
            const Res& r = res[ridx[i]];
            ++hist[r.minw]; ++hist_sb[r.sb]; nvalid += r.minw > Wmax;
            std::string l = P[sch[i].first] + " " + perm_str(sch[i].second);
            if (r.minw > Wmax) l += " VALID";
            else {
                ++hist_nb[r.wit.nb];
                l += " BAD " + std::to_string(r.minw);
                if (witness) { int cnt; std::string ws = concretize(m, P[sch[i].first], sch[i].second, r.wit, cnt); if (cnt > r.minw || cnt == 0) die("witness larger than claimed"); l += ws; }
            }
            fprintf(fo, "%s\n", l.c_str());
        }
        fprintf(stderr, "{\"mode\": \"list\", \"distance\": %d, \"max_weight\": %d, \"n_schedules\": %zu, \"distinct_tables\": %zu, \"n_valid\": %ld, \"min_weight_histogram\": {", d, Wmax, sch.size(), uniq.size(), nvalid);
        bool f = true; for (auto& [k, v] : hist) { fprintf(stderr, "%s\"%s%d\": %ld", f ? "" : ", ", k > Wmax ? ">=" : "", k, v); f = false; }
        fprintf(stderr, "}, \"single_block_min_histogram\": {"); f = true; for (auto& [k, v] : hist_sb) { fprintf(stderr, "%s\"%s%d\": %ld", f ? "" : ", ", k > Wmax ? ">=" : "", k, v); f = false; }
        fprintf(stderr, "}, \"witness_blocks_histogram\": {"); f = true; for (auto& [k, v] : hist_nb) { fprintf(stderr, "%s\"%d\": %ld", f ? "" : ", ", k, v); f = false; }
        fprintf(stderr, "}, \"dfs_nodes\": %ld, \"dfs_nodes_max\": %ld, \"oracle_branch_calls\": %ld, \"exact_minimum\": %s, \"threads\": %d, \"time_check_s\": %.2f}\n",
                nodes, maxnodes, oracle, first_only ? "false" : "true", threads, tcheck);
        return 0;
    }
    // ---- sweep over the full 954 x 8! space
    std::vector<Perm> perms(NPERM); for (int i = 0; i < NPERM; ++i) perms[i] = lehmer_unrank(i);
    std::vector<std::array<u8,256>> tmall(NPERM); for (int i = 0; i < NPERM; ++i) time_of(perms[i], tmall[i].data());
    std::vector<std::array<long,16>> hsb(threads); for (auto& h : hsb) h.fill(0);
    std::vector<std::vector<u32>> surv(P.size());
    double t1 = now_s();
    parallel_for(long(P.size()), threads, [&](long p, int tid) {
        Table t;
        for (int r = 0; r < NPERM; ++r) {
            const u8* tm = tmall[r].data(); for (int E = 0; E < 256; ++E) t[E] = base[p][tm[E]];
            int best = std::min(m.orc.L.mu1, d);
            for (int b = 0; b < m.nb; ++b) { const u8* e = m.eta[b].data(); int mn = 255; for (int E = 0; E < 256; ++E) { int v = t[E] + e[E]; mn = v < mn ? v : mn; } best = std::min(best, mn); }
            ++hsb[tid][best];
            if (best >= d) surv[p].push_back(u32(r));
        }
    });
    double t_sb = now_s() - t1;
    std::vector<std::pair<int,int>> sv; for (size_t p = 0; p < P.size(); ++p) for (u32 r : surv[p]) sv.push_back({int(p), int(r)});
    std::vector<Table> tabs(sv.size()); for (size_t i = 0; i < sv.size(); ++i) permute_table(base[sv[i].first], perms[sv[i].second], tabs[i]);
    std::vector<int> order(sv.size()); for (size_t i = 0; i < order.size(); ++i) order[i] = int(i);
    std::sort(order.begin(), order.end(), [&](int x, int y) { return tabs[x] < tabs[y]; });
    std::vector<int> uniq; for (size_t i = 0; i < order.size(); ++i) if (i == 0 || tabs[order[i]] != tabs[order[i-1]]) uniq.push_back(int(i));
    std::vector<Res> res(uniq.size()); std::vector<Scratch> scr(threads);
    t1 = now_s();
    parallel_for(long(uniq.size()), threads, [&](long u, int tid) { res[u] = check_table(m, tabs[order[uniq[u]]], scr[tid], d - 1, false); });
    double t_dfs = now_s() - t1;
    std::vector<int> ridx(sv.size());
    for (size_t u = 0; u < uniq.size(); ++u) { size_t end = u + 1 < uniq.size() ? size_t(uniq[u + 1]) : order.size(); for (size_t i = uniq[u]; i < end; ++i) ridx[order[i]] = int(u); }
    long nvalid = 0, nodes = 0, maxnodes = 0; std::map<int,long> hsurv;
    for (auto& r : res) { nodes += r.nodes; maxnodes = std::max(maxnodes, r.nodes); }
    for (size_t i = 0; i < sv.size(); ++i) {
        const Res& r = res[ridx[i]]; ++hsurv[r.minw];
        if (r.minw >= d) { ++nvalid; if (!stream) fprintf(fo, "%s %s\n", P[sv[i].first].c_str(), perm_str(perms[sv[i].second]).c_str()); }
    }
    if (stream) {
        // Witness stream for the independent checker: one line per schedule of the 954 x 8! space,
        // "<P> <pi> V" or "<P> <pi> W <faults>" (an explicit bad set of < d faults).
        // Single-block violations: data part S[b][E] (a minimum data set with key key_b(E) + lambda,
        // computed once per (b, E)) plus a cheapest realisation of E in the gadget of block b.
        std::vector<std::vector<std::string>> Sdata(m.nb, std::vector<std::string>(256));
        std::vector<std::array<int,256>> Scount(m.nb);
        for (int b = 0; b < m.nb; ++b) for (int E = 1; E < 256; ++E) {
            Scount[b][E] = -1;
            if (m.eta[b][E] >= d) continue;
            std::vector<int> S; if (!m.orc.mu_set(m.keys[b][E] ^ 1, m.eta[b][E], S)) die("stream: data set not found");
            std::sort(S.begin(), S.end()); Scount[b][E] = int(S.size());
            for (int q : S) Sdata[b][E] += " q" + std::to_string(q);
        }
        std::map<std::pair<int,int>, int> surv_idx; for (size_t i = 0; i < sv.size(); ++i) surv_idx[sv[i]] = int(i);
        std::vector<std::string> buf(P.size()); std::atomic<long> errors{0}; std::vector<std::array<long,16>> hw(threads); for (auto& h : hw) h.fill(0);
        const int batch = std::max(1, threads) * 2;
        for (int lo = 0; lo < int(P.size()); lo += batch) {
            int hi = std::min(int(P.size()), lo + batch);
            parallel_for(hi - lo, threads, [&](long ii, int tid) {
                int p = lo + int(ii); std::string& o = buf[p]; o.reserve(size_t(NPERM) * 72);
                std::array<uint16_t,256> arg{}; Table bt; base_kappa(P[p], bt, &arg);
                Table t;
                for (int r = 0; r < NPERM; ++r) {
                    const u8* tm = tmall[r].data(); for (int E = 0; E < 256; ++E) t[E] = base[p][tm[E]];
                    o += P[p]; o += ' '; o += perm_str(perms[r]);
                    int best = d, bb = -1, bE = -1;
                    for (int b = 0; b < m.nb; ++b) { const u8* e = m.eta[b].data(); for (int E = 1; E < 256; ++E) { int v = t[E] + e[E]; if (v < best) { best = v; bb = b; bE = E; } } }
                    if (bb < 0) {
                        auto it = surv_idx.find({p, r}); if (it == surv_idx.end()) die("stream: survivor bookkeeping");
                        const Res& rr = res[ridx[it->second]];
                        if (rr.minw >= d) { o += " V\n"; continue; }
                        int cnt; o += " W"; o += concretize(m, P[p], perms[r], rr.wit, cnt); o += '\n';
                        if (cnt >= d || cnt == 0) ++errors; ++hw[tid][std::min(cnt, 15)];
                        continue;
                    }
                    o += " W"; o += Sdata[bb][bE];
                    int cnt = Scount[bb][bE]; int row = c.w8[bb]; u32 Y = arg[tm[bE]], flags = 0;
                    for (int pos = 0; pos < 12; ++pos) if (Y >> pos & 1) {
                        for (int k = pos; k < 12; ++k) if (P[p][k] != 'D') flags ^= 1u << (P[p][k] - '1');
                        o += " g"; o += std::to_string(row); o += '.'; o += std::to_string(pos); ++cnt;
                    }
                    for (int k = 0; k < 2; ++k) if (flags >> k & 1) { o += " f"; o += std::to_string(row); o += '.'; o += std::to_string(k); ++cnt; }
                    o += '\n';
                    if (cnt != best) ++errors;
                    ++hw[tid][std::min(cnt, 15)];
                }
            });
            for (int p = lo; p < hi; ++p) { fwrite(buf[p].data(), 1, buf[p].size(), fo); std::string().swap(buf[p]); }
        }
        fflush(fo);
        std::array<long,16> HW{}; HW.fill(0); for (auto& h : hw) for (int k = 0; k < 16; ++k) HW[k] += h[k];
        fprintf(stderr, "{\"mode\": \"witness-stream\", \"internal_errors\": %ld, \"witness_size_histogram\": {", errors.load());
        bool ff = true; for (int k = 0; k < 16; ++k) if (HW[k]) { fprintf(stderr, "%s\"%d\": %ld", ff ? "" : ", ", k, HW[k]); ff = false; }
        fprintf(stderr, "}}\n");
        if (errors) return 3;
    }
    std::array<long,16> H{}; H.fill(0); for (auto& h : hsb) for (int k = 0; k < 16; ++k) H[k] += h[k];
    fprintf(stderr, "{\"mode\": \"sweep\", \"distance\": %d, \"n_schedules\": %ld, \"single_block_min_histogram\": {", d, long(P.size()) * NPERM);
    bool f = true; for (int k = 0; k < 16; ++k) if (H[k]) { fprintf(stderr, "%s\"%d\": %ld", f ? "" : ", ", k, H[k]); f = false; }
    fprintf(stderr, "}, \"single_block_survivors\": %zu, \"survivor_distinct_tables\": %zu, \"survivor_min_weight_histogram\": {", sv.size(), uniq.size());
    f = true; for (auto& [k, v] : hsurv) { fprintf(stderr, "%s\"%d\": %ld", f ? "" : ", ", k, v); f = false; }
    fprintf(stderr, "}, \"n_valid\": %ld, \"dfs_nodes\": %ld, \"dfs_nodes_max\": %ld, \"threads\": %d, \"time_single_block_s\": %.2f, \"time_dfs_s\": %.2f}\n",
            nvalid, nodes, maxnodes, threads, t_sb, t_dfs);
    return 0;
}
