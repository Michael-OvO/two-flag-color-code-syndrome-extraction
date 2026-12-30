// Independently check the chain bookkeeping against dd::Geometry. All
// data sites must appear exactly once, all signs and endpoint bits are
// checked on the original supports, and all dropped penalties are accounted for.
#include "../../twoflag/cpp/extra_weight_bounds.hpp"
using namespace optional_bounds;
#include <random>
#include <cstdio>
using dd::require;
using dual::ChainLower;
using dual::Potentials;
using Coord = std::pair<int,int>;
struct Patch {
    int d, L;
    dd::Geometry g;
    std::map<Coord,int> qids, squares, octagons;
    explicit Patch(int d) : d(d),L((d-3)/2),g(d) {
        int k=0;
        for (auto xy:g.xy) qids[xy]=k++;
        k=0;
        for (int a=0;a<=L;++a) for (int b=0;b<=L-a;++b) {
            octagons[{a,b}]=k++;
            squares[{a,b}]=k++;
        }
        for (int b=0;b<=L;b+=2) octagons[{-1,b}]=k++;
        for (int a=1;a<=L;a+=2) octagons[{a,-1}]=k++;
        require(k==int(g.faces.size()),"counts");
    }
    size_t trial(std::mt19937& rng,const Potentials& h) const {
        dd::Toll t{};
        for (int e=1;e<256;++e) t[e]=1+rng()%7;
        ChainLower test(t);
        std::vector<int> x(g.faces.size()), mask(x.size()), price(x.size());
        auto error=g.logical;
        for (int f=0;f<int(x.size());++f) {
            x[f]=rng()%2;
            if (g.faces[f].type>=0) {
                auto pick=test.allowed[rng()%test.allowed.size()];
                mask[f]=pick.bits;
                price[f]=pick.price;
            }
            for (int i=0;i<int(g.faces[f].q.size());++i) {
                int q=g.faces[f].q[i];
                error[q]=error[q]^x[f]^((mask[f]>>i)&1);
            }
        }
        auto sq=[&](int a,int b) {
            auto it=squares.find({a,b});
            return it==squares.end()?1:x[it->second];
        };
        auto oct=[&](int a,int b) {
            auto it=octagons.find({a,b});
            int e=it==octagons.end()?0:mask[it->second]^(255*x[it->second]);
            return chain::transform((a+b)&1,e,sq(a,b),sq(a+1,b+1));
        };
        auto pair=ChainLower::pair;
        std::vector<int> visits(g.xy.size());
        auto reserve=[&](int a,int b,int j,int v) {
            constexpr int dx[]={5,2,5,-2,2,-5,-2,-5};
            constexpr int dy[]={2,5,-2,5,-5,2,-5,-2};
            int q=qids.at({-10*a+dx[j],-10*b+dy[j]});
            require(!(visits[q]++),"repeated site");
            require(v==error[q],"wrong site parity");
        };
        int assignment=std::accumulate(price.begin(),price.end(),int(std::count(error.begin(),error.end(),true)));
        int separated=(L%2)?-h.last[0]:h.last[3];
        for (int r=0;r<=L;++r) {
            int c=r%2, a=c?r:-1,b=c?-1:r;
            int leg=x[octagons.at({a,b})],p=pair(oct(a,b),5-c);
            int m=sq(std::max(a,0),std::max(b,0)), n=sq(a+1,b+1);
            reserve(a,b,3-c,leg^m);
            reserve(a,b,6+c,leg^n);
            if (!r) reserve(-1,-1,7,m);
            separated+=(leg^m)+(leg^n)+(r ? (c?h.from(r-2,L)[2+m]:-h.from(r-2,L)[1-m]) : m);
            a=std::max(a,0); b=std::max(b,0);
            for (int k=r;k<=L;++k) {
                c=k%2;
                int f=octagons.at({a,b}),z=oct(a,b);
                int e=p^pair(z,c);
                reserve(a,b,c,e>>1);
                reserve(a,b,c+2,e&1);
                separated+=price[f]+std::popcount(unsigned(e))+(2*c-1)*h.from(k-1,L)[pair(z,1-c)];
                if (k<L) separated+=(2*c-1)*h.from(k,L)[pair(z,5-c)];
                p=pair(z,4+c);
                a+=c;b+=1-c;
            }
        }
        int dropped=0;
        for (int r=0;r<=L;++r) for (int a=0;a<=r;++a) {
            int b=r-a,c=r%2;
            int v=pair(oct(a,b),1-c),u=pair(oct(a-c,b-(1-c)),4+c);
            reserve(a,b,1-c,(u^v)>>1); reserve(a,b,3-c,(u^v)&1);
            auto& f=h.from(r-1,L);
            int delta=ChainLower::dist(v,u)-(2*c-1)*(f[v]-f[u]);
            require(delta>=0,"violates Lipschitz inequality");
            dropped+=delta;
        }
        require(std::count(visits.begin(),visits.end(),1)==int(visits.size()),"missing sites");
        require(assignment==separated+dropped,"bad decomposition");
        require(test.bound(d,h)<=separated,"lost feasible chain path");
        return visits.size();
    }
};
int main() {
    std::mt19937 rng(9933445);
    std::vector<dual::H> choices;
    for (int a=-1;a<=1;++a) for (int b=-1;b<=1;++b)
        for (int z=std::max(a,b)-1;z<=std::min(a,b)+1;++z)
            choices.push_back({0,a,b,z});
    auto pick=[&]() { return choices[rng()%choices.size()]; };
    size_t sites=0,n=0;
    for (int d=5;d<=31;d+=2) {
        Patch p(d);
        for (int step=0;step<300;++step) {
            sites+=p.trial(rng,{pick(),pick(),pick()});++n;
        }
    }
    std::printf("%zu assignments, %zu verified data sites\n",n,sites);
}
