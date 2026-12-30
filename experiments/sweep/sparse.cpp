// Exact sparse counterexample search for SUB, independent of the frontier DP.
// Build from the repository root with -std=c++20 -O3 -Itwoflag/cpp.
#include "frontier_dd.hpp"
#include <array>
#include <bit>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <string>
#include <vector>
#include <sys/resource.h>

namespace sparse {
using dd::require;
using Word = std::uint64_t;

#ifndef MAX_DISTANCE
#define MAX_DISTANCE 17
#endif
constexpr int limit = MAX_DISTANCE;
constexpr int layers = (limit-3)/2;
constexpr int qubits = (limit*limit+2*limit-1)/2;
constexpr int checks = (qubits-1)/2;
constexpr int events = qubits+30*layers*(layers+1)/2;

template<int N>
struct Bits {
    std::array<Word,(N+63)/64> word{};
    void set(int b) { word[b/64] |= Word(1) << (b%64); }
    void toggle(int b) { word[b/64] ^= Word(1) << (b%64); }
    bool has(int b) const { return (word[b/64] >> (b%64)) & 1; }
    Bits operator^(const Bits& x) const {
        Bits z;
        for (size_t i = 0; i < word.size(); ++i) z.word[i] = word[i] ^ x.word[i];
        return z;
    }
    bool empty() const {
        for (Word x : word) if (x) return false;
        return true;
    }
    bool operator==(const Bits&) const = default;
};
using Key = Bits<checks+3>;
using Mask = Bits<events>;
struct Event {
    int owner; // -1 for data, otherwise an octagon index
    int label; // qubit for data, local three-bit mask for octagons
    Key key;
};
struct Pair { int a,b,next; };

struct Search {
    std::vector<Event> moves;
    std::vector<Mask> incompatible, flips;
    std::vector<Key> overlap;
    std::vector<Pair> pairs;
    std::vector<int> index;
    std::vector<int> witness;
    Key logical, control;
    int d, r, charged, words;
    long long secondary = 0;
    std::uint64_t visits = 0;
    explicit Search(int distance, bool uniform) : d(distance) {
        require(d >= 5 && d <= limit && d%2, "unsupported d, compile with larger MAX_DISTANCE");
        const dd::Geometry g(d);
        r = int(g.faces.size());
        // The extra checks are parity XOR the syndrome components of
        // one color. Together with the real syndrome they encode exactly
        // the ordinary key, and in this basis only boundary events touch them.
        std::vector<int> color(r);
        for (int f = 0; f < r; ++f) {
            // The coordinates of a square average to 5 mod 10 on both axes.
            auto order = g.faces[f].order;
            int x = order.first - order.second;
            int y = order.first + order.second;
            if (std::abs(x)%160 == 80 && std::abs(y)%160 == 80) color[f] = 2;
            else {
                // A half octagon has the color of its complete parent.
                auto round10 = [](int t) {return (t + (t<0 ? -80 : 80))/160;};
                color[f] = (round10(x)+round10(y))&1;
            }
        }
        std::vector<Key> data(g.xy.size());
        std::vector<int> order(g.xy.size());
        std::iota(order.begin(),order.end(),0);
        std::sort(order.begin(),order.end(),[&](int i,int j) {
            auto [x,y] = g.xy[i]; auto [u,v] = g.xy[j];
            return std::pair{x+y,x} > std::pair{u+v,u};
        });
        for (int c = 0; c < 3; ++c) logical.set(r+c);
        for (int q : order) {
            Key v = logical;
            for (int f : g.incident[q]) { v.set(f); v.toggle(r+color[f]); }
            data[q] = v;
            moves.push_back({-1,q,v});
        }
        charged = g.blocks[g.blocks.size()/2];
        auto table = dd::profiles();
        dd::Toll maximum{};
        if (uniform)
            for (int j : g.blocks)
                for (int e = 0; e < 256; ++e)
                    maximum[e] = std::max(maximum[e],table[g.faces[j].type][e]);
        for (int b : g.blocks) {
            auto& face = g.faces[b];
            const auto& t = uniform ? maximum : table[face.type];
            std::array<Key,256> key{};
            std::vector<int> basis;
            for (unsigned e = 1; e < 256; ++e) {
                key[e] = key[e & (e-1)] ^ data[face.q[std::countr_zero(e)]];
                if (std::popcount(e)==3 && t[e]==1) {
                    basis.push_back(int(e));
                    moves.push_back({b,int(e),key[e]});
                }
            }
            require(key[255].empty(), "bad block key");
            auto mu = [](unsigned m){return std::min(std::popcount(m),8-std::popcount(m));};
            for (unsigned e = 0; e < 256; ++e) {
                int cost = mu(e);
                for (int h : basis) cost = std::min(cost,1+mu(e^h));
                require(cost == t[e],"one-triple formula failed");
            }
            if (b==charged) {
                const auto& local=table[face.type];
                int e = int(std::find(local.begin(),local.end(),4)-local.begin());
                require(e<256,"missing negative control");
                control = key[e];
            }
        }
        int n = int(moves.size());
        require(n<=events,"too many events");
        words = (n+63)/64;
        flips.resize(r+3); incompatible.resize(n); overlap.resize(r+3);
        for (int i=0;i<n;++i) {
            incompatible[i].set(i);
            auto key = moves[i].key;
            for (int k=0;k<r+3;++k) if (key.has(k)) {
                flips[k].set(i);
                for (size_t z=0;z<key.word.size();++z) overlap[k].word[z]|=key.word[z];
            }
        }
        // The priority of a pair (i,j), i>j, is lexicographic. A repeated
        // data qubit cancels. A repeated octagon would be illegal, so a
        // replacement may use only octagons already occupied by this pair.
        require(size_t(n)*(n-1)/2 <= std::numeric_limits<int>::max(), "too many event pairs");
        index.resize(std::bit_ceil(size_t(n)*n),-1);
        for (int i=0;i<n;++i) for (int j=0;j<i;++j) {
            const int a=moves[i].owner, b=moves[j].owner;
            bool conflict = a>=0 && a==b;
            if (!conflict) {
                const Key z = moves[i].key ^ moves[j].key;
                auto fits = [&](int l) {int k=moves[l].owner;return k<0||k==a||k==b;};
                int& head=index[bucket(z)];
                for (int h=head; h>=0; h=pairs[h].next) {
                    int u=pairs[h].a, v=pairs[h].b;
                    if (fits(u) && fits(v) && (moves[u].key ^ moves[v].key)==z) {
                        conflict=true; ++secondary; break;
                    }
                }
                if (!conflict) {
                    pairs.push_back({i,j,head});
                    head=int(pairs.size()-1);
                }
            }
            if (conflict) { incompatible[i].set(j); incompatible[j].set(i); }
        }
    }

