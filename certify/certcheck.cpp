// certcheck.cpp -- independent certificate checker for two-flag schedules on the
// 4.8.8 color codes D5, D7, D9, D11.
//
// THE MODEL (X sector, one noisy round, perfect later syndrome readout)
//   A weight-4 check is measured by the fixed one-flag gadget  d0 F d1 d2 F d3
//   (d0..d3 = its support in the listed order, F = its flag).  Every weight-8 check
//   is measured by a two-flag gadget with the same schedule (placement, pi): the 12
//   characters of the placement are its CNOTs in time order, the g-th 'D' targets
//   support[pi[g]], and '1' / '2' target flag 0 / 1.
//
//   Faults and their names (this table is the definition of the names):
//     q<i>        X error on data qubit i.
//     f<row>.<k>  flipped measurement of flag k of check `row` (k = 0 for a weight-4
//                 check; k = 0 / 1 for the flag written '1' / '2' in the placement).
//     g<row>.<p>  X error on the syndrome ancilla of check `row` just before its CNOT
//                 number p (0-based).  The ancilla is the control of every CNOT, so
//                 the X is copied onto the targets of CNOT p, p+1, ..., last.
//
//   A set of distinct faults is BAD if its combined effect has zero syndrome, zero
//   flags and odd data parity.  (The codes have k = 1, n odd and commuting checks of
//   even weight, so a zero-syndrome X error is a nontrivial logical iff its weight
//   is odd; make_model verifies these properties.)  A schedule is VALID for a bound
//   W if it has no bad set of at most W faults.  "Preserves distance d" means valid
//   for W = d - 1.
//
// STREAM MODE
//     certcheck --distance d [--method block|mitm] [--threads N]
//               [--valid-out FILE] [--defer-exhaustive]  < stream
//   One input line per schedule:
//     <placement> <pi> V                 claim: valid for W = d - 1
//     <placement> <pi> W <fault> ...     claim: the listed faults are a bad set of < d faults
//   <placement> is a canonical 12-character string over 'D', '1', '2' and <pi> the
//   8 digits pi[0..7].  certcheck
//     (a) verifies every W line by XOR of the effects of its faults      (section 6);
//     (b) proves every V line itself with the chosen method           (sections 7-9);
//     (c) checks that every schedule of the 954 x 8! space occurs exactly once
//                                                                       (section 10).
//   It prints a JSON summary and exits 0 iff everything verified.  --valid-out
//   writes the sorted V claims.  --defer-exhaustive skips (b); the V claims are then
//   proved later in check-list mode.  In the summary, "valid_exhaustively_verified"
//   is the number of V claims proved in (b) by the chosen method, whichever it is,
//   and "time_exhaustive_s" the time that took (the names date from certcheck 1).
//
// CHECK-LIST MODE
//     certcheck --distance d --check-list FILE [--method block|mitm]
//               [--max-weight W] [--threads N] [--shard i/N]
//   FILE has lines "<placement> <pi>".  For each line, in order, certcheck prints
//     <placement> <pi> VALID             no bad set of at most W faults
//     <placement> <pi> BAD <fault> ...   a bad set of at most W faults
//     <line> ERROR <message>             the line is not a schedule
//   and a JSON summary on stderr.  W is d - 1 unless --max-weight (1..10) is given.
//   --shard i/N (0 <= i < N) restricts the run to the non-empty lines with index
//   in [i * L / N, (i + 1) * L / N), L = number of non-empty lines: the N shards are
//   the contiguous slices of the list, in order, and their outputs concatenated are
//   the output of the unsharded run.  The output is deterministic (the same input
//   gives the same verdict lines whatever the threads), so a shard that is run
//   again prints the same lines.  The summary records the shard and the SHA-256 of
//   the slice and of the whole list (lines with "\n").
//   The exit code is 2 if some line was not a schedule, else 0.
//
// OTHER MODES
//     certcheck --self-test        certcheck --version
//     certcheck --print-code d     the check table of distance d, as JSON
//
// In both modes --method defaults to block and --threads to the number of cores.
// d is one of 5, 7, 9, 11.  For d = 11 the stream stage is meant to be run with
// --defer-exhaustive and the V claims proved by both methods in check-list mode,
// in shards (certify/README.md, "d = 11").
//
// THE TWO METHODS FOR A VALID VERDICT
//   mitm   Plain meet-in-the-middle search (section 7).  It enumerates every set of
//          at most ceil(W/2) distinct fault keys.  It shares neither code nor idea
//          with the witness generator.
//   block  Block method (section 8, the default).  It removes the flag bits gadget
//          by gadget and is several hundred times faster at D9.  It shares no code
//          with the witness generator, but its central idea (per gadget, a table of
//          the cheapest flag-neutral fault sets; these are combined through a table
//          of the data-qubit code) is also the idea behind the generator's verdicts.
//          A certificate therefore runs BOTH methods on every valid schedule and
//          requires them to agree.
//
// WHAT A VERDICT RESTS ON
//   Every verdict        the model as transcribed in sections 3-5; the compiler and
//                        the hardware.
//   BAD, accepted W line nothing else: the faults are XORed and the result compared
//                        with "syndrome 0, flags 0, parity 1" (section 6).
//   VALID by mitm        section 7.  One lemma: a smallest bad set has distinct
//                        nonzero keys and splits into two parts of at most
//                        ceil(W/2) and floor(W/2) keys; and the passes (a
//                        partition of those parts by a linear function of their
//                        XOR that ignores the parity bit).
//   VALID by block       section 8.  Hypotheses H0-H2, tested on the actual keys of
//                        every schedule, and Lemmas B1-B5.
//   Coverage             section 10: one counter per schedule of the space.
//   Not relied on        SHA-256 (fingerprints for the record); the reconstruction
//                        of a bad set after a search has found that one exists (the
//                        set is verified by XOR before it is reported); timings.
//
// Sections: 1 Basics, 2 SHA-256, 3 Codes, 4 Placements and pi, 5 Gadgets and faults,
// 6 Bad sets are verified by XOR, 7 Plain search, 8 Block method, 9 One schedule,
// 10 Stream mode, 11 Check-list mode, 12 Self-test, 13 main.  Section tags: [SPEC]
// is a transcription to compare with certify/README.md; [PROOF] carries a verdict
// and contains its argument; [IO] can make the program stop or reject, and says why
// it cannot make it accept wrongly.
//
// Keys are 128-bit words (type Key, section 1): D11 needs 81 key bits and 71
// data-qubit bits.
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
#include <map>
#include <mutex>
#include <set>
#include <string>
#include <thread>
#include <tuple>
#include <type_traits>
#include <vector>

// =============================================================================
// 1  Basics                                                                [IO]
// CLAIM       Types, named constants, the error exit and two small helpers.
// WHY         No verdict is formed here.  die() ends the program with exit code 2,
//             which every caller treats as "nothing verified".
// =============================================================================
using u8 = uint8_t;
using u32 = uint32_t;
using u64 = uint64_t;
// A KEY (section 3) and a set of data qubits are 128-bit words.  unsigned __int128 is
// a GCC/Clang extension with exact wrap-free bitwise operations, shifts and
// comparison; only those are used on it (and popcount through key_popcount).
using Key = unsigned __int128;

static const char* VERSION = "certcheck 2.1";

static constexpr int N_DATA_EVENTS = 8;            // data CNOTs of a weight-8 gadget; pi permutes them
static constexpr int N_EVENTS = 12;                // all its CNOTs: 8 data + 2 per flag
static constexpr int N_PERMUTATIONS = 40320;       // 8!
static constexpr int N_PLACEMENTS = 954;           // canonical admissible placements
static constexpr int N_TERNARY_STRINGS = 531441;   // 3^12 strings over {'1', '2', 'D'}
static constexpr int HEAD_LENGTH = N_EVENTS + 1 + N_DATA_EVENTS;  // "<placement> <pi>"
static constexpr int MAX_WEIGHT_BOUND = 10;        // largest bound W: d - 1 for d = 11
static constexpr int KEY_BITS = 128;               // width of a Key
static constexpr int MAX_KEY_BITS = 125;           // (key >> 1) and 4 marker bits share 128 bits (section 7)

static double now_s() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

[[noreturn]] static void die(const std::string& message) {
    fprintf(stderr, "certcheck: %s\n", message.c_str());
    exit(2);
}

// Returns the word with only bit i set (0 <= i < 128).
static Key key_bit(int i) { return Key(1) << i; }

// Returns the number of set bits of x.
static int key_popcount(Key x) { return __builtin_popcountll(u64(x)) + __builtin_popcountll(u64(x >> 64)); }

// Runs work(0), ..., work(threads - 1) concurrently and waits for all of them.
template <class Work>
static void run_in_threads(int threads, Work&& work) {
    std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) pool.emplace_back([&work, t] { work(t); });
    for (auto& thread : pool) thread.join();
}

// Returns the numbers that occur in exactly one of the two lists, ascending.
static std::vector<int> symmetric_difference(const std::vector<int>& a, const std::vector<int>& b) {
    std::set<int> in_one(a.begin(), a.end());
    for (int x : b)
        if (!in_one.erase(x)) in_one.insert(x);
    return {in_one.begin(), in_one.end()};
}

// =============================================================================
// 2  SHA-256                                                               [IO]
// CLAIM       Sha256::hex() is the FIPS 180-4 digest of the bytes given to update().
// WHY         Transcription of the standard.  No verdict depends on it: the digests
//             only fingerprint the input stream and the valid list for the record.
// CHECKED BY  self-test "sha256(abc)", "sha256(1M a)"; the driver recomputes the
//             digest of every valid list with Python's hashlib.
// =============================================================================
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

// =============================================================================
// 3  Codes                                                               [SPEC]
// CLAIM       make_model(d) returns the checks of the 4.8.8 color code of distance d
//             and has verified that they define a self-dual CSS code with k = 1,
//             n odd and checks of even weight.
// WHY         supports() is a table, to be compared with the statement.  The code
//             properties are computed by make_model, which stops if one fails.
// CHECKED BY  proof/checks/certificate_summary.py compares the table with the text
//             of the proof; tests/twoflag/test_family.py compares it (certcheck
//             --print-code) with twoflag/codes.py and with a generator of the
//             family; self-test "number of weight-8 checks".
// =============================================================================

// Returns the check supports of the code of distance d, rows in a fixed order, and
// sets n to the number of data qubits.  For a weight-8 check, "local index i" means
// the i-th listed qubit.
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
    if (d == 11) {
        // The first 24 rows are the faces of D9 in D9's order (rows 0-11 as in D7 and
        // D9; the four hypotenuse half octagons of D9 are full octagons, rows 19-22),
        // then the 11 new faces.  Every octagon lists its vertices in the same
        // geometric order as at d <= 9 (tests/twoflag/test_family.py).
        n = 71;
        std::vector<std::vector<int>> rows(d7.begin(), d7.begin() + 12);
        const std::vector<std::vector<int>> rest = {
            {18, 19, 25, 26, 33, 34, 42, 43}, {20, 21, 27, 28, 35, 36, 44, 45},
            {22, 23, 29, 30, 37, 38, 46, 47}, {24, 25, 32, 33}, {28, 29, 36, 37},
            {26, 27, 34, 35}, {30, 31, 38, 39}, {32, 33, 41, 42, 51, 52, 62, 63},
            {36, 37, 45, 46, 55, 56, 66, 67}, {34, 35, 43, 44, 53, 54, 64, 65},
            {38, 39, 47, 48, 57, 58, 68, 69}, {31, 39, 48, 49}, {40, 41, 50, 51},
            {42, 43, 52, 53}, {44, 45, 54, 55}, {46, 47, 56, 57}, {48, 49, 58, 59},
            {40, 50, 60, 61}, {50, 51, 61, 62}, {52, 53, 63, 64}, {54, 55, 65, 66},
            {56, 57, 67, 68}, {58, 59, 69, 70}};
        rows.insert(rows.end(), rest.begin(), rest.end());
        return rows;
    }
    die("unsupported distance " + std::to_string(d) + " (choose 5, 7, 9 or 11)");
}

// A code together with the packing of a fault effect into one 128-bit KEY:
//     bit 0                      parity of the data error
//     bits 1 .. n_checks         syndrome (bit 1 + row)
//     bits above                 flags (weight-4 checks have one, weight-8 checks two)
// The effect of a set of faults is the XOR of their keys, so a set is bad iff that
// XOR is exactly 1.
struct Model {
    int d = 0;                               // distance
    int n = 0;                               // data qubits
    int n_checks = 0;
    int n_flags = 0;
    std::vector<std::vector<int>> support;   // support[row] = data qubits of check `row`, by local index
    std::vector<Key> support_mask;           // the same as a bit mask over the data qubits
    std::vector<int> first_flag;             // position of flag 0 of each check among all flags
    std::vector<int> weight8_rows;           // the checks measured by a two-flag gadget

    int flags_of(int row) const { return support[row].size() == 4 ? 1 : 2; }
    Key flag_bit(int row, int k) const { return key_bit(1 + n_checks + first_flag[row] + k); }
    Key global_mask() const { return key_bit(1 + n_checks) - 1; }  // parity and syndrome bits

    // Returns the key of the data error with support `data_mask`.
    Key data_key(Key data_mask) const {
        Key syndrome = 0;
        for (int row = 0; row < n_checks; ++row)
            syndrome |= Key(key_popcount(data_mask & support_mask[row]) & 1) << row;
        return Key(key_popcount(data_mask) & 1) | syndrome << 1;
    }
};

// Returns the rank of the given vectors over GF(2).
static int gf2_rank(std::vector<Key> v) {
    int rank = 0;
    for (int bit = KEY_BITS - 1; bit >= 0; --bit) {
        auto it = std::find_if(v.begin(), v.end(), [&](Key x) { return (x >> bit & 1) != 0; });
        if (it == v.end()) continue;
        Key p = *it; v.erase(it); ++rank;
        for (auto& x : v) if (x >> bit & 1) x ^= p;
    }
    return rank;
}

// Returns the model of distance d after verifying the code properties that make
// "zero syndrome and odd parity" the same as "nontrivial logical".
static Model make_model(int d) {
    Model m;
    m.d = d;
    m.support = supports(d, m.n);
    m.n_checks = int(m.support.size());
    for (int row = 0; row < m.n_checks; ++row) {
        const auto& s = m.support[row];
        if (s.size() != 4 && s.size() != 8) die("check of unexpected weight");
        Key mask = 0;
        for (int q : s) {
            if (q < 0 || q >= m.n || q >= KEY_BITS || (mask >> q & 1)) die("bad support");
            mask |= key_bit(q);
        }
        m.support_mask.push_back(mask);
        m.first_flag.push_back(m.n_flags);
        m.n_flags += m.flags_of(row);
        if (s.size() == 8) m.weight8_rows.push_back(row);
    }
    if (1 + m.n_checks + m.n_flags > MAX_KEY_BITS) die("key does not fit in 125 bits");
    // Self-dual CSS code with k = 1: even overlaps (X and Z checks commute), even
    // weights, n odd and n - 2 rank = 1.  Then ker H = rowspace + {0, 1^n} and the
    // nontrivial zero-syndrome X errors are exactly the odd-weight ones.
    for (int i = 0; i < m.n_checks; ++i)
        for (int j = 0; j < m.n_checks; ++j)
            if (key_popcount(m.support_mask[i] & m.support_mask[j]) & 1) die("checks do not commute");
    if (m.n % 2 != 1) die("n must be odd");
    if (m.n - 2 * gf2_rank(m.support_mask) != 1) die("code does not encode exactly one qubit");
    return m;
}

// =============================================================================
// 4  Placements and pi                                                   [SPEC]
// CLAIM       enumerate_placements() is the sorted list of the canonical admissible
//             placements; lehmer_rank is a bijection from the permutations of
//             0..7 onto 0..40319 and lehmer_unrank is its inverse.  So (placement
//             index, rank) names each schedule of the space exactly once.
// WHY         The placements are found by filtering all 3^12 strings with the
//             definition.  Rank and unrank are the standard Lehmer code.
// CHECKED BY  self-test "954 placements", "Lehmer rank extremes", "Lehmer round
//             trip" (all 40320 ranks).
// =============================================================================

