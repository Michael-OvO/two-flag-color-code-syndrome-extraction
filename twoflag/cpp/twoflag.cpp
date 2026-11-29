// twoflag.cpp -- dependency-free fast path of the two-flag distance verifier.
//
// Same mathematics as the Python package `twoflag` (see twoflag/verify.py):
// a schedule S = (pi, placement) preserves distance d iff
//     min_{(E_b)} sum_b kappa_S(E_b) + M_d(sum_b H e_b, 1 + sum_b |E_b|) >= d,
// where kappa_S is the capped local toll table of a weight-8 block and M_d the
// capped fixed-part table.  kappa_{pi,P} = kappa_{id,P} o (pi^{-1} on patterns),
// so the verdict depends on S only through the capped table.  The sweep:
//   1. base table T_P (pi = id) for each selected placement P;
//   2. group placements into S_8-orbits of base tables (canonical = lexicographic
//      minimum over pi of the permuted table);
//   3. per orbit representative R: enumerate all 40320 permuted tables, sort and
//      deduplicate them, and run the global check once per DISTINCT table;
//   4. for P in the orbit, T_P = perm(R, tau_P), so kappa_{pi,P} = perm(R, pi o tau_P).
//
// Witness stream (--witness-stream): for EVERY schedule of the 954 x 8! space,
// one line "<placement> <pi> V" (valid) or "<placement> <pi> W <faults>" with an
// explicit bad set of < d faults, for the independent checker certify/certcheck.
// Fault names: q<qubit> (data X), f<row>.<k> (flipped flag measurement; k = 0 for
// a weight-4 check, k = 0/1 for the flag labelled '1'/'2' of a weight-8 check),
// g<row>.<pos> (X on the syndrome ancilla of check `row` just before its event
// `pos`; weight-4 gadget events are d0 F d1 d2 F d3).
//
// Conventions shared with Python: placement strings over 'D','1','2', canonical
// = first flag char is '1', id = index in ASCII-sorted list; pi[g] = local index
// of the g-th data CNOT; state key = (syndrome << 1) | parity; legacy
// config_index = pair * 40320 + lexicographic Lehmer rank of pi.
//
// Build: clang++ -std=c++20 -O3 -o twoflag twoflag.cpp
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
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <tuple>
#include <vector>

using u8 = uint8_t;
using u32 = uint32_t;
using u64 = uint64_t;
using Table = std::array<u8, 256>;
using Perm = std::array<u8, 8>;

static constexpr int NPERM = 40320;

// ------------------------------------------------------------------ codes
struct Code {
    int d = 0, n = 0, r = 0;
    std::vector<std::vector<int>> checks;
    std::vector<int> w8, w4;
    std::vector<u64> masks;
    u32 syndrome(u64 e) const {
        u32 s = 0;
        for (int i = 0; i < r; ++i) s |= u32(__builtin_popcountll(e & masks[i]) & 1) << i;
        return s;
    }
    u64 embed(int row, u32 local) const {
        u64 out = 0;
        for (size_t i = 0; i < checks[row].size(); ++i)
            if (local >> i & 1) out |= u64(1) << checks[row][i];
        return out;
    }
    u32 key(u64 e) const { return (syndrome(e) << 1) | u32(__builtin_popcountll(e) & 1); }
};

static Code make_code(int d) {
    using V = std::vector<std::vector<int>>;
    V d7 = {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},
            {6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},
            {12,18,24,25},{16,17,22,23},{18,19,25,26},{20,21,27,28},{22,23,29,30}};
    Code c; c.d = d;
    if (d == 3) { c.n = 7; c.checks = {{0,1,2,3},{0,2,4,5},{2,3,5,6}}; }
    else if (d == 5) {
        c.n = 17;
        c.checks = {{0,1,2,3},{0,2,4,5},{4,5,8,9},{8,9,12,13},{7,11,15,16},{6,7,10,11},
                    {10,11,14,15},{2,3,5,6,9,10,13,14}};
    } else if (d == 7) { c.n = 31; c.checks = d7; }
    else if (d == 9) {
        c.n = 49;
        c.checks = V(d7.begin(), d7.begin() + 12);
        V rest = {{18,19,25,26,33,34,41,42},{20,21,27,28,35,36,43,44},{22,23,29,30,37,38,45,46},
                  {24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,40,41},
                  {36,37,44,45},{34,35,42,43},{38,39,46,47},{31,39,47,48}};
        c.checks.insert(c.checks.end(), rest.begin(), rest.end());
    } else { fprintf(stderr, "unsupported distance %d\n", d); exit(2); }
    c.r = int(c.checks.size());
    for (int i = 0; i < c.r; ++i) {
        u64 m = 0; for (int q : c.checks[i]) m |= u64(1) << q;
        c.masks.push_back(m);
        (c.checks[i].size() == 8 ? c.w8 : c.w4).push_back(i);
    }
    return c;
}

