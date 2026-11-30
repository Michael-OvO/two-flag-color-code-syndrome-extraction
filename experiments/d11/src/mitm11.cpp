// mitm11.cpp -- METHOD C: plain meet-in-the-middle on the fault columns (the argument of
// certify/certcheck.cpp, section "exhaustive search"), made feasible at d = 11 by processing the
// family of subset-xors in passes.  No decoupling, no toll tables, no code-specific reasoning.
//
// Columns: every fault of the schedule as a 128-bit key  parity | syndrome << 1 | flags << (1 + r);
// keys are deduplicated and zero keys dropped (a minimum bad set has distinct nonzero keys).
// Claim "no bad set of at most W = 2h faults"  <=>  the family F_h = { xor(A) : |A| <= h } contains no
// pair {x, x ^ 1}: a minimum bad set splits into two parts of size <= h, and conversely two members
// x, x ^ 1 give the bad set A xor B of size <= 2h.
// Passes: a fixed GF(2)-linear map L : keys -> F_2^t that ignores bit 0, so x and x ^ 1 always fall in
// the same pass tau = L(x).  Pass tau enumerates exactly the members of F_h with L = tau:
//   sizes 0, 1 directly; size k + 2 (0 <= k <= h - 2) as a k-subset a_1 < ... < a_k with xor y, followed by
//   every pair (i < j), i > a_k, with L(c_i) ^ L(c_j) = tau ^ L(y) (pairs are pre-sorted by class).
// Every subset of size <= h is produced in exactly one pass.  Within a pass, a 64-bit fingerprint
// fp(x) = hash62(x >> 1) << 1 | (x & 1) is stored; an ALARM is two fingerprints that differ only in bit 0.
// A pair {x, x ^ 1} always raises an alarm, so "no alarm in any pass" proves the claim (no probability
// involved).  An alarmed pass is re-enumerated with the exact 128-bit keys, sorted and scanned.
// Build: clang++ -std=c++20 -O3 -o mitm11 mitm11.cpp
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <mutex>
#include <set>
#include <string>
#include <thread>
#include <vector>
typedef unsigned __int128 u128;
using u32 = uint32_t; using u64 = uint64_t;
[[noreturn]] static void die(const std::string& m) { fprintf(stderr, "mitm11: %s\n", m.c_str()); exit(2); }
static double now_s() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static inline int pc128(u128 x) { return __builtin_popcountll(u64(x)) + __builtin_popcountll(u64(x >> 64)); }

