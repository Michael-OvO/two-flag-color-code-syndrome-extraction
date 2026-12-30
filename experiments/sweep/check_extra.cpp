#define TWOFLAG_SWEEP_LIBRARY
#include "../../twoflag/cpp/fast_sweep.cpp"
#include "../../twoflag/cpp/extra_weight_bounds.hpp"
#include <random>

// Usage: ./check-extra nRandomSchedules d1 d2 ...
// Use nRandomSchedules=0 to time the fixed cases.
int main(int argc, char** argv) {
    using namespace optional_bounds;
    if (argc < 3) return 2;
    int n=std::stoi(argv[1]);
    if (n < 0) return 2;
    fast::Runs prices;
    SweepResult space;
    fast::make_space(space,"all");
    using Test=std::pair<int,std::string>;
    const Test cases[]={{0,"01234567"},{21,"03152476"},{264,"31254067"},
                        {306,"51436720"},{34,"06723145"},{723,"24567103"}};
    for (int k=2; k<argc; ++k) {
        int d=std::stoi(argv[k]);
        dd::Geometry g(d);
        dd::require(chain::verify(d).cases>0,"no profile proof");
        bool rows;
        dd::require(fast::joint(d,g,dd::Plan(g),rows).distance==d,"profile check");
        Stopwatch setup;
        Context cert(g);
        double elapsed=setup.total();
        std::mt19937 rng(0xFEED665);
        int counts[4]{}, independent=0, checked=0, by_slack=0, skipped=0;
        double time=0, ref=0;
        for(int j=0; j<(n?n:int(std::size(cases))); ++j) {
            auto [id,seq]=cases[n?0:j];
            auto pi=parse_perm(seq);
            if (n) {
                id=rng()%space.placements.size();
                std::shuffle(pi.begin(),pi.end(),rng);
            }
            Table t;
            permute_table(prices.tolls(space.placements[id],d),pi,t);
            Stopwatch timer;
            auto r=cert.try_exact(t,d,50000+(d>51?1950000:0));
            double t0=timer.total();
            time+=t0;
            ++counts[int(r.method)];
            int upper=dd::evaluate(dd::Plan(cert.legs,dd::Moves::Minimal,false,&t)).distance;
            bool previous=dd::tight_bound(g,t,d,upper);
            by_slack+=previous;
            independent+=bool(r)&&!previous;
            if(!n) {
                std::printf("d=%d pid=%d setup=%.6f method=%d lower=%d cost=%.7f",
                            d,id,elapsed,int(r.method),r.lower,t0);
                if (r) std::printf(" w=%d calls=%zu",r.result.distance,r.calls);
                else std::printf(" abstain");
            }
            if ((n && (d<=17 || r)) || (!n && (d<=51 || (id==264 && d<=101)))) {
                Stopwatch watch;
                int exact=-1;
                if (n && d>17) {
                    // This audit is separate from the production retry path.
                    // Count a double overflow explicitly, never as a match.
                    for (bool mirror : {false,true}) {
                        dd::Plan plan(g,dd::Moves::Minimal,false,&t,mirror);
                        try {
                            exact=dd::evaluate(plan,dd::NoAudit{},8192u*plan.width).distance;
                            break;
                        } catch (const dd::BudgetExceeded&) {}
                    }
                    if (exact<0) {
                        ++skipped;
                        continue;
                    }
                } else exact=dd::schedule_minimum(g,t).distance;
                double tr=watch.total();
                ref+=tr;
                ++checked;
                dd::require(!r || r.result.distance==exact,"certificate mismatch");
                dd::require(r.lower<=exact && exact<=upper,"bad brackets");
                size_t calls=0;
                dd::require(!labels::certify(g,cert.cover,t,exact+1,calls,50000),"unsound label equality search");
                if(!n) {
                    std::printf(" ref=%d time=%.7f",exact,tr);
                    if (r) std::printf(" speed=%.2f",tr/t0);
                }
            }
            if(!n) {std::puts("");std::fflush(stdout);}
        }
        if (n) {
            std::printf("d=%d n=%d checked=%d skipped=%d all=%d old=%d newly=%d method_chain=%d method_labels=%d method_slack=%d elapsed=%.5f ref=%.5f\n",
                        d,n,checked,skipped,n-counts[0],by_slack,independent,counts[1],counts[2],counts[3],time,ref);
            std::fflush(stdout);
        }
    }
}
