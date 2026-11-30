// ft1.cpp -- frontier DP in key space for Theorem T1 (same algorithm as frontier_t1.py), multi-threaded.
// Input (text, from export_plan.py): cap, then items:
//   O k            open k new check bits (state space doubles k times; new states = cap)
//   Q mask         data-qubit item: toggles `mask` (bit 0 = parity), cost 1
//   B m k1 c1 ...  block item with m options (key, cost)
//   C m p1 ...     close m bits, positions given in decreasing order (state must have bit 0 there)
// Output: min(w*, cap) = value of the final state with parity 1.
// Build: clang++ -std=c++20 -O3 -o ft1 ft1.cpp
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <thread>
#include <vector>
typedef uint64_t u64;
static int NT = 4;
template <class F> static void par(u64 n, F f) {
    if (n < (1u << 16)) { f(0, n); return; }
    std::vector<std::thread> th;
    u64 step = (n + NT - 1) / NT;
    for (int t = 0; t < NT; t++) { u64 a = t * step, b = std::min(n, a + step); if (a < b) th.emplace_back(f, a, b); }
    for (auto& x : th) x.join();
}
int main(int argc, char** argv) {
    if (argc < 2) { fprintf(stderr, "usage: ft1 plan.txt [threads]\n"); return 2; }
    if (argc > 2) NT = atoi(argv[2]);
    std::ifstream in(argv[1]);
    int cap; in >> cap;
    std::vector<uint8_t> arr(2, (uint8_t)cap), nw;
    arr[0] = 0;
    std::string op; u64 maxsize = 2; long nitems = 0;
    while (in >> op) {
        if (op == "O") {
            int k; in >> k;
            u64 old = arr.size();
            arr.resize(old << k, (uint8_t)cap);
            if (arr.size() > maxsize) maxsize = arr.size();
        } else if (op == "Q") {
            u64 mask; in >> mask;
            u64 low = mask & (~mask + 1);
            u64 n = arr.size(); uint8_t* a = arr.data();
            par(n, [&](u64 lo, u64 hi) {
                for (u64 s = lo; s < hi; s++) if (!(s & low)) {
                    u64 t = s ^ mask; uint8_t x = a[s], y = a[t];
                    uint8_t nx = (uint8_t)std::min<int>(x, std::min<int>(y + 1, cap)), ny = (uint8_t)std::min<int>(y, std::min<int>(x + 1, cap));
                    a[s] = nx; a[t] = ny;
                }
            });
            // note: pairs (s, s^mask) with s lacking the lowest bit of mask may straddle thread ranges only as
            // partner t, which is never visited as "s" by another thread (it has the low bit set): no race.
            nitems++;
        } else if (op == "B") {
            int m; in >> m;
            std::vector<u64> ks(m); std::vector<int> cs(m);
            for (int i = 0; i < m; i++) in >> ks[i] >> cs[i];
            nw = arr;
            u64 n = arr.size(); const uint8_t* a = arr.data(); uint8_t* b = nw.data();
            par(n, [&](u64 lo, u64 hi) {
                for (int i = 0; i < m; i++) {
                    u64 k = ks[i]; int c = cs[i];
                    for (u64 s = lo; s < hi; s++) { int v = a[s ^ k] + c; if (v < b[s]) b[s] = (uint8_t)v; }
                }
            });
            arr.swap(nw);
            nitems++;
        } else if (op == "C") {
            int m; in >> m;
            for (int i = 0; i < m; i++) {
                int p; in >> p;
                u64 n2 = arr.size() >> 1; nw.assign(n2, 0);
                const uint8_t* a = arr.data(); uint8_t* b = nw.data();
                u64 lowmask = (1ull << p) - 1;
                par(n2, [&](u64 lo, u64 hi) { for (u64 s = lo; s < hi; s++) b[s] = a[((s >> p) << (p + 1)) | (s & lowmask)]; });
                arr.swap(nw);
            }
        } else { fprintf(stderr, "bad op %s\n", op.c_str()); return 2; }
    }
    if (arr.size() != 2) { fprintf(stderr, "final size %zu\n", arr.size()); return 2; }
    printf("items %ld max_states %llu result %d\n", nitems, (unsigned long long)maxsize, (int)arr[1]);
    return 0;
}