    size_t bucket(const Key& z) const {
        Word h = 0;
        for (Word x : z.word) h=(h^x)*0x9e3779b97f4a7c15ULL;
        return (h^(h>>32)) & (index.size()-1);
    }

    // Propagate necessary conditions for a canonical shortest solution.
    // If one event, or a pair, leaves any required bit without even a
    // single compatible next event, that choice cannot occur. Repeating
    // the test after deletions only removes further impossible choices.
    void propagate(Key goal, Mask& skip) {
        auto possible = [&](Key z,int a,int b) {
            for (size_t i=0;i<z.word.size();++i)
                for (Word m=z.word[i];m;m&=m-1) {
                    int bit=64*int(i)+std::countr_zero(m);
                    bool covered=false;
                    for (int w=0;w<words;++w) {
                        Word excluded=skip.word[w]|incompatible[a].word[w]|incompatible[b].word[w];
                        if (flips[bit].word[w]&~excluded) {covered=true;break;}
                    }
                    if (!covered) return false;
                }
            return true;
        };
        bool changed;
        do {
            changed=false;
            for (int i=0;i<int(moves.size());++i) {
                if (skip.has(i)) continue;
                Key z=goal^moves[i].key;
                if (!possible(z,i,i)) {skip.set(i);changed=true;continue;}
                for (int j=0;j<i;++j) {
                    if (skip.has(j)||incompatible[i].has(j)) continue;
                    if (!possible(z^moves[j].key,i,j)) {
                        incompatible[i].set(j);
                        incompatible[j].set(i);
                        changed=true;
                    }
                }
            }
        } while (changed);
    }

