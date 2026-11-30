// blk11.cpp -- METHOD B for d = 5, 7, 9, 11: block-decoupled exact check on the fault columns themselves.
//
// Written from the problem statement of certify/certcheck.cpp (fault names, gadgets, bad sets); it shares
// no code and no data structure with kdp11.cpp (Method A): no toll tables, no pattern space, no relabelling
// by pi, no dominance/gain bound.  It follows scratchpad/design_algebraic/METHOD.md with the changes needed
// at d = 11 (each change is argued in REPORT.md, section "Method B"):
//   * a column is a pair (g, f): g = parity | syndrome << 1 (36 bits at d = 11), f = flag bits (45 bits);
//   * the base table T (minimum size of a set of data faults with a given g, exact up to CAP = 5) is a SORTED
//     ARRAY of the keys of all subsets of size <= CAP with a bucket index, not a dense 2^(r+1) array;
//   * base_find(v, R) = "some set of <= R data faults has xor v": meet in the middle, S = S1 + S2 with
//     |S2| <= CAP looked up in T and S1 enumerated (|S1| <= R - CAP); a popcount test skips lookups that
//     cannot succeed (a data fault flips at most `maxdeg` checks).
// A fault set is BAD iff the xor of its columns is (g, f) = (1, 0).
//
// Modes:
//   blk11 --distance d --check-list FILE [--max-weight W]     lines "<placement> <pi>"
//   blk11 --distance d --verify-stream [--partial]           stdin lines "<placement> <pi> V" or
//                                                             "<placement> <pi> W <faults>"; verifies every
//         witness by direct xor, re-proves every V claim by the block method, checks 954 x 8! coverage.
// Build: clang++ -std=c++20 -O3 -o blk11 blk11.cpp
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

typedef unsigned __int128 u128;
using u8 = uint8_t; using u32 = uint32_t; using u64 = uint64_t;
static constexpr int N_EVENTS = 12, N_PERM = 40320, CAP = 5;
[[noreturn]] static void die(const std::string& m) { fprintf(stderr, "blk11: %s\n", m.c_str()); exit(2); }
static double now_s() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

struct Col { u64 g = 0, f = 0; };