// Returns true iff s is a canonical admissible placement: 12 characters, eight 'D',
// two '1', two '2'; the two CNOTs of each flag enclose at least one data CNOT; the
// first flag character is '1' (the flag labels are interchangeable).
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

// Returns all canonical admissible placements in ascending (ASCII) order.
static std::vector<std::string> enumerate_placements() {
    std::vector<std::string> out;
    std::string s(N_EVENTS, 'D');
    const char alphabet[3] = {'1', '2', 'D'};
    for (int code = 0; code < N_TERNARY_STRINGS; ++code) {
        int x = code;
        for (int i = N_EVENTS - 1; i >= 0; --i) { s[i] = alphabet[x % 3]; x /= 3; }
        if (admissible_canonical(s)) out.push_back(s);
    }
    std::sort(out.begin(), out.end());
    return out;
}

// POSITION_WEIGHT[i] = (7 - i)!: the number of permutations that share pi[0..i].
static constexpr int POSITION_WEIGHT[N_DATA_EVENTS] = {5040, 720, 120, 24, 6, 2, 1, 1};

// Returns the lexicographic rank of the permutation pi of 0..7.
static int lehmer_rank(const int* pi) {
    int rank = 0;
    for (int i = 0; i < N_DATA_EVENTS; ++i) {
        int smaller_later = 0;
        for (int j = i + 1; j < N_DATA_EVENTS; ++j) smaller_later += pi[j] < pi[i];
        rank += smaller_later * POSITION_WEIGHT[i];
    }
    return rank;
}

// Writes to pi the permutation of 0..7 with lexicographic rank `rank`.
static void lehmer_unrank(int rank, int* pi) {
    int unused[N_DATA_EVENTS] = {0, 1, 2, 3, 4, 5, 6, 7};  // values not yet placed, ascending
    for (int i = 0; i < N_DATA_EVENTS; ++i) {
        const int smaller_later = rank / POSITION_WEIGHT[i];
        rank %= POSITION_WEIGHT[i];
        pi[i] = unused[smaller_later];
        for (int j = smaller_later; j + 1 < N_DATA_EVENTS - i; ++j) unused[j] = unused[j + 1];
    }
}

static std::string pi_text(const int* pi) {
    std::string text;
    for (int g = 0; g < N_DATA_EVENTS; ++g) text += char('0' + pi[g]);
    return text;
}

// =============================================================================
// 5  Gadgets and faults                                                  [SPEC]
// CLAIM       all_columns(model, schedule) lists every single fault of the schedule
//             with its key and its name, in the fixed order: q0 .. q(n-1), then for
//             each check row its flag faults f<row>.* and its ancilla faults
//             g<row>.* .
// WHY         Transcription of the gadget definitions in the file header.  The key
//             of an ancilla fault is obtained by walking through the CNOTs.
// CHECKED BY  proof/checks/certificate_summary.py (the weight-4 gadget and the role
//             of pi, read from this text); self-test "location 0 is zero" and
//             "real schedules: verify_witness accepts".
// =============================================================================

// One CNOT of a gadget.  Its control is the syndrome ancilla; its target is data
// qubit `target`, or flag number `target` of the gadget's check if is_flag.
struct Event { bool is_flag; int target; };

struct Schedule {
    int placement_index = -1;                 // index in the sorted placement list
    int pi[N_DATA_EVENTS];
    std::vector<std::vector<Event>> gadget;   // gadget[row] = the CNOTs of check `row` in time order
};

struct Fault { Key key; std::string name; };

static std::vector<Event> weight4_events(const Model& model, int row) {
    const auto& s = model.support[row];
    return {{false, s[0]}, {true, 0}, {false, s[1]}, {false, s[2]}, {true, 0}, {false, s[3]}};
}

static std::vector<Event> weight8_events(const Model& model, int row, const std::string& placement, const int* pi) {
    std::vector<Event> events;
    int g = 0;
    for (char c : placement) {
        if (c == 'D') events.push_back({false, model.support[row][pi[g++]]});
        else events.push_back({true, c - '1'});
    }
    return events;
}

// Fills schedule.gadget for the given placement and the pi already stored in it.
static void build_schedule(const Model& model, const std::string& placement, Schedule& schedule) {
    schedule.gadget.assign(model.n_checks, {});
    for (int row = 0; row < model.n_checks; ++row)
        schedule.gadget[row] = model.support[row].size() == 4 ? weight4_events(model, row)
                                                               : weight8_events(model, row, placement, schedule.pi);
}

// Returns the key of an X fault on the ancilla of `row` just before its CNOT p.
// A CNOT maps X on its control to X on control and target, so the ancilla keeps
// its X and every CNOT from p on copies it onto that CNOT's target.
static Key ancilla_fault_key(const Model& model, const Schedule& schedule, int row, int p) {
    Key data = 0, flags = 0;
    const auto& events = schedule.gadget[row];
    for (size_t k = size_t(p); k < events.size(); ++k) {
        if (events[k].is_flag) flags ^= model.flag_bit(row, events[k].target);
        else data ^= key_bit(events[k].target);
    }
    return model.data_key(data) ^ flags;
}

// Replaces `columns` by every fault of the schedule, in the order stated above.
static void all_columns(const Model& model, const Schedule& schedule, std::vector<Fault>& columns) {
    columns.clear();
    for (int q = 0; q < model.n; ++q) columns.push_back({model.data_key(key_bit(q)), "q" + std::to_string(q)});
    for (int row = 0; row < model.n_checks; ++row) {
        for (int k = 0; k < model.flags_of(row); ++k)
            columns.push_back({model.flag_bit(row, k), "f" + std::to_string(row) + "." + std::to_string(k)});
        for (int p = 0; p < int(schedule.gadget[row].size()); ++p)
            columns.push_back({ancilla_fault_key(model, schedule, row, p),
                               "g" + std::to_string(row) + "." + std::to_string(p)});
    }
}

// =============================================================================
// 6  Bad sets are verified by XOR                             [PROOF: invalid]
// CLAIM       verify_witness accepts a fault list only if it names distinct existing
//             faults of the schedule, fewer than d of them, whose keys XOR to 1.
//             is_bad_set accepts positions in a key list only if they are distinct,
//             at most max_weight, and their keys XOR to 1.
// WHY         Both compute the XOR directly.  A set accepted here is a bad set by
//             definition; nothing about how it was found is used.
// CHECKED BY  certify tests: test_corrupted_witnesses_are_rejected and
//             test_exhaustive_witness_is_accepted_by_stream_mode.
// =============================================================================

// What is needed to read a schedule: the code and the placement list.
struct Context {
    Model model;
    std::vector<std::string> placements;        // sorted; position = placement index
    std::map<std::string, int> placement_index;
};

static Context make_context(int d) {
    Context ctx;
    ctx.model = make_model(d);
    ctx.placements = enumerate_placements();
    if (ctx.placements.size() != N_PLACEMENTS) die("expected 954 placements");
    for (size_t i = 0; i < ctx.placements.size(); ++i) ctx.placement_index[ctx.placements[i]] = int(i);
    return ctx;
}

// Parses "<placement> <pi>" at the start of [p, end) into `schedule` and advances p
// behind it.  Returns false, with a message in err, if it is not a schedule.
static bool parse_head(const Context& ctx, const char*& p, const char* end, Schedule& schedule, std::string& err) {
    if (end - p < HEAD_LENGTH) { err = "line too short"; return false; }
    std::string placement(p, N_EVENTS);
    auto it = ctx.placement_index.find(placement);
    if (it == ctx.placement_index.end()) { err = "not a canonical admissible placement: " + placement; return false; }
    schedule.placement_index = it->second;
    p += N_EVENTS;
    if (*p++ != ' ') { err = "expected space after placement"; return false; }
    int seen = 0;
    for (int g = 0; g < N_DATA_EVENTS; ++g) {
        char c = *p++;
        if (c < '0' || c > '7') { err = "bad pi digit"; return false; }
        schedule.pi[g] = c - '0';
        if (seen >> schedule.pi[g] & 1) { err = "pi is not a permutation"; return false; }
        seen |= 1 << schedule.pi[g];
    }
    build_schedule(ctx.model, placement, schedule);
    return true;
}

static constexpr int MAX_TOKEN_NUMBER = 1000000;  // larger numbers in a fault name are rejected

// Parses a decimal number at p into v and advances p.  Returns false if there is none.
static bool parse_int(const char*& p, const char* end, int& v) {
    if (p >= end || *p < '0' || *p > '9') return false;
    v = 0;
    while (p < end && *p >= '0' && *p <= '9') {
        v = v * 10 + (*p - '0');
        if (v > MAX_TOKEN_NUMBER) return false;
        ++p;
    }
    return true;
}

// Verifies the witness " <fault> <fault> ..." in [p, end).  Returns the number of
// faults if they form a bad set of fewer than d distinct faults of the schedule;
// otherwise returns -1 with a message in err.
static int verify_witness(const Model& model, const Schedule& schedule, const char* p, const char* end,
                          std::string& err) {
    std::set<std::tuple<char, int, int>> seen;  // (type, first number, second number) of the faults so far
    Key acc = 0;
    int count = 0;
    while (p < end) {
        if (*p != ' ') { err = "expected space"; return -1; }
        ++p;
        if (p >= end) { err = "trailing space"; return -1; }
        char type = *p++;
        int a = 0, b = 0;
        if (!parse_int(p, end, a)) { err = "bad number"; return -1; }
        if (type == 'q') {
            if (a >= model.n) { err = "qubit out of range"; return -1; }
            acc ^= model.data_key(key_bit(a));
        } else if (type == 'f' || type == 'g') {
            if (p >= end || *p != '.') { err = "expected '.'"; return -1; }
            ++p;
            if (!parse_int(p, end, b)) { err = "bad number"; return -1; }
            if (a >= model.n_checks) { err = "check row out of range"; return -1; }
            if (type == 'f') {
                if (b >= model.flags_of(a)) { err = "flag index out of range"; return -1; }
                acc ^= model.flag_bit(a, b);
            } else {
                if (b >= int(schedule.gadget[a].size())) { err = "event position out of range"; return -1; }
                acc ^= ancilla_fault_key(model, schedule, a, b);
            }
        } else {
            err = std::string("unknown fault type '") + type + "'";
            return -1;
        }
        if (!seen.insert({type, a, b}).second) { err = "repeated fault"; return -1; }
        ++count;
    }
    if (acc != 1) {
        err = (acc & 1) ? "witness has nonzero syndrome or flags" : "witness has even parity";
        return -1;
    }
    if (count >= model.d) { err = "witness has " + std::to_string(count) + " >= d faults"; return -1; }
    return count;
}

// Returns true iff `faults` is a strictly ascending list of positions in `keys`, of
// length at most max_weight, whose keys XOR to 1.
static bool is_bad_set(const std::vector<Key>& keys, const std::vector<int>& faults, int max_weight) {
    if (int(faults.size()) > max_weight) return false;
    Key acc = 0;
    for (size_t i = 0; i < faults.size(); ++i) {
        if (faults[i] < 0 || faults[i] >= int(keys.size())) return false;
        if (i > 0 && faults[i] <= faults[i - 1]) return false;
        acc ^= keys[faults[i]];
    }
    return acc == 1;
}

// =============================================================================
// 7  Plain search (--method mitm)                              [PROOF: valid]
// CLAIM       mitm_no_bad_set(keys, W, ...) returns true iff no set of at most W of
//             the listed faults has key XOR 1 (1 <= W <= 10).
// WHY         (1) A smallest bad set contains no fault with key 0 and no two faults
//             with equal keys: removing them leaves the XOR unchanged.  So a bad
//             set of at most W faults exists iff some set of at most W DISTINCT
//             NONZERO KEYS has XOR 1 (conversely, take one fault per key).
//             (2) Let L = ceil(W/2) and R = floor(W/2).  Such a set of keys exists
//             iff there are sets A, B of distinct nonzero keys with |A| <= L,
//             |B| <= R and xor(A) ^ xor(B) = 1: split the set into two parts of
//             these sizes; conversely the symmetric difference of A and B has at
//             most L + R = W keys and XOR 1.
//             (3) PASSES.  pass_of(x) maps a key x to t bits; bit j is the parity of
//             x & PASS_MASK[j], and bit 0 of every PASS_MASK[j] is 0.  So pass_of is
//             GF(2)-linear and pass_of(1) = 0.  If xor(A) ^ xor(B) = 1, then
//             pass_of(xor(A)) ^ pass_of(xor(B)) = pass_of(1) = 0: A and B lie in
//             the same PASS p = pass_of(xor(A)).  So the pairs of (2) exist iff, for
//             some p, they exist among the sets A, B with pass_of(xor) = p.  This
//             holds for any masks; the masks only spread the sets over the 2^t
//             passes, which bounds the memory (t = 0: one pass holding every set).
//             (4) Within pass p, xor(A) ^ xor(B) = 1 says that xor(A) and xor(B)
//             agree in every bit except the parity bit.  find_parity_pair
//             enumerates every A with |A| <= L in the pass, files it under
//             xor(A) >> 1 with its parity and whether |A| <= R ("small"), and
//             reports a pair iff some value of xor >> 1 is reached with both
//             parities, at least once by a small set.  That is (2) within the pass,
//             with B the small one.  The values are compared exactly (128 bits).
//             (5) for_each_subset_in_pass visits every set of at most L keys whose
//             XOR is in pass p, each exactly once, and no other set.  [Proof there.]
//             As a run-time check, find_parity_pair stops the program unless the
//             passes together visited C(N, 0) + ... + C(N, L) sets (N keys).
//             W <= 10 because the sets have at most L <= MAX_HALF = 5 keys.
// CHECKED BY  self-test "plain search: ..." (directly: the pass enumeration for 1, 2,
//             8 and 16 passes, the merge table, and a single meeting planted in
//             each bucket and in each pass in turn), "synthetic: ..." (same verdict
//             as brute force and as the block method for every bound 1..10, with 1
//             and with 4 passes) and "real schedules: ...".
// =============================================================================
static constexpr int MAX_HALF = 5;                       // largest set size L of one side
static constexpr int AUTOMATIC_PASS_BITS = -1;           // choose t from the number of sets
static constexpr int MAX_PASS_BITS = 16;                 // at most 2^16 passes
// Sets per pass (time and memory only; measured on this machine): 2^23 narrow entries
// (64 MiB per thread) were faster at d = 9 than larger passes; at d = 11 smaller
// passes repeat the enumeration of prefixes too often, so 2^24 wide entries (256 MiB).
static constexpr u64 TARGET_PASS_SETS_NARROW = u64(1) << 23;
static constexpr u64 TARGET_PASS_SETS_WIDE = u64(1) << 24;
static constexpr u64 TARGET_BUCKET_LOAD = 4096;          // sets per bucket; keeps one bucket's table in cache
static constexpr u64 BUCKET_HASH_MULTIPLIER = 0x9E3779B97F4A7C15ull;
static constexpr u64 TABLE_HASH_MULTIPLIER = 0xD6E8FEB86659FD93ull;

// The distinct nonzero keys of a fault list, ascending, and for each the position of
// the first fault that has it.
struct DistinctKeys {
    std::vector<Key> key;
    std::vector<int> first_fault;
};

static DistinctKeys distinct_nonzero_keys(const std::vector<Key>& fault_keys) {
    std::vector<std::pair<Key, int>> by_key;
    for (int i = 0; i < int(fault_keys.size()); ++i)
        if (fault_keys[i] != 0) by_key.push_back({fault_keys[i], i});
    std::sort(by_key.begin(), by_key.end());
    DistinctKeys distinct;
    for (const auto& [key, fault] : by_key) {
        if (!distinct.key.empty() && distinct.key.back() == key) continue;
        distinct.key.push_back(key);
        distinct.first_fault.push_back(fault);
    }
    return distinct;
}

