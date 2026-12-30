// Standalone cross-check of the 21-switch census. Compile with -Itwoflag/cpp.
#define TWOFLAG_COMPACT_LIBRARY
#include "compact_sweep.cpp"

namespace {
using namespace compact;
void check(bool ok, const char* label) {
    if (!ok) die(EXIT_INTERNAL_ERROR,"compact audit failed at %s\n",label);
}

// Direct definition for all five choices of the fourth point.
int need(unsigned e, unsigned b) {
    int result = 0;
    for (int pos = 0; pos < 8; ++pos) if (!(b>>pos & 1)) {
        unsigned y = b | (1u<<pos);
        result = std::max(result, std::abs(2*std::popcount(e&y)-std::popcount(e)));
    }
    return result;
}

void audit(bool exhaustive) {
    auto names = all_placements();
    auto legacy = legacy_pair_of_placement(names);
    check(names.size() == placements.size(),"placement count");

    // The lookup must hold even for E and prices that never occur in real schedules.
    for (int n = 1; n <= 3; ++n) for (unsigned m = 0; m < 1024; ++m) {
        const int price = n + std::popcount(m>>8);
        u64 allowed = 0;
        for (unsigned b : triples)
            if (need(m & 255,b) <= price) allowed |= present[b];
        check(allowed == masks[n][m],"lookup");
    }
    std::puts("OK all 3 x 1024 x 56 lookup decisions");
    for (size_t id = 0; id < names.size(); ++id) {
        const auto& p = placements[id];
        check(std::string(p.name,12) == names[id] && p.pair == legacy[id],"legacy/placement");
        auto ref = base_gadget(names[id],14);
        for (int j = 0; j < 12; ++j)
            check(p.suffix[j] == (ref.effect[j].data | (ref.effect[j].flags << 8)), "fault column");
        u64 good = full;
        for (unsigned e = 0; e < 256; ++e) {
            if (ref.kappa[e] >= 4) continue;
            for (unsigned b : triples) if (need(e,b) > ref.kappa[e]) good &= ~present[b];
        }
        check(good == safe(p), "safe triples vs. 4096 fault sets");
    }
    std::puts("OK all 954 placements, legacy ids, columns and all safe masks vs. literal 2^12 faults");
    for (int d : {5,7,9}) {
        const auto cert = chain::verify(d);
        for (unsigned e = 0; e < 256; ++e) {
            int bound = need(e,0xa8); // Qt: 3,5,7
            if (d >= 7) bound = std::max({bound,need(e,0x68),need(e,0x54)});
            if (d >= 9) bound = std::max(bound,need(e,0x94));
            check(bound == cert.required[e],"chain threshold");
        }
        Census census(false,d);
        Expansion expansion;
        for (auto& group : census.groups) {
            expansion.expand(group,d);
            Perm pi = IDENTITY;
            size_t cursor = 0;
            int rank = 0;
            do {
                bool ok = group.safe & present[time_pattern(0xa8,pi)];
                if (d >= 7)
                    ok &= (group.safe & present[time_pattern(0x68,pi)]) &&
                          (group.safe & present[time_pattern(0x54,pi)]);
                if (d >= 9)
                    ok &= bool(group.safe & present[time_pattern(0x94,pi)]);
                if (ok) {
                    check(cursor < group.order.size() && group.order[cursor] == rank,"Lehmer expansion");
                    for (int i = 0; i < N_DATA; ++i)
                        check(expansion.digits[rank][i] == '0'+pi[i],"rank digits");
                    ++cursor;
                }
                ++rank;
            } while (std::next_permutation(pi.begin(),pi.end()));
            check(cursor == group.order.size(),"order count");
        }
        if (exhaustive) {
            Perm pi = IDENTITY;
            std::vector<Perm> orders;
            do { orders.push_back(pi); } while (std::next_permutation(pi.begin(),pi.end()));
            for (size_t id = 0; id < placements.size(); ++id) {
                const auto& accepted = census.groups[census.index[id]].order;
                size_t cursor = 0;
                for (int rank = 0; rank < int(orders.size()); ++rank) {
                    bool ok = cursor < accepted.size() && accepted[cursor] == rank;
                    int bound = verdict_bound({int(id),orders[rank]},d,cert.required);
                    check(bound > 0 && bound <= d && (bound == d) == ok,"listed verdict");
                    cursor += ok;
                }
                check(cursor == accepted.size(),"listed count");
            }
            std::printf("OK d=%d all %zu listed verdicts\n",d,placements.size()*orders.size());
        }
        std::printf("OK d=%d chain profile and %zu x 8! layouts, n_valid=%ld\n",d,census.groups.size(),census.total);
    }
}
}
int main(int argc, char** argv) {
    if (argc > 2 || (argc == 2 && std::string(argv[1]) != "--full"))
        die(EXIT_BAD_INPUT,"usage: audit_compact [--full]\n");
    audit(argc == 2);
}