// ----------------------------------------------------------------- code
static std::string g_codefile;  // optional "n r / one support per line" file (other members of the family, e.g. d = 13)
static std::vector<std::vector<int>> supports(int d, int& n) {
    if (!g_codefile.empty()) {
        std::ifstream in(g_codefile); if (!in) die("cannot open " + g_codefile);
        int r; in >> n >> r; std::string line; std::getline(in, line);
        std::vector<std::vector<int>> rows;
        for (int i = 0; i < r; ++i) { std::getline(in, line); std::vector<int> row; size_t p = 0;
            while (p < line.size()) { while (p < line.size() && line[p] == ' ') ++p; if (p >= line.size()) break; int v = 0; while (p < line.size() && line[p] != ' ') v = v * 10 + (line[p++] - '0'); row.push_back(v); }
            rows.push_back(row); }
        return rows;
    }
    if (d == 5) { n = 17; return {{0,1,2,3},{0,2,4,5},{4,5,8,9},{8,9,12,13},{7,11,15,16},{6,7,10,11},{10,11,14,15},{2,3,5,6,9,10,13,14}}; }
    if (d == 7) { n = 31; return {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26},{20,21,27,28},{22,23,29,30}}; }
    if (d == 9) { n = 49; return {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26,33,34,41,42},{20,21,27,28,35,36,43,44},{22,23,29,30,37,38,45,46},{24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,40,41},{36,37,44,45},{34,35,42,43},{38,39,46,47},{31,39,47,48}}; }
    if (d == 11) { n = 71; return {{0,1,2,3},{0,2,4,5},{2,3,5,6,9,10,14,15},{4,5,8,9},{8,9,13,14,19,20,26,27},{6,7,10,11},{10,11,15,16,21,22,28,29},{7,11,16,17},{14,15,20,21},{12,13,18,19},{12,18,24,25},{16,17,22,23},{18,19,25,26,33,34,42,43},{20,21,27,28,35,36,44,45},{22,23,29,30,37,38,46,47},{24,25,32,33},{28,29,36,37},{26,27,34,35},{30,31,38,39},{32,33,41,42,51,52,62,63},{36,37,45,46,55,56,66,67},{34,35,43,44,53,54,64,65},{38,39,47,48,57,58,68,69},{31,39,48,49},{40,41,50,51},{42,43,52,53},{44,45,54,55},{46,47,56,57},{48,49,58,59},{40,50,60,61},{50,51,61,62},{52,53,63,64},{54,55,65,66},{56,57,67,68},{58,59,69,70}}; }
    die("unsupported distance (5, 7, 9, 11)");
}
struct Model {
    int d = 0, n = 0, r = 0, nflags = 0, maxdeg = 0;
    std::vector<std::vector<int>> rows; std::vector<u128> rowmask; std::vector<int> flag_base;
    u64 data_g(u128 data) const {
        u64 syn = 0;
        for (int i = 0; i < r; ++i) { u128 x = data & rowmask[i]; syn |= u64((__builtin_popcountll(u64(x)) + __builtin_popcountll(u64(x >> 64))) & 1) << i; }
        int par = (__builtin_popcountll(u64(data)) + __builtin_popcountll(u64(data >> 64))) & 1;
        return u64(par) | syn << 1;
    }
    u64 flag_bit(int row, int k) const { return u64(1) << (flag_base[row] + k); }
    int nf(int row) const { return rows[row].size() == 4 ? 1 : 2; }
};
static int gf2_rank(std::vector<u128> v, int n) {
    int rank = 0;
    for (int bit = 0; bit < n; ++bit) {
        size_t p = rank; while (p < v.size() && !(v[p] >> bit & 1)) ++p;
        if (p == v.size()) continue;
        std::swap(v[rank], v[p]);
        for (size_t i = 0; i < v.size(); ++i) if (int(i) != rank && (v[i] >> bit & 1)) v[i] ^= v[rank];
        ++rank;
    }
    return rank;
}
static Model make_model(int d) {
    Model m; m.d = d; m.rows = supports(d, m.n); m.r = int(m.rows.size());
    int f = 0;
    for (int i = 0; i < m.r; ++i) {
        const auto& s = m.rows[i];
        if (s.size() != 4 && s.size() != 8) die("check of unexpected weight");
        u128 mask = 0;
        for (int q : s) { if (q < 0 || q >= m.n || (mask >> q & 1)) die("bad support"); mask |= u128(1) << q; }
        m.rowmask.push_back(mask); m.flag_base.push_back(f); f += s.size() == 4 ? 1 : 2;
    }
    m.nflags = f;
    if (1 + m.r > 56 || m.nflags > 64 || m.n > 127) die("key does not fit");
    for (int i = 0; i < m.r; ++i) for (int j = 0; j < m.r; ++j) {
        u128 x = m.rowmask[i] & m.rowmask[j];
        if ((__builtin_popcountll(u64(x)) + __builtin_popcountll(u64(x >> 64))) & 1) die("checks do not commute");
    }
    if (m.n % 2 != 1) die("n must be odd");
    if (m.n - 2 * gf2_rank(m.rowmask, m.n) != 1) die("code does not encode exactly one qubit");
    for (int q = 0; q < m.n; ++q) m.maxdeg = std::max(m.maxdeg, __builtin_popcountll(m.data_g(u128(1) << q) >> 1));
    return m;
}

