// certcheck.cpp -- independent certificate checker for two-flag schedules on the
// 4.8.8 color codes D5, D7, D9.
//
// This program shares NO code with the `twoflag` package.  Everything it needs
// is rebuilt here from the problem statement:
//   * the check supports of the codes (and a validation that they define a
//     self-dual CSS code with k = 1, n odd, even-weight checks);
//   * the 954 canonical two-flag placements and the Lehmer rank of pi;
//   * the fault columns, obtained by propagating an X fault CNOT by CNOT.
//
// The fault model (X sector, one noisy round, perfect later syndrome readout):
//   q<i>        X error on data qubit i: data effect {i}.
//   f<row>.<k>  flipped measurement of flag k of check `row` (k = 0 for a
//               weight-4 check; k = 0 / 1 for the flag labelled '1' / '2' in the
//               canonical placement string of a weight-8 check).
//   g<row>.<p>  X error on the syndrome ancilla of check `row` just before its
//               event p (0-based position in the gadget's CNOT sequence).  The
//               ancilla is the control of every CNOT, so the X is copied onto the
//               target of every event p, p+1, ..., end (data or flag qubit).
// Gadgets: a weight-4 check runs  d0 F d1 d2 F d3  (support order, one flag F);
// a weight-8 check with schedule (placement P, pi) runs the 12 events of P in
// order, where the g-th 'D' targets support[pi[g]] and '1'/'2' target flag 0/1.
// A set of faults is BAD if its combined effect has zero syndrome (every check
// overlaps the data error evenly), zero flags (every flag flipped an even number
// of times) and odd data parity (the code has k = 1, n odd and even-weight
// checks, so a zero-syndrome X error is a nontrivial logical iff it has odd
// weight).  A schedule preserves distance d iff no bad set of < d faults exists.
//
// Input stream (stdin), one line per schedule:
//   <placement> <pi> V                  claim: no bad set of < d faults
//   <placement> <pi> W <tok> <tok> ...  claim: the listed faults form a bad set
// <placement> is a canonical 12-character string over 'D','1','2' and <pi> the
// 8 digits pi[0..7].  certcheck
//   (a) verifies every witness by direct XOR of its fault effects;
//   (b) re-proves every V claim by its own exhaustive meet-in-the-middle search;
//   (c) checks that every (placement, pi) of the 954 x 8! space occurs exactly once.
// It prints a JSON summary and exits 0 iff everything verified.
//
// With --defer-exhaustive, step (b) is skipped and the VALID claims are only
// written (sorted) to --valid-out, to be re-proved with --check-list in shards.
//
// Other modes:
//   certcheck --self-test
//   certcheck --distance d --check-list FILE   (lines "<placement> <pi>"; prints
//             "<placement> <pi> VALID" or "<placement> <pi> BAD <witness>")
//   certcheck --distance d --check-list FILE --max-weight W   (W in [1, 8]:
//             VALID iff no bad set of at most W faults; default W = d - 1.
//             Used to certify exact minimum bad-set weights as lower bounds.)
//
// Build: clang++ -std=c++20 -O3 -o certcheck certcheck.cpp
#include <algorithm>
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
#include <string>
#include <thread>
#include <vector>

using u8 = uint8_t;
using u32 = uint32_t;
using u64 = uint64_t;

static constexpr int N_EVENTS = 12;   // CNOTs of a weight-8 two-flag gadget
static constexpr int N_PERM = 40320;  // 8!
static const char* VERSION = "certcheck 1.1";

static double now_s() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
[[noreturn]] static void die(const std::string& msg) {
    fprintf(stderr, "certcheck: %s\n", msg.c_str());
    exit(2);
}

