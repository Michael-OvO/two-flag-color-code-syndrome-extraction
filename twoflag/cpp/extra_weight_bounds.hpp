// Optional exact-weight certificates on a single explicit 4.8.8 patch.
// Includes two extra independent lower bounds and the existing slack
// certificate. A miss or a resource limit is always inconclusive.
#pragma once

#include "chain_bound.hpp"
#include "weight_bounds.hpp"

namespace optional_bounds {
namespace dual {
using H = std::array<int,4>; // h(00), h(01), h(10), h(11)
inline constexpr H sum{0,1,1,2}, first{0,0,1,1}, second{0,1,0,1},
                   either{0,1,1,1}, both{0,0,0,1}, zero{0,0,0,0};

struct Potentials {
    // Value on the two links from an even or odd octagon to its
    // successor in the adjacent chain. The last row may use another h.
    H even, odd, last;
    const H& from(int row, int L) const {
        if (row == L-1) return last;
        return (row%2) ? odd : even;
    }
};

struct ChainLower {
    static constexpr int inf = 1 << 26;
    using Costs = std::array<int,16>;
    using Matrix = std::array<Costs,16>;
    struct Move { unsigned bits; int price; };
    std::vector<Move> allowed;

    explicit ChainLower(const dd::Toll& raw) {
        dd::require(!raw.front(),"nonzero empty price");
        auto t = dd::data_closure(raw);
        // Include the two phase choices. Cheaper one-bit neighbours can
        // supply every deleted mask using additional ordinary data flips.
        for (unsigned e=0; e<256; ++e) {
            bool skip=false;
            for (unsigned k=1; k<256; k<<=1) if (t[e^k]<t[e]) skip=true;
            if (!skip) allowed.push_back({e,t[e]});
        }
    }
    static int bit(unsigned z, int i) { return (z>>i)&1; }
    static int pair(unsigned z, int i) { return 2*bit(z,i)+bit(z,i+2); }
    static int state(int m, int n, int p) { return 8*m+4*n+p; }
    static int dist(int a, int b) { return std::popcount(unsigned(a^b)); }

    // The two forward chain ports on a block of colour c are 4+c,6+c.
    // Incoming ports are c,2+c. Remaining ports touch an adjacent chain.
    Matrix transitions(int c, const H& incoming, const H& outgoing) const {
        Matrix mat;
        for (auto& row : mat) row.fill(inf);
        for (int m : {0,1}) for (int n : {0,1}) {
            int price[4][4];
            for (auto& row : price) std::fill(row,row+4,inf);
            for (auto [e,w] : allowed) {
                unsigned z=chain::transform(c,e,m,n);
                int val=w+(2*c-1)*(incoming[pair(z,1-c)]+outgoing[pair(z,5-c)]);
                auto& slot=price[pair(z,c)][pair(z,4+c)];
                slot=std::min(slot,val);
            }
            for (int x=0;x<4;++x) for (int y=0;y<4;++y) {
                int v=price[x][y];
                for (int a=0;a<4;++a) v=std::min(v,price[a][y]+dist(a,x));
                for (int j : {0,1}) mat[state(m,j,x)][state(j,n,y)]=v;
            }
        }
        return mat;
    }