// ----------------------------------------------------------------- placements and schedules
static bool admissible_canonical(const std::string& s) {
    if (s.size() != N_EVENTS) return false;
    int nd = 0, n1 = 0, n2 = 0;
    for (char c : s) { nd += c == 'D'; n1 += c == '1'; n2 += c == '2'; }
    if (nd != 8 || n1 != 2 || n2 != 2) return false;
    if (s[s.find_first_of("12")] != '1') return false;
    for (char fl : {'1', '2'}) {
        size_t a = s.find(fl), b = s.find(fl, a + 1); bool has = false;
        for (size_t i = a + 1; i < b; ++i) has |= s[i] == 'D';
        if (!has) return false;
    }
    return true;
}
static std::vector<std::string> enumerate_placements() {
    std::vector<std::string> out; std::string s(N_EVENTS, 'D'); const char al[3] = {'1', '2', 'D'};
    for (int code = 0; code < 531441; ++code) { int x = code; for (int i = N_EVENTS - 1; i >= 0; --i) { s[i] = al[x % 3]; x /= 3; } if (admissible_canonical(s)) out.push_back(s); }
    std::sort(out.begin(), out.end());
    return out;
}
static int lehmer_rank(const int* pi) {
    static const int fact[8] = {5040, 720, 120, 24, 6, 2, 1, 1}; int r = 0;
    for (int i = 0; i < 8; ++i) { int sm = 0; for (int j = i + 1; j < 8; ++j) sm += pi[j] < pi[i]; r += sm * fact[i]; }
    return r;
}
struct Event { bool is_flag; int target; };
struct Schedule { int pidx = -1; int pi[8]; std::string P; };
static void gadget_events(const Model& m, const Schedule& s, int row, std::vector<Event>& ev) {
    ev.clear(); const auto& sup = m.rows[row];
    if (sup.size() == 4) { ev = {{false, sup[0]}, {true, 0}, {false, sup[1]}, {false, sup[2]}, {true, 0}, {false, sup[3]}}; return; }
    int g = 0;
    for (char c : s.P) { if (c == 'D') ev.push_back({false, sup[s.pi[g++]]}); else ev.push_back({true, c - '1'}); }
}
// X on the syndrome ancilla of `row` just before event p: copied onto the target of every event >= p.
static Col ancilla_col(const Model& m, int row, const std::vector<Event>& ev, int p) {
    u128 data = 0; u64 flags = 0;
    for (size_t k = size_t(p); k < ev.size(); ++k) { if (ev[k].is_flag) flags ^= m.flag_bit(row, ev[k].target); else data ^= u128(1) << ev[k].target; }
    return {m.data_g(data), flags};
}

// ----------------------------------------------------------------- base table (sorted array)
struct Base {
    int n = 0, maxdeg = 0; std::vector<u64> key;  // key[q] = g of data fault q
    std::vector<u64> ent;                         // sorted, one entry g << 3 | w per distinct g (w = min size <= CAP)
    std::vector<u32> idx; int shift = 0;
    int get(u64 g) const {                        // exact minimum size if <= CAP, else 255
        const u64 b = g >> shift;
        for (u32 i = idx[b], e = idx[b + 1]; i < e; ++i) { const u64 x = ent[i] >> 3; if (x == g) return int(ent[i] & 7); if (x > g) break; }
        return 255;
    }
};
static void build_base(const Model& m, Base& b) {
    b.n = m.n; b.maxdeg = m.maxdeg; b.key.clear();
    for (int q = 0; q < m.n; ++q) b.key.push_back(m.data_g(u128(1) << q));
    std::vector<u64> all;
    auto rec = [&](auto&& self, int start, int depth, u64 acc) -> void {
        all.push_back(acc << 3 | u64(depth));
        if (depth == CAP) return;
        for (int i = start; i < b.n; ++i) self(self, i + 1, depth + 1, acc ^ b.key[i]);
    };
    rec(rec, 0, 0, 0);
    std::sort(all.begin(), all.end());           // by (g, size): the first entry of each g has the minimum size
    b.ent.clear();
    for (u64 e : all) if (b.ent.empty() || (b.ent.back() >> 3) != (e >> 3)) b.ent.push_back(e);
    const int gbits = 1 + m.r; int bbits = std::min(gbits, 22);
    b.shift = gbits - bbits; b.idx.assign((size_t(1) << bbits) + 1, 0);
    for (u64 e : b.ent) ++b.idx[((e >> 3) >> b.shift) + 1];
    for (size_t i = 1; i < b.idx.size(); ++i) b.idx[i] += b.idx[i - 1];
}
// Is there a set S of data faults with xor(S) = v and |S| <= R ?  (exact for every R >= 0)
static bool base_find(const Base& b, u64 v, int R, std::vector<int>* out) {
    if (R < 0) return false;
    std::vector<int> s1; bool found = false; u64 rest = 0;
    auto rec = [&](auto&& self, int start, int depth, u64 acc) -> void {
        if (found) return;
        const u64 x = v ^ acc; const int rem = R - depth;
        if (__builtin_popcountll(x >> 1) <= b.maxdeg * std::min(rem, CAP)) {
            const int t = b.get(x);
            if (t != 255 && t <= rem) { found = true; rest = x; return; }
        }
        if (depth >= R - CAP) return;
        for (int i = start; i < b.n && !found; ++i) { s1.push_back(i); self(self, i + 1, depth + 1, acc ^ b.key[i]); if (!found) s1.pop_back(); }
    };
    rec(rec, 0, 0, 0);
    if (!found) return false;
    if (out) {
        std::vector<int> s2; u64 x = rest;
        for (int t = b.get(x); t > 0; --t) {
            int pick = -1;
            for (int q = 0; q < b.n && pick < 0; ++q) if (b.get(x ^ b.key[q]) == t - 1) pick = q;
            if (pick < 0) die("base_find: descent failed");
            s2.push_back(pick); x ^= b.key[pick];
        }
        if (x) die("base_find: descent did not reach 0");
        std::set<int> S(s1.begin(), s1.end());
        for (int i : s2) if (!S.erase(i)) S.insert(i);
        out->assign(S.begin(), S.end());
    }
    return true;
}

