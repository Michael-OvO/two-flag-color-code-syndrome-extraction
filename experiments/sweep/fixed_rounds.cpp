// Arbitrarily many rounds with changing block schedules. See FIXED_ROUNDS.md.
// A vector index is (face syndrome << 1) | data parity.
// No application library, solver, or precomputed costs are used.
#include <algorithm>
#include <bit>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <utility>
#include <vector>

using Rows = std::vector<std::vector<int>>;
using Costs = std::vector<std::uint8_t>;
using Move = std::pair<unsigned, int>;

static void check(bool ok, const char* reason) {
    if (!ok) throw std::runtime_error(reason);
}

static int toll(int type, unsigned mask, bool strengthen) {
    // Lose one vertex from a five-set. Complementary four-sets give
    // the opposite signed score, so take its absolute value.
    int best = 0;
    for (int corner = 6; corner <= 6 + type%2; ++corner) {
        unsigned five = 0;
        for (int i : {0,1,2,4,corner}) five |= 1u << (i ^ (type/2));
        for (unsigned x = five; x; x &= x-1) {
            unsigned y = five ^ (x & -x);
            int score = 4 - std::popcount(mask ^ y);
            best = std::max({best, score, -score});
        }
    }
    if (strengthen && type%2 && best == 1) {
        // In a passing interior gadget a weak triple with two labels
        // from C and one from D cannot have cost one (LOCAL_MENUS.md).
        if (type == 3) mask = ((mask & 0x55) << 1) | ((mask & 0xaa) >> 1);
        if (std::popcount(mask) == 5) mask ^= 255;
        if (std::popcount(mask & 0x17) == 2 && std::popcount(mask & 0x28) == 1)
            return 2;
    }
    return best;
}

struct Model {
    int d;
    std::vector<unsigned> data;
    std::vector<std::vector<Move>> groups;
    unsigned size;
    std::uint64_t trials = 0;

    Model(int distance, const Rows& rows, std::vector<int> types)
        : d(distance), data((d*d+2*d-1)/2, 1), size(2u << rows.size()) {
        for (unsigned i = 0; i < rows.size(); ++i)
            for (int q : rows[i]) data.at(q) ^= 2u << i;
        for (const auto& face : rows) {
            unsigned key = 0;
            for (int q : face) key ^= data[q];
            check(key == 0, "not a stabilizer");
            if (face.size() == 4) continue;
            check(face.size() == 8 && !types.empty(), "unexpected face");
            int type = types.front();
            types.erase(types.begin());
            // One choice per octagon, with the zero move implicit.
            std::vector<Move> options;
            // Complementary patterns have the same state. Skip those
            // that ordinary data errors can supply just as cheaply.
            for (unsigned e = 1; e < 128; ++e) {
                const int w = toll(type, e, d == 9);
                if (w >= std::min(std::popcount(e), 8-std::popcount(e))) continue;
                unsigned h = 0;
                for (int j = 0; j < 8; ++j)
                    if (e & (1u << j)) h ^= data[face[j]];
                options.emplace_back(h, w);
            }
            groups.push_back(std::move(options));
        }
        check(types.empty(), "unused octagon types");
        for (unsigned h : data) groups.push_back({{h,1}});
    }

    // Before, after, or between complete Z-check subrounds, allow one
    // complete X-check layer and all single-qubit data changes.
    Costs x_layer(Costs cost) const {
        for (const auto& options : groups) {
            const auto old = cost;
            for (auto [h, w] : options)
                for (unsigned s = 0; s < size; ++s)
                    cost[s] = std::min<int>(cost[s], old[s ^ h] + w);
        }
        return cost;
    }

    Costs z_layer(const Costs& input) {
        Costs output(size, d);
        std::vector<std::vector<unsigned>> active(d);
        for (int m = 0; m < d; ++m)
            for (unsigned s = 0; s < size; ++s)
                if (input[s] + m < d) active[m].push_back(s);

        // Enumerate multisets, allowing repeat errors on the same site.
        // The xor controls residual data. Every touched check may have
        // its current measurement arbitrarily altered at no extra cost.
        auto visit = [&](auto&& self, int m, unsigned first, unsigned change, unsigned touched) -> void {
            trials += active[m].size();
            for (unsigned s : active[m]) {
                int pay = std::popcount((s & ~touched) >> 1);
                auto& v = output[s ^ change];
                v = std::min<int>(v, input[s] + m + pay);
            }
            if (m+1 == d) return;
            for (unsigned q = first; q < data.size(); ++q)
                self(self, m+1, q, change ^ data[q], touched | data[q]);
        };
        visit(visit, 0, 0, 0, 0);
        return output;
    }

