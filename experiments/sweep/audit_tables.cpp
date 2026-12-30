// Deliberately bypass the placement DFS, gap formula, symmetry pruning and
// transition cutoff when calculating the expected answer in this audit.
#define TWOFLAG_SWEEP_LIBRARY
#include "../../twoflag/cpp/fast_sweep.cpp"
#include <cstdio>

int main() {
    using dd::require;
    SweepResult space;
    fast::make_space(space,"all");
    require(space.placements == all_placements(), "placement enumeration");
    require(space.legacy_pair == legacy_pair_of_placement(space.placements), "legacy numbering");
    const fast::Runs runs;
    for (const auto& p : space.placements) {
        const Table expected = base_gadget(p,14).kappa;
        for (int d : {5,7,9,11,13,35,255,257}) {
            auto actual = runs.tolls(p,d);
            for (unsigned a = 0; a < N_PATTERNS; ++a)
                require(actual[a] == std::min<int>(expected[a],d), "local cost");
        }
    }
    std::puts("954 placements, 714 legacy ids, 1953792 local prices OK");
    for (int d : {5,7,9,11,13,35,101}) {
        const dd::Geometry patch(d);
        const auto cert = chain::verify(d);
        require(cert.cases == 6144 && cert.states == 6, "chain closure");
        require(cert.required == dd::Plan(patch).required, "chain profile");
    }
    for (int d : {5,7,9,11}) {
        fast::Tables tables(space,d,1);
        const dd::Geometry patch(d);
        const dd::Plan plan(patch);
        const Table& required = plan.required;
        const fast::Requirements group(required);
        const int n = int(tables.distinct.size());
        std::vector<int> stab(n);
        std::vector<std::array<u64,N_PERMS/64>> accepted(n);
        std::vector<Perm> digits(N_PERMS);
        std::vector<std::vector<u16>> ranks(group.representatives.size());
        for (int i = 0; i < n; ++i)
            for (int r : group.expand(group.valid(tables.distinct[i]),ranks,digits.data()))
                accepted[i][r/64] |= u64(1) << (r%64);

        Perm pi = IDENTITY;
        int r = 0;
        do {
            const Perm inv = inverse(pi);
            std::array<u8,256> image;
            for (int a = 0; a < 256; ++a) image[a] = u8(time_pattern(a,inv));
            for (int i = 0; i < n; ++i) {
                const auto& t = tables.distinct[i];
                int j = 0;
                while (j < 256 && t[j] == t[image[j]]) ++j;
                stab[i] += int(j == 256);
                j = 0;
                while (j < 256 && t[j] >= required[image[j]]) ++j;
                bool valid = j == 256;
                require(valid == bool((accepted[i][r/64] >> (r%64)) & 1), "expanded verdict");
            }
            ++r;
        } while (std::next_permutation(pi.begin(),pi.end()));
        require(stab == tables.stabilizer && r == N_PERMS, "stabilizer count");
        std::printf("d=%d %d x %d stabilizers and verdicts OK\n",d,n,r);
    }
    // Force the bounded search past its memory ceiling with a tiny index.
    for (int d : {5,7}) {
        const dd::Geometry patch(d);
        for (bool control : {false,true}) {
            const dd::Plan plan(patch,dd::Moves::Minimal,control);
            const auto result = dd::bounded(plan,patch,1);
            require(result.fallback && result.distance == d-int(control), "bounded fallback");
            std::printf("d=%d ctrl=%d limit=%zu DFS=%zu result=%d OK\n",
                        d,int(control),result.limit,result.calls,result.distance);
        }
    }
}
