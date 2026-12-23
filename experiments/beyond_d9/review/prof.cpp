// Referee's direct savings profiles: eta(e) = min{ wt(y+e) : y in ker H, wt(y) odd } for e = every local pattern of
// every octagon.  Parametrisation: y = 1 + sum_f c_f * face_f (valid because rank H = (n-1)/2, checked separately),
// DP over the face coefficients c_f of "open" faces along the qubit order of the input file; forward/backward messages.
// usage: prof code.txt out_tables.txt [threads] [npat=256]
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <thread>
#include <algorithm>
typedef uint32_t u32; typedef uint8_t u8;
int d, n, r, W; std::vector<std::vector<int>> chk; std::vector<int> isoct;
std::vector<u32> liveB, liveD, liveA, openm, closem, qm;   // per position
static inline int par(u32 x) { return __builtin_popcount(x) & 1; }
// one forward step at position i with error bit e: in over subsets of liveB[i], out over subsets of liveA[i]
static void fstep(int i, int e, const u8* in, u8* tmp, u8* out) {
    u32 LD = liveD[i], om = openm[i], cm = closem[i], m = qm[i], LA = liveA[i];
    for (u32 s = LD;; s = (s - 1) & LD) { tmp[s] = in[s & ~om] + ((1 ^ par(s & m)) ^ e); if (!s) break; }
    if (!cm) { if (tmp != out) for (u32 s = LA;; s = (s - 1) & LA) { out[s] = tmp[s]; if (!s) break; } return; }
    for (u32 s = LA;; s = (s - 1) & LA) {
        u8 v = 255;
        for (u32 c = cm;; c = (c - 1) & cm) { v = std::min(v, tmp[s | c]); if (!c) break; }
        out[s] = v; if (!s) break;
    }
}
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "r"); if (!f) return 2;
    int NT = argc > 3 ? atoi(argv[3]) : 4, NP = argc > 4 ? atoi(argv[4]) : 256;
    if (fscanf(f, "%d %d %d", &d, &n, &r) != 3) return 2;
    chk.resize(r); isoct.resize(r);
    for (int t = 0; t < r; t++) { int w; if (fscanf(f, "%d %d", &isoct[t], &w) != 2) return 2; chk[t].resize(w); for (int& q : chk[t]) if (fscanf(f, "%d", &q) != 1) return 2; }
    std::vector<int> first(r), last(r), slot(r, -1);
    std::vector<std::vector<int>> qf(n);
    for (int t = 0; t < r; t++) { first[t] = *std::min_element(chk[t].begin(), chk[t].end()); last[t] = *std::max_element(chk[t].begin(), chk[t].end()); for (int q : chk[t]) qf[q].push_back(t); }
    liveB.assign(n + 1, 0); liveD.assign(n, 0); liveA.assign(n, 0); openm.assign(n, 0); closem.assign(n, 0); qm.assign(n, 0);
    u32 live = 0; W = 0;
    for (int i = 0; i < n; i++) {
        liveB[i] = live;
        for (int t : qf[i]) if (first[t] == i) { int s = 0; while (live >> s & 1) s++; slot[t] = s; live |= 1u << s; openm[i] |= 1u << s; W = std::max(W, s + 1); }
        liveD[i] = live;
        for (int t : qf[i]) { qm[i] |= 1u << slot[t]; if (last[t] == i) closem[i] |= 1u << slot[t]; }
        live &= ~closem[i]; liveA[i] = live;
    }
    liveB[n] = live; if (live) { fprintf(stderr, "live at end\n"); return 2; }
    size_t S = (size_t)1 << W;
    fprintf(stderr, "d=%d n=%d r=%d W=%d\n", d, n, r, W);
    // forward F[i] (before position i), backward Bk[i] (cost of positions i..n-1), both with e = 0
    std::vector<std::vector<u8>> F(n + 1), Bk(n + 1);
    std::vector<u8> tmp(S);
    F[0].assign(S, 255); F[0][0] = 0;
    for (int i = 0; i < n; i++) { F[i + 1].assign(S, 255); fstep(i, 0, F[i].data(), tmp.data(), F[i + 1].data()); }
    int dist = F[n][0];
    Bk[n].assign(S, 255); Bk[n][0] = 0;
    for (int i = n - 1; i >= 0; i--) {
        Bk[i].assign(S, 255);
        u32 LD = liveD[i], om = openm[i], cm = closem[i], m = qm[i], LB = liveB[i];
        for (u32 s = LD;; s = (s - 1) & LD) { tmp[s] = Bk[i + 1][s & ~cm] + (1 ^ par(s & m)); if (!s) break; }
        for (u32 s = LB;; s = (s - 1) & LB) {
            u8 v = 255;
            for (u32 o = om;; o = (o - 1) & om) { v = std::min(v, tmp[s | o]); if (!o) break; }
            Bk[i][s] = v; if (!s) break;
        }
    }
    printf("distance_forward %d distance_backward %d\n", dist, (int)Bk[0][0]);
    FILE* out = fopen(argv[2], "w");
    long nb = 0;
    for (int t = 0; t < r; t++) if (isoct[t]) {
        const std::vector<int>& qs = chk[t];
        int p0 = *std::min_element(qs.begin(), qs.end()), p1 = *std::max_element(qs.begin(), qs.end());
        std::vector<int> eta(256, -1);
        auto work = [&](int tid) {
            std::vector<u8> a(S), b(S), tm(S);
            for (int E = tid; E < NP; E += NT) {
                std::vector<int> e(n, 0);
                for (int k = 0; k < 8; k++) if (E >> k & 1) e[qs[k]] = 1;
                const u8* cur = F[p0].data();
                for (int i = p0; i <= p1; i++) { u8* o = (cur == a.data()) ? b.data() : a.data(); fstep(i, e[i], cur, tm.data(), o); cur = o; }
                u32 LA = liveA[p1]; int best = 1 << 20; const u8* bk = Bk[p1 + 1].data();
                for (u32 s = LA;; s = (s - 1) & LA) { best = std::min(best, (int)cur[s] + (int)bk[s]); if (!s) break; }
                eta[E] = best;
            }
        };
        std::vector<std::thread> th; for (int i = 0; i < NT; i++) th.emplace_back(work, i); for (auto& x : th) x.join();
        fprintf(out, "%d", t); for (int E = 0; E < NP; E++) fprintf(out, " %d", d - eta[E]); fprintf(out, "\n"); fflush(out); nb++;
    }
    fclose(out);
    printf("blocks %ld written\n", nb);
    return 0;
}