    struct Test {
        const std::vector<unsigned>& data;
        Costs envelope, violations;
        std::uint64_t visits = 0;

        // A search path charges either a measurement or an incident data
        // fault at an unprocessed check. Non-improving paths stay so by
        // the unit Lipschitz bound for the envelope along data changes.
        void search(unsigned h, unsigned remaining, int spent) {
            ++visits;
            const int budget = envelope[h] - spent;
            if (budget <= 0) return;
            if (!remaining) {
                violations[h] = std::min<int>(violations[h], spent);
                return;
            }
            const unsigned row = remaining & -remaining;
            if (budget > 1) search(h, remaining ^ row, spent+1);
            for (unsigned q : data)
                if (q & row) search(h ^ q, remaining & ~q, spent+1);
        }
    };

    void verify() {
        Costs init(size, d);
        init[0] = 0;
        auto lower = x_layer(std::move(init));
        check(lower[1] == d, "base lower bound");
        int free_pair = d;
        for (unsigned s = 0; s < size; ++s)
            free_pair = std::min(free_pair, lower[s] + lower[s ^ 1]);
        check(free_pair < d, "negative control");
        std::cout << "d=" << d << " states=" << size << " consecutive=" << free_pair;

        if (d <= 7) {
            // Independent exhaustive version of the same closure test.
            check(x_layer(z_layer(lower)) == lower, "direct closure");
            std::cout << " direct=" << trials;
        }
        std::cout << '\n';
        for (int pass = 1; pass <= 2; ++pass) {
            Test test{data, lower, Costs(size, d)};
            for (auto& x : test.envelope) x = d - x;
            test.envelope = x_layer(std::move(test.envelope));
            for (auto& x : test.envelope) x = d - x;
            for (unsigned s = 0; s < size; ++s)
                if (test.envelope[s] > lower[s]) test.search(s, s & ~1u, lower[s]);
            const auto count = std::count_if(test.violations.begin(), test.violations.end(),
                                              [&](auto v) { return v < d; });
            std::cout << "pass=" << pass << " visits=" << test.visits << " violations=" << count;
            if (!count) {
                check(lower[1] == d, "logical state lost");
                std::cout << " fixed=" << int(lower[1]) << '\n';
                return;
            }
            // Each update only lowers entries. The final pass rechecks
            // the whole inequality from scratch on the resulting vector.
            auto repair = x_layer(std::move(test.violations));
            int lowered = 0;
            for (unsigned s = 0; s < size; ++s) {
                if (repair[s] >= lower[s]) continue;
                lower[s] = repair[s];
                ++lowered;
            }
            std::cout << " lowered=" << lowered << '\n';
        }
        throw std::runtime_error("no invariant after two passes");
    }
};

int main() {
    Model(5, {
        {0,1,2,3}, {4,5,8,9}, {6,7,10,11}, {2,3,5,6,9,10,13,14},
        {0,2,4,5}, {7,11,15,16}, {8,9,12,13}, {10,11,14,15},
    }, {0}).verify();
    Model(7, {
        {0,1,2,3}, {4,5,8,9}, {6,7,10,11}, {12,13,18,19}, {14,15,20,21},
        {16,17,22,23}, {2,3,5,6,9,10,14,15}, {8,9,13,14,19,20,26,27},
        {10,11,15,16,21,22,28,29}, {0,2,4,5}, {12,18,24,25}, {7,11,16,17},
        {18,19,25,26}, {20,21,27,28}, {22,23,29,30},
    }, {1,2,2}).verify();
    Model(9, {
        {0,1,2,3},
        {4,5,8,9},
        {6,7,10,11},
        {12,13,18,19},
        {14,15,20,21},
        {16,17,22,23},
        {24,25,32,33},
        {26,27,34,35},
        {28,29,36,37},
        {30,31,38,39},
        {0,2,4,5},
        {12,18,24,25},
        {7,11,16,17},
        {31,39,47,48},
        {32,33,40,41},
        {34,35,42,43},
        {36,37,44,45},
        {38,39,46,47},
        {2,3,5,6,9,10,14,15},
        {8,9,13,14,19,20,26,27},
        {10,11,15,16,21,22,28,29},
        {18,19,25,26,33,34,41,42},
        {20,21,27,28,35,36,43,44},
        {22,23,29,30,37,38,45,46},
    }, {1,3,3,0,0,0}).verify();
}