// ------------------------------------------------------------------ placements
static bool admissible(const std::string& s) {
    for (char f : {'1', '2'}) {
        size_t a = s.find(f), b = s.find(f, a + 1);
        if (s.substr(a, b - a).find('D') == std::string::npos) return false;
    }
    return true;
}
static std::string canonical(std::string s) {
    for (char ch : s) if (ch == '1' || ch == '2') {
        if (ch == '2') for (auto& x : s) x = (x == '1') ? '2' : (x == '2') ? '1' : x;
        break;
    }
    return s;
}
static std::vector<std::string> all_placements() {
    std::set<std::string> out;
    for (int mask = 0; mask < (1 << 12); ++mask) {
        if (__builtin_popcount(mask) != 4) continue;
        std::vector<int> pos; for (int i = 0; i < 12; ++i) if (mask >> i & 1) pos.push_back(i);
        std::string lab = "1122";
        do {
            std::string s(12, 'D');
            for (int k = 0; k < 4; ++k) s[pos[k]] = lab[k];
            if (admissible(s)) out.insert(canonical(s));
        } while (std::next_permutation(lab.begin(), lab.end()));
    }
    return {out.begin(), out.end()};
}
struct LegacyPair { int s1, e1, s2, e2, twist; };
static std::vector<LegacyPair> legacy_pairs() {
    std::vector<std::pair<int,int>> singles;
    for (int a = 0; a < 9; ++a) for (int b = a + 1; b < 9; ++b) singles.push_back({a, b});
    std::vector<LegacyPair> out;
    for (int i = 0; i < 36; ++i) for (int j = i + 1; j < 36; ++j)
        out.push_back({singles[i].first, singles[i].second, singles[j].first, singles[j].second, -1});
    for (int a = 0; a < 9; ++a) for (int b = a + 1; b < 9; ++b) for (int c = b + 1; c < 9; ++c)
        out.push_back({a, b, b, c, b});
    return out;
}
static std::string legacy_sequence(const LegacyPair& p) {
    std::string s;
    for (int g = 0; g <= 8; ++g) {
        std::array<std::pair<int,char>,4> ord = (g == p.twist)
            ? std::array<std::pair<int,char>,4>{{{p.s1,'1'},{p.s2,'2'},{p.e2,'2'},{p.e1,'1'}}}
            : std::array<std::pair<int,char>,4>{{{p.s1,'1'},{p.e1,'1'},{p.s2,'2'},{p.e2,'2'}}};
        for (auto& [gap, ch] : ord) if (gap == g) s += ch;
        if (g < 8) s += 'D';
    }
    return s;
}

// ------------------------------------------------------------------ permutations
static int factorial(int k) { int f = 1; for (int i = 2; i <= k; ++i) f *= i; return f; }
static int lehmer_rank(const Perm& p) {
    int r = 0;
    for (int i = 0; i < 8; ++i) {
        int sm = 0; for (int j = i + 1; j < 8; ++j) sm += p[j] < p[i];
        r += sm * factorial(7 - i);
    }
    return r;
}
static Perm lehmer_unrank(int idx) {
    std::vector<int> el = {0,1,2,3,4,5,6,7}; Perm out{};
    for (int i = 7, k = 0; i >= 0; --i, ++k) {
        int f = factorial(i), q = idx / f; idx %= f;
        out[k] = u8(el[q]); el.erase(el.begin() + q);
    }
    return out;
}
static Perm compose(const Perm& a, const Perm& b) { Perm c{}; for (int g = 0; g < 8; ++g) c[g] = a[b[g]]; return c; }
static Perm inverse(const Perm& a) { Perm c{}; for (int g = 0; g < 8; ++g) c[a[g]] = u8(g); return c; }

// perm(T, pi)[E_local] = T[time(E_local)], time bit g set iff E_local has bit pi[g].
static void permute_table(const Table& T, const Perm& pi, Table& out) {
    Perm inv = inverse(pi);
    u8 timeof[256]; timeof[0] = 0; out[0] = T[0];
    for (int E = 1; E < 256; ++E) {
        timeof[E] = u8(timeof[E & (E - 1)] | (1u << inv[__builtin_ctz(E)]));
        out[E] = T[timeof[E]];
    }
}

// ------------------------------------------------------------------ tables
struct Ev { char kind; int x; };  // 'd' local index, or 'f' flag index

// kappa over all local data patterns; optionally the argmin location subset Y
// (bit k = event k) for every pattern with kappa < cap.
static Table kappa_table(const std::vector<Ev>& ev, int cap, std::array<uint16_t,256>* arg = nullptr) {
    int m = int(ev.size());
    std::vector<std::pair<u32,u32>> loc(m);  // suffix columns
    u32 dm = 0, fm = 0;
    for (int k = m - 1; k >= 0; --k) {
        if (ev[k].kind == 'd') dm ^= 1u << ev[k].x; else fm ^= 1u << ev[k].x;
        loc[k] = {dm, fm};
    }
    Table t; t.fill(u8(cap));
    for (u32 Y = 0; Y < (1u << m); ++Y) {
        u32 d = 0, f = 0;
        for (int k = 0; k < m; ++k) if (Y >> k & 1) { d ^= loc[k].first; f ^= loc[k].second; }
        int c = __builtin_popcount(Y) + __builtin_popcount(f);
        if (c < t[d]) { t[d] = u8(c); if (arg) (*arg)[d] = uint16_t(Y); }
    }
    return t;
}
static std::vector<Ev> placement_events(const std::string& s, const Perm& pi) {
    std::vector<Ev> ev; int g = 0;
    for (char ch : s) { if (ch == 'D') ev.push_back({'d', pi[g++]}); else ev.push_back({'f', ch - '1'}); }
    return ev;
}

// A generator of the fixed part's Cayley graph: one data column (row < 0,
// a = qubit) or a weight-4 gadget pattern (row = check, a = local pattern).
struct Gen { u32 key; int cost, row, a; };

struct Model {
    Code code;
    int d;
    std::vector<u8> M;                       // fixed-part table, index (syn<<1)|par
    std::vector<std::array<u32,256>> keys;   // per weight-8 block: key of local pattern E
    std::vector<Gen> gens;                   // fixed-part generators (cheapest per key)
    std::vector<uint16_t> Mgen;              // witness mode: last generator on a shortest path
    std::array<uint16_t,256> w4arg{};        // witness mode: argmin subset of the weight-4 gadget
};