    int bound(int d,const Potentials& h) const {
        dd::require(d>=5 && d%2==1 && d<=32767,"invalid distance");
        for (const auto& f : {h.even,h.odd,h.last}) {
            dd::require(!f[0],"potentials must vanish on zero");
            for (int n : f) dd::require(n >= -2 && n <= 2,"invalid potential");
            for (int i=0;i<4;++i) for (int j=0;j<4;++j)
                dd::require(std::abs(f[i]-f[j])<=dist(i,j),"not Hamming-Lipschitz");
        }
        const int L=(d-3)/2, final=L%2;
        Matrix regular[2]={transitions(0,h.odd,h.even),transitions(1,h.even,h.odd)};
        Matrix last=transitions(1-final,h.from(L-2,L),h.last);

        // Hypotenuse. s holds current NE phase, predecessor SW phase,
        // and two bits on the predecessor's outgoing chain ports.
        Costs suffix;
        suffix.fill(inf);
        for (int s=0;s<16;++s) if (bit(s,2)) {
            for (unsigned phase : {0u,255u}) {
                auto z=chain::transform(final,phase,bit(s,3),1);
                int cost=dist(s%4,pair(z,final))+(2*final-1)*h.last[pair(z,1-final)];
                suffix[s]=std::min(suffix[s],cost);
            }
        }
        int total=final ? -h.last[0] : h.last[3];
        // One real leg starts a chain at each t. All chains ending in
        // the same row share a suffix recurrence.
        for (int t=L;t>=0;--t) {
            int c=t%2, best=inf;
            for (int m : {0,1}) {
                int external=t ? (c ? h.from(t-2,L)[2+m] : -h.from(t-2,L)[1-m]) : m;
                for (int n : {0,1}) for (int x : {0,1}) {
                    auto z=chain::transform(1-c,255*x,1,n);
                    int s=state(m,n,pair(z,5-c));
                    int v=(x^m)+(x^n)+external+suffix[s];
                    best=std::min(best,v);
                }
            }
            total+=best;
            if (!t) break;
            const auto& mat=(t==L ? last : regular[1-c]);
            Costs prev;
            prev.fill(inf);
            for (int s=0;s<16;++s) for (int j=0;j<16;++j)
                prev[s]=std::min(prev[s],mat[s][j]+suffix[j]);
            suffix=prev;
        }
        return total;
    }
};
} // namespace dual

namespace labels {
using dd::Geometry;
using dd::Toll;

// Two packings of odd logicals. Label i and label j both meet this
// data site unless they coincide, when the two incidences cancel.
struct Cover {
    using Pair = std::array<int,2>;
    int d, span;
    std::array<std::vector<Pair>,2> tags;
    std::array<std::vector<int>,2> sizes;
    bool valid = true;

    explicit Cover(const Geometry& g) :
        d(int(std::count(g.logical.begin(),g.logical.end(),true))),span(2*d+1) {
        auto floor10 = [](int a) { return a/10-(a%10 < 0); };
        for (int v : {0,1}) {
            sizes[v].resize(span);
            tags[v].reserve(g.xy.size());
            for (auto [x,y] : g.xy) {
                int u = x+y+5, b = 1-floor10(u);
                int i = floor10(x-y)+d;
                int j = ((b&1) ? -b-1 : b+1)+d-((u-10*floor10(u) <= 5)^v);
                if (i < 0 || j < 0 || i >= span || j >= span) { valid=false; return; }
                tags[v].push_back({i,j});
                if (i != j) { ++sizes[v][i]; ++sizes[v][j]; }
            }
            int total = 0;
            for (int n : sizes[v]) {
                if (n && !(n&1)) { valid=false; return; }
                total += n > 0;
            }
            if (total != d+1) { valid=false; return; }
            // An odd support with zero syndrome is the all-ones vector
            // plus a sum of checks by the rank lemma in chain.tex.
            std::vector<int> parity(span);
            for (auto& f : g.faces) {
                for (int q : f.q) for (int j : tags[v][q]) parity[j] ^= 1;
                for (int q : f.q) for (int j : tags[v][q])
                    if (parity[j]) { valid=false; return; }
            }
        }
    }
};

struct Equality {
    struct Move {
        std::array<int,10> bits{};
        std::array<int,24> tags{};
        int nbits = 0, ntags = 0;
        int owner = 0;
    };
    const Geometry& g;
    const Cover& cover;
    std::vector<Move> moves;
    std::vector<std::vector<int>> incident, labelled;
    std::vector<int> unsatisfied, where, banned;
    std::vector<unsigned char> used, chosen;
    size_t calls = 0, limit;
    int available;
    explicit Equality(const Geometry& g, const Cover& cover, size_t limit) :
       g(g),cover(cover),incident(g.faces.size()),labelled(cover.span),
       where(g.faces.size(),-1),used(2*cover.span),chosen(g.xy.size()+g.faces.size()),
       limit(limit),available(cover.d+1) {}

