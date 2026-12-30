// Standalone exhaustive suffix-fault audit. No project imports or linked libraries.
// Build with c++ -std=c++20 -O3 twentyone.cpp -o twentyone and run with one output directory.
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

using namespace std;
using U = uint64_t;
using Cost = array<uint8_t,128>;
static void require(bool ok, const char* why) { if (!ok) throw runtime_error(why); }
static double elapsed(chrono::steady_clock::time_point a) {
    return chrono::duration<double>(chrono::steady_clock::now()-a).count();
}

// The 40 sets of fault locations in order of cardinality then lexicographically.
static vector<vector<int>> cases() {
    vector<vector<int>> out;
    for (int i=2;i<=10;++i) out.push_back({i});
    for (int i=2;i<=10;++i) for (int j=i+3;j<=10;++j) out.push_back({i,j});
    for (int i=2;i<=10;++i) for (int j=i+3;j<=10;++j)
        for (int k=j+3;k<=10;++k) out.push_back({i,j,k});
    require(out.size()==40,"test count");
    return out;
}
const auto tests=cases();
static string tuple_str(int i) {
    string s;
    for (int k:tests[i]) { if(!s.empty())s+="-";s+=to_string(k); }
    return s;
}
static vector<string> placements() {
    vector<string> ps;
    string s="1122DDDDDDDD";
    do {
        auto a=s.find('1'),b=s.find('2');
        if(a<b && s.find('D',a)<s.rfind('1') && s.find('D',b)<s.rfind('2')) ps.push_back(s);
    } while(next_permutation(s.begin(),s.end()));
    require(ps.size()==954,"placement count");
    return ps;
}
static vector<string> orders() {
    vector<string> out;
    string pi="01234567";
    do { out.push_back(pi); } while(next_permutation(pi.begin(),pi.end()));
    require(out.size()==40320,"order count");
    return out;
}
const auto ps=placements(), perms=orders();

// T9: the admissible quadruples come from the four-subsets of A
// and their complements, with the tau and rho images as appropriate.
static array<int,256> thresholds(int d) {
    array<int,256> need{};
    for(int mirror=0;mirror<=int(d>=7);++mirror)
        for(int swap=0;swap<=int(mirror?d>=9:d>=7);++swap)
            for(int skip:{0,1,2,4,6}) {
                unsigned y=0;
                for(int k:{0,1,2,4,6})if(k!=skip) {
                    int j=(swap && k==6)?7:k;
                    y|=1u<<(j^mirror);
                }
                for(unsigned e=0;e<256;++e){
                    int v=2*popcount(e&y)-popcount(e);
                    need[e]=max(need[e],abs(v));
                }
            }
    for(int e=0;e<256;++e)require(need[e]==need[e^255],"complement symmetry");
    return need;
}