static const std::vector<Ev> W4_EVENTS = {{'d',0},{'f',0},{'d',1},{'d',2},{'f',0},{'d',3}};

static Model make_model(int d, bool with_parents = false) {
    Model md; md.code = make_code(d); md.d = d;
    const Code& c = md.code;
    // generators of the fixed part: data columns and weight-4 gadget patterns
    std::map<u32,Gen> best_gen;
    auto add = [&](Gen g) { if (g.key && g.cost < d) { auto it = best_gen.find(g.key); if (it == best_gen.end() || it->second.cost > g.cost) best_gen[g.key] = g; } };
    for (int q = 0; q < c.n; ++q) add({c.key(u64(1) << q), 1, -1, q});
    Table k4 = kappa_table(W4_EVENTS, d, &md.w4arg);
    for (int row : c.w4) for (u32 E = 1; E < 16; ++E) add({c.key(c.embed(row, E)), k4[E], row, int(E)});
    for (auto& [k, g] : best_gen) md.gens.push_back(g);
    size_t S = size_t(1) << (c.r + 1);
    md.M.assign(S, u8(d)); md.M[0] = 0;
    if (with_parents) md.Mgen.assign(S, 0xFFFF);
    std::vector<u32> frontier;
    // Dial's algorithm: every generator costs >= 1, so the states of cost `level`
    // are final when that level is expanded and M[t] = M[t ^ g] + cost(g) for the
    // recorded generator g (a shortest-path tree for witness reconstruction).
    for (int level = 0; level < d - 1; ++level) {
        frontier.clear();
        for (size_t s = 0; s < S; ++s) if (md.M[s] == level) frontier.push_back(u32(s));
        for (size_t gi = 0; gi < md.gens.size(); ++gi) {
            const Gen& g = md.gens[gi];
            int val = level + g.cost; if (val >= d) continue;
            for (u32 s : frontier) {
                u32 t = s ^ g.key;
                if (md.M[t] > val) { md.M[t] = u8(val); if (with_parents) md.Mgen[t] = uint16_t(gi); }
            }
        }
    }
    for (int row : c.w8) {
        std::array<u32,256> k{};
        for (u32 E = 0; E < 256; ++E) k[E] = c.key(c.embed(row, E));
        md.keys.push_back(k);
    }
    return md;
}

// ------------------------------------------------------------------ global check
struct Scratch {
    std::vector<u8> best; std::vector<u32> touched;
    std::vector<std::pair<u32,u8>> snap;
    std::vector<std::vector<std::pair<u32,u8>>> moves;
    explicit Scratch(const Model& m) : best(size_t(1) << (m.code.r + 1), 255), moves(m.keys.size()) {}
};

// Exact min bad-set weight capped at d (early_exit: only "< d" vs "== d" is exact).
static int min_bad_weight(const Model& m, const Table& t, Scratch& sc, bool early_exit, u64* work = nullptr) {
    const int d = m.d; const u8* M = m.M.data();
    int best = M[1];
    if (best >= d) best = d;
    if (early_exit && best < d) return best;
    for (size_t b = 0; b < m.keys.size(); ++b) {
        auto& mv = sc.moves[b]; mv.clear();
        for (int E = 1; E < 256; ++E) {
            int c = t[E]; if (c >= d) continue;
            u32 k = m.keys[b][E];
            if (c >= M[k]) continue;  // dominated by E = 0 plus fixed columns
            mv.push_back({k, u8(c)});
        }
        std::sort(mv.begin(), mv.end());
        size_t w = 0;
        for (size_t i = 0; i < mv.size(); ++i) if (w == 0 || mv[w-1].first != mv[i].first) mv[w++] = mv[i];
        mv.resize(w);
        if (early_exit) {  // single-block violations first (cheap filter)
            for (auto& [k, c] : mv) if (c + M[k ^ 1] < d) return c + M[k ^ 1];
        }
    }
    sc.touched.clear(); sc.best[0] = 0; sc.touched.push_back(0);
    u64 ops = 0;
    for (size_t b = 0; b < m.keys.size() && best > 0; ++b) {
        sc.snap.clear();
        for (u32 s : sc.touched) sc.snap.push_back({s, sc.best[s]});
        for (auto& [s, c] : sc.snap) {
            for (auto& [g, w] : sc.moves[b]) {
                int nc = c + w; if (nc >= d) continue;
                u32 x = s ^ g; ++ops;
                if (nc < sc.best[x]) {
                    if (sc.best[x] == 255) sc.touched.push_back(x);
                    sc.best[x] = u8(nc);
                    int tot = nc + M[x ^ 1];
                    if (tot < best) { best = tot; if (early_exit && best < d) goto done; }
                }
            }
        }
    }
done:
    for (u32 s : sc.touched) sc.best[s] = 255;
    if (work) *work += ops;
    return std::min(best, d);
}

