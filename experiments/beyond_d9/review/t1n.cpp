// Referee's evaluator of the T1 minimum
//   w = min { wt(x) + sum_b tab_b(E_b) : x + sum_b iota_b(E_b) in ker H, odd weight }
// Key-space DP with FIXED bit slots (no compaction): bit 0 = weight parity, bit 1+slot = parity of an open check.
// A closed/unopened slot is "dead": every state with a dead bit set holds INF (=255, saturating; no cap at d+1).
// No pruning of block options.  Block item placed after the PLACE-th of its qubits in file order.
// usage: t1 code.txt tables.txt threads place(1..8, 0 = best) noclose(0/1) [block E delta]...
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <thread>
#include <algorithm>
#include <map>
#include <arm_neon.h>
typedef uint64_t u64; typedef uint8_t u8;
static int NT = 4;
template <class Fn> static void par(u64 nblk, Fn fn) {
    std::vector<std::thread> th; u64 step = (nblk + NT - 1) / NT;
    for (int t = 0; t < NT; t++) { u64 a = t * step, b = std::min(nblk, a + step); if (a < b) th.emplace_back(fn, a, b); }
    for (auto& x : th) x.join();
}
static inline u8 sat(int v) { return v > 255 ? 255 : (u8)v; }
int main(int argc, char** argv) {
    if (argc < 6) return 2;
    FILE* f = fopen(argv[1], "r"); if (!f) return 2;
    NT = atoi(argv[3]); int place = atoi(argv[4]), noclose = atoi(argv[5]);
    int d, n, r; if (fscanf(f, "%d %d %d", &d, &n, &r) != 3) return 2;
    std::vector<std::vector<int>> chk(r); std::vector<int> isoct(r);
    for (int t = 0; t < r; t++) { int w; if (fscanf(f, "%d %d", &isoct[t], &w) != 2) return 2; chk[t].resize(w); for (int& q : chk[t]) if (fscanf(f, "%d", &q) != 1) return 2; }
    fclose(f);
    std::map<int, std::vector<int>> tab;
    f = fopen(argv[2], "r"); if (!f) return 2;
    { int t; while (fscanf(f, "%d", &t) == 1) { std::vector<int> v(256); for (int& x : v) if (fscanf(f, "%d", &x) != 1) return 2; tab[t] = v; } }
    fclose(f);
    int nblocks = 0; for (int t = 0; t < r; t++) if (isoct[t]) { nblocks++; if (!tab.count(t)) { fprintf(stderr, "no table for block %d\n", t); return 2; } }
    if ((int)tab.size() != nblocks) { fprintf(stderr, "table count\n"); return 2; }
    for (int a = 6; a + 2 < argc; a += 3) { int b = atoi(argv[a]), E = atoi(argv[a + 1]), dl = atoi(argv[a + 2]); if (!tab.count(b)) return 2; tab[b][E] += dl; if (tab[b][E] < 0) { fprintf(stderr, "negative toll\n"); return 2; } }
    std::vector<std::vector<int>> qf(n);
    for (int t = 0; t < r; t++) for (int q : chk[t]) qf[q].push_back(t);
    // item list for a given place; returns max number of simultaneously open checks
    struct Item { int kind, id; };
    auto build = [&](int pl, std::vector<Item>& items, std::vector<std::vector<int>>& touch) {
        std::vector<std::vector<int>> after(n);
        for (int t = 0; t < r; t++) if (isoct[t]) { std::vector<int> qs = chk[t]; std::sort(qs.begin(), qs.end()); after[qs[pl - 1]].push_back(t); }
        items.clear(); touch.clear();
        for (int q = 0; q < n; q++) {
            items.push_back({0, q}); touch.push_back(qf[q]);
            for (int t : after[q]) { items.push_back({1, t}); std::vector<int> ts; for (int qq : chk[t]) for (int tt : qf[qq]) ts.push_back(tt); std::sort(ts.begin(), ts.end()); ts.erase(std::unique(ts.begin(), ts.end()), ts.end()); touch.push_back(ts); }
        }
        std::vector<int> fi(r, -1), la(r, -1);
        for (int i = 0; i < (int)items.size(); i++) for (int t : touch[i]) { if (fi[t] < 0) fi[t] = i; la[t] = i; }
        int open = 0, mx = 0; std::vector<int> delta(items.size() + 1, 0);
        for (int t = 0; t < r; t++) { delta[fi[t]]++; delta[la[t] + 1]--; }
        for (int i = 0; i < (int)items.size(); i++) { open += delta[i]; mx = std::max(mx, open); }
        return mx;
    };
    std::vector<Item> items; std::vector<std::vector<int>> touch;
    if (place == 0) { int best = 1 << 30; for (int pl = 1; pl <= 8; pl++) { int m = build(pl, items, touch); if (m < best) { best = m; place = pl; } } }
    int W = build(place, items, touch); if (noclose) W = r;
    std::vector<int> fi(r, -1), la(r, -1);
    for (int i = 0; i < (int)items.size(); i++) for (int t : touch[i]) { if (fi[t] < 0) fi[t] = i; la[t] = i; }
    for (int t = 0; t < r; t++) if (fi[t] < 0) return 2;
    if (W + 1 > 34) { fprintf(stderr, "W=%d too large\n", W); return 2; }
    u64 S = (u64)1 << (W + 1);
    std::vector<u8> A(S, 255), Bv; A[0] = 0;
    std::vector<int> slot(r, -1); std::vector<char> used(W, 0);
    long nq = 0, nb = 0, nopen = 0, nclose = 0; u64 dead = (S - 1) & ~(u64)1;
    const u64 BLK = 64;
    for (int i = 0; i < (int)items.size(); i++) {
        for (int t : touch[i]) if (fi[t] == i) { int s = 0; while (used[s]) s++; used[s] = 1; slot[t] = s; dead &= ~((u64)2 << s); nopen++; }
        auto qmask = [&](int q) { u64 m = 1; for (int t : qf[q]) { if (slot[t] < 0) { fprintf(stderr, "closed check touched\n"); exit(2); } m |= (u64)2 << slot[t]; } return m; };
        u8* a = A.data();
        if (items[i].kind == 0) {
            u64 m = qmask(items[i].id); nq++;
            par(S / BLK, [&](u64 lo, u64 hi) {
                for (u64 bb = lo; bb < hi; bb++) { u64 base = bb * BLK; if (base & dead) continue;
                    for (u64 s = base; s < base + BLK; s += 2) { u64 t = s ^ m; u8 x = a[s], y = a[t]; a[s] = std::min(x, sat(y + 1)); a[t] = std::min(y, sat(x + 1)); } }
            });
        } else {
            int t = items[i].id; nb++;
            std::map<u64, int> opt; const std::vector<int>& T = tab[t];
            u64 qm[8]; for (int k = 0; k < 8; k++) qm[k] = qmask(chk[t][k]);
            for (int E = 1; E < 256; E++) { u64 key = 0; for (int k = 0; k < 8; k++) if (E >> k & 1) key ^= qm[k]; auto it = opt.find(key); if (it == opt.end() || T[E] < it->second) opt[key] = T[E]; }
            opt.erase(0);
            std::vector<std::pair<u64, int>> ov(opt.begin(), opt.end());
            Bv = A; u8* b = Bv.data();
            static const u8 io[16] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}; uint8x16_t iota = vld1q_u8(io);
            par(S / BLK, [&](u64 lo, u64 hi) {
                for (auto& kc : ov) { u64 key = kc.first; int c = kc.second;
                    u64 kh = key & ~(BLK - 1); int kl = (int)(key & 63);
                    uint8x16_t perm = veorq_u8(iota, vdupq_n_u8((u8)(kl & 15))), cv = vdupq_n_u8((u8)c);
                    for (u64 bb = lo; bb < hi; bb++) { u64 base = bb * BLK; if (base & dead) continue;
                        const u8* src = a + (base ^ kh);
                        for (int v = 0; v < 4; v++) {
                            uint8x16_t x = vqtbl1q_u8(vld1q_u8(src + 16 * (v ^ (kl >> 4))), perm);
                            vst1q_u8(b + base + 16 * v, vminq_u8(vld1q_u8(b + base + 16 * v), vqaddq_u8(x, cv)));
                        } } }
            });
            A.swap(Bv);
        }
        if (!noclose) for (int t : touch[i]) if (la[t] == i) {
            u64 bit = (u64)2 << slot[t]; u8* a2 = A.data();
            par(S / BLK, [&](u64 lo, u64 hi) { for (u64 s = lo * BLK; s < hi * BLK; s++) if (s & bit) a2[s] = 255; });
            dead |= bit; used[slot[t]] = 0; slot[t] = -1; nclose++;
        }
    }
    printf("d=%d qubit_items=%ld block_items=%ld opened=%ld closed=%ld place=%d state_bits=%d result=%d even_class=%d\n", d, nq, nb, nopen, nclose, place, W + 1, (int)A[1], (int)A[0]);
    return 0;
}