// ----------------------------------------------------------------- block method
struct Option { u64 v; int cost; u32 mask; };
struct Stats { long schedules = 0, options = 0, nodes = 0, max_options = 0, max_nodes = 0, base_ext = 0; };
struct Scratch { std::vector<std::vector<Option>> opts; std::vector<std::vector<Col>> bcols; std::vector<u128> rec; std::vector<Event> ev; Stats st; };

static std::string fault_name(const Model& m, int row, int i) {  // i-th column of the block of `row`
    const int nf = m.nf(row);
    return i < nf ? "f" + std::to_string(row) + "." + std::to_string(i) : "g" + std::to_string(row) + "." + std::to_string(i - nf);
}

// true iff NO bad set of at most W faults exists; otherwise *witness = an explicit bad set (xor-checked here).
static bool no_bad_set_upto(const Model& m, const Base& b, const Schedule& s, int W, bool base_alone, Scratch& sc, std::string* witness) {
    const u64 gmask = (u64(1) << (1 + m.r)) - 1;
    // (H1) base columns: flag part 0, global part inside gmask (by construction of data_g; re-checked)
    for (int q = 0; q < m.n; ++q) if (b.key[q] & ~gmask) die("base column outside the global bits");
    sc.opts.assign(m.r, {}); sc.bcols.assign(m.r, {});
    u64 seen_private = 0;
    for (int row = 0; row < m.r; ++row) {
        const int nf = m.nf(row);
        gadget_events(m, s, row, sc.ev);
        auto& c = sc.bcols[row];
        u64 pmask = 0;
        for (int k = 0; k < nf; ++k) { u64 fb = m.flag_bit(row, k); if (__builtin_popcountll(fb) != 1 || (seen_private & fb)) die("private bits are not disjoint"); seen_private |= fb; pmask |= fb; c.push_back({0, fb}); }
        for (int p = 0; p < int(sc.ev.size()); ++p) c.push_back(ancilla_col(m, row, sc.ev, p));
        const int k = int(c.size());
        if (k > 20) die("block too large");
        // (H2) a column of this block touches only global bits and its own private bits
        for (auto& x : c) if ((x.g & ~gmask) || (x.f & ~pmask)) die("block column touches a foreign bit");
        sc.rec.clear();
        u64 ag = 0, af = 0; u32 gray = 0;
        for (u32 i = 1; i < (u32(1) << k); ++i) {
            const int bit = __builtin_ctz(i);
            gray ^= u32(1) << bit; ag ^= c[bit].g; af ^= c[bit].f;
            if (af) continue;               // not flag-neutral
            if (!ag) continue;              // contributes nothing
            const int sz = __builtin_popcount(gray);
            if (sz > W) continue;
            if (__builtin_popcountll(ag >> 1) <= b.maxdeg * std::min(sz, CAP)) { const int t = b.get(ag); if (t <= sz) continue; }  // dominated
            sc.rec.push_back(u128(ag) << 32 | u128(sz) << 24 | gray);
        }
        std::sort(sc.rec.begin(), sc.rec.end());
        auto& o = sc.opts[row];
        for (size_t i = 0; i < sc.rec.size(); ++i) {
            const u64 v = u64(sc.rec[i] >> 32);
            if (i && u64(sc.rec[i - 1] >> 32) == v) continue;
            o.push_back({v, int(u64(sc.rec[i]) >> 24 & 0xff), u32(u64(sc.rec[i]) & 0xfffff)});
        }
    }
    std::vector<int> act; long nopt = 0;
    for (int row = 0; row < m.r; ++row) if (!sc.opts[row].empty()) { act.push_back(row); nopt += long(sc.opts[row].size()); }
    const int na = int(act.size());
    std::vector<std::pair<int,int>> chosen; bool bad = false; u64 bad_v = 0; int bad_R = 0; long nodes = 0, ext = 0;
    auto dfs = [&](auto&& self, int j, u64 u, int c) -> void {
        ++nodes;
        const u64 v = u ^ 1; const int R = W - c; bool hit;
        if (c == 0) hit = base_alone;
        else if (R <= CAP) hit = (__builtin_popcountll(v >> 1) <= b.maxdeg * R) && b.get(v) <= R;
        else { ++ext; hit = base_find(b, v, R, nullptr); }
        if (hit) { bad = true; bad_v = v; bad_R = R; return; }
        for (int jj = j; jj < na; ++jj) {
            const auto& o = sc.opts[act[jj]];
            for (int t = 0; t < int(o.size()); ++t) {
                if (c + o[t].cost > W) continue;
                chosen.push_back({act[jj], t});
                self(self, jj + 1, u ^ o[t].v, c + o[t].cost);
                if (bad) return;
                chosen.pop_back();
            }
        }
    };
    dfs(dfs, 0, 0, 0);
    sc.st.schedules++; sc.st.options += nopt; sc.st.nodes += nodes; sc.st.base_ext += ext;
    sc.st.max_options = std::max(sc.st.max_options, nopt); sc.st.max_nodes = std::max(sc.st.max_nodes, nodes);
    if (!bad) return true;
    std::vector<int> S;
    if (!base_find(b, bad_v, bad_R, &S)) die("witness: base part not found");
    Col acc; int count = 0; std::string w;
    for (int q : S) { acc.g ^= b.key[q]; ++count; w += (w.empty() ? "q" : " q") + std::to_string(q); }
    for (auto [row, t] : chosen) {
        const u32 mask = sc.opts[row][t].mask;
        for (int i = 0; i < 20; ++i) if (mask >> i & 1) { acc.g ^= sc.bcols[row][i].g; acc.f ^= sc.bcols[row][i].f; ++count; w += (w.empty() ? "" : " ") + fault_name(m, row, i); }
    }
    if (acc.g != 1 || acc.f != 0 || count > W) die("witness: not a bad set of size <= W");
    if (witness) *witness = w;
    return false;
}