// ------------------------------------------------------------------ utilities
template <class F> static void parallel_for(int n, int threads, F f) {
    std::atomic<int> next{0};
    std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) pool.emplace_back([&, t] { for (int i; (i = next++) < n;) f(i, t); });
    for (auto& th : pool) th.join();
}
static double now_s() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static std::string perm_str(const Perm& p) { std::string s; for (u8 x : p) s += char('0' + x); return s; }
// Strict: exactly the 8 digits of a permutation of 0..7 (surrounding blanks allowed).
static Perm parse_perm(const std::string& raw) {
    size_t a = raw.find_first_not_of(" \t\r"), b = raw.find_last_not_of(" \t\r");
    std::string s = a == std::string::npos ? "" : raw.substr(a, b - a + 1);
    Perm p{}; int seen = 0;
    bool ok = s.size() == 8;
    for (int k = 0; ok && k < 8; ++k) {
        int v = s[k] - '0';
        if (v < 0 || v > 7 || (seen >> v & 1)) ok = false; else { p[k] = u8(v); seen |= 1 << v; }
    }
    if (!ok) { fprintf(stderr, "bad permutation '%s' (need 8 distinct digits 0..7)\n", raw.c_str()); exit(2); }
    return p;
}

enum class WitnessMode { First, DpOnly, Minimum };  // see find_violation

struct Args {
    int d = 5, threads = int(std::max(1u, std::thread::hardware_concurrency()));
    std::string placements = "all", out, counts, schedules;
    bool list = false, dump = false, verdict_only = false, witness_stream = false;
    WitnessMode witness_mode = WitnessMode::First;
};

// ------------------------------------------------------------------ sweep
static int run_sweep(const Args& a) {
    double t0 = now_s();
    Model m = make_model(a.d);
    double t_model = now_s() - t0;
    auto P = all_placements();
    auto LP = legacy_pairs();
    std::map<std::string,int> pid_of; for (size_t i = 0; i < P.size(); ++i) pid_of[P[i]] = int(i);
    std::vector<int> legacy_of(P.size(), -1);
    for (size_t p = 0; p < LP.size(); ++p) legacy_of[pid_of.at(canonical(legacy_sequence(LP[p])))] = int(p);
    std::vector<int> sel;
    for (size_t i = 0; i < P.size(); ++i) if (a.placements == "all" || legacy_of[i] >= 0) sel.push_back(int(i));
    if (a.placements != "all" && a.placements != "legacy714") { fprintf(stderr, "--placements all|legacy714\n"); return 2; }

    std::vector<Perm> perms(NPERM); for (int i = 0; i < NPERM; ++i) perms[i] = lehmer_unrank(i);
    Perm id = perms[0];

    // 1. base tables and dedup
    std::vector<Table> base(sel.size());
    for (size_t i = 0; i < sel.size(); ++i) base[i] = kappa_table(placement_events(P[sel[i]], id), a.d);
    std::map<Table,int> distinct_base_idx; std::vector<Table> dbase; std::vector<int> base_of(sel.size());
    for (size_t i = 0; i < sel.size(); ++i) {
        auto it = distinct_base_idx.find(base[i]);
        if (it == distinct_base_idx.end()) { it = distinct_base_idx.emplace(base[i], int(dbase.size())).first; dbase.push_back(base[i]); }
        base_of[i] = it->second;
    }
    // 2. canonical form (lexicographic min over pi) of each distinct base table
    std::vector<Table> canon(dbase.size()); std::vector<int> canon_pi(dbase.size());
    parallel_for(int(dbase.size()), a.threads, [&](int j, int) {
        Table cur, mn; mn.fill(255); int arg = 0;
        for (int pi = 0; pi < NPERM; ++pi) { permute_table(dbase[j], perms[pi], cur); if (cur < mn) { mn = cur; arg = pi; } }
        canon[j] = mn; canon_pi[j] = arg;
    });
    std::map<Table,int> orbit_idx; std::vector<int> orbit_of(dbase.size()), orbit_rep;
    for (size_t j = 0; j < dbase.size(); ++j) {
        auto it = orbit_idx.find(canon[j]);
        if (it == orbit_idx.end()) { it = orbit_idx.emplace(canon[j], int(orbit_rep.size())).first; orbit_rep.push_back(int(j)); }
        orbit_of[j] = it->second;
    }
    double t_tables = now_s() - t0 - t_model;

    // 3. per orbit: distinct tables, one global check each
    int nor = int(orbit_rep.size());
    std::vector<std::vector<u8>> verdict(nor);       // indexed by Lehmer rank of pi, for rep R
    std::vector<long> n_distinct(nor), n_distinct_valid(nor);
    std::vector<double> orbit_time(nor);
    std::vector<Scratch> scratch; for (int t = 0; t < a.threads; ++t) scratch.emplace_back(m);
    std::vector<u64> work(a.threads, 0);
    parallel_for(nor, a.threads, [&](int o, int tid) {
        double ts = now_s();
        const Table& R = dbase[orbit_rep[o]];
        std::vector<Table> tabs(NPERM);
        for (int pi = 0; pi < NPERM; ++pi) permute_table(R, perms[pi], tabs[pi]);
        std::vector<int> order(NPERM); for (int i = 0; i < NPERM; ++i) order[i] = i;
        std::sort(order.begin(), order.end(), [&](int x, int y) { return tabs[x] < tabs[y]; });
        verdict[o].assign(NPERM, 0);
        long nd = 0, nv = 0; u8 v = 0;
        for (int i = 0; i < NPERM; ++i) {
            if (i == 0 || tabs[order[i]] != tabs[order[i-1]]) {
                ++nd;
                v = min_bad_weight(m, tabs[order[i]], scratch[tid], true, &work[tid]) >= a.d;
                nv += v;
            }
            verdict[o][order[i]] = v;
        }
        n_distinct[o] = nd; n_distinct_valid[o] = nv; orbit_time[o] = now_s() - ts;
    });
    double t_check = now_s() - t0 - t_model - t_tables;

    // 4. expand to schedules: kappa_{pi,P} = perm(R, pi o tau_P), tau_P = (pi*_P)^{-1} o rho
    std::vector<long> count(sel.size(), 0);
    std::vector<std::string> rows(sel.size());
    std::vector<int> mismatches(a.threads, 0);
    parallel_for(int(sel.size()), a.threads, [&](int i, int tid) {
        int j = base_of[i], o = orbit_of[j], rep = orbit_rep[o];
        Perm tau = compose(inverse(perms[canon_pi[j]]), perms[canon_pi[rep]]);
        {   // self-check of the orbit bookkeeping on a few pi
            Table x, y;
            for (int pi : {0, 1, 777, 40319}) {
                permute_table(base[i], perms[pi], x);
                permute_table(dbase[rep], compose(perms[pi], tau), y);
                if (x != y) ++mismatches[tid];
            }
        }
        std::string out; long c = 0;
        int pid = sel[i]; int lp = legacy_of[pid];
        for (int pi = 0; pi < NPERM; ++pi) {
            if (!verdict[o][lehmer_rank(compose(perms[pi], tau))]) continue;
            ++c;
            if (!a.out.empty()) {
                out += std::to_string(pid); out += ',';
                if (lp >= 0) out += std::to_string(long(lp) * NPERM + pi);
                out += ','; out += perm_str(perms[pi]); out += '\n';
            }
        }
        count[i] = c; rows[i] = std::move(out);
    });
    int mism = 0; for (int x : mismatches) mism += x;
    if (mism) { fprintf(stderr, "internal error: orbit bookkeeping mismatch (%d)\n", mism); return 3; }
    double t_expand = now_s() - t0 - t_model - t_tables - t_check;

    if (!a.out.empty()) {
        std::ofstream f(a.out);
        f << "placement_id,legacy_config_index,pi\n";
        for (auto& r : rows) f << r;
    }
    long total = 0, total_legacy = 0, nd = 0, ndv = 0;
    for (size_t i = 0; i < sel.size(); ++i) { total += count[i]; if (legacy_of[sel[i]] >= 0) total_legacy += count[i]; }
    for (int o = 0; o < nor; ++o) { nd += n_distinct[o]; ndv += n_distinct_valid[o]; }
    if (!a.counts.empty()) {
        std::ofstream f(a.counts);
        f << "placement_id,placement,legacy_pair,orbit,valid_count\n";
        for (size_t i = 0; i < sel.size(); ++i)
            f << sel[i] << ',' << P[sel[i]] << ',' << legacy_of[sel[i]] << ',' << orbit_of[base_of[i]] << ',' << count[i] << '\n';
    }
    u64 wsum = 0; for (auto w : work) wsum += w;
    double tmax = 0; for (double x : orbit_time) tmax = std::max(tmax, x);
    printf("{\"distance\": %d, \"placements\": \"%s\", \"n_placements\": %zu, \"n_schedules\": %ld, "
           "\"n_valid\": %ld, \"n_valid_legacy714\": %ld, \"distinct_base_tables\": %zu, \"orbits\": %d, "
           "\"distinct_capped_tables\": %ld, \"distinct_valid_tables\": %ld, \"dp_ops\": %llu, "
           "\"threads\": %d, \"time_model_s\": %.3f, \"time_tables_s\": %.3f, \"time_check_s\": %.3f, "
           "\"time_expand_s\": %.3f, \"time_total_s\": %.3f, \"max_orbit_time_s\": %.3f, "
           "\"check_time_per_distinct_table_us\": %.3f}\n",
           a.d, a.placements.c_str(), sel.size(), long(sel.size()) * NPERM, total, total_legacy, dbase.size(), nor,
           nd, ndv, (unsigned long long)wsum, a.threads, t_model, t_tables, t_check, t_expand, now_s() - t0, tmax,
           nd ? 1e6 * t_check * a.threads / double(nd) : 0.0);
    return 0;
}