// Returns the number of subsets of an n-set with at most max_size elements.
static u64 n_small_subsets(u64 n, int max_size) {
    u64 total = 0, binomial = 1;
    for (int size = 0; size <= max_size; ++size) {
        total += binomial;
        binomial = binomial * (n - size) / (size + 1);
    }
    return total;
}

// Returns PASS_MASK[j]: a fixed pseudo-random 128-bit mask (splitmix64 of j) with
// bit 0 cleared.  WHY (3) holds for any such masks.
static Key pass_mask(int j) {
    auto mix = [](u64 z) {
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return z ^ (z >> 31);
    };
    const u64 base = 0x243F6A8885A308D3ull + 2 * u64(j);
    return (Key(mix(base)) << 64 | Key(mix(base + 1))) & ~Key(1);
}

// Returns pass_of(x) for the given masks: bit j is the parity of x & mask[j].
static u32 pass_of(Key x, const std::vector<Key>& mask) {
    u32 pass = 0;
    for (size_t j = 0; j < mask.size(); ++j) pass |= u32(key_popcount(x & mask[j]) & 1) << j;
    return pass;
}

// Returns the smallest t <= MAX_PASS_BITS with n_sets / 2^t <= target.
static int pass_bits_for(u64 n_sets, u64 target) {
    int pass_bits = 0;
    while ((n_sets >> pass_bits) > target && pass_bits < MAX_PASS_BITS) ++pass_bits;
    return pass_bits;
}

// The keys of one search, sorted by class (pass_of of the key), so that a pass can be
// enumerated without visiting the sets of the other passes:
//   single[c]  the positions i with class_of[i] = c, ascending;
//   pairs[c]   the pairs i < j with class_of[i] ^ class_of[j] = c, with key_i ^ key_j,
//              ordered by i DESCENDING (then j ascending).
struct KeyPair { Key xor_of_pair; int i, j; };

struct Passes {
    int max_size = 0;                          // L: the sets have at most this many keys
    std::vector<Key> key;
    std::vector<Key> mask;                     // PASS_MASK[0 .. t)
    std::vector<u32> class_of;
    std::vector<std::vector<int>> single;
    std::vector<std::vector<KeyPair>> pairs;

    u32 n_passes() const { return u32(1) << mask.size(); }
};

static void make_passes(const std::vector<Key>& keys, int max_size, int pass_bits, Passes& passes) {
    if (max_size < 0 || max_size > MAX_HALF) die("plain search: set size must be in [0, 5]");
    if (pass_bits < 0 || pass_bits > MAX_PASS_BITS) die("plain search: pass bits must be in [0, 16]");
    const int n = int(keys.size());
    passes.max_size = max_size;
    passes.key = keys;
    passes.mask.clear();
    for (int j = 0; j < pass_bits; ++j) passes.mask.push_back(pass_mask(j));
    passes.class_of.resize(n);
    for (int i = 0; i < n; ++i) passes.class_of[i] = pass_of(keys[i], passes.mask);
    passes.single.assign(passes.n_passes(), {});
    passes.pairs.assign(passes.n_passes(), {});
    for (int i = n - 1; i >= 0; --i) {
        passes.single[passes.class_of[i]].push_back(i);
        if (max_size < 2) continue;  // no set has a pair
        for (int j = i + 1; j < n; ++j)
            passes.pairs[passes.class_of[i] ^ passes.class_of[j]].push_back({keys[i] ^ keys[j], i, j});
    }
    for (auto& positions : passes.single) std::reverse(positions.begin(), positions.end());
}

// The positions of the set being visited: prefix[0 .. prefix_size), then i (a set
// of one key: i alone) and j (a set of at least two keys: the pair (i, j)).  Used only
// to report a bad set, which is then verified.
struct SubsetPositions {
    int prefix[MAX_HALF];
    int prefix_size = 0;
    int i = -1, j = -1;
};

// The sets of at least two keys of for_each_subset_in_pass whose prefix starts with
// at.prefix[0 .. at.prefix_size) (positions < first, XOR acc, class acc_class).
template <class Visit>
static void visit_prefix_and_pairs(const Passes& passes, u32 p, int first, Key acc, u32 acc_class,
                                   SubsetPositions& at, Visit& visit) {
    const int size = at.prefix_size + 2;
    for (const KeyPair& pair : passes.pairs[p ^ acc_class]) {
        if (pair.i < first) break;
        at.i = pair.i;
        at.j = pair.j;
        visit(acc ^ pair.xor_of_pair, size, at);
    }
    if (size + 1 > passes.max_size) return;  // a longer prefix would give sets of more than max_size keys
    for (int a = first; a < int(passes.key.size()); ++a) {
        at.prefix[at.prefix_size++] = a;
        visit_prefix_and_pairs(passes, p, a + 1, acc ^ passes.key[a], acc_class ^ passes.class_of[a], at, visit);
        --at.prefix_size;
    }
}

// Calls visit(xor(A), |A|, positions of A) once for every set A of at most
// passes.max_size keys with pass_of(xor(A)) = p, and for no other set.
//   The empty set (XOR 0, pass 0) is visited iff p = 0, a single key i iff
//   class_of[i] = p.  A set of s >= 2 keys is visited as its PREFIX, its s - 2
//   smallest positions, followed by its PAIR, its two largest positions (i, j).  By
//   linearity pass_of(xor(A)) = class(prefix) ^ class_of[i] ^ class_of[j], so A is in
//   pass p iff its pair is in pairs[p ^ class(prefix)]; exactly these pairs with i
//   above the prefix are visited.
//   Exactly once: a set has one prefix and one pair; visit_prefix_and_pairs extends a
//   prefix by increasing positions only, so it meets each prefix once, and each pair
//   is in one list once.  Every set of pass p: its prefix has at most max_size - 2
//   positions, and every shorter prefix of it continues to it (each recursion level
//   adds one position up to that size); pairs[c] is ordered by i descending, so the
//   scan stops only after the last pair with i above the prefix.
template <class Visit>
static void for_each_subset_in_pass(const Passes& passes, u32 p, Visit&& visit) {
    SubsetPositions at;
    if (p == 0) visit(Key(0), 0, at);
    if (passes.max_size < 1) return;
    for (int i : passes.single[p]) {
        at.i = i;
        visit(passes.key[i], 1, at);
    }
    at.i = -1;
    if (passes.max_size < 2) return;
    visit_prefix_and_pairs(passes, p, 0, Key(0), 0, at, visit);
}

// An enumerated set A is stored as one ENTRY:  (xor(A) >> 1) << 4 | markers.
// The VALUE of the entry is xor(A) >> 1.  The markers say which parity xor(A) has
// and whether A is small.  Entries of the same value are merged by OR, so the
// markers of a merged entry describe all sets with that value.  An entry is never
// 0, because it has a marker.
// ENTRY WIDTH.  An entry is a 64-bit word (u64) when every key of the search has at
// most 61 bits, as at d <= 9 (and in certcheck 2.0), and a 128-bit word (Key)
// otherwise (d = 11 needs 81 key bits).  Either way the entry holds the value
// exactly: a key below 2^b gives an entry below 2^(b - 1 + 4), and b <= 61 resp.
// b <= MAX_KEY_BITS = 125.  The narrow width only halves the memory traffic; the
// code below is the same template for both.
static constexpr int MARKER_BITS = 4;
static constexpr int MAX_NARROW_KEY_BITS = 61;
static constexpr u64 EVEN_SEEN = 1, EVEN_SMALL_SEEN = 2, ODD_SEEN = 4, ODD_SMALL_SEEN = 8;
// MARKERS[parity of xor(A)][A is small]
static constexpr u64 MARKERS[2][2] = {{EVEN_SEEN, EVEN_SEEN | EVEN_SMALL_SEEN}, {ODD_SEEN, ODD_SEEN | ODD_SMALL_SEEN}};

template <class Entry>
static Entry subset_entry(Key x, bool small) {
    return Entry(x >> 1) << MARKER_BITS | Entry(MARKERS[int(x & 1)][small]);
}

// Returns true iff the markers show both parities, at least one from a small set.
template <class Entry>
static bool markers_show_pair(Entry entry) {
    const u64 markers = u64(entry) & 15;
    return ((markers & EVEN_SMALL_SEEN) && (markers & ODD_SEEN)) || ((markers & EVEN_SEEN) && (markers & ODD_SMALL_SEEN));
}

// A 64-bit hash of a value.  Which bucket or slot a value goes to does not matter
// for the result, only that all entries of one value go to the same one.
static u64 hash_of_value(u64 value, u64 multiplier) { return value * multiplier; }
static u64 hash_of_value(Key value, u64 multiplier) { return (u64(value) ^ u64(value >> 64)) * multiplier; }

// The entries of one pass, sorted into buckets: bucket b is entries[bucket_start[b] ..
// bucket_start[b + 1]).  The buckets only keep the merge table of one bucket small.
template <class Entry>
struct EntryBuffers {
    std::vector<Entry> entries, table;
};

// Per-thread working memory of the plain search.
struct MitmScratch {
    Passes passes;
    std::vector<u32> bucket_start, fill_position;
    EntryBuffers<u64> narrow;
    EntryBuffers<Key> wide;

    template <class Entry>
    EntryBuffers<Entry>& buffers() {
        if constexpr (std::is_same_v<Entry, u64>) return narrow;
        else return wide;
    }
};

// Returns the smallest number of bits for which `n_sets` sets, spread over
// 2^bits buckets, give at most TARGET_BUCKET_LOAD per bucket on average.
static int bucket_bits_for(u64 n_sets) {
    int bucket_bits = 0;
    while ((n_sets >> bucket_bits) > TARGET_BUCKET_LOAD) ++bucket_bits;
    return bucket_bits;
}

// Returns the bucket, in [0, 2^bucket_bits), of the entries with this value.
template <class Entry>
static u64 bucket_of_value(Entry value, int bucket_bits) {
    return bucket_bits ? hash_of_value(value, BUCKET_HASH_MULTIPLIER) >> (64 - bucket_bits) : 0;
}

// Fills the entries with the entry of every set of pass p (marked small if its size
// is <= max_right), sorted by bucket, and scratch.bucket_start with the bucket
// boundaries.  Returns the number of sets of the pass.
//   Counting sort: count the sets of each bucket, turn the counts into start
//   positions, then enumerate again and put each entry at the next free position of
//   its bucket.  Both enumerations are the same, so each bucket is filled exactly;
//   the tests that stop the program guard the array bounds.
template <class Entry>
static u64 sort_pass_into_buckets(u32 p, int max_right, int bucket_bits, MitmScratch& scratch) {
    const Passes& passes = scratch.passes;
    std::vector<Entry>& entries = scratch.buffers<Entry>().entries;
    const u64 n_buckets = u64(1) << bucket_bits;
    std::vector<u64> count(n_buckets + 1, 0);
    u64 total = 0;
    for_each_subset_in_pass(passes, p, [&](Key x, int, const SubsetPositions&) {
        ++count[bucket_of_value(Entry(x >> 1), bucket_bits) + 1];
        ++total;
    });
    if (total > UINT32_MAX) die("plain search: too many sets in one pass");
    auto& start = scratch.bucket_start;
    start.assign(n_buckets + 1, 0);
    for (u64 b = 0; b < n_buckets; ++b) start[b + 1] = u32(start[b] + count[b + 1]);
    entries.resize(total);
    scratch.fill_position.assign(start.begin(), start.end() - 1);
    u64 filled = 0;
    for_each_subset_in_pass(passes, p, [&](Key x, int size, const SubsetPositions&) {
        u32& position = scratch.fill_position[bucket_of_value(Entry(x >> 1), bucket_bits)];
        if (++filled > total) die("plain search: internal: the second enumeration is longer");
        entries[position++] = subset_entry<Entry>(x, size <= max_right);
    });
    for (u64 b = 0; b < n_buckets; ++b)
        if (scratch.fill_position[b] != start[b + 1]) die("plain search: internal: a bucket is not filled exactly");
    return total;
}

// Returns the slot of `value` in an open-addressed table of 2^table_bits entries: the
// first slot, in the probe order of this value, that is empty (0) or holds entries
// of this value.  Entries of equal value therefore meet in one slot, and entries of
// different values never share one.  The caller keeps the table at most half full,
// so an empty slot always ends the probe.
template <class Entry>
static Entry& slot_of_value(std::vector<Entry>& table, int table_bits, Entry value) {
    const u64 slot_mask = (u64(1) << table_bits) - 1;
    u64 slot = hash_of_value(value, TABLE_HASH_MULTIPLIER) >> (64 - table_bits);
    while (table[slot] != 0 && (table[slot] >> MARKER_BITS) != value) slot = (slot + 1) & slot_mask;
    return table[slot];
}

// Returns true iff, for some value, the markers of the entries [first, last) with
// that value together show a pair; *merged_entry is then that value with the merged
// markers.
//   The table gets at least twice as many slots as there are entries, so it is at
//   most half full.  A slot holds 0 or the OR of the entries of one value seen so
//   far (slot_of_value).  Markers only grow, so the test after each insertion sees
//   a pair when its second half arrives.
template <class Entry>
static bool bucket_shows_pair(const Entry* first, const Entry* last, std::vector<Entry>& table, Entry* merged_entry) {
    int table_bits = 4;
    while ((u64(1) << table_bits) < 2 * u64(last - first)) ++table_bits;
    table.assign(size_t(1) << table_bits, 0);
    for (const Entry* entry = first; entry < last; ++entry) {
        Entry& merged = slot_of_value(table, table_bits, Entry(*entry >> MARKER_BITS));
        merged |= *entry;
        if (!markers_show_pair(merged)) continue;
        *merged_entry = merged;
        return true;
    }
    return false;
}

// The passes of find_parity_pair, with entries of type Entry.
template <class Entry>
static bool find_pair_in_passes(int max_right, int bucket_bits, MitmScratch& scratch, u64& visited, Key* xor_a,
                                Key* xor_b) {
    EntryBuffers<Entry>& buffers = scratch.buffers<Entry>();
    for (u32 p = 0; p < scratch.passes.n_passes(); ++p) {
        visited += sort_pass_into_buckets<Entry>(p, max_right, bucket_bits, scratch);
        const Entry* entries = buffers.entries.data();
        for (u64 b = 0; b + 1 < scratch.bucket_start.size(); ++b) {
            Entry merged = 0;
            if (!bucket_shows_pair(entries + scratch.bucket_start[b], entries + scratch.bucket_start[b + 1],
                                   buffers.table, &merged))
                continue;
            const bool small_is_even = (merged & EVEN_SMALL_SEEN) && (merged & ODD_SEEN);
            *xor_b = Key(merged >> MARKER_BITS) << 1 | Key(small_is_even ? 0 : 1);
            *xor_a = *xor_b ^ 1;
            return true;
        }
    }
    return false;
}

// Returns true iff sets A, B of `keys` exist with |A| <= max_left, |B| <= max_right
// and xor(A) ^ xor(B) = 1.  Then *xor_a and *xor_b are the XORs of one such pair, and
// scratch.passes is the pass structure they were found in.
//   A and B form such a pair iff they are in the same pass (WHY (3)) and their entries
//   have the same value, opposite parity markers, and B is marked small.  Entries of
//   one value lie in one bucket of the pass, and every bucket of every pass is
//   examined, so the pair exists iff some bucket shows one.  pass_bits = t, or
//   AUTOMATIC_PASS_BITS to choose t by pass_bits_for.  The entry width is chosen
//   from the widest key (ENTRY WIDTH above).
static bool find_parity_pair(const std::vector<Key>& keys, int max_left, int max_right, int pass_bits,
                             MitmScratch& scratch, Key* xor_a, Key* xor_b) {
    Key all_bits = 0;
    for (Key key : keys) all_bits |= key;
    if (all_bits >> MAX_KEY_BITS) die("plain search: key does not fit in 125 bits");
    const bool narrow = (all_bits >> MAX_NARROW_KEY_BITS) == 0;
    const u64 expected = n_small_subsets(keys.size(), max_left);
    if (pass_bits == AUTOMATIC_PASS_BITS)
        pass_bits = pass_bits_for(expected, narrow ? TARGET_PASS_SETS_NARROW : TARGET_PASS_SETS_WIDE);
    make_passes(keys, max_left, pass_bits, scratch.passes);
    const int bucket_bits = bucket_bits_for(expected >> pass_bits);
    u64 visited = 0;
    const bool found = narrow ? find_pair_in_passes<u64>(max_right, bucket_bits, scratch, visited, xor_a, xor_b)
                              : find_pair_in_passes<Key>(max_right, bucket_bits, scratch, visited, xor_a, xor_b);
    if (found) return true;
    if (visited != expected) die("plain search: internal: the passes did not visit every set exactly once");
    return false;
}

