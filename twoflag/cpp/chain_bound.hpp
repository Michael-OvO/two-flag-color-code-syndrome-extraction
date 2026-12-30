// Fixed-size check of the local inequalities and arbitrary-length chain
// induction in experiments/sweep/chain.tex. The physical incidence,
// boundary counting, logical seeds and fault reduction are mathematical inputs.
// This is an alternative to running a whole-patch frontier calculation.
#pragma once

#include "frontier_dd.hpp"

namespace chain {

struct Certificate {
    dd::Toll required{};
    int cases = 0;
    int states = 0;
};

// Each octagon has a phase (the coefficient of its check in a logical
// representative). XOR the phase into the pattern before calling this.
// m and n are the northeast and southwest square phases, with missing
// squares fixed to one. The colour is the parity of the octagon row.
inline unsigned transform(int colour, unsigned v, int m, int n) {
    return v ^ (colour ? 255u : 0u) ^ (m ? 0u : 3u) ^ (n ? 0u : 192u);
}

inline Certificate verify(int distance) {
    using dd::require;
    const auto t = dd::profiles();
    Certificate result;
    for (int e = 0; e < 256; ++e) {
        require(t[0][e] <= t[1][e] && t[2][e] <= t[3][e], "boundary profile");
        // Types present for L=1, L=2, and L>=3 respectively.
        result.required[e] = distance == 5 ? t[0][e] :
                             std::max(t[1][e],t[distance == 7 ? 2 : 3][e]);
    }

    // At the next octagon store (its NE phase, its predecessor's SW
    // phase, and the predecessor's two outgoing bits). The next NE
    // phase after this step is precisely the old predecessor's SW phase.
    auto state = [](int m, int n, int a, int b) { return (m<<3) | (n<<2) | (a<<1) | b; };
    auto bit = [](unsigned z, int i) { return int((z>>i)&1); };
    auto good = [&](int colour, int s, unsigned z) {
        int a = bit(s,1), b = bit(s,0);
        if (colour == 0) return a <= bit(z,0) && b <= bit(z,2); // O5,E0 and O7,E2
        return bit(z,1) <= a && bit(z,3) <= b;                  // E4,O1 and E6,O3
    };
    // For a zero-phase starting leg the predecessor edge forces m = 0.
    // Both SW phases are admitted. A chain with no full octagon has n=1.
    unsigned live[2]{}, terminal[2]{};
    for (int colour : {0,1})
        for (int n : {0,1}) {
            unsigned leg = transform(1-colour,0,1,n);
            unsigned s = state(0,n,bit(leg,5-colour),bit(leg,7-colour));
            live[colour] |= 1u << s;
            if (n) terminal[colour] |= 1u << s;
        }

    unsigned next[2][2][16]{}; // [last full face][colour][input state]
    for (int colour : {0,1})
        for (int last : {0,1})
            for (int m : {0,1})
                for (int n = last; n < 2; ++n)
                    for (unsigned phase : {0u,255u})
                        for (unsigned e = 0; e < 256; ++e) {
                            ++result.cases;
                            unsigned z = transform(colour,e ^ phase,m,n);
                            int slack = t[2*colour+1-last][e] + std::popcount(z & 0x55)
                                      - std::popcount(z & 0xaa);
                            require(slack >= 0 && !(slack&1), "invalid octagon slack");
                            if (slack) continue;
                            for (int s = 8*m; s < 8*m+8; ++s)
                                if (good(colour,s,z)) {
                                    int target = state(bit(s,2),n,bit(z,4+colour),bit(z,6+colour));
                                    next[last][colour][s] |= 1u << target;
                                }
                        }
    // Least fixed point of all zero-penalty interiors. No input length
    // appears in this loop. At most 32 states can be added in total.
    for (;;) {
        int size = std::popcount(live[0]) + std::popcount(live[1]);
        if (size == result.states) break;
        result.states = size;
        for (int colour : {0,1})
            for (unsigned w = live[colour]; w; w &= w-1) {
                int s = std::countr_zero(w);
                live[1-colour] |= next[0][colour][s];
                terminal[1-colour] |= next[1][colour][s];
            }
    }
    for (int colour : {0,1}) {
        require(terminal[colour] != 0, "empty set of chain endings");
        for (unsigned w = terminal[colour]; w; w &= w-1) {
            int s = std::countr_zero(w);
            require(bit(s,2) == 1, "missing outer square");
            for (unsigned phase : {0u,255u}) {
                unsigned hyp = transform(colour,phase,bit(s,3),1);
                require(!good(colour,s,hyp), "zero-cost chain reaches the hypotenuse");
            }
        }
    }
    return result;
}
}  // namespace chain