struct Option { int pattern,price; };
// For a toggle at i, all targets at i..11 acquire X. A second
// toggle cancels targets past it. Reset each raised flag at unit cost.
static Option local(const string& s, int k) {
    unsigned errors=0,flags=0,bit=1;
    bool x=false;
    for(int i=0;i<12;++i) {
        if(find(tests[k].begin(),tests[k].end(),i)!=tests[k].end()) x=!x;
        if(s[i]=='D'){
            if(x) errors|=bit;
            bit<<=1;
        } else if(x)flags^=1u<<(s[i]-'1');
    }
    return {int(errors>=128?errors^255:errors),int(tests[k].size())+popcount(flags)};
}
static vector<unsigned> original_sets() {
    vector<unsigned> out;
    for(unsigned m=0;m<4096;++m)if(popcount(m)<=3)out.push_back(m);
    require(out.size()==299,"original set count");
    return out;
}
const auto originals=original_sets();
static string locations(unsigned m) {
    string s;
    while(m){if(!s.empty())s+="-";s+=to_string(countr_zero(m));m&=m-1;}
    return s;
}
static unsigned word(int k){
    unsigned m=0;for(auto i:tests[k])m|=1u<<i;return m;
}
// Independent check of the selected witnesses. Work with the actual
// octagon labels and all 299 toggle sets. Neither symmetry nor dominance
// is used here.
static vector<unsigned> failures(const string& p,const string& pi,const array<int,256>& need) {
    unsigned effect[12]={},suffix=0;
    int j=8;
    for(int i=11;i>=0;--i) {
        int target=p[i]=='D'?pi[--j]-'0':8+p[i]-'1';
        suffix^=1u<<target;
        effect[i]=suffix;
    }
    vector<unsigned> violations;
    for(unsigned m:originals){
        unsigned image=0;
        for(unsigned b=m;b;b&=b-1)image^=effect[countr_zero(b)];
        if(popcount(m)+popcount(image>>8)<need[image&255])
            violations.push_back(m);
    }
    return violations;
}
struct Stat {
    int count=0, pid=-1,rank=-1;
};
struct Sweep {
    int d;
    unordered_map<U,Stat> hist;
    vector<int> class_of, multiplicity, representative;
    vector<U> masks;
    explicit Sweep(int d):d(d) {
        auto time0=chrono::steady_clock::now();
        auto need=thresholds(d);
        // Deduplicate orders only by equality of all 128 independent
        // thresholds. Keep their multiplicity and original rank for expansion.
        map<Cost,int> ids;
        array<vector<uint8_t>,128> by_pattern;
        for(int r=0;r<40320;++r) {
            Cost t{};
            array<uint8_t,128> image{};
            for(unsigned a=1;a<128;++a) {
                image[a]=image[a&(a-1)]|(1u<<(perms[r][countr_zero(a)]-'0'));
                t[a]=uint8_t(need[image[a]]);
            }
            auto [it,fresh]=ids.emplace(t,int(ids.size()));
            if(fresh){
                multiplicity.push_back(0);
                representative.push_back(r);
                for(int i=0;i<128;++i)by_pattern[i].push_back(t[i]);
            }
            class_of.push_back(it->second);
            ++multiplicity[it->second];
        }
        size_t n=ids.size();
        masks.resize(ps.size()*n);
        auto start=chrono::steady_clock::now();
        for(int pid=0;pid<int(ps.size());++pid) {
            U* row=masks.data()+n*pid;
            for(int k=0;k<40;++k) {
                auto [a,c]=local(ps[pid],k);
                int w=popcount(unsigned(a));
                if(c>=min(w,8-w))continue;
                const auto& t=by_pattern[a];
                for(size_t i=0;i<n;++i) row[i]|=U(c<t[i])<<k;
            }
            for(size_t i=0;i<n;++i){
                auto& s=hist[row[i]];
                if(!s.count){s.pid=pid;s.rank=representative[i];}
                s.count+=multiplicity[i];
            }
        }
        printf("d%d groups=%zu signatures=%zu valid=%d seconds=%.5f incl_setup=%.5f\n",d,n,hist.size(),hist.at(0).count,elapsed(start),elapsed(time0));
        int total=0;
        for(auto& [m,s]:hist)total+=s.count;
        require(total==954*40320,"lost schedules");
    }
    void report(const string& path) const {
        ofstream out(path+"/d"+to_string(d)+"_masks.tsv");
        out<<"mask_hex\tcount\tplacement_id\trank\tplacement\tpi\n";
        vector<U> keys;
        for(auto& [m,s]:hist)keys.push_back(m);
        sort(keys.begin(),keys.end());
        for(U m:keys){
            auto& s=hist.at(m);
            out<<hex<<m<<dec<<'\t'<<s.count<<'\t'<<s.pid<<'\t'<<s.rank<<'\t'<<ps[s.pid]<<'\t'<<perms[s.rank]<<'\n';
        }
        out.close();require(out.good(),"write masks");
        U forced=0;
        for(int k=0;k<40;++k) {
            auto it=hist.find(U(1)<<k);
            if(it!=hist.end())forced|=U(1)<<k;
        }
        printf("mandatory %.10llx (%d), missing ",(unsigned long long)forced,popcount(forced));
        for(int k=0;k<40;++k)if(!(forced>>k&1))printf("%s ",tuple_str(k).c_str());
        printf("\n");
        int n=0; for(U k:keys)n+=k!=0 && !(k&forced); printf("residual %d\n",n);
    }
    U witnesses(const string& path) const {
        const auto need=thresholds(d);
        U forced=0;
        for(int k=0;k<40;++k)if(hist.contains(U(1)<<k))forced|=U(1)<<k;
        for(auto& [m,s]:hist)require(m==0 || (m&forced),"singleton lower bound not tight");
        vector<vector<unsigned>> best(40);
        vector<Stat> sample(40);
        vector<int> isolated(40);
        for(int pid=0;pid<int(ps.size());++pid) {
            const U* row=masks.data()+multiplicity.size()*pid;
            for(size_t i=0;i<multiplicity.size();++i)if(has_single_bit(row[i])) {
                int k=countr_zero(row[i]),r=representative[i];
                auto v=failures(ps[pid],perms[r],need);
                require(find(v.begin(),v.end(),word(k))!=v.end(),"missing singleton");
                if(v.size()==1)isolated[k]+=multiplicity[i];
                if(best[k].empty() || best[k].size()>v.size()){
                    best[k]=v;
                    sample[k]={0,pid,r};
                }
            }
        }
        ofstream out(path+"/d"+to_string(d)+"_witnesses.tsv");
        out<<"bit\tpositions\tmandatory\tcount\tunique_40\tunique_299\tplacement_id\trank\tplacement\tpi\ttriggered_299\n";
        array<int,4096> used{};
        int single=0,overlap=0;
        for(int k=0;k<40;++k){
            int n=0;
            for(auto& [m,s]:hist)if(m>>k&1)n+=s.count;
            out<<k<<'\t'<<tuple_str(k)<<'\t'<<((forced>>k)&1)<<'\t'<<n;
            if(!(forced>>k&1)){out<<"\t0\t0\t\t\t\t\t\n";continue;}
            int pid=sample[k].pid,r=sample[k].rank;
            out<<'\t'<<hist.at(U(1)<<k).count<<'\t'<<isolated[k]<<'\t'<<pid<<'\t'<<r<<'\t'<<ps[pid]<<'\t'<<perms[r]<<'\t';
            single+=best[k].size()==1;
            for(size_t i=0;i<best[k].size();++i){
                if(i)out<<',';
                out<<locations(best[k][i]);
                overlap+=used[best[k][i]]++!=0;
            }
            out<<'\n';
        }
        out.close();require(out.good(),"witnesses file");
        printf("d%d isolated_full=%d overlap=%d\n",d,single,overlap);
        require(single==popcount(forced) && !overlap,"incomplete lower bound");
        return forced;
    }
    // An independent suffix-XOR construction for every toggle set of
    // size 0, 1, 2 or 3. Count all violations and verify the complete
    // 40-bit signatures as well as the proposed reduced verdict.
    void compare_full(U reduced) const {
        array<int,4096> index;
        index.fill(-1);
        for(int k=0;k<40;++k)index[word(k)]=k;
        auto start=chrono::steady_clock::now();
        size_t n=multiplicity.size();
        vector<uint16_t> full(n);
        vector<U> direct(n);
        auto need=thresholds(d);
        array<vector<uint8_t>,256> prices;
        for(unsigned a=0;a<256;++a) {
            for(int r:representative) {
                unsigned e=0;
                for(int i=0;i<8;++i)if(a>>i&1)e|=1u<<(perms[r][i]-'0');
                prices[a].push_back(uint8_t(need[e]));
            }
        }
        for(int pid=0;pid<int(ps.size());++pid) {
            const U* row=masks.data()+n*pid;
            const auto& p=ps[pid];
            unsigned effect[12]={},suffix=0;
            int j=8;
            for(int i=11;i>=0;--i) {
                int target=p[i]=='D'?--j:8+p[i]-'1';
                suffix^=1u<<target;
                effect[i]=suffix;
            }
            fill(direct.begin(),direct.end(),0);
            fill(full.begin(),full.end(),0);
            for(unsigned m:originals){
                unsigned image=0;
                for(unsigned b=m;b;b&=b-1)image^=effect[countr_zero(b)];
                uint8_t c=uint8_t(popcount(m)+popcount(image>>8));
                const auto& t=prices[image&255];
                for(size_t i=0;i<n;++i)full[i]+=c<t[i];
                if(index[m]<0)continue;
                for(size_t i=0;i<n;++i)direct[i]|=U(c<t[i])<<index[m];
            }
            for(size_t i=0;i<n;++i) {
                require(direct[i]==row[i],"mismatched 40-bit signature");
                require(bool(full[i])==bool(row[i]&reduced),"299/21 disagreement");
            }
        }
        printf("d%d 299 vs 40 vs 21 OK %.5fs\n",d,elapsed(start));
    }
    void shared(const string& path) const {
        require(d==9,"use largest distance");
        const auto t5=thresholds(5), t7=thresholds(7),t9=thresholds(9);
        vector<vector<int>> members(multiplicity.size());
        for(int r=0;r<40320;++r)members[class_of[r]].push_back(r);
        array<Stat,40> all{};
        int n=0;
        for(int pid=0;pid<int(ps.size());++pid) {
            const U* row=masks.data()+multiplicity.size()*pid;
            for(size_t i=0;i<multiplicity.size();++i)if(has_single_bit(row[i])) {
                int k=countr_zero(row[i]);
                if(all[k].count)continue;
                vector<unsigned> wanted{word(k)};
                if(failures(ps[pid],perms[representative[i]],t9)!=wanted)continue;
                for(int r:members[i])if(failures(ps[pid],perms[r],t5)==wanted){
                    require(failures(ps[pid],perms[r],t7)==wanted,"D7 witness");
                    require(failures(ps[pid],perms[r],t9)==wanted,"D9 witness");
                    all[k]={1,pid,r};++n;break;
                }
            }
        }
        ofstream out(path+"/common_witnesses.tsv");
        out<<"bit\tpositions\tplacement_id\trank\tplacement\tpi\n";
        for(int k=0;k<40;++k)if(all[k].count){
            auto [count,pid,r]=all[k];
            out<<k<<'\t'<<tuple_str(k)<<'\t'<<pid<<'\t'<<r<<'\t'<<ps[pid]<<'\t'<<perms[r]<<'\n';
        }
        out.close();require(out.good(),"common witnesses file");
        require(n==21,"common witness count");
        printf("%d common witnesses\n",n);
    }
    void emit(const string& path,U mask) const {
        ofstream out(path+"/d"+to_string(d)+"_valid.txt",ios::binary);
        int count=0;
        for(int pid=0;pid<int(ps.size());++pid) {
            const U* row=masks.data()+multiplicity.size()*pid;
            bool any=false;
            for(size_t i=0;i<multiplicity.size();++i){
                require(bool(row[i]&mask)==bool(row[i]),"uncovered order");
                any|=!(row[i]&mask);
            }
            if(!any)continue;
            for(int r=0;r<40320;++r)if(!(row[class_of[r]]&mask)){
                out<<ps[pid]<<' '<<perms[r]<<'\n';
                ++count;
            }
        }
        out.close();require(out.good() && count==hist.at(0).count,"write list");
    }
};
int main(int argc,char**argv){
    if(argc!=2)return 2;
    U common=0, parity=0;
    for(int k=0;k<40;++k)if(popcount(word(k)&0x555u)%2)parity|=U(1)<<k;
    require(popcount(parity)==21,"parity count");
    for(int k=0;k<40;++k)if(!(parity>>k&1)){
        bool neighbor=false;
        for(int j=0;j<40;++j)if(parity>>j&1){
            unsigned diff=word(k)^word(j);
            if(popcount(diff)==2 && (diff & (diff>>1))) neighbor=true;
        }
        require(neighbor,"no parity witness");
    }
    for(int d:{5,7,9}) {
        Sweep s(d);
        s.report(argv[1]);
        U reduced=s.witnesses(argv[1]);
        require(!common || common==reduced,"no common solution");
        require(parity==reduced,"parity test mismatch");
        common=reduced;
        s.compare_full(reduced);
        s.emit(argv[1],reduced);
        if(d==9)s.shared(argv[1]);
    }
}