// Writes to `subset` the positions of a set of at most max_size keys with XOR
// `target`, found by enumerating the pass of `target`.  Returns false if there is none.
static bool find_subset_in_pass(const Passes& passes, Key target, int max_size, std::vector<int>& subset) {
    bool found = false;
    for_each_subset_in_pass(passes, pass_of(target, passes.mask), [&](Key x, int size, const SubsetPositions& at) {
        if (found || x != target || size > max_size) return;
        found = true;
        subset.assign(at.prefix, at.prefix + at.prefix_size);
        if (size >= 1) subset.push_back(at.i);
        if (size >= 2) subset.push_back(at.j);
    });
    return found;
}

// Returns true iff no set of at most max_weight of the listed faults has key XOR 1.
// Otherwise *bad_set receives candidate positions of such a set (the caller
// verifies them with is_bad_set; the reconstruction below is not relied on).
static bool mitm_no_bad_set(const std::vector<Key>& fault_keys, int max_weight, MitmScratch& scratch,
                            std::vector<int>* bad_set, int pass_bits = AUTOMATIC_PASS_BITS) {
    if (max_weight < 1 || max_weight > 2 * MAX_HALF) die("plain search: the weight bound must be in [1, 10]");
    const DistinctKeys distinct = distinct_nonzero_keys(fault_keys);
    for (Key key : distinct.key)
        if (key >> MAX_KEY_BITS) die("plain search: key does not fit in 125 bits");
    const int max_left = (max_weight + 1) / 2, max_right = max_weight / 2;
    Key xor_a = 0, xor_b = 0;
    if (!find_parity_pair(distinct.key, max_left, max_right, pass_bits, scratch, &xor_a, &xor_b)) return true;

    std::vector<int> a, b;
    if (!find_subset_in_pass(scratch.passes, xor_a, max_left, a) ||
        !find_subset_in_pass(scratch.passes, xor_b, max_right, b))
        die("plain search: could not reconstruct the pair");
    std::sort(a.begin(), a.end());
    std::sort(b.begin(), b.end());
    bad_set->clear();
    for (int key_index : symmetric_difference(a, b)) bad_set->push_back(distinct.first_fault[key_index]);
    std::sort(bad_set->begin(), bad_set->end());
    return false;
}

// =============================================================================
// 8  Block method (--method block)                             [PROOF: valid]
//
// CLAIM       If the hypotheses H0-H2 below hold for the keys, block_no_bad_set(prover,
//             keys, ...) returns true iff no set of at most W = prover.max_weight of
//             the listed faults has key XOR 1.  If one of them fails, it returns
//             false and names it.
//
// SETTING     The fault list is cut into the DATA FAULTS and one BLOCK per gadget
//             (its flag faults and its ancilla faults), as described by a
//             BlockLayout.  G is the mask of the global bits (parity and syndrome)
//             and P_b the mask of the private bits of block b (its flag bits).
//             block_structure_violation tests on the keys of every schedule that
//               (H0) G is the mask of the data table (so bit 0, the parity, is in
//                    G), and G, P_0, P_1, ... are pairwise disjoint;
//               (H1) the data faults are those of the data table, key by key (so
//                    every data key lies inside G);
//               (H2) every key of block b lies inside G | P_b.
//             If one of them fails, block_no_bad_set gives no verdict and the
//             program stops (section 9).  Nothing else about the circuit is used:
//             were the layout wrong while H0-H2 held, the method would still be
//             exact.
//
// WHY         Write xor(Y) for the XOR of the keys of a set of faults Y.
//
//   B1 (data table)  min_size(v) is the smallest number of data faults with XOR v
//      if that number is at most `radius`, and BEYOND_RADIUS otherwise.
//      [Proof at fill_data_table and DataTable::slot_of.]
//
//   B2 (data sets)  find_data_set succeeds iff some set of at most `budget` data
//      faults has XOR `target`.  [Proof at extend_enumerated_part.]
//
//   B3 (decoupling)  Split a set of faults as X = X_data + X_0 + X_1 + ... with X_b
//      in block b.  X is bad iff xor(X_b) lies inside G for every b and
//      xor(X_data) ^ xor(X_0) ^ xor(X_1) ^ ... = 1.
//      [By H0-H2 the bits of P_b are touched by block b only, so the P_b part of
//      xor(X) is the P_b part of xor(X_b), and every key lies inside G | P_0 | P_1
//      | ... .  Hence xor(X) = 1 iff every P_b part of xor(X_b) vanishes, that is,
//      xor(X_b) lies inside G, and the G part of xor(X) is 1.  Given the first
//      condition, the G part of xor(X) is the left side of the displayed equation.]
//
//   B4 (options)  For v != 0 inside G let cost_b(v) be the smallest size of a subset
//      of block b with XOR v.  Every option (v, c, Y) returned by block_options has
//      Y inside block b, xor(Y) = v and |Y| = c = cost_b(v) <= W.  For every v with
//      cost_b(v) <= W there is such an option, unless min_size(v) <= cost_b(v).
//      [Proof at block_options.]
//
//   B5 (reduction)  A bad set of at most W faults exists iff there are options
//      (v_j, c_j, Y_j) of distinct blocks and a set S of data faults with
//      c_1 + c_2 + ... + |S| <= W  and  xor(S) ^ v_1 ^ v_2 ^ ... = 1.
//      [If: X = S + Y_1 + Y_2 + ... consists of distinct faults, at most W of them,
//      and is bad by B3.  Only if: let X be bad with |X| <= W, split it as in B3 and
//      put v_b = xor(X_b), which lies inside G.  Drop the blocks with v_b = 0.  If
//      block b has an option for v_b, choose it; by B4 its cost is at most |X_b|.
//      Otherwise B4 gives min_size(v_b) <= cost_b(v_b) <= |X_b|, so by B1 some set
//      S_b of at most |X_b| data faults has XOR v_b.  Let S be the symmetric
//      difference of X_data and these S_b.  Then the equation holds by B3, and the
//      left side of the inequality is at most |X|.]
//      OptionSearch::completes tries every choice of options of distinct blocks
//      with total cost at most W and asks B2 for the set S.  [Proof there.]
//
//   THE BOUND AND THE RADIUS.  B1-B5 hold for every bound W and every radius:
//      B2 enumerates the part of a data set beyond the radius, and B4 records
//      options of any cost up to W.  The radius changes the running time only.
//      At d = 11 (W = 10) the radius stays 5: a table to radius 5 holds at most
//      C(71, 0) + ... + C(71, 5) = 14,051,256 values, and B2 then enumerates up
//      to W - c - 5 data faults for a choice of cost c (up to 5 when c = 0).
//
// CHECKED BY  self-test "synthetic: ..." (same verdict as brute force and as the
//             plain search for every bound 1..10 and several table radii, on hand-made
//             and random fault lists; the hand-made ones need six gadgets at once,
//             a block subset of seven faults, and data sets beyond the radius),
//             "structure: ..." (each clause of H0-H2, violated alone, is reported
//             by block_no_bad_set under its own name, and no verdict is given) and
//             "real schedules: ...".
// =============================================================================
static constexpr int DATA_TABLE_RADIUS = 5;    // the data table is exact up to this many data faults
static constexpr u8 BEYOND_RADIUS = 255;       // min_size of a value that needs more
static constexpr int MAX_GLOBAL_BITS = 56;     // a value inside G and its size share one 64-bit slot
static constexpr int MAX_BLOCK_FAULTS = 20;    // a block's subsets are walked in 2^(faults) steps
static constexpr u64 EMPTY_SLOT = ~u64(0);     // never a stored slot: a stored size is < 255

// How a fault list splits: first the data faults, then block 0, block 1, ...
struct BlockLayout {
    Key global_mask = 0;             // G
    int n_data = 0;
    std::vector<int> block_size;     // number of faults of each block
    std::vector<Key> private_mask;   // P_b
};

// The data table: for every value v inside G reached by at most `radius` data faults,
// the smallest such number, in an open-addressed hash table.  A slot is EMPTY_SLOT or
// holds one value and its size as  v << 8 | size  (v < 2^56, size <= radius < 255).
struct DataTable {
    Key global_mask = 0;         // G: the lowest bits, starting with the parity bit
    int radius = 0;
    std::vector<Key> key;        // keys of the data faults
    int slot_bits = 0;
    std::vector<u64> slots;

    // The slot of value v: the first slot, in the probe order of v, that is empty or
    // holds v.  So slots of different values are never shared, and a value that was
    // stored is found.  The table has at least twice as many slots as there are sets
    // of at most `radius` data faults, hence than stored values: it is at most half
    // full, and an empty slot always ends the probe.
    size_t slot_of(u64 v) const {
        const u64 slot_mask = (u64(1) << slot_bits) - 1;
        u64 slot = (v * TABLE_HASH_MULTIPLIER) >> (64 - slot_bits);
        while (slots[slot] != EMPTY_SLOT && (slots[slot] >> 8) != v) slot = (slot + 1) & slot_mask;
        return size_t(slot);
    }
    // B1.  A value outside G is reached by no set of data faults (their keys lie inside
    // G, tested by build_data_table), so it gets BEYOND_RADIUS without a lookup.
    // The guard is needed for values with bits >= 64, which u64(value) would cut to a
    // value inside G; below 2^64 slot_of could not match them anyway (stored values
    // are < 2^56 and are compared whole).  test_data_table checks both kinds.
    u8 min_size(Key value) const {
        if (value & ~global_mask) return BEYOND_RADIUS;
        const u64 slot = slots[slot_of(u64(value))];
        return slot == EMPTY_SLOT ? BEYOND_RADIUS : u8(slot & 255);
    }
};

// B1.  Called with (first, size, acc) = "a set of `size` data faults, all before
// position `first`, has XOR acc".  The recursion visits every set of at most
// `radius` data faults exactly once (as an increasing list of positions) and the
// table keeps, in the slot of each XOR, the smallest size seen for it.  A value that
// no such set reaches keeps no slot, so min_size gives it BEYOND_RADIUS.
static void fill_data_table(DataTable& table, int first, int size, Key acc) {
    u64& slot = table.slots[table.slot_of(u64(acc))];
    if (slot == EMPTY_SLOT || int(slot & 255) > size) slot = u64(acc) << 8 | u64(size);
    if (size == table.radius) return;
    for (int i = first; i < int(table.key.size()); ++i) fill_data_table(table, i + 1, size + 1, acc ^ table.key[i]);
}

static DataTable build_data_table(const std::vector<Key>& data_keys, Key global_mask, int radius) {
    if (!(global_mask & 1) || (global_mask & (global_mask + 1)))
        die("block method: the global bits must be the lowest bits, starting with the parity bit");
    if (global_mask >> MAX_GLOBAL_BITS) die("block method: too many global bits for the data table");
    if (radius < 0 || radius >= BEYOND_RADIUS) die("block method: bad table radius");
    for (Key key : data_keys)
        if (key & ~global_mask) die("block method: a data fault touches a non-global bit");
    DataTable table;
    table.global_mask = global_mask;
    table.radius = radius;
    table.key = data_keys;
    table.slot_bits = 4;
    while ((u64(1) << table.slot_bits) < 2 * n_small_subsets(data_keys.size(), radius)) ++table.slot_bits;
    table.slots.assign(size_t(1) << table.slot_bits, EMPTY_SLOT);
    fill_data_table(table, 0, 0, 0);
    return table;
}

// The question "is there a set of at most `budget` data faults with XOR `target`?"
// and, after a successful find_data_set, one answer: the set is the symmetric
// difference of `enumerated` and min_size(table_part) faults with XOR table_part.
struct DataSetSearch {
    const DataTable& table;
    Key target = 0;
    int budget = 0;
    std::vector<int> enumerated;
    Key table_part = 0;
};

// B2.  Tries S1 = `enumerated` (XOR acc) and every extension of it by later data
// faults, up to budget - radius faults; succeeds iff the table completes one of
// them within the budget.
//   Success is sound: the table entry t <= radius is exact (B1), so some S2 with
//   |S2| = t has XOR target ^ xor(S1), and the symmetric difference of S1 and S2
//   has XOR target and at most |S1| + t <= budget faults.
//   Nothing is missed: let S have XOR target and |S| <= budget.  If |S| <= radius,
//   the empty S1 succeeds.  Otherwise take S2 = the last `radius` faults of S and
//   S1 = the rest, |S1| = |S| - radius <= budget - radius.  Every proper prefix of
//   S1 is smaller than budget - radius, so the recursion reaches S1, where the
//   table entry is at most radius and |S1| + entry <= |S| <= budget.
static bool extend_enumerated_part(DataSetSearch& search, int first, Key acc) {
    const int size = int(search.enumerated.size());
    const u8 rest = search.table.min_size(search.target ^ acc);
    if (rest != BEYOND_RADIUS && size + rest <= search.budget) {
        search.table_part = search.target ^ acc;
        return true;
    }
    if (size >= search.budget - search.table.radius) return false;
    for (int i = first; i < int(search.table.key.size()); ++i) {
        search.enumerated.push_back(i);
        if (extend_enumerated_part(search, i + 1, acc ^ search.table.key[i])) return true;
        search.enumerated.pop_back();
    }
    return false;
}

static bool find_data_set(DataSetSearch& search) {
    search.enumerated.clear();
    return search.budget >= 0 && extend_enumerated_part(search, 0, 0);
}

// Returns positions of min_size(value) data faults with XOR `value`, by stepping
// down the table.  Used only to report a bad set, which is then verified.
static std::vector<int> data_faults_from_table(const DataTable& table, Key value) {
    std::vector<int> faults;
    for (int left = table.min_size(value); left > 0; --left) {
        int next = -1;
        for (int q = 0; q < int(table.key.size()) && next < 0; ++q)
            if (table.min_size(value ^ table.key[q]) == left - 1) next = q;
        if (next < 0) die("block method: no step down in the data table");
        faults.push_back(next);
        value ^= table.key[next];
    }
    return faults;
}

// Returns nullptr if the fault list has the structure the method needs (H0-H2 for
// this layout, data faults equal to those of the table); otherwise names the
// violation.
static const char* block_structure_violation(const BlockLayout& layout, const DataTable& table,
                                             const std::vector<Key>& fault_keys) {
    const int n_blocks = int(layout.block_size.size());
    if (int(layout.private_mask.size()) != n_blocks) return "layout: one private mask per block is required";
    int n_faults = layout.n_data;
    for (int size : layout.block_size) {
        if (size < 0 || size > MAX_BLOCK_FAULTS) return "layout: a block has more than 20 faults";
        n_faults += size;
    }
    if (int(fault_keys.size()) != n_faults) return "the number of faults differs from the layout";
    if (layout.global_mask != table.global_mask) return "(H0) the data table was built for other global bits";
    Key claimed = layout.global_mask;
    for (Key private_mask : layout.private_mask) {
        if (claimed & private_mask) return "(H0) private bits overlap the global bits or another block's";
        claimed |= private_mask;
    }
    if (int(table.key.size()) != layout.n_data) return "(H1) the data table was built for other data faults";
    for (int q = 0; q < layout.n_data; ++q)
        if (fault_keys[q] != table.key[q]) return "(H1) a data fault differs from the data table";
    int position = layout.n_data;
    for (int b = 0; b < n_blocks; ++b)
        for (int i = 0; i < layout.block_size[b]; ++i)
            if (fault_keys[position++] & ~(layout.global_mask | layout.private_mask[b]))
                return "(H2) a block fault touches a bit outside G and its private bits";
    return nullptr;
}

