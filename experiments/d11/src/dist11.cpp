// dist11.cpp -- complete weight enumerator of the row space of a self-dual CSS code read from a
// "n r / supports" file (Gray-code enumeration of all 2^r stabilizer words), hence of the logical
// coset rowspace + 1^n (weights n - w).  Exact distance = n - (maximum stabilizer weight).
// Build: clang++ -std=c++20 -O3 -o dist11 dist11.cpp
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <thread>
#include <vector>
#include <string>
typedef unsigned __int128 u128;
typedef uint64_t u64;
static inline int pc(u128 x) { return __builtin_popcountll(u64(x)) + __builtin_popcountll(u64(x >> 64)); }
int main(int argc, char** argv) {
    if (argc < 3) { fprintf(stderr, "usage: dist11 code.txt threads\n"); return 2; }
    std::ifstream in(argv[1]); int n, r; in >> n >> r; std::string line; std::getline(in, line);
    std::vector<u128> rows;
    for (int i = 0; i < r; ++i) { std::getline(in, line); std::stringstream ss(line); int q; u128 m = 0; while (ss >> q) m |= u128(1) << q; rows.push_back(m); }
    int threads = atoi(argv[2]);
    // rank check by elimination (rows must be independent for the count 2^r to be the row space)
    { std::vector<u128> v = rows; int rk = 0;
      for (int bit = 0; bit < n; ++bit) { int p = -1; for (size_t i = rk; i < v.size(); ++i) if (v[i] >> bit & 1) { p = int(i); break; }
        if (p < 0) continue; std::swap(v[rk], v[p]); for (size_t i = 0; i < v.size(); ++i) if (int(i) != rk && (v[i] >> bit & 1)) v[i] ^= v[rk]; ++rk; }
      if (rk != r) { fprintf(stderr, "rows are dependent (rank %d)\n", rk); return 2; } }
    const int top = 6;  // 64 chunks fixed by the top bits
    std::vector<std::vector<u64>> hist(1 << top, std::vector<u64>(n + 1, 0));
    std::vector<u128> best(1 << top, 0);
    std::vector<int> bestw(1 << top, -1);
    std::vector<std::thread> pool; std::atomic<int> next{0};
    for (int t = 0; t < threads; ++t) pool.emplace_back([&] {
        for (int c; (c = next++) < (1 << top);) {
            u128 x = 0; for (int b = 0; b < top; ++b) if (c >> b & 1) x ^= rows[r - top + b];
            u64* h = hist[c].data(); int bw = -1; u128 bx = 0;
            const u64 N = u64(1) << (r - top);
            ++h[pc(x)]; if (pc(x) > bw) { bw = pc(x); bx = x; }
            for (u64 i = 1; i < N; ++i) { x ^= rows[__builtin_ctzll(i)]; int w = pc(x); ++h[w]; if (w > bw) { bw = w; bx = x; } }
            bestw[c] = bw; best[c] = bx;
        }
    });
    for (auto& th : pool) th.join();
    std::vector<u64> H(n + 1, 0); int bw = -1; u128 bx = 0;
    for (int c = 0; c < (1 << top); ++c) { for (int w = 0; w <= n; ++w) H[w] += hist[c][w]; if (bestw[c] > bw) { bw = bestw[c]; bx = best[c]; } }
    u64 tot = 0; for (int w = 0; w <= n; ++w) tot += H[w];
    printf("stabilizer words enumerated: %llu (2^%d = %llu)\n", (unsigned long long)tot, r, (unsigned long long)(u64(1) << r));
    printf("stabilizer weight enumerator (w: count):"); for (int w = 0; w <= n; ++w) if (H[w]) printf(" %d:%llu", w, (unsigned long long)H[w]); printf("\n");
    printf("logical coset weight enumerator (w: count):"); for (int w = 0; w <= n; ++w) if (H[n - w]) printf(" %d:%llu", w, (unsigned long long)H[n - w]); printf("\n");
    printf("distance = %d, number of minimum-weight logicals = %llu\n", n - bw, (unsigned long long)H[bw]);
    u128 lg = bx ^ ((u128(1) << n) - 1);
    printf("one minimum-weight logical:"); bool first = true; for (int q = 0; q < n; ++q) if (lg >> q & 1) { printf(first ? " %d" : ",%d", q); first = false; } printf("\n");
    return 0;
}