// ------------------------------------------------------------------ explicit schedules
static int run_schedules(const Args& a) {
    double t0 = now_s();
    Model m = make_model(a.d);
    auto P = all_placements();
    std::ifstream in(a.schedules);
    if (!in) { fprintf(stderr, "cannot open %s\n", a.schedules.c_str()); return 2; }
    std::vector<std::pair<int,Perm>> sch; std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#' || line.rfind("placement_id", 0) == 0) continue;  // blank, comment, header
        // format: placement_id,<legacy idx or empty>,pi   or   placement_id,pi
        std::vector<std::string> f; std::stringstream ss(line); std::string tok;
        while (std::getline(ss, tok, ',')) f.push_back(tok);
        if (f.size() < 2 || f[0].find_first_not_of("0123456789") != std::string::npos) {
            fprintf(stderr, "bad schedule line '%s'\n", line.c_str()); return 2;
        }
        long pid = std::stol(f[0]);
        if (pid < 0 || pid >= long(P.size())) {
            fprintf(stderr, "placement_id %ld out of range [0, %zu)\n", pid, P.size()); return 2;
        }
        sch.push_back({int(pid), parse_perm(f.back())});
    }
    Perm id{}; for (int g = 0; g < 8; ++g) id[g] = u8(g);
    std::vector<Table> base(P.size()); std::vector<char> have(P.size(), 0);
    for (auto& [pid, pi] : sch) if (!have[pid]) { base[pid] = kappa_table(placement_events(P[pid], id), a.d); have[pid] = 1; }
    std::vector<Table> tabs(sch.size());
    for (size_t i = 0; i < sch.size(); ++i) permute_table(base[sch[i].first], sch[i].second, tabs[i]);
    std::vector<int> order(sch.size()); for (size_t i = 0; i < order.size(); ++i) order[i] = int(i);
    std::sort(order.begin(), order.end(), [&](int x, int y) { return tabs[x] < tabs[y]; });
    std::vector<int> uniq;  // representatives (positions in order) of distinct tables
    for (size_t i = 0; i < order.size(); ++i) if (i == 0 || tabs[order[i]] != tabs[order[i-1]]) uniq.push_back(int(i));
    std::vector<int> res(uniq.size());
    std::vector<Scratch> scratch; for (int t = 0; t < a.threads; ++t) scratch.emplace_back(m);
    double t1 = now_s();
    parallel_for(int(uniq.size()), a.threads, [&](int u, int tid) {
        res[u] = min_bad_weight(m, tabs[order[uniq[u]]], scratch[tid], a.verdict_only);
    });
    double tcheck = now_s() - t1;
    std::vector<int> w(sch.size());
    for (size_t u = 0; u < uniq.size(); ++u) {
        size_t end = u + 1 < uniq.size() ? size_t(uniq[u + 1]) : order.size();
        for (size_t i = uniq[u]; i < end; ++i) w[order[i]] = res[u];
    }
    long nvalid = 0;
    std::ostream* os = &std::cout; std::ofstream f;
    if (!a.out.empty()) { f.open(a.out); os = &f; }
    *os << "placement_id,pi,min_weight,preserves\n";
    for (size_t i = 0; i < sch.size(); ++i) {
        nvalid += w[i] >= a.d;
        *os << sch[i].first << ',' << perm_str(sch[i].second) << ',' << w[i] << ',' << (w[i] >= a.d) << '\n';
    }
    fprintf(stderr, "{\"distance\": %d, \"n_schedules\": %zu, \"distinct_tables\": %zu, \"n_valid\": %ld, "
            "\"time_model_s\": %.3f, \"time_check_s\": %.3f, \"check_time_per_distinct_table_ms\": %.4f}\n",
            a.d, sch.size(), uniq.size(), nvalid, t1 - t0, tcheck,
            uniq.empty() ? 0.0 : 1e3 * tcheck * a.threads / double(uniq.size()));
    return 0;
}