// ----------------------------------------------------------------- parsing
struct Context { Model m; std::vector<std::string> placements; std::map<std::string,int> pindex; };
static bool parse_head(const Context& cx, const char*& p, const char* end, Schedule& s, std::string& err) {
    if (end - p < N_EVENTS + 1 + 8) { err = "line too short"; return false; }
    s.P.assign(p, N_EVENTS);
    auto it = cx.pindex.find(s.P);
    if (it == cx.pindex.end()) { err = "not a canonical admissible placement"; return false; }
    s.pidx = it->second; p += N_EVENTS;
    if (*p++ != ' ') { err = "expected space"; return false; }
    int seen = 0;
    for (int g = 0; g < 8; ++g) { char c = *p++; if (c < '0' || c > '7') { err = "bad pi digit"; return false; } s.pi[g] = c - '0'; if (seen >> s.pi[g] & 1) { err = "pi is not a permutation"; return false; } seen |= 1 << s.pi[g]; }
    return true;
}
// Verify an explicit witness: distinct faults, at most W of them, xor = (1, 0).
static bool verify_witness(const Context& cx, const Schedule& s, const char* p, const char* end, int W, std::string& err) {
    const Model& m = cx.m; Col acc; int count = 0; std::set<std::string> seen; std::vector<Event> ev;
    while (p < end) {
        while (p < end && *p == ' ') ++p;
        if (p >= end) break;
        const char* q = p; while (q < end && *q != ' ') ++q;
        std::string tok(p, q); p = q;
        if (!seen.insert(tok).second) { err = "repeated fault " + tok; return false; }
        ++count;
        auto num = [&](const std::string& t, int& v) -> bool { if (t.empty() || t.size() > 4) return false; v = 0; for (char c : t) { if (c < '0' || c > '9') return false; v = v * 10 + (c - '0'); } return true; };
        if (tok[0] == 'q') { int i; if (!num(tok.substr(1), i) || i >= m.n) { err = "bad token " + tok; return false; } acc.g ^= m.data_g(u128(1) << i); }
        else if (tok[0] == 'f' || tok[0] == 'g') {
            size_t dot = tok.find('.'); int row, k;
            if (dot == std::string::npos || !num(tok.substr(1, dot - 1), row) || !num(tok.substr(dot + 1), k) || row >= m.r) { err = "bad token " + tok; return false; }
            if (tok[0] == 'f') { if (k >= m.nf(row)) { err = "bad flag " + tok; return false; } acc.f ^= m.flag_bit(row, k); }
            else { gadget_events(m, s, row, ev); if (k >= int(ev.size())) { err = "bad position " + tok; return false; } Col c = ancilla_col(m, row, ev, k); acc.g ^= c.g; acc.f ^= c.f; }
        } else { err = "bad token " + tok; return false; }
    }
    if (count == 0 || count > W) { err = "witness size " + std::to_string(count) + " not in [1, " + std::to_string(W) + "]"; return false; }
    if (acc.g != 1 || acc.f != 0) { err = "witness is not a bad set"; return false; }
    return true;
}