static std::vector<std::vector<int>> supports(int d, int& n) {
    if (d == 9) { n = 49; return {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26,33,34,41,42},{20,21,27,28,35,36,43,44},{22,23,29,30,37,38,45,46},{24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,40,41},{36,37,44,45},{34,35,42,43},{38,39,46,47},{31,39,47,48}}; }
    if (d == 11) { n = 71; return {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26,33,34,42,43},{20,21,27,28,35,36,44,45},{22,23,29,30,37,38,46,47},{24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,41,42,51,52,62,63},{36,37,45,46,55,56,66,67},{34,35,43,44,53,54,64,65},{38,39,47,48,57,58,68,69},{31,39,48,49},{40,41,50,51},{42,43,52,53},{44,45,54,55},{46,47,56,57},{48,49,58,59},{40,50,60,61},{50,51,61,62},{52,53,63,64},{54,55,65,66},{56,57,67,68},{58,59,69,70}}; }
    die("unsupported distance (9, 11)");
}
// all fault columns of schedule (P, pi), deduplicated, zero keys dropped
static std::vector<u128> columns(int d, const std::string& P, const int* pi, int& nfaults) {
    int n; auto rows = supports(d, n); const int r = int(rows.size());
    std::vector<u128> rowmask(r, 0); for (int i = 0; i < r; ++i) for (int q : rows[i]) rowmask[i] |= u128(1) << q;
    auto data_key = [&](u128 data) { u128 k = u128(pc128(data) & 1); for (int i = 0; i < r; ++i) k |= u128(pc128(data & rowmask[i]) & 1) << (1 + i); return k; };
    std::vector<u128> cols; int fb = 1 + r;
    for (int q = 0; q < n; ++q) cols.push_back(data_key(u128(1) << q));
    for (int row = 0; row < r; ++row) {
        const auto& s = rows[row]; std::vector<std::pair<bool,int>> ev;
        if (s.size() == 4) ev = {{false, s[0]}, {true, 0}, {false, s[1]}, {false, s[2]}, {true, 0}, {false, s[3]}};
        else { int g = 0; for (char c : P) { if (c == 'D') ev.push_back({false, s[pi[g++]]}); else ev.push_back({true, c - '1'}); } }
        const int nf = s.size() == 4 ? 1 : 2;
        for (int k = 0; k < nf; ++k) cols.push_back(u128(1) << (fb + k));
        for (size_t p = 0; p < ev.size(); ++p) {
            u128 data = 0, flags = 0;
            for (size_t k = p; k < ev.size(); ++k) { if (ev[k].first) flags ^= u128(1) << (fb + ev[k].second); else data ^= u128(1) << ev[k].second; }
            cols.push_back(data_key(data) ^ flags);
        }
        fb += nf;
    }
    if (fb > 128) die("key too wide");
    nfaults = int(cols.size());
    std::sort(cols.begin(), cols.end()); cols.erase(std::unique(cols.begin(), cols.end()), cols.end());
    if (!cols.empty() && cols[0] == 0) cols.erase(cols.begin());
    return cols;
}
static inline u64 hash62(u128 y) {  // y = x >> 1; any function of y works (exactness never depends on it)
    u64 a = u64(y) * 0x9E3779B97F4A7C15ull, b = u64(y >> 64) * 0xC2B2AE3D27D4EB4Full;
    u64 h = a ^ (b + 0x165667B19E3779F9ull + (a << 6) + (a >> 2)); h ^= h >> 31; h *= 0xD6E8FEB86659FD93ull; h ^= h >> 29;
    return h >> 2;
}
struct PassCtx {
    const std::vector<u128>* c; std::vector<u32> Lc; int h, t;
    std::vector<std::vector<std::pair<u32,u32>>> pairs;  // by class, sorted by first index descending
    std::vector<std::vector<u32>> singles;
};
// enumerate the members of F_h with L = tau
template <class F> static void enum_pass(const PassCtx& cx, u32 tau, F&& f) {
    const auto& c = *cx.c; const int N = int(c.size());
    if (tau == 0) f(u128(0));
    if (cx.h >= 1) for (u32 i : cx.singles[tau]) f(c[i]);
    if (cx.h < 2) return;
    auto with_pairs = [&](u128 y, u32 Ly, int last) {
        for (auto [i, j] : cx.pairs[tau ^ Ly]) { if (int(i) <= last) break; f(y ^ c[i] ^ c[j]); }
    };
    with_pairs(0, 0, -1);
    if (cx.h < 3) return;
    for (int a = 0; a < N; ++a) {
        const u128 y1 = c[a]; const u32 l1 = cx.Lc[a];
        with_pairs(y1, l1, a);
        if (cx.h < 4) continue;
        for (int b = a + 1; b < N; ++b) {
            const u128 y2 = y1 ^ c[b]; const u32 l2 = l1 ^ cx.Lc[b];
            with_pairs(y2, l2, b);
            if (cx.h < 5) continue;
            for (int e = b + 1; e < N; ++e) with_pairs(y2 ^ c[e], l2 ^ cx.Lc[e], e);
        }
    }
}
struct PassScratch { std::vector<u64> buf, part; std::vector<u32> cnt; std::vector<u64> table; std::vector<u128> exact; };
// Fingerprint of a member x: fp = hash62(x >> 1) << 1 | (x & 1)  (63 bits).  x and x ^ 1 have fingerprints that
// differ exactly in bit 0.  returns 0 = no pair in this pass, 1 = genuine pair {x, x ^ 1} (in *found).
static int run_pass(const PassCtx& cx, u32 tau, PassScratch& sc, u64& members, long& false_alarms, u128* found) {
    sc.buf.clear();
    enum_pass(cx, tau, [&](u128 x) { sc.buf.push_back(hash62(x >> 1) << 1 | u64(x & 1)); });
    members = sc.buf.size();
    // partition by the top bits of the fingerprint into cache-sized buckets (x and x ^ 1 share a bucket)
    int bbits = 0; while ((sc.buf.size() >> bbits) > 16384) ++bbits;
    if (bbits > 40) die("pass too large");
    const size_t nb = size_t(1) << bbits;
    sc.cnt.assign(nb + 1, 0);
    auto bucket = [&](u64 fp) -> size_t { return bbits ? size_t(fp >> (63 - bbits)) : 0; };
    for (u64 fp : sc.buf) ++sc.cnt[bucket(fp) + 1];
    for (size_t b = 0; b < nb; ++b) sc.cnt[b + 1] += sc.cnt[b];
    sc.part.resize(sc.buf.size());
    { std::vector<u32> pos(sc.cnt.begin(), sc.cnt.end() - 1); for (u64 fp : sc.buf) sc.part[pos[bucket(fp)]++] = fp; }
    bool alarm = false;
    for (size_t b = 0; b < nb && !alarm; ++b) {
        const u32 lo = sc.cnt[b], hi = sc.cnt[b + 1];
        int tb = 4; while ((size_t(1) << tb) < 2 * size_t(hi - lo)) ++tb;
        sc.table.assign(size_t(1) << tb, 0); const u64 tmask = (u64(1) << tb) - 1;
        for (u32 i = lo; i < hi && !alarm; ++i) {
            const u64 fp = sc.part[i], id = fp >> 1;          // id = hash62(x >> 1)
            for (u64 s = (id * 0x9E3779B97F4A7C15ull) >> (64 - tb);; s = (s + 1) & tmask) {
                const u64 e = sc.table[s];                    // stored entries are fp << 1 | 1 (never 0)
                if (!e) { sc.table[s] = fp << 1 | 1; break; }
                if ((e >> 2) == id) { if (((e >> 1) & 1) != (fp & 1)) alarm = true; break; }
            }
        }
    }
    if (!alarm) return 0;
    // exact stage for this pass: full 128-bit members, sorted; x and x ^ 1 are adjacent
    sc.exact.clear();
    enum_pass(cx, tau, [&](u128 x) { sc.exact.push_back(x); });
    std::sort(sc.exact.begin(), sc.exact.end());
    for (size_t i = 1; i < sc.exact.size(); ++i) if ((sc.exact[i - 1] >> 1) == (sc.exact[i] >> 1) && sc.exact[i - 1] != sc.exact[i]) { *found = sc.exact[i - 1]; return 1; }
    ++false_alarms;
    return 0;
}