// Everything of the block method that does not depend on the schedule.
struct BlockProver {
    BlockLayout layout;
    DataTable table;
    int max_weight = 0;
};

static BlockProver make_block_prover(const BlockLayout& layout, const std::vector<Key>& data_keys, int max_weight,
                                     int radius) {
    if (max_weight < 0 || max_weight > MAX_WEIGHT_BOUND) die("block method: the weight bound must be in [0, 10]");
    return {layout, build_data_table(data_keys, layout.global_mask, radius), max_weight};
}

// A flag-neutral subset of one block, the cheapest for its value.
struct Option {
    Key value;    // its XOR: nonzero, inside G
    int cost;     // its size
    u32 subset;   // bit i = the i-th fault of the block belongs to it
};

// B4.  Replaces `options` by the options of the block with keys key[0 .. n_faults).
//   The loop visits every nonempty subset exactly once: after `step` steps the
//   subset is the Gray code step ^ (step >> 1), a bijection, and consecutive Gray
//   codes differ in bit ctz(step); `acc` is the XOR of the current subset.
//   A subset is skipped only if its XOR has a private bit (it cannot occur in a bad
//   set, B3), is 0 (it contributes nothing), it has more than W faults, or as many
//   data faults have the same XOR (B1; BEYOND_RADIUS exceeds every size).  So for
//   every v with cost_b(v) <= W and min_size[v] > cost_b(v), a smallest subset
//   with XOR v is recorded, nothing smaller is, and the sort puts it first for v.
static void block_options(const Key* key, int n_faults, const BlockProver& prover, std::vector<Option>& options) {
    options.clear();
    const Key global_mask = prover.layout.global_mask;
    Key acc = 0;
    u32 subset = 0;
    for (u32 step = 1; step < (u32(1) << n_faults); ++step) {
        const int changed = __builtin_ctz(step);
        subset ^= u32(1) << changed;
        acc ^= key[changed];
        if ((acc & ~global_mask) || acc == 0) continue;
        const int size = __builtin_popcount(subset);
        if (size > prover.max_weight) continue;
        if (prover.table.min_size(acc) <= size) continue;
        options.push_back({acc, size, subset});
    }
    std::sort(options.begin(), options.end(), [](const Option& a, const Option& b) {
        return std::tie(a.value, a.cost, a.subset) < std::tie(b.value, b.cost, b.subset);
    });
    size_t kept = 0;
    for (size_t i = 0; i < options.size(); ++i)
        if (i == 0 || options[i].value != options[i - 1].value) options[kept++] = options[i];
    options.resize(kept);
}

// The search of B5 over choices of at most one option per block.  While completes()
// runs, `chosen` is the current choice.  When completes() returns true it has
// stopped at a successful choice: `chosen` is that choice and `data_part` holds
// the data faults that complete it to a bad set (see DataSetSearch).
struct OptionSearch {
    const BlockProver& prover;
    const std::vector<std::vector<Option>>& options;  // options[b] = options of block b
    std::vector<std::pair<int, int>> chosen;          // (block, position of its option), blocks ascending
    DataSetSearch data_part;

    // Returns true iff the current choice (XOR `value`, total `cost` <= max_weight),
    // or an extension of it by options of blocks >= first_block, is completed to a
    // bad set by data faults: by a set of at most max_weight - cost data faults
    // with XOR value ^ 1 (B2 answers that).
    //   Every choice of options of distinct blocks with total cost <= max_weight is
    //   an increasing list of blocks; each of its prefixes also has cost <=
    //   max_weight, so by induction the recursion reaches it, unless it has already
    //   returned true.  Options over budget are skipped one by one; no order of the
    //   options is assumed.
    bool completes(int first_block, Key value, int cost) {
        data_part.target = value ^ 1;
        data_part.budget = prover.max_weight - cost;
        if (find_data_set(data_part)) return true;
        for (int b = first_block; b < int(options.size()); ++b) {
            for (int i = 0; i < int(options[b].size()); ++i) {
                const Option& option = options[b][i];
                if (cost + option.cost > prover.max_weight) continue;
                chosen.push_back({b, i});
                if (completes(b + 1, value ^ option.value, cost + option.cost)) return true;
                chosen.pop_back();
            }
        }
        return false;
    }
};

struct BlockScratch {
    std::vector<std::vector<Option>> options;
    std::vector<int> block_start;  // position of each block's first fault in the fault list
};

// Returns the positions, in the fault list, of the set that a successful search
// stopped at: the data faults of search.data_part and the subsets of the chosen
// options.  Used only to report a bad set, which is then verified.
static std::vector<int> bad_set_found(const OptionSearch& search, const std::vector<int>& block_start) {
    const DataSetSearch& data = search.data_part;
    std::vector<int> faults =
        symmetric_difference(data.enumerated, data_faults_from_table(data.table, data.table_part));
    for (const auto& [b, i] : search.chosen)
        for (int fault = 0; fault < search.prover.layout.block_size[b]; ++fault)
            if (search.options[b][i].subset >> fault & 1) faults.push_back(block_start[b] + fault);
    std::sort(faults.begin(), faults.end());
    return faults;
}

// Returns true iff H0-H2 hold for these keys and no set of at most prover.max_weight
// of the listed faults has key XOR 1.  When it returns false, either
//   *violation names a hypothesis that failed: there is no verdict, and *bad_set is
//   empty (so a caller that overlooked the violation still stops at is_bad_set); or
//   *violation is nullptr and *bad_set receives candidate positions of a bad set
//   (the caller verifies them with is_bad_set; bad_set_found is not relied on).
static bool block_no_bad_set(const BlockProver& prover, const std::vector<Key>& fault_keys, BlockScratch& scratch,
                             std::vector<int>* bad_set, const char** violation) {
    bad_set->clear();
    *violation = block_structure_violation(prover.layout, prover.table, fault_keys);
    if (*violation) return false;
    const int n_blocks = int(prover.layout.block_size.size());
    scratch.options.resize(n_blocks);
    scratch.block_start.resize(n_blocks);
    int position = prover.layout.n_data;
    for (int b = 0; b < n_blocks; ++b) {
        scratch.block_start[b] = position;
        block_options(fault_keys.data() + position, prover.layout.block_size[b], prover, scratch.options[b]);
        position += prover.layout.block_size[b];
    }
    OptionSearch search{prover, scratch.options, {}, {prover.table, 0, 0, {}, 0}};
    if (!search.completes(0, 0, 0)) return true;
    *bad_set = bad_set_found(search, scratch.block_start);
    return false;
}

// Returns the layout of all_columns(): the data faults, then per check its flag
// faults and its ancilla faults; the private bits of a check are its flag bits.
static BlockLayout gadget_block_layout(const Model& model, const Schedule& any_schedule) {
    BlockLayout layout;
    layout.global_mask = model.global_mask();
    layout.n_data = model.n;
    for (int row = 0; row < model.n_checks; ++row) {
        Key flag_bits = 0;
        for (int k = 0; k < model.flags_of(row); ++k) flag_bits |= model.flag_bit(row, k);
        layout.private_mask.push_back(flag_bits);
        layout.block_size.push_back(model.flags_of(row) + int(any_schedule.gadget[row].size()));
    }
    return layout;
}

// =============================================================================
// 9  One schedule                                              [PROOF: valid]
// CLAIM       no_bad_set(prover, schedule, ...) returns true iff the schedule has no
//             bad set of at most prover.max_weight faults; otherwise *witness names
//             a bad set of at most that many faults.
// WHY         The faults are those of all_columns (section 5); the verdict is that
//             of the chosen method on their keys (CLAIM of section 7 or 8).  If
//             the block method reports a violated hypothesis, the program stops.
//             A set is reported only after is_bad_set accepted it (section 6), so
//             a BAD verdict never depends on either search.
// CHECKED BY  certify tests: test_check_list_verdicts, test_methods_agree,
//             test_false_valid_claim_is_refuted_and_duplicates_detected.
// =============================================================================
enum class Method { Block, Mitm };

static const char* method_name(Method method) { return method == Method::Block ? "block" : "mitm"; }

// What is needed to decide schedules; shared read-only by all threads.
struct Prover {
    const Model& model;
    Method method;
    int max_weight;
    BlockProver block;  // filled for Method::Block only
};

static Prover make_prover(const Context& ctx, Method method, int max_weight) {
    if (max_weight < 1 || max_weight > MAX_WEIGHT_BOUND) die("the weight bound must be in [1, 10]");
    Prover prover{ctx.model, method, max_weight, {}};
    if (method == Method::Block) {
        // The sizes of the gadgets do not depend on the schedule; take them from any one.
        Schedule any_schedule;
        lehmer_unrank(0, any_schedule.pi);
        build_schedule(ctx.model, ctx.placements[0], any_schedule);
        std::vector<Key> data_keys;
        for (int q = 0; q < ctx.model.n; ++q) data_keys.push_back(ctx.model.data_key(key_bit(q)));
        prover.block = make_block_prover(gadget_block_layout(ctx.model, any_schedule), data_keys, max_weight,
                                         DATA_TABLE_RADIUS);
    }
    return prover;
}

// Per-thread working memory, and one statistic: the largest number of distinct
// nonzero keys among the schedules decided so far.
struct ProofScratch {
    std::vector<Fault> columns;
    std::vector<Key> keys;
    MitmScratch mitm;
    BlockScratch block;
    size_t max_distinct_columns = 0;
};

static bool no_bad_set(const Prover& prover, const Schedule& schedule, ProofScratch& scratch, std::string* witness) {
    all_columns(prover.model, schedule, scratch.columns);
    scratch.keys.clear();
    for (const Fault& fault : scratch.columns) scratch.keys.push_back(fault.key);
    scratch.max_distinct_columns =
        std::max(scratch.max_distinct_columns, distinct_nonzero_keys(scratch.keys).key.size());

    std::vector<int> bad_set;
    const char* violation = nullptr;
    const bool none = prover.method == Method::Block
                          ? block_no_bad_set(prover.block, scratch.keys, scratch.block, &bad_set, &violation)
                          : mitm_no_bad_set(scratch.keys, prover.max_weight, scratch.mitm, &bad_set);
    if (violation) die(std::string("block method: ") + violation);
    if (none) return true;
    if (!is_bad_set(scratch.keys, bad_set, prover.max_weight)) die("internal: a search reported a set that is not bad");
    witness->clear();
    for (int fault : bad_set) *witness += (witness->empty() ? "" : " ") + scratch.columns[fault].name;
    return false;
}

// =============================================================================
// 10  Stream mode                                    [PROOF: coverage] and [IO]
// CLAIM       run_stream returns 0 only if every line of the stream was a schedule
//             with an accepted claim, every schedule of the space occurred exactly
//             once, and (unless deferred) every V claim was proved.
// WHY         Each line is handled by verify_slice: W claims by verify_witness, V
//             claims are collected and proved by no_bad_set.  Coverage: a line
//             that parses increments the counter of its schedule (placement index,
//             Lehmer rank; section 4).  The counters are 8 bits wide and wrap, but
//             the final test also requires "lines == space": if every counter reads
//             1, every schedule occurred at least once, and `space` lines leave
//             room for exactly one occurrence each.
//             IO parts (reading, threads, JSON): a worker writes only its own
//             tally and the atomic counters; an error here can stop or fail the
//             run but adds neither a verified line nor a counter increment.
// CHECKED BY  certify tests: test_false_valid_claim_is_refuted_and_duplicates_
//             detected, test_corrupted_witnesses_are_rejected,
//             test_full_d5_certificate.
// =============================================================================
static constexpr int HISTOGRAM_BINS = 16;           // witness sizes 0..14, and "15 or more"
static constexpr size_t MAX_REPORTED_ERRORS = 20;   // rejected lines quoted in the summary
static constexpr size_t STREAM_CHUNK_BYTES = size_t(64) << 20;
static constexpr size_t MAX_LINE_BYTES = size_t(1) << 20;

using ScheduleId = std::pair<int, int>;  // (placement index, Lehmer rank of pi)

// What one worker saw in its slices of the stream.
struct StreamTally {
    long lines = 0, witnesses = 0, valid_claims = 0, rejected = 0;
    long witness_size_count[HISTOGRAM_BINS] = {};
    std::vector<ScheduleId> valid;     // the V claims
    std::vector<std::string> errors;   // the first rejected lines, with the reason

    void report(const std::string& error) {
        if (errors.size() < MAX_REPORTED_ERRORS) errors.push_back(error);
    }
    void add(const StreamTally& other) {
        lines += other.lines; witnesses += other.witnesses; valid_claims += other.valid_claims;
        rejected += other.rejected;
        for (int i = 0; i < HISTOGRAM_BINS; ++i) witness_size_count[i] += other.witness_size_count[i];
        valid.insert(valid.end(), other.valid.begin(), other.valid.end());
        for (const auto& error : other.errors) report(error);
    }
};

// Handles the complete lines in [p, end): counts each schedule, verifies each W
// claim, collects each V claim, and rejects everything else.
static void verify_slice(const Context& ctx, const char* p, const char* end, std::vector<std::atomic<u8>>& times_seen,
                         StreamTally& tally) {
    Schedule schedule;
    while (p < end) {
        const char* eol = static_cast<const char*>(memchr(p, '\n', size_t(end - p)));
        if (!eol) eol = end;
        const char* claim = p;  // moved behind "<placement> <pi>" by parse_head
        std::string err;
        ++tally.lines;
        bool ok = parse_head(ctx, claim, eol, schedule, err);
        if (ok) {
            const int rank = lehmer_rank(schedule.pi);
            times_seen[size_t(schedule.placement_index) * N_PERMUTATIONS + size_t(rank)].fetch_add(
                1, std::memory_order_relaxed);
            if (eol - claim == 2 && claim[0] == ' ' && claim[1] == 'V') {
                ++tally.valid_claims;
                tally.valid.push_back({schedule.placement_index, rank});
            } else if (eol - claim >= 2 && claim[0] == ' ' && claim[1] == 'W') {
                const int size = verify_witness(ctx.model, schedule, claim + 2, eol, err);
                if (size < 0) ok = false;
                else { ++tally.witnesses; ++tally.witness_size_count[std::min(size, HISTOGRAM_BINS - 1)]; }
            } else {
                ok = false;
                err = "expected ' V' or ' W ...'";
            }
        }
        if (!ok) {
            ++tally.rejected;
            tally.report(std::string(p, eol) + "  <-- " + err);
        }
        p = eol + 1;
    }
}

// Reads stdin to the end in large chunks, cuts each chunk at line ends into one
// slice per thread, and verifies the slices in parallel while one more thread
// hashes the chunk.  Returns the merged tally.
static StreamTally verify_stream(const Context& ctx, int threads, std::vector<std::atomic<u8>>& times_seen,
                                 Sha256& stream_hash, u64& stream_bytes) {
    std::vector<StreamTally> tallies(threads);
    std::vector<char> buf(STREAM_CHUNK_BYTES + MAX_LINE_BYTES);
    size_t carry = 0;  // bytes of an unfinished line kept from the previous chunk
    bool eof = false;
    while (!eof) {
        const size_t got = fread(buf.data() + carry, 1, STREAM_CHUNK_BYTES, stdin);
        if (got == 0) eof = true;
        const size_t len = carry + got;
        size_t cut = len;  // end of the last complete line
        if (!eof) {
            while (cut > 0 && buf[cut - 1] != '\n') --cut;
            if (cut == 0 || len - cut > MAX_LINE_BYTES) die("line longer than 1 MiB");
        }
        stream_bytes += cut;
        const char* base = buf.data();
        std::vector<const char*> bounds(threads + 1);
        bounds[0] = base;
        for (int t = 1; t < threads; ++t) {
            const char* b = base + cut * size_t(t) / size_t(threads);
            if (b < bounds[t - 1]) b = bounds[t - 1];
            while (b < base + cut && b > base && b[-1] != '\n') ++b;
            bounds[t] = b;
        }
        bounds[threads] = base + cut;
        run_in_threads(threads + 1, [&](int t) {
            if (t == threads) stream_hash.update(base, cut);
            else verify_slice(ctx, bounds[t], bounds[t + 1], times_seen, tallies[t]);
        });
        carry = len - cut;
        memmove(buf.data(), buf.data() + cut, carry);
    }
    StreamTally total;
    for (const auto& tally : tallies) total.add(tally);
    return total;
}