int main(int argc, char** argv) {
    int d = 0, threads = 1, W = 0; std::string check_list; bool stream = false, partial = false, stats = false, defer = false;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i]; auto next = [&]() -> std::string { if (i + 1 >= argc) die("missing value for " + a); return argv[++i]; };
        if (a == "--distance") d = std::stoi(next()); else if (a == "--threads") threads = std::max(1, std::stoi(next()));
        else if (a == "--check-list") check_list = next(); else if (a == "--max-weight") W = std::stoi(next());
        else if (a == "--verify-stream") stream = true; else if (a == "--partial") partial = true; else if (a == "--stats") stats = true;
        else if (a == "--defer-valid") defer = true; else if (a == "--code") g_codefile = next();
        else die("unknown argument " + a);
    }
    Context cx; cx.m = make_model(d); cx.placements = enumerate_placements();
    if (cx.placements.size() != 954) die("placement count");
    for (size_t i = 0; i < cx.placements.size(); ++i) cx.pindex[cx.placements[i]] = int(i);
    if (!W) W = d - 1;
    if (W < 0 || W > 2 * CAP + 10) die("--max-weight out of range");
    double t0 = now_s();
    Base base; build_base(cx.m, base);
    const bool base_alone = base_find(base, 1, W, nullptr);  // a data-only bad set (logical of weight <= W)?
    double t_base = now_s() - t0;
    fprintf(stderr, "{\"tool\": \"blk11\", \"distance\": %d, \"n\": %d, \"r\": %d, \"nflags\": %d, \"maxdeg\": %d, \"base_entries\": %zu, \"base_alone_bad\": %s, \"time_base_s\": %.2f}\n",
            d, cx.m.n, cx.m.r, cx.m.nflags, cx.m.maxdeg, base.ent.size(), base_alone ? "true" : "false", t_base);
    if (!stream) {
        if (check_list.empty()) die("--check-list FILE or --verify-stream required");
        std::ifstream in(check_list); if (!in) die("cannot open " + check_list);
        std::vector<std::string> lines; for (std::string l; std::getline(in, l);) if (!l.empty()) lines.push_back(l);
        std::vector<std::string> res(lines.size()); std::atomic<size_t> next{0}; std::atomic<int> bad_input{0};
        std::vector<Stats> sts(threads); std::vector<std::thread> pool;
        for (int t = 0; t < threads; ++t) pool.emplace_back([&, t] {
            Scratch sc; Schedule s;
            for (size_t i; (i = next++) < lines.size();) {
                const char* p = lines[i].data(); std::string err;
                if (!parse_head(cx, p, p + lines[i].size(), s, err)) { res[i] = lines[i] + " ERROR " + err; ++bad_input; continue; }
                std::string w; const bool ok = no_bad_set_upto(cx.m, base, s, W, base_alone, sc, &w);
                res[i] = lines[i].substr(0, N_EVENTS + 9) + (ok ? " VALID" : " BAD " + w);
            }
            sts[t] = sc.st;
        });
        for (auto& th : pool) th.join();
        long nvalid = 0; for (auto& r : res) { printf("%s\n", r.c_str()); nvalid += r.size() >= 27 && r.compare(21, 6, " VALID") == 0; }
        Stats a; for (auto& x : sts) { a.schedules += x.schedules; a.options += x.options; a.nodes += x.nodes; a.base_ext += x.base_ext; a.max_options = std::max(a.max_options, x.max_options); a.max_nodes = std::max(a.max_nodes, x.max_nodes); }
        fprintf(stderr, "{\"mode\": \"check-list\", \"distance\": %d, \"max_weight\": %d, \"n\": %zu, \"n_valid\": %ld, \"n_bad\": %ld, \"options_total\": %ld, \"options_max\": %ld, \"nodes_total\": %ld, \"nodes_max\": %ld, \"base_ext_calls\": %ld, \"threads\": %d, \"time_s\": %.2f}\n",
                d, W, lines.size(), nvalid, long(lines.size()) - nvalid, a.options, a.max_options, a.nodes, a.max_nodes, a.base_ext, threads, now_s() - t0);
        return bad_input ? 2 : 0;
    }
    // ---- stream verification
    std::vector<u8> seen(size_t(954) * N_PERM, 0);
    long n_lines = 0, n_w = 0, n_v = 0, n_bad_lines = 0, n_dup = 0; std::map<int,long> wsize;
    std::vector<std::string> valid_claims; std::string first_err;
    std::vector<std::string> batch; const size_t BATCH = 1 << 16;
    std::mutex mu;
    auto process = [&](std::vector<std::string>& lines) {
        std::atomic<size_t> next{0}; std::vector<std::thread> pool;
        for (int t = 0; t < threads; ++t) pool.emplace_back([&] {
            Schedule s; long lw = 0, lv = 0, lbad = 0, ldup = 0; std::map<int,long> lsize; std::vector<std::string> lvalid; std::string lerr;
            for (size_t i; (i = next++) < lines.size();) {
                const std::string& l = lines[i]; const char* p = l.data(); const char* end = p + l.size(); std::string err;
                if (!parse_head(cx, p, end, s, err)) { ++lbad; if (lerr.empty()) lerr = err + ": " + l.substr(0, 60); continue; }
                const size_t id = size_t(s.pidx) * N_PERM + lehmer_rank(s.pi);
                { std::lock_guard<std::mutex> lk(mu); if (seen[id]) { ++ldup; continue; } seen[id] = 1; }
                if (end - p == 2 && p[0] == ' ' && p[1] == 'V') { ++lv; lvalid.push_back(l.substr(0, N_EVENTS + 9)); }
                else if (end - p > 3 && p[0] == ' ' && p[1] == 'W' && p[2] == ' ') {
                    if (verify_witness(cx, s, p + 3, end, W, err)) { ++lw; int cnt = 1; for (const char* q = p + 3; q < end; ++q) cnt += *q == ' '; ++lsize[cnt]; }
                    else { ++lbad; if (lerr.empty()) lerr = err + ": " + l.substr(0, 80); std::lock_guard<std::mutex> lk(mu); seen[id] = 2; }
                } else { ++lbad; if (lerr.empty()) lerr = "bad claim: " + l.substr(0, 60); }
            }
            std::lock_guard<std::mutex> lk(mu);
            n_w += lw; n_v += lv; n_bad_lines += lbad; n_dup += ldup; for (auto& [k, v] : lsize) wsize[k] += v;
            valid_claims.insert(valid_claims.end(), lvalid.begin(), lvalid.end()); if (first_err.empty()) first_err = lerr;
        });
        for (auto& th : pool) th.join();
        n_lines += long(lines.size()); lines.clear();
    };
    { std::string l; std::ios::sync_with_stdio(false);
      while (std::getline(std::cin, l)) { if (l.empty()) continue; batch.push_back(std::move(l)); if (batch.size() >= BATCH) process(batch); }
      if (!batch.empty()) process(batch); }
    double t_stream = now_s() - t0;
    std::sort(valid_claims.begin(), valid_claims.end());
    long missing = 0; for (u8 x : seen) missing += x == 0;
    // re-prove the VALID claims by the block method
    long proved = 0, refuted = 0; Stats a;
    if (!defer) {
        std::atomic<size_t> next{0}; std::atomic<long> ok{0}, no{0}; std::vector<Stats> sts(threads); std::vector<std::thread> pool;
        for (int t = 0; t < threads; ++t) pool.emplace_back([&, t] {
            Scratch sc; Schedule s;
            for (size_t i; (i = next++) < valid_claims.size();) {
                const char* p = valid_claims[i].data(); std::string err;
                if (!parse_head(cx, p, p + valid_claims[i].size(), s, err)) die("internal: valid claim does not parse");
                if (no_bad_set_upto(cx.m, base, s, W, base_alone, sc, nullptr)) ++ok; else ++no;
            }
            sts[t] = sc.st;
        });
        for (auto& th : pool) th.join();
        proved = ok; refuted = no;
        for (auto& x : sts) { a.nodes += x.nodes; a.options += x.options; a.max_nodes = std::max(a.max_nodes, x.max_nodes); }
    }
    for (auto& v : valid_claims) printf("%s\n", v.c_str());
    const bool all_ok = n_bad_lines == 0 && n_dup == 0 && (partial || missing == 0) && refuted == 0 && (defer || proved == long(valid_claims.size()));
    fprintf(stderr, "{\"mode\": \"verify-stream\", \"distance\": %d, \"max_weight\": %d, \"lines\": %ld, \"witnesses_verified\": %ld, \"valid_claims\": %ld, \"valid_claims_proved\": %ld, \"valid_claims_refuted\": %ld, "
                    "\"malformed_or_bad_lines\": %ld, \"duplicates\": %ld, \"missing\": %ld, \"partial\": %s, \"exhaustive_deferred\": %s, \"witness_size_histogram\": {",
            d, W, n_lines, n_w, n_v, proved, refuted, n_bad_lines, n_dup, missing, partial ? "true" : "false", defer ? "true" : "false");
    bool f = true; for (auto& [k, v] : wsize) { fprintf(stderr, "%s\"%d\": %ld", f ? "" : ", ", k, v); f = false; }
    fprintf(stderr, "}, \"first_error\": \"%s\", \"nodes_total\": %ld, \"nodes_max\": %ld, \"threads\": %d, \"time_stream_s\": %.2f, \"time_total_s\": %.2f, \"certified\": %s}\n",
            first_err.c_str(), a.nodes, a.max_nodes, threads, t_stream, now_s() - t0, all_ok ? "true" : "false");
    return all_ok ? 0 : 1;
}