// ------------------------------------------------------------------ witness stream
// A pattern-level violation: blocks b_i with local patterns E_i (distinct blocks)
// and the fixed-part state t, with sum_i kappa(E_i) + M[t] < d and
// t = 1 ^ sum_i key_b(E_i).  It depends on the schedule only through the capped
// table, so one is found per distinct table and then made concrete per schedule.
struct PatWit { int nb = 0; u8 block[16]; u8 E[16]; u32 fixed = 0; };

struct WScratch {
    std::vector<u8> best; std::vector<u32> node_of, touched;
    std::vector<std::tuple<u32,u8,u32>> snap;
    std::vector<std::vector<std::tuple<u32,u8,u8>>> moves;  // (key, cost, E)
    std::vector<std::array<u32,3>> nodes;                   // (parent node, block, E)
    explicit WScratch(const Model& m) : best(size_t(1) << (m.code.r + 1), 255),
        node_of(size_t(1) << (m.code.r + 1), 0), moves(m.keys.size()) {}
};

// Same search as min_bad_weight (dominance pruning, single-block filter, then the
// block DP applying each block once from a snapshot), but every DP state keeps a
// node chain (immutable nodes, each pointing to a node of an earlier block), so a
// violation is returned with its patterns.  false = valid.  Modes:
//   First    the first violation found (what the certificate stream uses);
//   DpOnly   testing: skip the single-block filter, so witnesses come from the DP;
//   Minimum  the minimum-weight violation (full DP, no early exit), so the witness
//            size is the exact minimum bad-set weight of the table.
static bool find_violation(const Model& m, const Table& t, WScratch& sc, PatWit& w,
                           WitnessMode mode = WitnessMode::First) {
    const int d = m.d; const u8* M = m.M.data();
    const bool stop_at_first = mode != WitnessMode::Minimum;
    int best = d;
    w.nb = 0;
    if (M[1] < d) { best = M[1]; w.fixed = 1; if (stop_at_first) return true; }
    for (size_t b = 0; b < m.keys.size(); ++b) {
        auto& mv = sc.moves[b]; mv.clear();
        for (int E = 1; E < 256; ++E) {
            int c = t[E]; if (c >= d) continue;
            u32 k = m.keys[b][E];
            if (c >= M[k]) continue;
            mv.push_back({k, u8(c), u8(E)});
        }
        std::sort(mv.begin(), mv.end());
        size_t n = 0;
        for (size_t i = 0; i < mv.size(); ++i)
            if (n == 0 || std::get<0>(mv[n-1]) != std::get<0>(mv[i])) mv[n++] = mv[i];
        mv.resize(n);
        if (mode == WitnessMode::DpOnly) continue;
        for (auto& [k, c, E] : mv)
            if (c + M[k ^ 1] < best) {
                best = c + M[k ^ 1];
                w.nb = 1; w.block[0] = u8(b); w.E[0] = E; w.fixed = k ^ 1;
                if (stop_at_first) return true;
            }
    }
    const u32 NONE = 0xFFFFFFFFu;
    sc.nodes.clear(); sc.touched.clear();
    sc.best[0] = 0; sc.node_of[0] = NONE; sc.touched.push_back(0);
    u32 best_node = NONE, best_x = 0;
    bool stop = false;
    for (size_t b = 0; b < m.keys.size() && !stop; ++b) {
        sc.snap.clear();
        for (u32 s : sc.touched) sc.snap.push_back({s, sc.best[s], sc.node_of[s]});
        for (auto& [s, c, nd] : sc.snap) {
            for (auto& [g, wt, E] : sc.moves[b]) {
                int nc = c + wt; if (nc >= d) continue;
                u32 x = s ^ g;
                if (nc < sc.best[x]) {
                    if (sc.best[x] == 255) sc.touched.push_back(x);
                    sc.best[x] = u8(nc);
                    sc.nodes.push_back({nd, u32(b), u32(E)});
                    sc.node_of[x] = u32(sc.nodes.size() - 1);
                    if (nc + M[x ^ 1] < best) {
                        best = nc + M[x ^ 1]; best_node = sc.node_of[x]; best_x = x;
                        if (stop_at_first) { stop = true; break; }
                    }
                }
            }
            if (stop) break;
        }
    }
    for (u32 s : sc.touched) sc.best[s] = 255;
    if (best_node != NONE) {  // the DP improved on every earlier candidate
        w.nb = 0;
        for (u32 v = best_node; v != NONE; v = sc.nodes[v][0]) {
            w.block[w.nb] = u8(sc.nodes[v][1]); w.E[w.nb] = u8(sc.nodes[v][2]); ++w.nb;
        }
        w.fixed = best_x ^ 1;
    }
    return best < d;
}