struct Coverage { long missing = 0, duplicated = 0; };

static Coverage count_coverage(const std::vector<std::atomic<u8>>& times_seen) {
    Coverage coverage;
    for (const auto& counter : times_seen) {
        const u8 times = counter.load(std::memory_order_relaxed);
        coverage.missing += times == 0;
        coverage.duplicated += times > 1;
    }
    return coverage;
}

struct ProofTally {
    long refuted = 0;
    size_t max_distinct_columns = 0;
    std::vector<std::string> errors;  // the first refuted V claims, with a bad set
};

// Decides every V claim with no_bad_set for the bound d - 1.
static ProofTally prove_valid_claims(const Context& ctx, const Prover& prover, const std::vector<ScheduleId>& valid,
                                     int threads) {
    ProofTally total;
    std::atomic<size_t> next{0};
    std::mutex total_lock;
    run_in_threads(threads, [&](int) {
        ProofScratch scratch;
        ProofTally mine;
        Schedule schedule;
        for (size_t i; (i = next++) < valid.size();) {
            schedule.placement_index = valid[i].first;
            lehmer_unrank(valid[i].second, schedule.pi);
            if (lehmer_rank(schedule.pi) != valid[i].second) die("internal: Lehmer unrank mismatch");
            const std::string& placement = ctx.placements[schedule.placement_index];
            build_schedule(ctx.model, placement, schedule);
            std::string witness;
            if (no_bad_set(prover, schedule, scratch, &witness)) continue;
            ++mine.refuted;
            if (mine.errors.size() < MAX_REPORTED_ERRORS)
                mine.errors.push_back(placement + " " + pi_text(schedule.pi) + " V  <-- refuted by bad set: " +
                                      witness);
        }
        std::lock_guard<std::mutex> lock(total_lock);
        total.refuted += mine.refuted;
        total.max_distinct_columns = std::max(total.max_distinct_columns, scratch.max_distinct_columns);
        total.errors.insert(total.errors.end(), mine.errors.begin(), mine.errors.end());
    });
    return total;
}

// Writes the V claims as sorted lines "<placement> <pi>\n" to `path` (unless it is
// empty) and returns the SHA-256 of that text.
static std::string write_sorted_valid_list(const Context& ctx, const std::vector<ScheduleId>& valid,
                                           const std::string& path) {
    std::vector<std::string> lines;
    lines.reserve(valid.size());
    for (const auto& [placement_index, rank] : valid) {
        int pi[N_DATA_EVENTS];
        lehmer_unrank(rank, pi);
        lines.push_back(ctx.placements[placement_index] + " " + pi_text(pi) + "\n");
    }
    std::sort(lines.begin(), lines.end());
    Sha256 hash;
    std::ofstream file;
    if (!path.empty()) {
        file.open(path);
        if (!file) die("cannot write " + path);
    }
    for (const auto& line : lines) {
        hash.update(line.data(), line.size());
        if (file.is_open()) file << line;
    }
    return hash.hex();
}

static std::string json_escape(const std::string& s) {
    std::string out;
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { out += '\\'; out += char(c); }
        else if (c < 0x20) { char b[8]; snprintf(b, sizeof b, "\\u%04x", unsigned(c)); out += b; }
        else out += char(c);
    }
    return out;
}

// One JSON object, written field by field in the order of the calls.
struct JsonObject {
    std::string body;

    void json(const char* name, const std::string& value_as_json) {
        body += (body.empty() ? "\"" : ", \"") + std::string(name) + "\": " + value_as_json;
    }
    void text(const char* name, const std::string& value) { json(name, "\"" + json_escape(value) + "\""); }
    void number(const char* name, long long value) { json(name, std::to_string(value)); }
    void flag(const char* name, bool value) { json(name, value ? "true" : "false"); }
    void seconds(const char* name, double value) {
        char b[32];
        snprintf(b, sizeof b, "%.3f", value);
        json(name, b);
    }
    std::string closed() const { return "{" + body + "}"; }
};

// Everything run_stream reports.
struct StreamResult {
    int distance = 0, threads = 0;
    Method method = Method::Block;
    bool deferred = false;       // --defer-exhaustive: no V claim was proved here
    size_t placements = 0, space = 0;
    StreamTally tally;
    Coverage coverage;
    ProofTally proofs;
    u64 stream_bytes = 0;
    std::string stream_sha256, valid_list_sha256;
    double time_stream_s = 0, time_proofs_s = 0, time_total_s = 0;

    long proved() const { return deferred ? 0 : long(tally.valid.size()) - proofs.refuted; }
    // The condition in the CLAIM of this section.  (A deferred run has refuted == 0.)
    bool ok() const {
        return tally.rejected == 0 && proofs.refuted == 0 && coverage.missing == 0 && coverage.duplicated == 0 &&
               tally.lines == long(space);
    }
};

// Prints the JSON summary of stream mode.  The three keys with "exhaustive" in their
// names keep the names they had in certcheck 1, where the plain search was the only
// method.  They describe the proofs of the V claims by `method`, whichever it is.
static void print_stream_summary(const StreamResult& r) {
    JsonObject histogram, summary;
    for (int size = 0; size < HISTOGRAM_BINS; ++size)
        if (r.tally.witness_size_count[size])
            histogram.number(std::to_string(size).c_str(), r.tally.witness_size_count[size]);
    std::string errors;
    for (const auto& error : r.tally.errors) errors += (errors.empty() ? "\"" : ", \"") + json_escape(error) + "\"";

    summary.text("tool", VERSION);
    summary.number("distance", r.distance);
    summary.text("method", method_name(r.method));
    summary.flag("ok", r.ok());
    summary.number("placements", r.placements);
    summary.number("space", r.space);
    summary.number("lines", r.tally.lines);
    summary.number("witnesses_verified", r.tally.witnesses);
    summary.number("valid_claims", r.tally.valid_claims);
    summary.flag("exhaustive_deferred", r.deferred);
    summary.number("valid_exhaustively_verified", r.proved());
    summary.number("valid_refuted", r.proofs.refuted);
    summary.number("malformed_or_bad_lines", r.tally.rejected);
    summary.number("missing", r.coverage.missing);
    summary.number("duplicated", r.coverage.duplicated);
    summary.json("witness_size_histogram", histogram.closed());
    summary.number("max_distinct_nonzero_columns", r.proofs.max_distinct_columns);
    summary.number("stream_bytes", r.stream_bytes);
    summary.text("stream_sha256", r.stream_sha256);
    summary.text("valid_list_sha256", r.valid_list_sha256);
    summary.number("threads", r.threads);
    summary.seconds("time_stream_s", r.time_stream_s);
    summary.seconds("time_exhaustive_s", r.time_proofs_s);
    summary.seconds("time_total_s", r.time_total_s);
    summary.json("errors", "[" + errors + "]");
    printf("%s\n", summary.closed().c_str());
}

static int run_stream(int d, Method method, int threads, const std::string& valid_out, bool defer) {
    const double t_start = now_s();
    const Context ctx = make_context(d);
    StreamResult r;
    r.distance = d; r.threads = threads; r.method = method; r.deferred = defer;
    r.placements = ctx.placements.size();
    r.space = r.placements * N_PERMUTATIONS;
    std::vector<std::atomic<u8>> times_seen(r.space);
    for (auto& counter : times_seen) counter.store(0, std::memory_order_relaxed);

    // (a) every line: W claims are verified, V claims collected
    Sha256 stream_hash;
    r.tally = verify_stream(ctx, threads, times_seen, stream_hash, r.stream_bytes);
    std::sort(r.tally.valid.begin(), r.tally.valid.end());
    r.stream_sha256 = stream_hash.hex();
    r.time_stream_s = now_s() - t_start;

    // (c) coverage: every schedule exactly once
    r.coverage = count_coverage(times_seen);

    // (b) every V claim is proved here, unless deferred to check-list mode
    const double t_proofs_start = now_s();
    if (!defer) r.proofs = prove_valid_claims(ctx, make_prover(ctx, method, d - 1), r.tally.valid, threads);
    r.time_proofs_s = now_s() - t_proofs_start;
    for (const auto& error : r.proofs.errors) r.tally.report(error);

    r.valid_list_sha256 = write_sorted_valid_list(ctx, r.tally.valid, valid_out);
    r.time_total_s = now_s() - t_start;
    print_stream_summary(r);
    return r.ok() ? 0 : 1;
}

// =============================================================================
// 11  Check-list mode                                                      [IO]
// CLAIM       Every output line "<placement> <pi> VALID" or "... BAD <faults>" is
//             the verdict of no_bad_set for the schedule on the input line with the
//             same number (within the shard).  With --shard i/N the input lines are
//             those of index [i * L / N, (i + 1) * L / N) among the L non-empty
//             lines of the file; for i = 0 .. N - 1 these are disjoint, contiguous
//             and cover all L lines.
// WHY         Each worker reads line i and writes result i only; lines that are not
//             schedules get "ERROR" and make the exit code 2.  The slice bounds are
//             floor(i * L / N), which increase with i and run from 0 (i = 0) to L
//             (i = N).  The verdict of a schedule depends on nothing but the
//             schedule, the method and W (sections 7-9), so the output lines do not
//             depend on threads, timing or the shard a line falls in.
// CHECKED BY  certify tests: test_check_list_verdicts, test_methods_agree,
//             test_shards_partition_the_list.
// =============================================================================
struct Shard {
    u64 index = 0, count = 1;  // shard `index` of `count`; the default is the whole list
};

static int run_check_list(int d, Method method, int threads, const std::string& path, int max_weight,
                          const Shard& shard) {
    const Context ctx = make_context(d);
    const Prover prover = make_prover(ctx, method, max_weight);
    std::ifstream in(path);
    if (!in) die("cannot open " + path);
    std::vector<std::string> all_lines;
    for (std::string line; std::getline(in, line);)
        if (!line.empty()) all_lines.push_back(line);
    const u64 first_line = shard.index * all_lines.size() / shard.count;
    const u64 end_line = (shard.index + 1) * all_lines.size() / shard.count;
    Sha256 list_hash, slice_hash;
    for (u64 i = 0; i < all_lines.size(); ++i) {
        list_hash.update(all_lines[i].data(), all_lines[i].size());
        list_hash.update("\n", 1);
        if (i < first_line || i >= end_line) continue;
        slice_hash.update(all_lines[i].data(), all_lines[i].size());
        slice_hash.update("\n", 1);
    }
    const std::vector<std::string> lines(all_lines.begin() + first_line, all_lines.begin() + end_line);

    std::vector<std::string> results(lines.size());
    std::vector<size_t> max_distinct_columns(threads, 0);
    std::atomic<size_t> next{0};
    std::atomic<int> not_schedules{0};
    const double t_start = now_s();
    run_in_threads(threads, [&](int t) {
        ProofScratch scratch;
        Schedule schedule;
        for (size_t i; (i = next++) < lines.size();) {
            const char* p = lines[i].data();
            std::string err;
            if (!parse_head(ctx, p, p + lines[i].size(), schedule, err)) {
                results[i] = lines[i] + " ERROR " + err;
                ++not_schedules;
                continue;
            }
            std::string witness;
            const bool valid = no_bad_set(prover, schedule, scratch, &witness);
            results[i] = lines[i].substr(0, HEAD_LENGTH) + (valid ? " VALID" : " BAD " + witness);
        }
        max_distinct_columns[t] = scratch.max_distinct_columns;
    });
    for (const auto& result : results) printf("%s\n", result.c_str());
    JsonObject summary;
    summary.text("tool", VERSION);
    summary.number("distance", d);
    summary.text("method", method_name(method));
    summary.number("max_weight", max_weight);
    summary.number("n", lines.size());
    summary.number("shard", shard.index);
    summary.number("nshards", shard.count);
    summary.number("list_lines", all_lines.size());
    summary.number("first_line", first_line);
    summary.number("end_line", end_line);
    summary.text("list_sha256", list_hash.hex());
    summary.text("slice_sha256", slice_hash.hex());
    summary.number("max_distinct_nonzero_columns",
                   *std::max_element(max_distinct_columns.begin(), max_distinct_columns.end()));
    summary.seconds("time_s", now_s() - t_start);
    summary.number("threads", threads);
    fprintf(stderr, "%s\n", summary.closed().c_str());
    return not_schedules ? 2 : 0;
}

// =============================================================================
// 12  Self-test
// CLAIM       run_self_test returns 0 only if every expectation below held.
// WHY         The two searches are compared with each other and with a brute-force
//             enumeration on fault lists built to reach every part of them: a bad
//             set spread over six gadgets, a block subset of seven faults, data
//             sets larger than the table radius, an option that two data faults
//             almost replace, a value reached by a cheap and a dear block subset,
//             a block of 14 faults, bad sets of 9 and 10 faults, and random lists;
//             the plain search with one pass and with four.  Real schedules of D5,
//             D7 and D11 add searches with many buckets and 128-bit keys.  Tested
//             directly: is_bad_set; of the plain search the pass enumeration (every
//             set once, in its own pass, with the right positions), the merge
//             table, and that a single meeting is found in whichever bucket and in
//             whichever pass it lies; of the block method that each clause of
//             H0-H2, violated alone, is reported under its own name.
// =============================================================================
struct SelfTest {
    int failures = 0;
    void expect(bool condition, const std::string& what) {
        if (condition) return;
        fprintf(stderr, "self-test FAILED: %s\n", what.c_str());
        ++failures;
    }
};

// Returns the next value of a fixed pseudo-random sequence (splitmix64).
static u64 next_random(u64& state) {
    u64 z = (state += 0x9E3779B97F4A7C15ull);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}

// Returns the key with only bit i set.
static Key bit(int i) { return key_bit(i); }

// is_bad_set must reject everything that is not a bad set within the bound.
static void test_bad_set_check(SelfTest& test) {
    const std::vector<Key> keys = {bit(0) | bit(1), bit(1), bit(2), bit(2)};
    test.expect(is_bad_set(keys, {0, 1}, 2), "is_bad_set: accepts a bad set");
    test.expect(!is_bad_set(keys, {0}, 2), "is_bad_set: rejects a wrong XOR");
    test.expect(!is_bad_set(keys, {}, 2), "is_bad_set: rejects the empty set");
    test.expect(!is_bad_set(keys, {0, 1}, 1), "is_bad_set: rejects more faults than the bound");
    test.expect(!is_bad_set(keys, {0, 1, 2, 2}, 4), "is_bad_set: rejects a repeated fault");
    test.expect(!is_bad_set(keys, {0, 1, 4}, 4), "is_bad_set: rejects a position outside the list");
}

// With one distinct bit per key (bits 0 .. 12, the parity bit too), the XOR of a set
// is the set itself, so the visits can be counted and compared with C(13, 0) + ... +
// C(13, max_size), and the reported positions compared with the set.  For 1, 2, 8
// and 16 passes and every max_size, each set must be visited exactly once, in the
// pass of its XOR.
static void test_pass_enumeration(SelfTest& test) {
    std::vector<Key> keys;
    for (int i = 0; i < 13; ++i) keys.push_back(bit(i));
    const u64 n_subsets[MAX_HALF + 1] = {1, 14, 92, 378, 1093, 2380};
    for (int pass_bits : {0, 1, 3, 4}) {
        for (int max_size = 0; max_size <= MAX_HALF; ++max_size) {
            Passes passes;
            make_passes(keys, max_size, pass_bits, passes);
            std::set<Key> seen;
            u64 visits = 0;
            bool right = true;
            for (u32 p = 0; p < passes.n_passes(); ++p) {
                for_each_subset_in_pass(passes, p, [&](Key x, int size, const SubsetPositions& at) {
                    ++visits;
                    seen.insert(x);
                    Key from_positions = 0;
                    for (int k = 0; k < at.prefix_size; ++k) from_positions |= keys[at.prefix[k]];
                    if (size >= 1) from_positions |= keys[at.i];
                    if (size >= 2) from_positions |= keys[at.j];
                    right &= key_popcount(x) == size && size <= max_size && pass_of(x, passes.mask) == p &&
                             from_positions == x && at.prefix_size == std::max(0, size - 2);
                });
            }
            test.expect(right && visits == n_subsets[max_size] && seen.size() == visits &&
                            n_small_subsets(keys.size(), max_size) == visits,
                        "plain search: with " + std::to_string(1 << pass_bits) + " passes every set of at most " +
                            std::to_string(max_size) + " keys is visited once, in its pass");
        }
    }
}