    bool solve(Key z, int left, Mask skip, bool seen_logical=false) {
        ++visits;
        if (z.empty()) return true;
        if (!left) return false;
        // The only nonzero virtual-only target is logical. Revisiting it
        // would insert a removable even zero-syndrome cycle in a witness.
        if (z==logical) {
            if (seen_logical) return false;
            seen_logical=true;
        }
        // Remaining weight has the parity of left. The only nonzero
        // solution at radius two consists of a pair of ordinary events.
        if (left==2) {
            for (int h=index[bucket(z)]; h>=0; h=pairs[h].next) {
                int i=pairs[h].a,j=pairs[h].b;
                if (!incompatible[i].has(j) && !skip.has(i) && !skip.has(j) && (moves[i].key ^ moves[j].key)==z) {
                    witness.push_back(i); witness.push_back(j);
                    return true;
                }
            }
            return false;
        }
        int pivot=-1,best=int(moves.size())+1;
        // A packing of unsatisfied checks with disjoint incident sets
        // gives a cheap lower bound on the number of remaining events.
        Key pending=z; int cover=0;
        for (size_t a=0; a<z.word.size(); ++a) {
            for (Word m=z.word[a]; m; m&=m-1) {
                int face=64*int(a)+std::countr_zero(m);
                if (pending.has(face)) {
                    if (++cover>left) return false;
                    for (size_t j=0;j<pending.word.size();++j)
                        pending.word[j]&=~overlap[face].word[j];
                }
                int choices=0;
                for (int j=0;j<words;++j) choices+=std::popcount(flips[face].word[j]&~skip.word[j]);
                if (!choices) return false;
                if (choices<best) {best=choices;pivot=face;}
            }
        }
        // Every completion uses at least one event at the pivot.
        // Branch on its least such event and exclude all earlier ones.
        for (int j=0;j<words;++j) {
            for (Word m=flips[pivot].word[j]&~skip.word[j];m;m&=m-1) {
                int h=64*j+std::countr_zero(m);
                skip.set(h);
                Mask next;
                for (int w=0;w<words;++w)next.word[w]=skip.word[w]|incompatible[h].word[w];
                if (solve(z^moves[h].key,left-1,next,seen_logical)) {
                    witness.push_back(h);return true;
                }
            }
        }
        return false;
    }

    bool run(bool negative) {
        witness.clear();visits=0;
        Key goal=logical;
        Mask skip;
        if (negative) {
            goal=goal^control;
            for (size_t i=0;i<moves.size();++i) if (moves[i].owner==charged) skip.set(int(i));
        }
        // Ordinary events have odd data parity and unit cost. The
        // distinguished four-set has even parity and costs three.
        int left=d-(negative?4:2);
        auto original=incompatible;
        propagate(goal,skip);
        bool found=solve(goal,left,skip);
        incompatible.swap(original);
        if (found) {
            std::set<int> used;
            require(int(witness.size())<=left,"witness exceeds radius");
            for (int i:witness) {
                goal=goal^moves[i].key;
                if (moves[i].owner<0) continue;
                require((!negative||moves[i].owner!=charged)&&used.insert(moves[i].owner).second,"reused block");
            }
            require(goal.empty(),"wrong witness syndrome");
        }
        return found;
    }
};
}  // namespace sparse
int main(int argc,char**argv) {
    using Clock=std::chrono::steady_clock;
    if (argc<2 || argc>3) return 2;
    int d=std::stoi(argv[1]);bool uniform=argc==3;
    if (uniform && (std::string(argv[2])!="uniform" || d<9)) return 2;
    auto start=Clock::now();
    sparse::Search s(d,uniform);
    auto middle=Clock::now();
    bool normal=s.run(false); auto visits=s.visits;
    auto end=Clock::now();
    bool ctrl=s.run(true);
    auto stop=Clock::now();
    rusage usage{};getrusage(RUSAGE_SELF,&usage); long rss=usage.ru_maxrss;
#ifdef __APPLE__
    rss/=1024;
#endif
    std::printf("{\"d\":%d,\"uniform\":%d,\"moves\":%zu,\"pairs\":%zu,\"dominated_pairs\":%lld,"
                "\"counterexample\":%d,\"ctrl_found\":%d,\"ctrl_cost\":%zu,"
                "\"visits\":%llu,\"ctrl_visits\":%llu,\"setup_s\":%.6f,\"solve_s\":%.6f,"
                "\"ctrl_s\":%.6f,\"rss_KiB\":%ld}\n",d,int(uniform),s.moves.size(),s.pairs.size(),s.secondary,
                int(normal),int(ctrl),s.witness.size()+3,(unsigned long long)visits,(unsigned long long)s.visits,
                std::chrono::duration<double>(middle-start).count(),std::chrono::duration<double>(end-middle).count(),
                std::chrono::duration<double>(stop-end).count(),rss);
    return normal||!ctrl||s.witness.size()+3!=size_t(d-1) ? 1:0;
}