// Concrete fault list for schedule (P, pi) from a pattern-level violation.
// Block b's pattern E (local indices) is the time pattern T = pi^{-1} E of P,
// realised by the argmin location subset of P's base table (event positions of
// the schedule's own gadget).  The fixed state is unrolled along the recorded
// shortest-path tree into data qubits and weight-4 gadget subsets.  Faults are
// reduced mod 2, then one flag-measurement fault is added per residual flag, so
// the set has zero flags, the claimed syndrome/parity, and size <= claimed cost.
static int concretize(const Model& m, const std::string& P, const Perm& pi,
                      const std::array<uint16_t,256>& argP, const PatWit& w, std::string& out) {
    const Code& c = m.code;
    u64 data = 0;
    std::vector<uint16_t> gmask(c.r, 0);
    for (int i = 0; i < w.nb; ++i) {
        int row = c.w8[w.block[i]];
        u32 E = w.E[i], T = 0;
        for (int g = 0; g < 8; ++g) if (E >> pi[g] & 1) T |= 1u << g;
        gmask[row] ^= argP[T];
    }
    for (u32 t = w.fixed; t; ) {
        uint16_t gi = m.Mgen[t];
        if (gi == 0xFFFF) { fprintf(stderr, "internal error: no shortest-path parent\n"); exit(3); }
        const Gen& g = m.gens[gi];
        if (g.row < 0) data ^= u64(1) << g.a; else gmask[g.row] ^= m.w4arg[g.a];
        t ^= g.key;
    }
    int count = 0;
    for (int q = 0; q < c.n; ++q) if (data >> q & 1) { out += " q"; out += std::to_string(q); ++count; }
    for (int row = 0; row < c.r; ++row) {
        if (!gmask[row]) continue;
        bool w8 = c.checks[row].size() == 8;
        int len = w8 ? 12 : 6;
        u32 flags = 0;
        for (int pos = 0; pos < len; ++pos) {
            if (!(gmask[row] >> pos & 1)) continue;
            for (int k = pos; k < len; ++k) {  // X before event pos reaches events pos..end
                if (w8) { if (P[k] != 'D') flags ^= 1u << (P[k] - '1'); }
                else if (W4_EVENTS[k].kind == 'f') flags ^= 1u;
            }
            out += " g"; out += std::to_string(row); out += '.'; out += std::to_string(pos); ++count;
        }
        for (int k = 0; k < 2; ++k)
            if (flags >> k & 1) { out += " f"; out += std::to_string(row); out += '.'; out += std::to_string(k); ++count; }
    }
    return count;
}