// A half-full table of 16 slots must keep the markers of every value apart, also of
// values that differ in one bit and of values whose probe sequences run into each
// other.  With 8 of the 16 possible values per round, both happen all the time.
static void test_merge_table(SelfTest& test) {
    const int table_bits = 4;
    u64 rng = 16;
    bool as_a_map = true;
    for (int round = 0; round < 1000; ++round) {
        std::vector<Key> table(size_t(1) << table_bits, 0);
        std::map<u64, u64> markers_of;  // value -> OR of the markers inserted for it
        while (markers_of.size() < table.size() / 2) {
            const u64 value = next_random(rng) % 16;
            const u64 marker = u64(1) << (next_random(rng) % MARKER_BITS);
            const Key wide = Key(value) << 100 | value;  // the high word must count too
            slot_of_value(table, table_bits, wide) |= wide << MARKER_BITS | marker;
            markers_of[value] |= marker;
        }
        for (const auto& [value, markers] : markers_of) {
            const Key wide = Key(value) << 100 | value;
            as_a_map &= slot_of_value(table, table_bits, wide) == (wide << MARKER_BITS | markers);
        }
    }
    test.expect(as_a_map, "plain search: the merge table keeps the markers of each value");
}

// find_parity_pair must examine every bucket, from its first to its last entry.
// 40,000 random keys with distinct values and bound 2 (the subsets are the empty
// set and the single keys) fill 16 buckets and have no meeting.  Then one key at a
// time gets a partner that differs from it in the parity bit only: now exactly one
// value meets, in the bucket of that key.  For every bucket this is done with the
// key the enumeration puts first into the bucket and with the one it puts last.
static void test_single_meeting_in_every_bucket(SelfTest& test) {
    const int n_keys = 40000;
    const int bucket_bits = bucket_bits_for(n_small_subsets(n_keys + 1, 1));
    const int n_buckets = 1 << bucket_bits;
    u64 rng = 40000;
    std::vector<Key> keys;
    for (int i = 0; i < n_keys; ++i) keys.push_back((next_random(rng) >> 4) | 2);  // nonzero value, below 2^61
    std::sort(keys.begin(), keys.end());
    bool distinct_values = true;
    for (int i = 1; i < n_keys; ++i) distinct_values &= (keys[i] >> 1) != (keys[i - 1] >> 1);
    std::vector<int> first_key(n_buckets, -1), last_key(n_buckets, -1);
    for (int i = 0; i < n_keys; ++i) {
        const int bucket = int(bucket_of_value(keys[i] >> 1, bucket_bits));
        if (first_key[bucket] < 0) first_key[bucket] = i;
        last_key[bucket] = i;
    }
    bool keys_in_every_bucket = n_buckets == 16;
    for (int bucket = 0; bucket < n_buckets; ++bucket) keys_in_every_bucket &= first_key[bucket] >= 0;
    test.expect(distinct_values && keys_in_every_bucket,
                "plain search: the test keys are distinct and fill 16 buckets");
    if (!distinct_values || !keys_in_every_bucket) return;

    MitmScratch scratch;
    Key xor_a = 0, xor_b = 0;
    keys.push_back(0);  // the partner; with key 0 it meets nothing but is counted, so the buckets stay the same
    test.expect(!find_parity_pair(keys, 1, 1, 0, scratch, &xor_a, &xor_b),
                "plain search: no meeting among keys with distinct values");
    for (int bucket = 0; bucket < n_buckets; ++bucket) {
        for (int i : {first_key[bucket], last_key[bucket]}) {
            keys.back() = keys[i] ^ 1;
            const bool found = find_parity_pair(keys, 1, 1, 0, scratch, &xor_a, &xor_b);
            test.expect(found && (xor_a ^ xor_b) == 1 && (xor_a >> 1) == (keys[i] >> 1),
                        "plain search: the single meeting in bucket " + std::to_string(bucket) + " is found");
        }
    }
}

// find_parity_pair must examine every pass.  The same construction with 8 passes and
// keys above 2^64: for every pass, the first and the last key of that pass (in the
// order of the keys) gets a partner that differs from it in the parity bit only, and
// that single meeting must be found.
static void test_single_meeting_in_every_pass(SelfTest& test) {
    const int n_keys = 20000, pass_bits = 3, n_passes = 1 << pass_bits;
    u64 rng = 20000;
    std::vector<Key> keys;
    for (int i = 0; i < n_keys; ++i) keys.push_back(Key(next_random(rng) >> 8) << 64 | (next_random(rng) | 2));
    std::sort(keys.begin(), keys.end());
    bool distinct_values = true;
    for (int i = 1; i < n_keys; ++i) distinct_values &= (keys[i] >> 1) != (keys[i - 1] >> 1);
    std::vector<Key> masks;
    for (int j = 0; j < pass_bits; ++j) masks.push_back(pass_mask(j));
    std::vector<int> first_key(n_passes, -1), last_key(n_passes, -1);
    for (int i = 0; i < n_keys; ++i) {
        const int pass = int(pass_of(keys[i], masks));
        if (first_key[pass] < 0) first_key[pass] = i;
        last_key[pass] = i;
    }
    bool keys_in_every_pass = true;
    for (int pass = 0; pass < n_passes; ++pass) keys_in_every_pass &= first_key[pass] >= 0;
    test.expect(distinct_values && keys_in_every_pass, "plain search: the test keys are distinct and fill 8 passes");
    if (!distinct_values || !keys_in_every_pass) return;

    MitmScratch scratch;
    Key xor_a = 0, xor_b = 0;
    keys.push_back(0);
    test.expect(!find_parity_pair(keys, 1, 1, pass_bits, scratch, &xor_a, &xor_b),
                "plain search: no meeting among keys with distinct values, 8 passes");
    for (int pass = 0; pass < n_passes; ++pass) {
        for (int i : {first_key[pass], last_key[pass]}) {
            keys.back() = keys[i] ^ 1;
            const bool found = find_parity_pair(keys, 1, 1, pass_bits, scratch, &xor_a, &xor_b);
            test.expect(found && (xor_a ^ xor_b) == 1 && (xor_a >> 1) == (keys[i] >> 1),
                        "plain search: the single meeting in pass " + std::to_string(pass) + " is found");
        }
    }
}

// Returns true iff some set of exactly `size` positions >= first has key XOR acc ^ 1.
static bool some_set_of_size_is_bad(const std::vector<Key>& keys, int first, int size, Key acc) {
    if (size == 0) return acc == 1;
    for (int i = first; i + size <= int(keys.size()); ++i)
        if (some_set_of_size_is_bad(keys, i + 1, size - 1, acc ^ keys[i])) return true;
    return false;
}

// Returns the size of a smallest bad set of the fault list if it is at most
// `limit`, and limit + 1 otherwise.  Plain enumeration of all sets.
static int brute_force_min_bad_weight(const std::vector<Key>& keys, int limit) {
    for (int size = 1; size <= limit; ++size)
        if (some_set_of_size_is_bad(keys, 0, size, 0)) return size;
    return limit + 1;
}

// A fault list given by its parts, for tests of the two searches without a circuit.
struct SyntheticFaults {
    Key global_mask = 0;
    std::vector<Key> data;                  // keys of the data faults
    std::vector<Key> private_mask;          // per block
    std::vector<std::vector<Key>> block;    // keys of each block's faults

    void add_block(Key mask, std::vector<Key> keys) {
        private_mask.push_back(mask);
        block.push_back(std::move(keys));
    }
    BlockLayout layout() const {
        BlockLayout layout;
        layout.global_mask = global_mask;
        layout.n_data = int(data.size());
        layout.private_mask = private_mask;
        for (const auto& keys : block) layout.block_size.push_back(int(keys.size()));
        return layout;
    }
    std::vector<Key> fault_keys() const {
        std::vector<Key> keys = data;
        for (const auto& block_keys : block) keys.insert(keys.end(), block_keys.begin(), block_keys.end());
        return keys;
    }
};

static constexpr int SELF_TEST_RADII[] = {0, 2, DATA_TABLE_RADIUS};

// Expects that, for every bound 1..10, the plain search (with one pass and with four)
// and the block method (with a data table of each radius above) give the verdict of
// brute force, and that every set they report is a bad set within the bound.
// Returns the brute-force minimum bad weight (11 if there is no bad set of at most
// 10 faults).
static int expect_methods_agree(SelfTest& test, const SyntheticFaults& faults, const std::string& what) {
    const std::vector<Key> keys = faults.fault_keys();
    const int min_weight = brute_force_min_bad_weight(keys, MAX_WEIGHT_BOUND);
    MitmScratch mitm_scratch;
    BlockScratch block_scratch;
    for (int max_weight = 1; max_weight <= MAX_WEIGHT_BOUND; ++max_weight) {
        const bool none = min_weight > max_weight;
        const std::string at = what + ", bound " + std::to_string(max_weight);
        std::vector<int> bad_set;
        for (int pass_bits : {0, 2}) {
            const std::string with = at + ", " + std::to_string(1 << pass_bits) + " passes";
            test.expect(mitm_no_bad_set(keys, max_weight, mitm_scratch, &bad_set, pass_bits) == none,
                        with + ": plain search verdict");
            test.expect(none || is_bad_set(keys, bad_set, max_weight), with + ": plain search bad set");
        }
        for (int radius : SELF_TEST_RADII) {
            const BlockProver prover = make_block_prover(faults.layout(), faults.data, max_weight, radius);
            const std::string with = at + ", radius " + std::to_string(radius);
            const char* violation = nullptr;
            test.expect(block_no_bad_set(prover, keys, block_scratch, &bad_set, &violation) == none && !violation,
                        with + ": block method verdict");
            test.expect(none || is_bad_set(keys, bad_set, max_weight), with + ": block method bad set");
        }
    }
    return min_weight;
}

// Hand-made fault lists.  Each is built around one bad set that needs a particular
// part of the searches; the minimum bad weight stated for it is what brute force
// must return (expect_methods_agree), so it is tested, not assumed.
static void test_handmade_fault_lists(SelfTest& test) {
    {   // Six gadgets, one fault each: the keys chain bit 0 to bit 5, and only all six together give 1.
        SyntheticFaults faults;
        faults.global_mask = bit(7) - 1;
        faults.data = {bit(6)};
        for (int j = 0; j < 6; ++j)
            faults.add_block(bit(8 + j), {j < 5 ? bit(j) | bit(j + 1) : bit(5), bit(8 + j)});
        test.expect(expect_methods_agree(test, faults, "synthetic: six gadgets") == 6,
                    "synthetic: six gadgets have minimum bad weight 6");
    }
    {   // Four gadgets, two faults each: every fault of the chain also flips its gadget's flag,
        // which the gadget's flag fault repairs.
        SyntheticFaults faults;
        faults.global_mask = bit(5) - 1;
        faults.data = {bit(4)};
        for (int j = 0; j < 4; ++j)
            faults.add_block(bit(8 + j), {(j < 3 ? bit(j) | bit(j + 1) : bit(3)) | bit(8 + j), bit(8 + j)});
        test.expect(expect_methods_agree(test, faults, "synthetic: four gadgets, two faults each") == 8,
                    "synthetic: four gadgets with two faults each have minimum bad weight 8");
    }
    {   // Eight data faults in a chain: more than the table radius, with nothing chosen from a block.
        SyntheticFaults faults;
        faults.global_mask = bit(9) - 1;
        for (int j = 0; j < 8; ++j) faults.data.push_back(j < 7 ? bit(j) | bit(j + 1) : bit(7));
        faults.add_block(bit(10), {bit(8) | bit(10), bit(10)});
        test.expect(expect_methods_agree(test, faults, "synthetic: eight data faults") == 8,
                    "synthetic: eight data faults have minimum bad weight 8");
    }
    {   // Ten data faults in a chain: a bad set of 10, more than twice the table radius.
        SyntheticFaults faults;
        faults.global_mask = bit(11) - 1;
        for (int j = 0; j < 10; ++j) faults.data.push_back(j < 9 ? bit(j) | bit(j + 1) : bit(9));
        faults.add_block(bit(12), {bit(10) | bit(12), bit(12)});
        test.expect(expect_methods_agree(test, faults, "synthetic: ten data faults") == 10,
                    "synthetic: ten data faults have minimum bad weight 10");
    }
    {   // Five gadgets, two faults each, as in the four-gadget case: a bad set of 10 faults, all in
        // blocks, five options of cost 2 at once.
        SyntheticFaults faults;
        faults.global_mask = bit(6) - 1;
        faults.data = {bit(5)};
        for (int j = 0; j < 5; ++j)
            faults.add_block(bit(8 + j), {(j < 4 ? bit(j) | bit(j + 1) : bit(4)) | bit(8 + j), bit(8 + j)});
        test.expect(expect_methods_agree(test, faults, "synthetic: five gadgets, two faults each") == 10,
                    "synthetic: five gadgets with two faults each have minimum bad weight 10");
    }
    {   // Four gadgets with two faults each, and the data fault that ends the chain: a bad set of 9.
        SyntheticFaults faults;
        faults.global_mask = bit(5) - 1;
        faults.data = {bit(4)};
        for (int j = 0; j < 4; ++j)
            faults.add_block(bit(8 + j), {(j < 3 ? bit(j) | bit(j + 1) : bit(3) | bit(4)) | bit(8 + j), bit(8 + j)});
        test.expect(expect_methods_agree(test, faults, "synthetic: four gadgets and one data fault") == 9,
                    "synthetic: four gadgets with two faults each and one data fault have minimum bad weight 9");
    }
    {   // One block fault starts the chain and six data faults finish it: more data faults than
        // the table radius after an option was chosen.
        SyntheticFaults faults;
        faults.global_mask = bit(8) - 1;
        for (int j = 1; j < 7; ++j) faults.data.push_back(j < 6 ? bit(j) | bit(j + 1) : bit(6));
        faults.add_block(bit(10), {bit(0) | bit(1), bit(10)});
        test.expect(expect_methods_agree(test, faults, "synthetic: one option and six data faults") == 7,
                    "synthetic: one option and six data faults have minimum bad weight 7");
    }
    {   // One block of seven faults chained through six private bits: its only flag-neutral
        // subset is the whole block.
        SyntheticFaults faults;
        faults.global_mask = bit(2) - 1;
        faults.data = {bit(1)};
        std::vector<Key> chain;
        for (int j = 0; j < 7; ++j) chain.push_back((j == 0 ? bit(0) : bit(9 + j)) | (j < 6 ? bit(10 + j) : 0));
        faults.add_block(bit(16) - bit(10), chain);
        test.expect(expect_methods_agree(test, faults, "synthetic: block subset of seven faults") == 7,
                    "synthetic: a block of seven chained faults has minimum bad weight 7");
    }
    {   // One block of 14 faults, the size of a weight-8 gadget.  Twelve of them each flip a
        // private bit of their own; the seventh and the last share one and are the option.
        SyntheticFaults faults;
        faults.global_mask = bit(3) - 1;
        faults.data = {bit(1) | bit(2)};
        std::vector<Key> keys;
        for (int j = 0; j < 14; ++j) keys.push_back(bit(10 + j));
        keys[6] = bit(0) | bit(1) | bit(9);
        keys[13] = bit(2) | bit(9);
        faults.add_block(bit(24) - bit(9), keys);
        test.expect(expect_methods_agree(test, faults, "synthetic: block of 14 faults") == 3,
                    "synthetic: the block of 14 faults gives minimum bad weight 3");
    }
    {   // The option {a} has the XOR of two data faults; the cheaper bad set needs the option.
        SyntheticFaults faults;
        faults.global_mask = bit(3) - 1;
        faults.data = {bit(1), bit(2), bit(0) | bit(1) | bit(2)};
        faults.add_block(bit(4), {bit(1) | bit(2), bit(4)});
        test.expect(expect_methods_agree(test, faults, "synthetic: option equal to two data faults") == 2,
                    "synthetic: an option equal to two data faults gives minimum bad weight 2");
    }
    {   // The value bit 1 | bit 2 is reached by one block fault and by three others together.
        SyntheticFaults faults;
        faults.global_mask = bit(3) - 1;
        faults.data = {bit(0) | bit(1) | bit(2)};
        faults.add_block(bit(4) | bit(5), {bit(1) | bit(2) | bit(4), bit(4) | bit(5), bit(5), bit(1) | bit(2)});
        test.expect(expect_methods_agree(test, faults, "synthetic: cheap and dear subset of one value") == 2,
                    "synthetic: the cheap subset gives minimum bad weight 2");
    }
}