    // Cancel repeated coordinates in a short XOR list.
    template <size_t n>
    static void toggle(std::array<int,n>& ids,int& count,int j) {
        for (int i=0; i<count; ++i) if (ids[i]==j) { ids[i]=ids[--count];return; }
        dd::require(count<int(n),"label neighbourhood too large");
        ids[count++]=j;
    }
    void add(const Move& m) {
        int i = int(moves.size());
        moves.push_back(m);
        for (int k=0; k<m.nbits; ++k) incident[m.bits[k]].push_back(i);
        for (int k=0; k<m.ntags/2; ++k) labelled[m.tags[k]].push_back(i);
    }
    // Return false if any reduced mask violates a capacity inequality.
    // If equality is needed, also list all moves tight in both covers.
    bool prepare(const Toll& raw, bool equality) {
        auto t=dd::data_closure(raw);
        std::vector<int> allowed;
        for (unsigned a=1; a<128; ++a) {
            if (!t[a]) return false;
            bool skip=t[a]>=std::min(std::popcount(a),8-std::popcount(a));
            for (unsigned k=1; k<256; k<<=1) if (t[a^k]<t[a]) skip=true;
            if (!skip) allowed.push_back(a);
        }
        for (int b : g.blocks) {
            const auto& f=g.faces[b];
            for (unsigned a : allowed) {
                Move m; m.owner=b;
                bool tight=true;
                for (int v : {0,1}) {
                    int start=m.ntags;
                    for (unsigned e=a;e;e&=e-1) {
                        int q=f.q[std::countr_zero(e)];
                        for (int z : cover.tags[v][q])
                            toggle(m.tags,m.ntags,v*cover.span+z);
                    }
                    int weight=m.ntags-start;
                    if (weight>2*t[a]) return false;
                    if (weight!=2*t[a]) tight=false;
                }
                if (equality && tight) {
                    for (unsigned e=a;e;e&=e-1)
                        for (int j : g.incident[f.q[std::countr_zero(e)]])
                            toggle(m.bits,m.nbits,j);
                    add(m);
                }
            }
        }
        if (!equality) return true;
        for (int q=0; q<int(g.xy.size()); ++q) {
            Move m; m.owner=int(g.faces.size())+q;
            for (int v : {0,1}) for (int j : cover.tags[v][q])
                toggle(m.tags,m.ntags,v*cover.span+j);
            if (m.ntags!=4) continue;
            for (int f : g.incident[q]) m.bits[m.nbits++]=f;
            add(m);
        }
        banned.assign(moves.size(),-1);
        return true;
    }

    bool free(int i) const {
        const auto& m=moves[i];
        if (banned[i]>=0 || chosen[m.owner]) return false;
        for (int j=0; j<m.ntags; ++j) if (used[m.tags[j]]) return false;
        return true;
    }
    void apply(const Move& m, int on) {
        available += (on?-1:1)*(m.ntags/2);
        chosen[m.owner]=on;
        for(int j=0;j<m.ntags;++j) used[m.tags[j]]=on;
        for(int j=0;j<m.nbits;++j) {
            int f=m.bits[j];
            if(where[f]<0) { where[f]=int(unsatisfied.size());unsatisfied.push_back(f); }
            else {
                int i=where[f],last=unsatisfied.back();
                where[last]=i; unsatisfied[i]=last; unsatisfied.pop_back(); where[f]=-1;
            }
        }
    }
    bool possible(int depth=0) {
        if (++calls>limit) throw dd::BudgetExceeded{};
        if (!available) return unsatisfied.empty();
        const std::vector<int>* pivot=nullptr;
        int best=0x7fffffff;
        if (unsatisfied.empty()) {
            for (int j=0; j<cover.span; ++j) {
                if (!cover.sizes[0][j] || used[j]) continue;
                if (int(labelled[j].size())<best) { best=int(labelled[j].size());pivot=&labelled[j]; }
            }
        } else {
            for (int j : unsatisfied) {
                int n=0;
                for (int i : incident[j]) if (free(i) && ++n>=best) break;
                if (!n) return false;
                if (n<best) { best=n;pivot=&incident[j]; }
            }
        }
        dd::require(pivot,"missing label");
        for (int i : *pivot) if (free(i)) {
            apply(moves[i],1);
            if (possible(depth+1)) return true;
            apply(moves[i],0);
            banned[i]=depth;
        }
        for (int i : *pivot) if (banned[i]==depth) banned[i]=-1;
        return false;
    }
};

// Prove a supplied feasible upper bound, or abstain. The cost charged
// to each label is at least one in any logical error. Equality requires
// saturating every selected move with disjoint labels in both covers.
inline bool certify(const Geometry& g,const Cover& cover,const Toll& raw,int upper,
                    size_t& calls,size_t limit=2000000) {
    calls=0;
    if (!cover.valid || raw.front()!=0) return false;
    int gap=upper-(cover.d+1)/2;
    if (gap<0 || gap>1 || (gap && cover.d>1023)) return false;
    Equality test(g,cover,limit);
    if (!test.prepare(raw,gap!=0)) return false;
    if (!gap) return true;
    bool found=true;
    try { found=test.possible(); }
    catch (const dd::BudgetExceeded&) {}
    calls=test.calls;
    return !found;
}
} // namespace labels

namespace dual {
// Induced problem. Every kept block has all its sites; every check
// incident to a kept site remains, with its global parity convention.
inline dd::Geometry restrict_patch(const dd::Geometry& g,int radius, int side=0) {
    dd::Geometry out(5);
    out.xy.clear(); out.incident.clear(); out.logical.clear();
    out.blocks.clear(); out.faces.clear();
    std::vector<int> id(g.faces.size(),-1), qmap(g.xy.size(),-1);
    for (int q=0;q<int(g.xy.size());++q) {
        auto [x,y]=g.xy[q];
        if (!((side!=1 && x>=-radius)||(side!=2 && y>=-radius))) continue;
        int j=int(out.xy.size());
        qmap[q]=j;
        out.xy.emplace_back(x,y);
        out.logical.push_back(g.logical[q]);
        auto& row=out.incident.emplace_back();
        for (int f:g.incident[q]) {
            if (id[f]<0) {
                id[f]=int(out.faces.size());
                out.faces.push_back({{},-1,g.faces[f].order});
            }
            row.push_back(id[f]);
            out.faces[id[f]].q.push_back(j);
        }
    }
    for (int f:g.blocks) if (id[f]>=0 && out.faces[id[f]].q.size()==8) {
        auto& b=out.faces[id[f]];
        b.type=g.faces[f].type;
        for (int j=0;j<8;++j) {
            b.q[j]=qmap[g.faces[f].q[j]];
            dd::require(b.q[j]>=0,"incomplete strip block");
        }
        out.blocks.push_back(id[f]);
    }
    return out;
}
}

enum class Method { None, Chain, Labels, Slack };
struct Evidence {
    Method method=Method::None;
    dd::BoundedResult result{};
    int lower=0;
    size_t calls=0;
    explicit operator bool() const { return method!=Method::None; }
};

struct Context {
    const dd::Geometry& g;
    labels::Cover cover;
    dd::Geometry legs, top, right;