// =====================================================================  SHA-256
// FIPS 180-4.  Used to fingerprint the input stream and the sorted valid list.
struct Sha256 {
    u32 h[8];
    u64 total = 0;
    u8 buf[64];
    size_t used = 0;
    Sha256() {
        static const u32 init[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                                    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
        memcpy(h, init, sizeof h);
    }
    static u32 rotr(u32 x, int n) { return (x >> n) | (x << (32 - n)); }
    void block(const u8* p) {
        static const u32 K[64] = {
            0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
            0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
            0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
            0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
            0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
            0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
            0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
            0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
        u32 w[64];
        for (int i = 0; i < 16; ++i)
            w[i] = u32(p[4 * i]) << 24 | u32(p[4 * i + 1]) << 16 | u32(p[4 * i + 2]) << 8 | u32(p[4 * i + 3]);
        for (int i = 16; i < 64; ++i) {
            u32 s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
            u32 s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        u32 a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], hh = h[7];
        for (int i = 0; i < 64; ++i) {
            u32 t1 = hh + (rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i];
            u32 t2 = (rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
            hh = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
    }
    void update(const void* data, size_t n) {
        const u8* p = static_cast<const u8*>(data);
        total += n;
        if (used) {
            size_t take = std::min(n, 64 - used);
            memcpy(buf + used, p, take); used += take; p += take; n -= take;
            if (used == 64) { block(buf); used = 0; }
        }
        for (; n >= 64; p += 64, n -= 64) block(p);
        if (n) { memcpy(buf, p, n); used = n; }
    }
    std::string hex() {
        u64 bits = total * 8;
        u8 pad = 0x80;
        update(&pad, 1);
        u8 zero = 0;
        while (used != 56) update(&zero, 1);
        u8 len[8];
        for (int i = 0; i < 8; ++i) len[i] = u8(bits >> (56 - 8 * i));
        update(len, 8);
        char out[65];
        for (int i = 0; i < 8; ++i) snprintf(out + 8 * i, 9, "%08x", h[i]);
        return out;
    }
};

// =====================================================================  codes
// Check supports of the 4.8.8 color codes, rows in a fixed order.  For a
// weight-8 check, "local index i" means the i-th listed qubit.
static std::vector<std::vector<int>> supports(int d, int& n) {
    const std::vector<std::vector<int>> d7 = {
        {0, 1, 2, 3}, {0, 2, 4, 5}, {2, 3, 5, 6, 9, 10, 14, 15}, {4, 5, 8, 9},
        {8, 9, 13, 14, 19, 20, 26, 27}, {6, 7, 10, 11}, {10, 11, 15, 16, 21, 22, 28, 29},
        {7, 11, 16, 17}, {14, 15, 20, 21}, {12, 13, 18, 19}, {12, 18, 24, 25},
        {16, 17, 22, 23}, {18, 19, 25, 26}, {20, 21, 27, 28}, {22, 23, 29, 30}};
    if (d == 5) {
        n = 17;
        return {{0, 1, 2, 3}, {0, 2, 4, 5}, {4, 5, 8, 9}, {8, 9, 12, 13}, {7, 11, 15, 16},
                {6, 7, 10, 11}, {10, 11, 14, 15}, {2, 3, 5, 6, 9, 10, 13, 14}};
    }
    if (d == 7) { n = 31; return d7; }
    if (d == 9) {
        n = 49;
        std::vector<std::vector<int>> rows(d7.begin(), d7.begin() + 12);
        const std::vector<std::vector<int>> rest = {
            {18, 19, 25, 26, 33, 34, 41, 42}, {20, 21, 27, 28, 35, 36, 43, 44},
            {22, 23, 29, 30, 37, 38, 45, 46}, {24, 25, 32, 33}, {28, 29, 36, 37},
            {26, 27, 34, 35}, {30, 31, 38, 39}, {32, 33, 40, 41}, {36, 37, 44, 45},
            {34, 35, 42, 43}, {38, 39, 46, 47}, {31, 39, 47, 48}};
        rows.insert(rows.end(), rest.begin(), rest.end());
        return rows;
    }
    die("unsupported distance " + std::to_string(d) + " (choose 5, 7 or 9)");
}

// =====================================================================  model
// A fault column is packed as  key = parity | syndrome << 1 | flags << (1 + r).
// A set of faults is bad iff the XOR of its keys is exactly 1.
struct Model {
    int d = 0, n = 0, r = 0, nflags = 0;
    std::vector<std::vector<int>> rows;
    std::vector<u64> rowmask;    // data-qubit mask of each check
    std::vector<int> flag_base;  // first global flag bit of each check
    std::vector<int> w8;         // rows of weight 8 (two-flag blocks)

    u64 data_key(u64 data_mask) const {
        u64 syn = 0;
        for (int i = 0; i < r; ++i) syn |= u64(__builtin_popcountll(data_mask & rowmask[i]) & 1) << i;
        return u64(__builtin_popcountll(data_mask) & 1) | syn << 1;
    }
    u64 flag_bit(int row, int k) const { return u64(1) << (1 + r + flag_base[row] + k); }
};

// One CNOT of a gadget: target is a data qubit or flag k of the gadget's check.
struct Event { bool is_flag; int target; };

static int gf2_rank(std::vector<u64> v) {
    int rank = 0;
    for (int bit = 63; bit >= 0; --bit) {
        auto it = std::find_if(v.begin(), v.end(), [&](u64 x) { return x >> bit & 1; });
        if (it == v.end()) continue;
        u64 p = *it; v.erase(it); ++rank;
        for (auto& x : v) if (x >> bit & 1) x ^= p;
    }
    return rank;
}

static Model make_model(int d) {
    Model m; m.d = d;
    m.rows = supports(d, m.n);
    m.r = int(m.rows.size());
    int f = 0;
    for (int i = 0; i < m.r; ++i) {
        const auto& s = m.rows[i];
        if (s.size() != 4 && s.size() != 8) die("check of unexpected weight");
        u64 mask = 0;
        for (int q : s) {
            if (q < 0 || q >= m.n || (mask >> q & 1)) die("bad support");
            mask |= u64(1) << q;
        }
        m.rowmask.push_back(mask);
        m.flag_base.push_back(f);
        f += s.size() == 4 ? 1 : 2;
        if (s.size() == 8) m.w8.push_back(i);
    }
    m.nflags = f;
    if (1 + m.r + m.nflags > 64) die("key does not fit in 64 bits");
    // Self-dual CSS code with k = 1: even overlaps (X and Z checks commute), even
    // weights, n odd and n - 2 rank = 1.  Then ker H = rowspace + {0, 1^n} and the
    // nontrivial zero-syndrome X errors are exactly the odd-weight ones.
    for (int i = 0; i < m.r; ++i)
        for (int j = 0; j < m.r; ++j)
            if (__builtin_popcountll(m.rowmask[i] & m.rowmask[j]) & 1) die("checks do not commute");
    if (m.n % 2 != 1) die("n must be odd");
    if (m.n - 2 * gf2_rank(m.rowmask) != 1) die("code does not encode exactly one qubit");
    return m;
}

// ===================================================================  placements
// Canonical admissible placements: 12 characters, eight 'D', two '1', two '2';
// each flag's two CNOTs enclose at least one data CNOT; the first flag character
// is '1' (flag labels are interchangeable).  Index = rank in sorted order.
static bool admissible_canonical(const std::string& s) {
    if (s.size() != N_EVENTS) return false;
    int nd = 0, n1 = 0, n2 = 0;
    for (char c : s) { nd += c == 'D'; n1 += c == '1'; n2 += c == '2'; }
    if (nd != 8 || n1 != 2 || n2 != 2) return false;
    if (s[s.find_first_of("12")] != '1') return false;
    for (char fl : {'1', '2'}) {
        size_t a = s.find(fl), b = s.find(fl, a + 1);
        bool has_data = false;
        for (size_t i = a + 1; i < b; ++i) has_data |= s[i] == 'D';
        if (!has_data) return false;
    }
    return true;
}

static std::vector<std::string> enumerate_placements() {
    std::vector<std::string> out;
    // all 3^12 strings over {1,2,D}, filtered (531441 candidates, instant)
    std::string s(N_EVENTS, 'D');
    const char alphabet[3] = {'1', '2', 'D'};
    for (int code = 0; code < 531441; ++code) {
        int x = code;
        for (int i = N_EVENTS - 1; i >= 0; --i) { s[i] = alphabet[x % 3]; x /= 3; }
        if (admissible_canonical(s)) out.push_back(s);
    }
    std::sort(out.begin(), out.end());
    return out;
}

// Lexicographic rank of a permutation of 0..7 (Lehmer code).
static int lehmer_rank(const int* pi) {
    static const int fact[8] = {5040, 720, 120, 24, 6, 2, 1, 1};
    int r = 0;
    for (int i = 0; i < 8; ++i) {
        int smaller = 0;
        for (int j = i + 1; j < 8; ++j) smaller += pi[j] < pi[i];
        r += smaller * fact[i];
    }
    return r;
}

// =====================================================================  schedule
struct Schedule {
    int pidx = -1;  // index in the sorted placement list
    int pi[8];
    std::vector<std::vector<Event>> gadget;  // per check row: its CNOT sequence
};

static std::vector<Event> weight4_events(const Model& m, int row) {
    const auto& s = m.rows[row];
    return {{false, s[0]}, {true, 0}, {false, s[1]}, {false, s[2]}, {true, 0}, {false, s[3]}};
}

static std::vector<Event> weight8_events(const Model& m, int row, const std::string& P, const int* pi) {
    std::vector<Event> ev;
    int g = 0;
    for (char c : P) {
        if (c == 'D') ev.push_back({false, m.rows[row][pi[g++]]});
        else ev.push_back({true, c - '1'});
    }
    return ev;
}

static void build_schedule(const Model& m, const std::string& P, Schedule& s) {
    s.gadget.assign(m.r, {});
    for (int row = 0; row < m.r; ++row)
        s.gadget[row] = m.rows[row].size() == 4 ? weight4_events(m, row) : weight8_events(m, row, P, s.pi);
}

// Effect of an X fault on the ancilla of `row` just before event p: propagate
// through the CNOTs one at a time (the ancilla is the control of each CNOT).
static u64 ancilla_fault_key(const Model& m, const Schedule& s, int row, int p) {
    // A CNOT maps X on its control to X on control and target, so the ancilla
    // keeps its X and every later CNOT copies it onto that CNOT's target.
    u64 data = 0, flags = 0;
    const auto& ev = s.gadget[row];
    for (size_t k = size_t(p); k < ev.size(); ++k) {
        if (ev[k].is_flag) flags ^= m.flag_bit(row, ev[k].target);
        else data ^= u64(1) << ev[k].target;
    }
    return m.data_key(data) ^ flags;
}

// Every fault column of a schedule, with a printable name.
static void all_columns(const Model& m, const Schedule& s, std::vector<std::pair<u64, std::string>>& cols) {
    cols.clear();
    for (int q = 0; q < m.n; ++q) cols.push_back({m.data_key(u64(1) << q), "q" + std::to_string(q)});
    for (int row = 0; row < m.r; ++row) {
        int nf = m.rows[row].size() == 4 ? 1 : 2;
        for (int k = 0; k < nf; ++k)
            cols.push_back({m.flag_bit(row, k), "f" + std::to_string(row) + "." + std::to_string(k)});
        for (int p = 0; p < int(s.gadget[row].size()); ++p)
            cols.push_back({ancilla_fault_key(m, s, row, p), "g" + std::to_string(row) + "." + std::to_string(p)});
    }
}

// =====================================================================  exhaustive search
// Claim: no bad set of fewer than d faults.  Let h = (d-1)/2.  Deduplicate the
// columns by key and drop zero keys (a minimal bad set never contains a zero
// column or two faults with equal keys: removing them keeps the XOR equal to 1).
// A minimal bad set of size w <= d-1 = 2h therefore consists of distinct keys and
// splits into two parts A, B of sizes <= h with xor(A) ^ xor(B) = 1, i.e. the
// family S = {xor(A) : |A| <= h} contains two values x, x ^ 1.  Conversely two
// such members give the bad set A xor B of size <= 2h < d.  So the claim holds
// iff S has no pair {x, x ^ 1}.  S is bucketed by a hash of x >> 1 (so x and
// x ^ 1 land in the same bucket) and each bucket is checked with a small table.
struct SearchScratch {
    std::vector<u32> count, buf32, table32;
    std::vector<u64> buf;
    long false_alarms = 0;  // schedules whose stage-1 alarms were all spurious
};

template <class F>
static void for_each_subset_xor(const std::vector<u64>& c, int h, F&& f) {
    // Enumerates subsets of size <= h; sizes above 4 are not implemented (d <= 9 needs h <= 4).
    if (h < 0 || h > 4) die("for_each_subset_xor: h must be in [0, 4]");
    const int n = int(c.size());
    f(u64(0));
    for (int i = 0; i < n; ++i) {
        const u64 a = c[i];
        f(a);
        if (h < 2) continue;
        for (int j = i + 1; j < n; ++j) {
            const u64 b = a ^ c[j];
            f(b);
            if (h < 3) continue;
            for (int k = j + 1; k < n; ++k) {
                const u64 e = b ^ c[k];
                f(e);
                if (h < 4) continue;
                for (int l = k + 1; l < n; ++l) f(e ^ c[l]);
            }
        }
    }
}

static u64 n_subsets(u64 n, int h) {
    u64 tot = 0, binom = 1;
    for (int i = 0; i <= h; ++i) { tot += binom; binom = binom * (n - i) / (i + 1); }
    return tot;
}

// Returns true iff S contains a pair {x, x ^ 1}; then *found = the even one.
//
// Implementation (two exact stages, memory-light):
//  1. Every member x of S is put in the bucket given by a hash of x >> 1 (so x
//     and x ^ 1 always share a bucket), stored as a 32-bit fingerprint
//     fp(x) = (31-bit hash of x >> 1) << 1 | parity(x).  A bucket is ALARMED if
//     it holds two fingerprints that differ only in the last bit.  If S has a
//     pair {x, x ^ 1}, its bucket is alarmed.  So if no bucket is alarmed, S has
//     no pair: this is a proof, no probability involved.
//  2. Otherwise S is enumerated again, the exact 64-bit members falling in
//     alarmed buckets are collected, sorted and scanned for x, x ^ 1 (which are
//     adjacent integers).  Spurious alarms (fingerprint collisions) are thus
//     resolved exactly.
static bool find_parity_pair(const std::vector<u64>& c, int h, SearchScratch& sc, u64* found) {
    const u64 total = n_subsets(c.size(), h);
    int bbits = 0;
    while ((total >> bbits) > 4096) ++bbits;
    const u64 nb = u64(1) << bbits;
    auto bucket = [&](u64 x) -> u64 { return bbits ? ((x >> 1) * 0x9E3779B97F4A7C15ull) >> (64 - bbits) : 0; };
    auto fp = [](u64 x) -> u32 {  // never 0: bit 1 is forced to 1
        return ((u32(((x >> 1) * 0xD6E8FEB86659FD93ull) >> 32) | 2u) & ~1u) | u32(x & 1);
    };
    sc.count.assign(nb + 1, 0);
    for_each_subset_xor(c, h, [&](u64 x) { ++sc.count[bucket(x) + 1]; });
    for (u64 b = 0; b < nb; ++b) sc.count[b + 1] += sc.count[b];
    sc.buf32.resize(total);
    {
        std::vector<u32> pos(sc.count.begin(), sc.count.end() - 1);
        for_each_subset_xor(c, h, [&](u64 x) { sc.buf32[pos[bucket(x)]++] = fp(x); });
    }
    std::vector<char> alarm(nb, 0);
    bool any_alarm = false;
    for (u64 b = 0; b < nb; ++b) {
        const u32 lo = sc.count[b], hi = sc.count[b + 1];
        int tbits = 4;
        while ((u64(1) << tbits) < 2 * u64(hi - lo)) ++tbits;
        sc.table32.assign(size_t(1) << tbits, 0u);
        const u32 tmask = (u32(1) << tbits) - 1;
        for (u32 i = lo; i < hi && !alarm[b]; ++i) {
            const u32 x = sc.buf32[i];
            u32 slot = ((x >> 1) * 0x9E3779B9u) >> (32 - tbits);
            for (;; slot = (slot + 1) & tmask) {
                const u32 y = sc.table32[slot];
                if (y == 0) { sc.table32[slot] = x; break; }
                if ((y >> 1) == (x >> 1)) {
                    if (y != x) alarm[b] = 1, any_alarm = true;
                    break;
                }
            }
        }
    }
    if (!any_alarm) return false;
    sc.buf.clear();
    for_each_subset_xor(c, h, [&](u64 x) { if (alarm[bucket(x)]) sc.buf.push_back(x); });
    std::sort(sc.buf.begin(), sc.buf.end());
    for (size_t i = 1; i < sc.buf.size(); ++i) {
        const u64 a = sc.buf[i - 1], b = sc.buf[i];
        if ((a >> 1) == (b >> 1) && a != b) { *found = a; return true; }
    }
    ++sc.false_alarms;
    return false;
}

// Odd bound W = hl + hr with hl = hr + 1 (used by --max-weight).  A minimal bad
// set of size <= W has distinct nonzero keys and splits into A, B with |A| <= hl,
// |B| <= hr; conversely such A, B with xor(A) ^ xor(B) = 1 give the bad set
// A xor B of size <= W.  So: is there a pair {x, x ^ 1} where x is the xor of a
// subset of size <= hl and x ^ 1 the xor of a subset of size <= hr ("small")?
// Same two exact stages as find_parity_pair, with a "small" bit carried along:
// a value reached by several subsets is small iff one of them has size <= hr.
template <class F>
static void for_each_subset_xor_sized(const std::vector<u64>& c, int h, F&& f) {
    if (h < 0 || h > 4) die("for_each_subset_xor_sized: h must be in [0, 4]");
    const int n = int(c.size());
    auto rec = [&](auto&& self, int start, int depth, u64 acc) -> void {
        f(acc, depth);
        if (depth == h) return;
        for (int i = start; i < n; ++i) self(self, i + 1, depth + 1, acc ^ c[i]);
    };
    rec(rec, 0, 0, 0);
}

// Returns true iff such a pair exists; then *xl (from a subset of size <= hl)
// and *xr = *xl ^ 1 (from a subset of size <= hr).
static bool find_parity_pair_odd(const std::vector<u64>& c, int hl, SearchScratch& sc, u64* xl, u64* xr) {
    const int hr = hl - 1;
    const u64 total = n_subsets(c.size(), hl);
    int bbits = 0;
    while ((total >> bbits) > 4096) ++bbits;
    const u64 nb = u64(1) << bbits;
    auto bucket = [&](u64 x) -> u64 { return bbits ? ((x >> 1) * 0x9E3779B97F4A7C15ull) >> (64 - bbits) : 0; };
    // fingerprint: bits 3.. hash of x >> 1, bit 2 = 1 (never 0), bit 1 = small, bit 0 = parity
    auto fp = [](u64 x, bool small) -> u32 {
        return (u32(((x >> 1) * 0xD6E8FEB86659FD93ull) >> 32) & ~7u) | 4u | (small ? 2u : 0u) | u32(x & 1);
    };
    sc.count.assign(nb + 1, 0);
    for_each_subset_xor_sized(c, hl, [&](u64 x, int) { ++sc.count[bucket(x) + 1]; });
    for (u64 b = 0; b < nb; ++b) sc.count[b + 1] += sc.count[b];
    sc.buf32.resize(total);
    {
        std::vector<u32> pos(sc.count.begin(), sc.count.end() - 1);
        for_each_subset_xor_sized(c, hl, [&](u64 x, int sz) { sc.buf32[pos[bucket(x)]++] = fp(x, sz <= hr); });
    }
    std::vector<char> alarm(nb, 0);
    bool any_alarm = false;
    for (u64 b = 0; b < nb; ++b) {
        const u32 lo = sc.count[b], hi = sc.count[b + 1];
        int tbits = 4;
        while ((u64(1) << tbits) < 2 * u64(hi - lo)) ++tbits;
        sc.table32.assign(size_t(1) << tbits, 0u);
        const u32 tmask = (u32(1) << tbits) - 1;
        auto slot_of = [&](u32 id) -> u32 { return (id * 0x9E3779B9u) >> (32 - tbits); };
        // entries are keyed by id = fp without the small bit; small bits are OR-ed
        for (u32 i = lo; i < hi; ++i) {
            const u32 x = sc.buf32[i], id = x & ~2u;
            for (u32 slot = slot_of(id);; slot = (slot + 1) & tmask) {
                const u32 y = sc.table32[slot];
                if (y == 0) { sc.table32[slot] = x; break; }
                if ((y & ~2u) == id) { sc.table32[slot] = y | (x & 2u); break; }
            }
        }
        for (size_t t = 0; t < sc.table32.size() && !alarm[b]; ++t) {
            const u32 y = sc.table32[t];
            if (y == 0) continue;
            const u32 pid = (y & ~2u) ^ 1u;
            for (u32 slot = slot_of(pid);; slot = (slot + 1) & tmask) {
                const u32 z = sc.table32[slot];
                if (z == 0) break;
                if ((z & ~2u) == pid) {
                    if ((y | z) & 2u) alarm[b] = 1, any_alarm = true;
                    break;
                }
            }
        }
    }
    if (!any_alarm) return false;
    std::vector<std::pair<u64, char>> v;  // exact members in alarmed buckets
    for_each_subset_xor_sized(c, hl, [&](u64 x, int sz) { if (alarm[bucket(x)]) v.push_back({x, char(sz <= hr)}); });
    std::sort(v.begin(), v.end());
    std::vector<std::pair<u64, char>> u;  // distinct values, small = OR over subsets
    for (auto& e : v) {
        if (!u.empty() && u.back().first == e.first) u.back().second |= e.second;
        else u.push_back(e);
    }
    for (size_t i = 1; i < u.size(); ++i) {
        const auto& a = u[i - 1];
        const auto& b = u[i];
        if ((a.first >> 1) == (b.first >> 1) && a.first != b.first && (a.second || b.second)) {
            if (b.second) { *xl = a.first; *xr = b.first; } else { *xl = b.first; *xr = a.first; }
            return true;
        }
    }
    ++sc.false_alarms;
    return false;
}

// Check of one schedule against an explicit bound W in [1, 8] (--max-weight):
// returns true iff no bad set of at most W faults exists; otherwise fills
// *witness with one bad set of size <= W.  Even W uses find_parity_pair with
// h = W / 2, exactly as exhaustive_ok; odd W uses find_parity_pair_odd.
static bool no_bad_set_upto(const Model& m, const Schedule& s, int W, SearchScratch& sc, std::string* witness) {
    if (W < 1 || W > 8) die("--max-weight must be in [1, 8]");
    std::vector<std::pair<u64, std::string>> cols;
    all_columns(m, s, cols);
    std::map<u64, std::string> first;
    for (auto& [k, name] : cols) if (k) first.emplace(k, name);
    std::vector<u64> keys;
    for (auto& [k, name] : first) keys.push_back(k);
    const int hl = (W + 1) / 2, hr = W / 2;
    u64 xa, xb;
    if (W % 2 == 0) {
        if (!find_parity_pair(keys, hl, sc, &xa)) return true;
        xb = xa ^ 1;
    } else if (!find_parity_pair_odd(keys, hl, sc, &xa, &xb)) {
        return true;
    }
    // recover A (|A| <= hl, xor xa) and B (|B| <= hr, xor xb); bad set = A xor B
    auto recover = [&](u64 target, int maxsz, std::vector<int>& out) -> bool {
        std::vector<int> cur;
        bool got = false;
        auto rec = [&](auto&& self, int start, int depth, u64 acc) -> void {
            if (got) return;
            if (acc == target) { out = cur; got = true; return; }
            if (depth == maxsz) return;
            for (int i = start; i < int(keys.size()) && !got; ++i) {
                cur.push_back(i);
                self(self, i + 1, depth + 1, acc ^ keys[i]);
                cur.pop_back();
            }
        };
        rec(rec, 0, 0, 0);
        return got;
    };
    std::vector<int> A, B;
    if (!recover(xa, hl, A) || !recover(xb, hr, B)) die("no_bad_set_upto: witness recovery failed");
    std::set<int> bad;
    for (int i : A) bad.insert(i);
    for (int i : B) if (!bad.erase(i)) bad.insert(i);
    u64 acc = 0;
    for (int i : bad) acc ^= keys[i];
    if (acc != 1 || int(bad.size()) > W) die("no_bad_set_upto: recovered set is not a bad set of size <= W");
    if (witness) {
        std::string w;
        for (int i : bad) w += (w.empty() ? "" : " ") + first[keys[i]];
        *witness = w;
    }
    return false;
}

// Exhaustive check of one schedule.  Returns true iff no bad set of < d faults
// exists; otherwise fills *witness with one bad set (diagnostics).
static bool exhaustive_ok(const Model& m, const Schedule& s, SearchScratch& sc, std::string* witness,
                          size_t* n_distinct = nullptr) {
    std::vector<std::pair<u64, std::string>> cols;
    all_columns(m, s, cols);
    std::map<u64, std::string> first;  // key -> first fault name
    for (auto& [k, name] : cols) if (k) first.emplace(k, name);
    std::vector<u64> keys;
    for (auto& [k, name] : first) keys.push_back(k);
    if (n_distinct) *n_distinct = keys.size();
    const int h = (m.d - 1) / 2;
    u64 x;
    if (!find_parity_pair(keys, h, sc, &x)) return true;
    if (witness) {  // recover A, B with xor(A) = x, xor(B) = x ^ 1 by a second enumeration
        std::vector<int> A, B, cur;
        bool gotA = false, gotB = false;
        std::vector<int> idx(h);
        auto rec = [&](auto&& self, int start, int depth, u64 acc) -> void {
            if (!gotA && acc == x) { A = cur; gotA = true; }
            if (!gotB && acc == (x ^ 1)) { B = cur; gotB = true; }
            if (depth == h || (gotA && gotB)) return;
            for (int i = start; i < int(keys.size()); ++i) {
                cur.push_back(i);
                self(self, i + 1, depth + 1, acc ^ keys[i]);
                cur.pop_back();
            }
        };
        rec(rec, 0, 0, 0);
        std::set<int> bad;
        for (int i : A) bad.insert(i);
        for (int i : B) if (!bad.erase(i)) bad.insert(i);
        std::string w;
        for (int i : bad) w += (w.empty() ? "" : " ") + first[keys[i]];
        *witness = w;
    }
    return false;
}

// =====================================================================  witness lines
struct Context {
    Model m;
    std::vector<std::string> placements;
    std::map<std::string, int> pindex;
};

// Parse "<placement> <pi>" at the start of [p, end).  Returns false on error.
static bool parse_head(const Context& cx, const char*& p, const char* end, Schedule& s, std::string& err) {
    if (end - p < N_EVENTS + 1 + 8) { err = "line too short"; return false; }
    std::string P(p, N_EVENTS);
    auto it = cx.pindex.find(P);
    if (it == cx.pindex.end()) { err = "not a canonical admissible placement: " + P; return false; }
    s.pidx = it->second;
    p += N_EVENTS;
    if (*p++ != ' ') { err = "expected space after placement"; return false; }
    int seen = 0;
    for (int g = 0; g < 8; ++g) {
        char c = *p++;
        if (c < '0' || c > '7') { err = "bad pi digit"; return false; }
        s.pi[g] = c - '0';
        if (seen >> s.pi[g] & 1) { err = "pi is not a permutation"; return false; }
        seen |= 1 << s.pi[g];
    }
    build_schedule(cx.m, P, s);
    return true;
}

static bool parse_int(const char*& p, const char* end, int& v) {
    if (p >= end || *p < '0' || *p > '9') return false;
    v = 0;
    while (p < end && *p >= '0' && *p <= '9') { v = v * 10 + (*p - '0'); if (v > 1000000) return false; ++p; }
    return true;
}

// Verify a witness token list; returns the number of faults, or -1 on error.
static int verify_witness(const Model& m, const Schedule& s, const char* p, const char* end, std::string& err) {
    std::set<std::pair<int, std::pair<int, int>>> seen;  // (type, (a, b)) distinct faults
    u64 acc = 0;
    int count = 0;
    while (p < end) {
        if (*p != ' ') { err = "expected space"; return -1; }
        ++p;
        if (p >= end) { err = "trailing space"; return -1; }
        char t = *p++;
        int a = 0, b = 0;
        if (!parse_int(p, end, a)) { err = "bad number"; return -1; }
        if (t == 'q') {
            if (a >= m.n) { err = "qubit out of range"; return -1; }
            acc ^= m.data_key(u64(1) << a);
        } else if (t == 'f' || t == 'g') {
            if (p >= end || *p != '.') { err = "expected '.'"; return -1; }
            ++p;
            if (!parse_int(p, end, b)) { err = "bad number"; return -1; }
            if (a >= m.r) { err = "check row out of range"; return -1; }
            if (t == 'f') {
                int nf = m.rows[a].size() == 4 ? 1 : 2;
                if (b >= nf) { err = "flag index out of range"; return -1; }
                acc ^= m.flag_bit(a, b);
            } else {
                if (b >= int(s.gadget[a].size())) { err = "event position out of range"; return -1; }
                acc ^= ancilla_fault_key(m, s, a, b);
            }
        } else {
            err = std::string("unknown fault type '") + t + "'";
            return -1;
        }
        if (!seen.insert({t, {a, b}}).second) { err = "repeated fault"; return -1; }
        ++count;
    }
    if (acc != 1) {
        err = (acc & 1) ? "witness has nonzero syndrome or flags" : "witness has even parity";
        return -1;
    }
    if (count >= m.d) { err = "witness has " + std::to_string(count) + " >= d faults"; return -1; }
    return count;
}

struct WorkerOut {
    long lines = 0, witnesses = 0, valid_claims = 0, failures = 0;
    std::vector<long> wsize_hist = std::vector<long>(16, 0);
    std::vector<std::pair<int, int>> valid;  // (pidx, Lehmer rank)
    std::vector<std::string> errors;
};

static void process_slice(const Context& cx, const char* p, const char* end, std::vector<std::atomic<u8>>& cov,
                          WorkerOut& out) {
    Schedule s;
    while (p < end) {
        const char* eol = static_cast<const char*>(memchr(p, '\n', size_t(end - p)));
        if (!eol) eol = end;
        const char* q = p;
        std::string err;
        ++out.lines;
        bool ok = parse_head(cx, q, eol, s, err);
        if (ok) {
            int rank = lehmer_rank(s.pi);
            size_t id = size_t(s.pidx) * N_PERM + size_t(rank);
            cov[id].fetch_add(1, std::memory_order_relaxed);
            if (eol - q >= 2 && q[0] == ' ' && q[1] == 'V' && eol - q == 2) {
                ++out.valid_claims;
                out.valid.push_back({s.pidx, rank});
            } else if (eol - q >= 2 && q[0] == ' ' && q[1] == 'W') {
                int w = verify_witness(cx.m, s, q + 2, eol, err);
                if (w < 0) ok = false;
                else { ++out.witnesses; ++out.wsize_hist[std::min(w, 15)]; }
            } else {
                ok = false; err = "expected ' V' or ' W ...'";
            }
        }
        if (!ok) {
            ++out.failures;
            if (out.errors.size() < 20) out.errors.push_back(std::string(p, eol) + "  <-- " + err);
        }
        p = eol + 1;
    }
}

static std::string json_escape(const std::string& s) {
    std::string o;
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { o += '\\'; o += char(c); }
        else if (c < 0x20) { char b[8]; snprintf(b, sizeof b, "\\u%04x", unsigned(c)); o += b; }
        else o += char(c);
    }
    return o;
}

static int run_stream(int d, int threads, const std::string& valid_out, bool defer) {
    double t0 = now_s();
    Context cx;
    cx.m = make_model(d);
    cx.placements = enumerate_placements();
    if (cx.placements.size() != 954) die("expected 954 placements");
    for (size_t i = 0; i < cx.placements.size(); ++i) cx.pindex[cx.placements[i]] = int(i);
    const size_t space = cx.placements.size() * N_PERM;
    std::vector<std::atomic<u8>> cov(space);
    for (auto& c : cov) c.store(0, std::memory_order_relaxed);

    // (a) stream: read big chunks, split at newlines, verify in parallel while
    // the main thread hashes the chunk.
    Sha256 stream_hash;
    std::vector<WorkerOut> outs(threads);
    const size_t CHUNK = size_t(64) << 20;
    std::vector<char> buf(CHUNK + (1 << 20));
    size_t carry = 0;
    u64 bytes = 0;
    bool eof = false;
    while (!eof) {
        size_t got = fread(buf.data() + carry, 1, CHUNK, stdin);
        if (got == 0) eof = true;
        size_t len = carry + got;
        size_t cut = len;
        if (!eof) {
            while (cut > 0 && buf[cut - 1] != '\n') --cut;
            if (cut == 0) die("line longer than the chunk size");
        }
        bytes += cut;
        const char* base = buf.data();
        std::vector<std::thread> pool;
        std::vector<const char*> bounds(threads + 1);
        bounds[0] = base;
        for (int t = 1; t < threads; ++t) {
            const char* b = base + cut * size_t(t) / size_t(threads);
            if (b < bounds[t - 1]) b = bounds[t - 1];
            while (b < base + cut && b > base && b[-1] != '\n') ++b;
            bounds[t] = b;
        }
        bounds[threads] = base + cut;
        for (int t = 0; t < threads; ++t)
            pool.emplace_back([&, t] { process_slice(cx, bounds[t], bounds[t + 1], cov, outs[t]); });
        stream_hash.update(base, cut);
        for (auto& th : pool) th.join();
        carry = len - cut;
        memmove(buf.data(), buf.data() + cut, carry);
    }
    double t_stream = now_s() - t0;

    WorkerOut tot;
    std::vector<std::pair<int, int>> valid;
    for (auto& o : outs) {
        tot.lines += o.lines; tot.witnesses += o.witnesses; tot.valid_claims += o.valid_claims;
        tot.failures += o.failures;
        for (int i = 0; i < 16; ++i) tot.wsize_hist[i] += o.wsize_hist[i];
        valid.insert(valid.end(), o.valid.begin(), o.valid.end());
        for (auto& e : o.errors) if (tot.errors.size() < 20) tot.errors.push_back(e);
    }
    // (c) coverage: every schedule exactly once
    long missing = 0, duplicated = 0;
    for (size_t i = 0; i < space; ++i) {
        u8 c = cov[i].load(std::memory_order_relaxed);
        missing += c == 0; duplicated += c > 1;
    }

    // (b) exhaustive re-proof of every VALID claim
    double t1 = now_s();
    std::sort(valid.begin(), valid.end());
    std::atomic<size_t> next{0};
    std::atomic<long> refuted{0};
    std::mutex mu;
    std::vector<std::thread> pool;
    std::vector<size_t> max_cols(threads, 0);
    if (defer) next = valid.size();  // VALID claims are re-proved later with --check-list
    for (int t = 0; t < threads; ++t) pool.emplace_back([&, t] {
        SearchScratch sc;
        Schedule s;
        for (size_t i; (i = next++) < valid.size();) {
            s.pidx = valid[i].first;
            // unrank pi (own inverse of lehmer_rank)
            int idx = valid[i].second, el[8] = {0, 1, 2, 3, 4, 5, 6, 7}, ne = 8;
            static const int fact[8] = {5040, 720, 120, 24, 6, 2, 1, 1};
            for (int g = 0; g < 8; ++g) {
                int k = idx / fact[g]; idx %= fact[g];
                s.pi[g] = el[k];
                for (int j = k; j < ne - 1; ++j) el[j] = el[j + 1];
                --ne;
            }
            if (lehmer_rank(s.pi) != valid[i].second) die("internal: Lehmer unrank mismatch");
            build_schedule(cx.m, cx.placements[s.pidx], s);
            std::string w;
            size_t nd = 0;
            if (!exhaustive_ok(cx.m, s, sc, &w, &nd)) {
                ++refuted;
                std::lock_guard<std::mutex> lk(mu);
                if (tot.errors.size() < 20) {
                    std::string pi;
                    for (int g = 0; g < 8; ++g) pi += char('0' + s.pi[g]);
                    tot.errors.push_back(cx.placements[s.pidx] + " " + pi + " V  <-- refuted by bad set: " + w);
                }
            }
            max_cols[t] = std::max(max_cols[t], nd);
        }
    });
    for (auto& th : pool) th.join();
    double t_exh = now_s() - t1;

    // sorted valid list "placement pi\n" and its SHA-256
    Sha256 vh;
    std::ofstream vf;
    if (!valid_out.empty()) vf.open(valid_out);
    std::vector<std::string> vlines;
    vlines.reserve(valid.size());
    for (auto& [pidx, rank] : valid) {
        int idx = rank, el[8] = {0, 1, 2, 3, 4, 5, 6, 7}, ne = 8;
        static const int fact[8] = {5040, 720, 120, 24, 6, 2, 1, 1};
        std::string pi;
        for (int g = 0; g < 8; ++g) {
            int k = idx / fact[g]; idx %= fact[g];
            pi += char('0' + el[k]);
            for (int j = k; j < ne - 1; ++j) el[j] = el[j + 1];
            --ne;
        }
        vlines.push_back(cx.placements[pidx] + " " + pi + "\n");
    }
    std::sort(vlines.begin(), vlines.end());
    for (auto& l : vlines) { vh.update(l.data(), l.size()); if (vf) vf << l; }
    size_t maxc = 0; for (auto x : max_cols) maxc = std::max(maxc, x);

    const bool ok = tot.failures == 0 && refuted == 0 && missing == 0 && duplicated == 0 &&
                    tot.lines == long(space);
    const long verified = defer ? 0 : long(valid.size()) - refuted.load();
    printf("{\"tool\": \"%s\", \"distance\": %d, \"ok\": %s, \"placements\": %zu, \"space\": %zu, "
           "\"lines\": %ld, \"witnesses_verified\": %ld, \"valid_claims\": %ld, "
           "\"exhaustive_deferred\": %s, \"valid_exhaustively_verified\": %ld, \"valid_refuted\": %ld, "
           "\"malformed_or_bad_lines\": %ld, "
           "\"missing\": %ld, \"duplicated\": %ld, \"witness_size_histogram\": {",
           VERSION, d, ok ? "true" : "false", cx.placements.size(), space, tot.lines, tot.witnesses,
           tot.valid_claims, defer ? "true" : "false", verified, refuted.load(), tot.failures, missing,
           duplicated);
    bool first = true;
    for (int i = 0; i < 16; ++i)
        if (tot.wsize_hist[i]) { printf("%s\"%d\": %ld", first ? "" : ", ", i, tot.wsize_hist[i]); first = false; }
    printf("}, \"max_distinct_nonzero_columns\": %zu, \"stream_bytes\": %llu, \"stream_sha256\": \"%s\", "
           "\"valid_list_sha256\": \"%s\", \"threads\": %d, \"time_stream_s\": %.3f, "
           "\"time_exhaustive_s\": %.3f, \"time_total_s\": %.3f, \"errors\": [",
           maxc, (unsigned long long)bytes, stream_hash.hex().c_str(), vh.hex().c_str(), threads, t_stream,
           t_exh, now_s() - t0);
    for (size_t i = 0; i < tot.errors.size(); ++i)
        printf("%s\"%s\"", i ? ", " : "", json_escape(tot.errors[i]).c_str());
    printf("]}\n");
    return ok ? 0 : 1;
}

// =====================================================================  check-list mode
static int run_check_list(int d, int threads, const std::string& file, int max_weight) {
    Context cx;
    cx.m = make_model(d);
    cx.placements = enumerate_placements();
    for (size_t i = 0; i < cx.placements.size(); ++i) cx.pindex[cx.placements[i]] = int(i);
    std::ifstream in(file);
    if (!in) die("cannot open " + file);
    std::vector<std::string> lines;
    for (std::string l; std::getline(in, l);) if (!l.empty()) lines.push_back(l);
    std::vector<std::string> res(lines.size());
    std::atomic<size_t> next{0};
    std::atomic<int> bad_input{0};
    double t0 = now_s();
    std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) pool.emplace_back([&] {
        SearchScratch sc;
        Schedule s;
        for (size_t i; (i = next++) < lines.size();) {
            const char* p = lines[i].data();
            std::string err;
            if (!parse_head(cx, p, p + lines[i].size(), s, err)) { res[i] = lines[i] + " ERROR " + err; ++bad_input; continue; }
            std::string w;
            const bool ok = max_weight ? no_bad_set_upto(cx.m, s, max_weight, sc, &w) : exhaustive_ok(cx.m, s, sc, &w);
            res[i] = lines[i].substr(0, N_EVENTS + 9) + (ok ? " VALID" : " BAD " + w);
        }
    });
    for (auto& th : pool) th.join();
    for (auto& r : res) printf("%s\n", r.c_str());
    fprintf(stderr, "{\"distance\": %d, \"max_weight\": %d, \"n\": %zu, \"time_s\": %.3f, \"threads\": %d}\n", d,
            max_weight ? max_weight : d - 1, lines.size(), now_s() - t0, threads);
    return bad_input ? 2 : 0;
}

// =====================================================================  self test
static int run_self_test() {
    int fails = 0;
    auto expect = [&](bool c, const char* what) { if (!c) { fprintf(stderr, "self-test FAILED: %s\n", what); ++fails; } };
    { Sha256 h; h.update("abc", 3);
      expect(h.hex() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "sha256(abc)"); }
    { Sha256 h; std::string s(1000000, 'a'); h.update(s.data(), s.size());
      expect(h.hex() == "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0", "sha256(1M a)"); }
    auto P = enumerate_placements();
    expect(P.size() == 954, "954 placements");
    int id[8] = {0, 1, 2, 3, 4, 5, 6, 7}, rev[8] = {7, 6, 5, 4, 3, 2, 1, 0};
    expect(lehmer_rank(id) == 0 && lehmer_rank(rev) == N_PERM - 1, "Lehmer rank extremes");
    for (int d : {5, 7, 9}) {
        Model m = make_model(d);
        expect(int(m.w8.size()) == (d == 5 ? 1 : d == 7 ? 3 : 6), "number of weight-8 checks");
        // the location-0 fault of every gadget is a stabilizer with flags hit twice: zero column
        Schedule s;
        for (int g = 0; g < 8; ++g) s.pi[g] = g;
        build_schedule(m, P[0], s);
        for (int row = 0; row < m.r; ++row) expect(ancilla_fault_key(m, s, row, 0) == 0, "location 0 is zero");
    }
    printf("{\"self_test\": %s, \"tool\": \"%s\"}\n", fails ? "false" : "true", VERSION);
    return fails ? 1 : 0;
}

int main(int argc, char** argv) {
    int d = 0;
    int threads = int(std::max(1u, std::thread::hardware_concurrency()));
    std::string check_list, valid_out;
    bool self_test = false, defer = false;
    int max_weight = 0;  // 0: the default bound d - 1
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        auto next = [&]() -> std::string { if (i + 1 >= argc) die("missing value for " + a); return argv[++i]; };
        if (a == "--distance") d = std::stoi(next());
        else if (a == "--threads") threads = std::max(1, std::stoi(next()));
        else if (a == "--check-list") check_list = next();
        else if (a == "--valid-out") valid_out = next();
        else if (a == "--max-weight") max_weight = std::stoi(next());
        else if (a == "--self-test") self_test = true;
        else if (a == "--defer-exhaustive") defer = true;
        else if (a == "--version") { printf("%s\n", VERSION); return 0; }
        else die("unknown argument " + a);
    }
    if (self_test) return run_self_test();
    if (d != 5 && d != 7 && d != 9) die("--distance 5|7|9 required");
    if (max_weight && (max_weight < 1 || max_weight > 8)) die("--max-weight must be in [1, 8]");
    if (max_weight && check_list.empty()) die("--max-weight needs --check-list");
    if (!check_list.empty()) return run_check_list(d, threads, check_list, max_weight);
    return run_stream(d, threads, valid_out, defer);
}