// Random fault lists of at most 21 faults (so that brute force is fast).
static void test_random_fault_lists(SelfTest& test) {
    u64 rng = 2026;
    for (int round = 0; round < 150; ++round) {
        SyntheticFaults faults;
        const int global_bits = 4 + int(next_random(rng) % 8);
        faults.global_mask = bit(global_bits) - 1;
        const int n_data = 3 + int(next_random(rng) % 4);
        for (int q = 0; q < n_data; ++q) faults.data.push_back(next_random(rng) & faults.global_mask);
        const int n_blocks = 3 + int(next_random(rng) % 3);
        int next_private_bit = global_bits;
        for (int b = 0; b < n_blocks; ++b) {
            const int private_bits = 1 + int(next_random(rng) % 2);
            const Key private_mask = (bit(private_bits) - 1) << next_private_bit;
            next_private_bit += private_bits;
            std::vector<Key> keys(2 + next_random(rng) % 2);
            for (Key& key : keys) key = next_random(rng) & (faults.global_mask | private_mask);
            faults.add_block(private_mask, keys);
        }
        expect_methods_agree(test, faults, "synthetic: random list " + std::to_string(round));
    }
}

// The data table (B1) on two data faults, read value by value: exact sizes up to the
// radius, BEYOND_RADIUS for values no set reaches, for values beyond the radius, and
// for values outside G, also those that agree with a value inside G in their low 64
// bits (a slot holds 64 bits of a value).
static void test_data_table(SelfTest& test) {
    const std::vector<Key> data = {bit(1), bit(0) | bit(2)};
    const DataTable table = build_data_table(data, bit(3) - 1, 1);
    test.expect(table.min_size(0) == 0 && table.min_size(bit(1)) == 1 && table.min_size(bit(0) | bit(2)) == 1,
                "data table: sizes within the radius");
    test.expect(table.min_size(bit(0) | bit(1) | bit(2)) == BEYOND_RADIUS, "data table: a value beyond the radius");
    test.expect(table.min_size(bit(0)) == BEYOND_RADIUS, "data table: a value that no set reaches");
    test.expect(table.min_size(bit(3) | bit(1)) == BEYOND_RADIUS && table.min_size(bit(64) | bit(1)) == BEYOND_RADIUS &&
                    table.min_size(bit(100)) == BEYOND_RADIUS,
                "data table: values outside G");
}

// Each clause of the structure test, violated alone, must make block_no_bad_set
// refuse a verdict and name that clause.  "Alone" matters: every case below keeps
// all other clauses satisfied, so only the clause under test can report it.
static void test_block_structure_check(SelfTest& test) {
    SyntheticFaults good;
    good.global_mask = bit(3) - 1;
    good.data = {bit(1), bit(0) | bit(2)};
    good.add_block(bit(4), {bit(1) | bit(4), bit(4)});
    good.add_block(bit(5), {bit(2) | bit(5), bit(5)});
    const DataTable table = build_data_table(good.data, good.global_mask, DATA_TABLE_RADIUS);
    BlockScratch scratch;
    // Returns true iff block_no_bad_set gives no verdict and reports a violation that starts with `clause`.
    auto refused = [&](const BlockLayout& layout, const std::vector<Key>& keys, const std::string& clause) {
        const BlockProver prover{layout, table, 2};
        std::vector<int> bad_set = {0};
        const char* violation = nullptr;
        const bool none = block_no_bad_set(prover, keys, scratch, &bad_set, &violation);
        return !none && bad_set.empty() && violation && std::string(violation).rfind(clause, 0) == 0;
    };
    {
        const BlockProver prover{good.layout(), table, 2};
        std::vector<int> bad_set;
        const char* violation = "unset";
        test.expect(block_no_bad_set(prover, good.fault_keys(), scratch, &bad_set, &violation) && !violation,
                    "structure: a proper fault list is accepted");
    }

    BlockLayout layout = good.layout();
    layout.private_mask.pop_back();
    test.expect(refused(layout, good.fault_keys(), "layout: one private mask"), "structure: a private mask is missing");
    layout = good.layout();
    layout.block_size[1] = MAX_BLOCK_FAULTS + 1;
    std::vector<Key> keys = good.fault_keys();
    keys.resize(good.data.size() + 2 + MAX_BLOCK_FAULTS + 1, bit(5));  // the right number of faults, all inside G | P_1
    test.expect(refused(layout, keys, "layout: a block has more than"), "structure: a block of 21 faults");
    keys = good.fault_keys();
    keys.push_back(bit(5));
    test.expect(refused(good.layout(), keys, "the number of faults"), "structure: fault count differs from the layout");

    layout = good.layout();
    layout.global_mask = bit(4) - 1;
    layout.private_mask[0] = bit(6);  // so that the larger G does not overlap a private bit
    keys = good.fault_keys();
    keys[2] = bit(1) | bit(6);
    keys[3] = bit(6);
    test.expect(refused(layout, keys, "(H0) the data table"), "structure: (H0) global bits differ from the data table");
    layout = good.layout();
    layout.private_mask[1] = bit(4) | bit(5);  // every key stays inside G and the mask of its own block
    test.expect(refused(layout, good.fault_keys(), "(H0) private bits"),
                "structure: (H0) two blocks share a private bit");
    layout = good.layout();
    layout.private_mask[0] = bit(2) | bit(4);
    test.expect(refused(layout, good.fault_keys(), "(H0) private bits"),
                "structure: (H0) a private bit is a global bit");
    {   // What H0 is for: if two blocks could share a private bit, the faults bit 0 | bit 4 of block 0 and
        // bit 4 of block 1 would be a bad set of two faults that no choice of flag-neutral subsets contains.
        SyntheticFaults shared;
        shared.global_mask = bit(3) - 1;
        shared.data = {bit(1)};
        shared.add_block(bit(4), {bit(0) | bit(4)});
        shared.add_block(bit(4), {bit(4)});
        const DataTable shared_table = build_data_table(shared.data, shared.global_mask, DATA_TABLE_RADIUS);
        const BlockProver prover{shared.layout(), shared_table, 2};
        std::vector<int> bad_set;
        const char* violation = nullptr;
        test.expect(is_bad_set(shared.fault_keys(), {1, 2}, 2) &&
                        !block_no_bad_set(prover, shared.fault_keys(), scratch, &bad_set, &violation) && violation &&
                        std::string(violation).rfind("(H0) private bits", 0) == 0,
                    "structure: (H0) a shared private bit that would hide a bad set");
    }

    layout = good.layout();
    layout.n_data = 1;
    layout.block_size[0] = 3;  // the second data fault is counted as a fault of block 0; its key is inside G
    test.expect(refused(layout, good.fault_keys(), "(H1) the data table"),
                "structure: (H1) the table has other data faults than the layout");
    keys = good.fault_keys();
    keys[0] ^= bit(2);
    test.expect(refused(good.layout(), keys, "(H1) a data fault"),
                "structure: (H1) a data fault differs from the table");
    keys = good.fault_keys();
    keys[0] ^= bit(4);
    test.expect(refused(good.layout(), keys, "(H1) a data fault"),
                "structure: (H1) a data fault touches a private bit");

    keys = good.fault_keys();
    keys[2] ^= bit(5);
    test.expect(refused(good.layout(), keys, "(H2)"), "structure: (H2) a block fault touches another block's bit");
    keys = good.fault_keys();
    keys[5] ^= bit(7);
    test.expect(refused(good.layout(), keys, "(H2)"), "structure: (H2) a block fault touches an unowned bit");
}

// On pseudo-random schedules of the real codes, both methods must give the same
// verdict for every bound (D5 and D7: 1..8; D11, with 128-bit keys: 4 and 6), and the
// stream-mode witness check must accept every bad set they report with fewer than d
// faults.
static void test_real_schedules(SelfTest& test, const std::vector<std::string>& placements) {
    u64 rng = 488;
    for (int d : {5, 7, 11}) {
        const Context ctx = make_context(d);
        const int n_schedules = d == 5 ? 24 : d == 7 ? 4 : 2;
        const std::vector<int> bounds = d == 11 ? std::vector<int>{4, 6} : std::vector<int>{1, 2, 3, 4, 5, 6, 7, 8};
        for (int max_weight : bounds) {
            const Prover block = make_prover(ctx, Method::Block, max_weight);
            const Prover mitm = make_prover(ctx, Method::Mitm, max_weight);
            ProofScratch scratch;
            for (int i = 0; i < n_schedules; ++i) {
                Schedule schedule;
                schedule.placement_index = int(next_random(rng) % placements.size());
                lehmer_unrank(int(next_random(rng) % N_PERMUTATIONS), schedule.pi);
                build_schedule(ctx.model, placements[schedule.placement_index], schedule);
                std::string by_block, by_mitm, err;
                const bool none = no_bad_set(block, schedule, scratch, &by_block);
                test.expect(no_bad_set(mitm, schedule, scratch, &by_mitm) == none, "real schedules: block == mitm");
                for (const std::string& witness : {by_block, by_mitm}) {
                    if (witness.empty() || std::count(witness.begin(), witness.end(), ' ') + 1 >= d) continue;
                    const std::string text = " " + witness;
                    test.expect(verify_witness(ctx.model, schedule, text.data(), text.data() + text.size(), err) >= 0,
                                "real schedules: verify_witness accepts the reported bad set");
                }
            }
        }
    }
}

static int run_self_test() {
    SelfTest test;
    { Sha256 h; h.update("abc", 3);
      test.expect(h.hex() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "sha256(abc)"); }
    { Sha256 h; std::string s(1000000, 'a'); h.update(s.data(), s.size());
      test.expect(h.hex() == "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0", "sha256(1M a)"); }

    const std::vector<std::string> placements = enumerate_placements();
    test.expect(placements.size() == N_PLACEMENTS, "954 placements");
    int identity[8] = {0, 1, 2, 3, 4, 5, 6, 7}, reversed[8] = {7, 6, 5, 4, 3, 2, 1, 0};
    test.expect(lehmer_rank(identity) == 0 && lehmer_rank(reversed) == N_PERMUTATIONS - 1, "Lehmer rank extremes");
    bool round_trip = true;
    for (int rank = 0; rank < N_PERMUTATIONS; ++rank) {
        int pi[N_DATA_EVENTS];
        lehmer_unrank(rank, pi);
        round_trip &= lehmer_rank(pi) == rank;
    }
    test.expect(round_trip, "Lehmer round trip");

    for (int d : {5, 7, 9, 11}) {
        const Model model = make_model(d);
        test.expect(int(model.weight8_rows.size()) == (d == 5 ? 1 : d == 7 ? 3 : d == 9 ? 6 : 10),
                    "number of weight-8 checks");
        test.expect(model.n == (d * d + 2 * d - 1) / 2, "number of data qubits");
        // A fault before the first CNOT of a gadget spreads to the whole check (a
        // stabilizer) and hits every flag twice: its key is 0.
        Schedule schedule;
        lehmer_unrank(0, schedule.pi);
        build_schedule(model, placements[0], schedule);
        for (int row = 0; row < model.n_checks; ++row)
            test.expect(ancilla_fault_key(model, schedule, row, 0) == 0, "location 0 is zero");
    }

    test_bad_set_check(test);
    test_pass_enumeration(test);
    test_merge_table(test);
    test_single_meeting_in_every_bucket(test);
    test_single_meeting_in_every_pass(test);
    test_handmade_fault_lists(test);
    test_random_fault_lists(test);
    test_data_table(test);
    test_block_structure_check(test);
    test_real_schedules(test, placements);

    printf("{\"self_test\": %s, \"tool\": \"%s\"}\n", test.failures ? "false" : "true", VERSION);
    return test.failures ? 1 : 0;
}

// =============================================================================
// 13  main
// =============================================================================

// Returns the integer written in `text`; stops if it is not one.
static int int_argument(const std::string& name, const std::string& text) {
    char* end = nullptr;
    const long value = strtol(text.c_str(), &end, 10);
    if (text.empty() || *end != '\0' || value < -1000000 || value > 1000000) die("bad value for " + name + ": " + text);
    return int(value);
}

// Returns the shard written "i/N" with 0 <= i < N <= 1000000; stops otherwise.
static Shard shard_argument(const std::string& text) {
    const size_t slash = text.find('/');
    if (slash == std::string::npos) die("--shard must be i/N");
    Shard shard;
    const int index = int_argument("--shard", text.substr(0, slash));
    const int count = int_argument("--shard", text.substr(slash + 1));
    if (count < 1 || index < 0 || index >= count) die("--shard i/N needs 0 <= i < N");
    shard.index = u64(index);
    shard.count = u64(count);
    return shard;
}

// Prints the check table of distance d (after make_model has validated it) as JSON.
static int print_code(int d) {
    const Model model = make_model(d);
    std::string rows;
    for (const auto& support : model.support) {
        std::string row;
        for (int q : support) row += (row.empty() ? "" : ", ") + std::to_string(q);
        rows += (rows.empty() ? "[" : ", [") + row + "]";
    }
    printf("{\"distance\": %d, \"n\": %d, \"supports\": [%s]}\n", d, model.n, rows.c_str());
    return 0;
}

int main(int argc, char** argv) {
    int d = 0;
    int max_weight = 0;  // 0: not given, use d - 1
    int threads = int(std::max(1u, std::thread::hardware_concurrency()));
    Method method = Method::Block;
    std::string check_list, valid_out;
    bool self_test = false, defer = false, sharded = false;
    Shard shard;
    for (int i = 1; i < argc; ++i) {
        const std::string name = argv[i];
        auto value = [&]() -> std::string {
            if (i + 1 >= argc) die("missing value for " + name);
            return argv[++i];
        };
        if (name == "--distance") d = int_argument(name, value());
        else if (name == "--threads") threads = std::max(1, int_argument(name, value()));
        else if (name == "--check-list") check_list = value();
        else if (name == "--valid-out") valid_out = value();
        else if (name == "--max-weight") {
            max_weight = int_argument(name, value());
            if (max_weight < 1 || max_weight > MAX_WEIGHT_BOUND) die("--max-weight must be in [1, 10]");
        } else if (name == "--shard") {
            shard = shard_argument(value());
            sharded = true;
        } else if (name == "--print-code") {
            return print_code(int_argument(name, value()));
        } else if (name == "--method") {
            const std::string choice = value();
            if (choice == "block") method = Method::Block;
            else if (choice == "mitm") method = Method::Mitm;
            else die("--method must be block or mitm");
        } else if (name == "--self-test") self_test = true;
        else if (name == "--defer-exhaustive") defer = true;
        else if (name == "--version") { printf("%s\n", VERSION); return 0; }
        else die("unknown argument " + name);
    }
    if (self_test) return run_self_test();
    if (d != 5 && d != 7 && d != 9 && d != 11) die("--distance 5|7|9|11 required");
    if (max_weight && check_list.empty()) die("--max-weight needs --check-list");
    if (sharded && check_list.empty()) die("--shard needs --check-list");
    if (!check_list.empty())
        return run_check_list(d, method, threads, check_list, max_weight ? max_weight : d - 1, shard);
    return run_stream(d, method, threads, valid_out, defer);
}