int main(int argc, char** argv) {
    int d = 0, threads = 1, W = 0, tbits = -1; std::string list;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i]; auto next = [&]() -> std::string { if (i + 1 >= argc) die("missing value"); return argv[++i]; };
        if (a == "--distance") d = std::stoi(next()); else if (a == "--threads") threads = std::max(1, std::stoi(next()));
        else if (a == "--check-list") list = next(); else if (a == "--max-weight") W = std::stoi(next()); else if (a == "--pass-bits") tbits = std::stoi(next());
        else die("unknown argument " + a);
    }
    if (!W) W = d - 1;
    if (W % 2 || W < 2 || W > 10) die("--max-weight must be even, 2..10");
    const int h = W / 2;
    std::ifstream in(list); if (!in) die("cannot open list");
    for (std::string l; std::getline(in, l);) {
        if (l.size() < 21) continue;
        std::string P = l.substr(0, 12); int pi[8]; for (int g = 0; g < 8; ++g) pi[g] = l[13 + g] - '0';
        double t0 = now_s(); int nfaults;
        std::vector<u128> c = columns(d, P, pi, nfaults); const int N = int(c.size());
        double total = 0, binom = 1; for (int i = 0; i <= h; ++i) { total += binom; binom = binom * (N - i) / (i + 1); }
        int t = tbits; if (t < 0) { t = 0; while (total / double(u64(1) << t) > 2.5e7) ++t; }
        if (t > 20) die("too many passes");
        // linear map L: t fixed pseudo-random 128-bit masks with bit 0 cleared
        std::vector<u128> masks(t); u64 seed = 0x243F6A8885A308D3ull;
        auto rnd = [&]() { seed += 0x9E3779B97F4A7C15ull; u64 z = seed; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); };
        for (int i = 0; i < t; ++i) { masks[i] = (u128(rnd()) << 64 | rnd()) & ~u128(1); }
        PassCtx cx; cx.c = &c; cx.h = h; cx.t = t; cx.Lc.resize(N);
        for (int i = 0; i < N; ++i) { u32 v = 0; for (int k = 0; k < t; ++k) v |= u32(pc128(c[i] & masks[k]) & 1) << k; cx.Lc[i] = v; }
        cx.pairs.assign(size_t(1) << t, {}); cx.singles.assign(size_t(1) << t, {});
        for (int i = N - 1; i >= 0; --i) { cx.singles[cx.Lc[i]].push_back(u32(i)); for (int j = i + 1; j < N; ++j) cx.pairs[cx.Lc[i] ^ cx.Lc[j]].push_back({u32(i), u32(j)}); }
        std::atomic<u32> next{0}; std::atomic<u64> members{0}; std::atomic<long> fa{0}; std::atomic<int> bad{0}; std::mutex mu; u128 found = 0;
        std::vector<std::thread> pool;
        for (int th = 0; th < threads; ++th) pool.emplace_back([&] {
            PassScratch sc;
            for (u32 tau; (tau = next++) < (u32(1) << t) && !bad;) {
                u64 mem = 0; long f = 0; u128 fx = 0;
                if (run_pass(cx, tau, sc, mem, f, &fx)) { std::lock_guard<std::mutex> lk(mu); found = fx; bad = 1; }
                members += mem; fa += f;
            }
        });
        for (auto& thd : pool) thd.join();
        printf("%s %s\n", l.substr(0, 21).c_str(), bad ? "BAD" : "VALID");
        fprintf(stderr, "{\"tool\": \"mitm11\", \"schedule\": \"%s\", \"distance\": %d, \"max_weight\": %d, \"faults\": %d, \"distinct_nonzero_columns\": %d, \"subsets_of_size_le_h\": %.0f, "
                        "\"members_enumerated\": %llu, \"passes\": %u, \"false_alarms\": %ld, \"verdict\": \"%s\", \"threads\": %d, \"time_s\": %.1f}\n",
                l.substr(0, 21).c_str(), d, W, nfaults, N, total, (unsigned long long)members.load(), u32(1) << t, fa.load(), bad ? "BAD" : "VALID", threads, now_s() - t0);
        fflush(stdout);
    }
    return 0;
}