    explicit Context(const dd::Geometry& g) :
        g(g),cover(g),legs(dual::restrict_patch(g,5)),
        top(dual::restrict_patch(g,15,1)),right(dual::restrict_patch(g,15,2)) {}

    // Set profile_distance only when a verified profile lower bound is
    // already available. The other two methods do not depend on it.
    Evidence try_exact(const dd::Toll& t,int profile_distance=0,size_t budget=2000000) const {
        Evidence out;
        const int d=cover.d;
        auto restrict_to=[&](const dd::Geometry& strip) {
            dd::Plan plan(strip,dd::Moves::Minimal,false,&t);
            size_t limit=2048*size_t(plan.width);
            return dd::BoundedResult{dd::evaluate(plan,dd::NoAudit{},limit),false,limit};
        };
        try {
            auto r=restrict_to(legs);
            dual::ChainLower score(t);
            using namespace dual;
            constexpr Potentials cuts[]={
                {first,first,sum},{second,second,sum},{either,both,either},
                {either,both,both},{sum,sum,sum},{sum,both,sum},{both,sum,sum},
                {first,sum,sum},{sum,first,sum},{second,sum,sum},{sum,second,sum},
                {sum,both,both},{both,sum,both}
            };
            for (const auto& p : cuts) {
                out.lower=std::max(out.lower,score.bound(d,p));
                if (out.lower==r.distance) return {Method::Chain,r,out.lower,0};
            }
            dd::require(out.lower<=r.distance,"inconsistent bounds");
            if (profile_distance>0 && dd::tight_bound(g,t,profile_distance,r.distance))
                return {Method::Slack,r,r.distance,0};
            if (labels::certify(g,cover,t,r.distance,out.calls,budget))
                return {Method::Labels,r,r.distance,out.calls};
            // Extend a strip by one row only if the lower bound is close.
            if (out.lower>=r.distance-1 && out.lower>=(d+1)/2) {
                for (const auto* strip : {&top,&right}) {
                    auto wider=restrict_to(*strip);
                    if (wider.distance==out.lower) return {Method::Chain,wider,out.lower,out.calls};
                }
            }
        } catch (const dd::BudgetExceeded&) {
            // No verdict.
        }
        return out;
    }
};
} // namespace optional_bounds