static int run_witness_stream(const Args& a) {
    double t0 = now_s();
    Model m = make_model(a.d, true);
    auto P = all_placements();
    std::vector<Perm> perms(NPERM); for (int i = 0; i < NPERM; ++i) perms[i] = lehmer_unrank(i);
    FILE* fo = a.out.empty() ? stdout : fopen(a.out.c_str(), "wb");
    if (!fo) { fprintf(stderr, "cannot open %s\n", a.out.c_str()); return 2; }
    std::vector<WScratch> scratch; for (int t = 0; t < a.threads; ++t) scratch.emplace_back(m);
    std::vector<std::string> buf(P.size());
    std::vector<long> nvalid(P.size(), 0), ndistinct(P.size(), 0), multiblock(P.size(), 0);
    std::vector<std::array<long,16>> hist(P.size());
    std::atomic<int> errors{0};
    const int batch = std::max(1, a.threads) * 2;
    for (int lo = 0; lo < int(P.size()); lo += batch) {
        int hi = std::min(int(P.size()), lo + batch);
        parallel_for(hi - lo, a.threads, [&](int i, int tid) {
            int p = lo + i;
            std::array<uint16_t,256> argP{};
            Table base = kappa_table(placement_events(P[p], perms[0]), a.d, &argP);
            std::vector<Table> tabs(NPERM);
            for (int r = 0; r < NPERM; ++r) permute_table(base, perms[r], tabs[r]);
            std::vector<int> order(NPERM); for (int r = 0; r < NPERM; ++r) order[r] = r;
            std::sort(order.begin(), order.end(), [&](int x, int y) { return tabs[x] < tabs[y]; });
            std::vector<PatWit> wit; std::vector<int> wit_of(NPERM, -1);
            int cur = -1;
            for (int j = 0; j < NPERM; ++j) {
                int r = order[j];
                if (j == 0 || tabs[r] != tabs[order[j-1]]) {
                    ++ndistinct[p];
                    PatWit w;
                    if (find_violation(m, tabs[r], scratch[tid], w, a.witness_mode)) { wit.push_back(w); cur = int(wit.size()) - 1; multiblock[p] += w.nb > 1; }
                    else cur = -1;
                }
                wit_of[r] = cur;
            }
            std::string& o = buf[p];
            o.reserve(size_t(NPERM) * 48);
            hist[p].fill(0);
            for (int r = 0; r < NPERM; ++r) {
                o += P[p]; o += ' '; o += perm_str(perms[r]);
                if (wit_of[r] < 0) { o += " V\n"; ++nvalid[p]; continue; }
                o += " W";
                int cnt = concretize(m, P[p], perms[r], argP, wit[wit_of[r]], o);
                if (cnt >= a.d || cnt == 0) ++errors;
                ++hist[p][std::min(cnt, 15)];
                o += '\n';
            }
        });
        for (int p = lo; p < hi; ++p) { fwrite(buf[p].data(), 1, buf[p].size(), fo); std::string().swap(buf[p]); }
    }
    if (fo != stdout) fclose(fo); else fflush(stdout);
    long nv = 0, nd = 0, mb = 0; std::array<long,16> h{}; h.fill(0);
    for (size_t p = 0; p < P.size(); ++p) { nv += nvalid[p]; nd += ndistinct[p]; mb += multiblock[p]; for (int k = 0; k < 16; ++k) h[k] += hist[p][k]; }
    fprintf(stderr, "{\"distance\": %d, \"mode\": \"witness-stream\", \"n_schedules\": %ld, \"n_valid\": %ld, "
            "\"n_witnesses\": %ld, \"distinct_tables_per_placement_sum\": %ld, \"multiblock_pattern_witnesses\": %ld, "
            "\"internal_errors\": %d, \"threads\": %d, \"time_s\": %.3f, \"witness_size_histogram\": {",
            a.d, long(P.size()) * NPERM, nv, long(P.size()) * NPERM - nv, nd, mb, errors.load(), a.threads, now_s() - t0);
    bool first = true;
    for (int k = 0; k < 16; ++k) if (h[k]) { fprintf(stderr, "%s\"%d\": %ld", first ? "" : ", ", k, h[k]); first = false; }
    fprintf(stderr, "}}\n");
    return errors ? 3 : 0;
}

static void usage() {
    fprintf(stderr,
        "usage: twoflag --distance d [--placements all|legacy714] [--threads N] [--out valid.csv] [--counts counts.csv]\n"
        "       twoflag --distance d --schedules FILE [--verdict-only] [--threads N] [--out results.csv]\n"
        "       twoflag --distance d --witness-stream [--witness-min|--witness-dp-only] [--threads N] [--out FILE]\n"
        "       twoflag --list-placements | --dump-code --distance d\n");
}

int main(int argc, char** argv) {
    Args a;
    for (int i = 1; i < argc; ++i) {
        std::string s = argv[i];
        auto next = [&]() -> std::string { if (i + 1 >= argc) { usage(); exit(2); } return argv[++i]; };
        if (s == "--distance") a.d = std::stoi(next());
        else if (s == "--placements") a.placements = next();
        else if (s == "--threads") a.threads = std::max(1, std::stoi(next()));
        else if (s == "--out") a.out = next();
        else if (s == "--counts") a.counts = next();
        else if (s == "--schedules") a.schedules = next();
        else if (s == "--verdict-only") a.verdict_only = true;
        else if (s == "--witness-stream") a.witness_stream = true;
        else if (s == "--witness-dp-only") a.witness_mode = WitnessMode::DpOnly;    // testing
        else if (s == "--witness-min") a.witness_mode = WitnessMode::Minimum;       // minimum-weight witnesses
        else if (s == "--list-placements") a.list = true;
        else if (s == "--dump-code") a.dump = true;
        else { usage(); return 2; }
    }
    if (a.list) {
        auto P = all_placements(); auto LP = legacy_pairs();
        std::map<std::string,int> pid_of; for (size_t i = 0; i < P.size(); ++i) pid_of[P[i]] = int(i);
        std::vector<int> leg(P.size(), -1);
        for (size_t p = 0; p < LP.size(); ++p) leg[pid_of.at(canonical(legacy_sequence(LP[p])))] = int(p);
        for (size_t i = 0; i < P.size(); ++i) printf("%zu,%s,%d\n", i, P[i].c_str(), leg[i]);
        return 0;
    }
    if (a.dump) {
        Code c = make_code(a.d);
        printf("%d %d\n", c.n, c.r);
        for (auto& row : c.checks) { for (size_t k = 0; k < row.size(); ++k) printf(k ? " %d" : "%d", row[k]); printf("\n"); }
        return 0;
    }
    if (a.d == 3) {  // no weight-8 checks: the schedule is irrelevant
        Model m = make_model(3); Scratch sc(m); Table t{}; t.fill(3); t[0] = 0;
        int w = min_bad_weight(m, t, sc, false);
        printf("{\"distance\": 3, \"min_weight\": %d, \"preserves\": %s}\n", w, w >= 3 ? "true" : "false");
        return 0;
    }
    if (a.d != 5 && a.d != 7 && a.d != 9) { fprintf(stderr, "--distance must be 3, 5, 7 or 9\n"); return 2; }
    if (a.witness_stream) return run_witness_stream(a);
    if (!a.schedules.empty()) return run_schedules(a);
    return run_sweep(a);
}
