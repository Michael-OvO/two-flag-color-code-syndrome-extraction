// Try a cheap upper and lower bound for exact *individual* weights.
// Only used after checking the joint lower bound on the explicit patch.
#pragma once

#include "frontier_dd.hpp"
#include <iterator>

namespace dd {
// Sparse GF(2) quotient by the zero-slack moves. The remaining moves
// carry a positive integer slack and are used in a bounded-depth search.
struct SlackProof {
    using Mask = std::vector<int>; // sorted: logical bit, price parity, checks
    struct Move { Mask key; int slack; };
    std::vector<Mask> basis, incidence;
    std::vector<Move> choices;
    size_t remaining;

    explicit SlackProof(size_t r) : basis(r+2), incidence(r+2), remaining(128*(r+2)) {}

    // Abort the certificate if elimination becomes dense. The unrestricted
    // frontier solver is still exact, regardless of how far we got here.
    void spend(size_t n) {
        if (n > remaining) throw BudgetExceeded{};
        remaining -= n;
    }
    static Mask difference(const Mask& x, const Mask& y) {
        Mask z;
        z.reserve(x.size()+y.size());
        std::set_symmetric_difference(x.begin(),x.end(),y.begin(),y.end(),std::back_inserter(z));
        return z;
    }
    void insert(Mask key) {
        while (!key.empty()) {
            auto& row = basis[key.back()];
            if (row.empty()) {
                spend(key.size());
                row = std::move(key);
                return;
            }
            spend(1);
            key = difference(key,row);
            if (key.size() > 256) throw BudgetExceeded{};
        }
    }
    // Each pivot is equal to a sum of earlier coordinates modulo the
    // span of all zero-slack moves. Replace it by the nonpivot coordinates.
    void eliminate() {
        for (int j = 0; j < int(basis.size()); ++j) {
            auto& row = basis[j];
            if (row.empty()) row.push_back(j);
            else {
                row.pop_back();
                row = reduce(row);
                spend(row.size());
            }
        }
    }
    Mask reduce(const Mask& key) const {
        Mask x;
        for (int j : key) {
            x = difference(x,basis[j]);
            if (x.size() > 256) throw BudgetExceeded{};
        }
        return x;
    }
    void append(const Mask& raw, int slack) {
        Mask key = reduce(raw);
        if (key.empty()) return;
        spend(key.size());
        for (int j : key) incidence[j].push_back(int(choices.size()));
        choices.push_back({std::move(key),slack});
    }
    // Allow any number of moves from any block. This is a relaxation.
    // A nonempty target must be hit at any chosen nonzero coordinate.
    bool possible(const Mask& target, int budget) {
        if (budget < 0) return false;
        if (target.empty()) return true;
        if (!budget) return false;
        auto pivot = *std::min_element(target.begin(),target.end(),[&](int x, int y) {
            return incidence[x].size() < incidence[y].size();
        });
        spend(incidence[pivot].size());
        for (int i : incidence[pivot]) {
            const auto& m = choices[i];
            if (m.slack > budget) continue;
            if (m.key == target || (m.slack < budget &&
                possible(difference(target,m.key),budget-m.slack))) return true;
        }
        return false;
    }
};

// Given a verified profile distance D, every solution of price C has
// sum(2*price - profile) <= 2*C - D, with data flips contributing one.
// At most three units of nonnegative slack suffice in the intended cases.
// Check the largest price below U of each parity, covering all smaller
// prices of that parity. Only return U if both tests are impossible.
inline bool tight_bound(const Geometry& g, const Toll& raw, int D, int U) {
    if (2*(U-1)-D > 3) return false;
    const auto t = data_closure(raw);
    static const auto profiles_by_type = profiles();
    std::vector<int> masks;
    for (unsigned a = 1; a < 128; ++a) {
        bool skip = t[a] >= std::min(std::popcount(a),8-std::popcount(a));
        for (int k = 1; k < 256; k <<= 1)
            if (t[a^k] < t[a]) skip = true;
        if (!skip) masks.push_back(a);
    }
    // Use exactly the full solver's reduced move set. Unused masks are
    // replaceable by cheaper block masks with ordinary data corrections.
    auto append = [&](SlackProof::Mask& x, int q) {
        if (g.logical[q]) x.push_back(0);
        for (int f : g.incident[q]) x.push_back(f+2);
    };
    auto block_key = [&](const Geometry::Face& f,int a) {
        SlackProof::Mask x;
        if (t[a]&1) x.push_back(1);
        for (unsigned e = a; e; e &= e-1) append(x,f.q[std::countr_zero(e)]);
        std::sort(x.begin(),x.end());
        size_t j=0;
        for (int i : x) {
            if (j && x[j-1] == i) --j;
            else x[j++] = i;
        }
        x.resize(j);
        return x;
    };
    try {
        SlackProof s(g.faces.size());
        for (int b : g.blocks) {
            const auto& f = g.faces[b];
            for (int a : masks) {
                int diff = 2*t[a] - profiles_by_type[f.type][a];
                if (diff < 0) return false;
                if (!diff) s.insert(block_key(f,a));
            }
        }
        int budget = 2*(U-1)-D;
        if (budget < 0) return true;
        s.eliminate();
        for (int q = 0; q < int(g.xy.size()); ++q) {
            SlackProof::Mask x{1};
            append(x,q); // reduce() takes a sum, so the input need not be sorted
            s.append(x,1);
        }
        for (int b : g.blocks) {
            const auto& f = g.faces[b];
            for (int a : masks) {
                int diff = 2*t[a] - profiles_by_type[f.type][a];
                if (diff > 0 && diff <= budget) s.append(block_key(f,a),diff);
            }
        }
        for (int c : {U-1,U-2}) {
            SlackProof::Mask goal{0};
            if (c&1) goal.push_back(1);
            if (s.possible(s.reduce(goal),2*c-D)) return false;
        }
        return true;
    } catch (const BudgetExceeded&) {
        return false;
    }
}
}  // namespace dd
