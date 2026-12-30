// Optional exact two-sided experiment. Uses the unmodified packed plan
// and the existing row compiler and DD machine in both directions.
#pragma once
#include "../../twoflag/cpp/row_frontier.hpp"

namespace bidirectional {
using std::size_t;
using std::vector;
using dd::require;
using dd::Geometry;
using dd::Plan;
using dd::row::Compiler;
using dd::row::Machine;

// Identify the middle geometric octagon by its complete set of incident
// checks. This chooses a cut independently of the actual price of any move.
inline size_t middle_block(const Plan& plan, const Geometry& g) {
    require(!g.blocks.empty(), "missing block");
    std::set<int> support;
    for (int q : g.faces.at(g.blocks[g.blocks.size()/2]).q)
        support.insert(g.incident.at(q).begin(),g.incident.at(q).end());
    for (size_t i = 0; i < plan.steps.size(); ++i) {
        const auto& edits = plan.steps.packed[i].edits;
        if (edits.size() == support.size()+1 &&
            std::all_of(edits.begin()+1,edits.end(),
                        [&](auto& e) { return support.count(e.level.face); })) return i;
    }
    throw std::runtime_error("no matching block in plan");
}

// Both halves start with zero parity and zero checks. Join matching
// syndromes and opposite logical bits by minimizing over all paired paths.
inline int join(const Machine& machine, const vector<int>& left, const vector<int>& right) {
    require(!left.empty() && left.size() == right.size(), "different cut lengths");
    vector<int> below(4,0), current;
    size_t stride = 2;
    for (size_t pos = left.size(); pos-- > 0;) {
        const auto& a = machine.layers[left[pos]];
        const auto& b = machine.layers[right[pos]];
        current.assign(a.size()*b.size(),Machine::INF);
        for (size_t i = 1; i < a.size(); ++i) for (size_t j = 1; j < b.size(); ++j) {
            int& best = current[i*b.size()+j];
            for (int x = 0; x < 2; ++x) {
                auto u = a[i][x], v = b[j][x ^ int(pos == 0)];
                if (!u.id || !v.id) continue;
                int rest = below.at(u.id*stride+v.id);
                if (rest != Machine::INF) best = std::min(best,u.cost+v.cost+rest);
            }
        }
        stride = b.size();
        below.swap(current);
    }
    require(stride == 2 && below.size() == 4 && below[3] != Machine::INF, "unreachable parity");
    return below[3];
}

template<typename Audit = dd::NoAudit>
dd::Result evaluate(const Plan& plan, const Geometry& g, size_t pivot,
                    size_t limit, Audit audit = {}) {
    const auto& ends = plan.row_ends;
    require(!ends.empty() && ends.back() == plan.steps.size(), "missing row boundaries");
    require(pivot < ends.back() && ends.front() > 0, "bad pivot or row boundary");
    for (size_t i = 1; i < ends.size(); ++i)
        require(ends[i-1] < ends[i], "nonincreasing row boundaries");
    size_t cut = 1 + (std::upper_bound(ends.begin(),ends.end(),pivot)-ends.begin());

    Machine machine(limit);
    Compiler left(g), right(g);
    dd::Result result{};
    auto advance = [&](bool reverse, const dd::row::Row& fields) {
        dd::Diagram old;
        if constexpr (!std::is_same_v<Audit,dd::NoAudit>) old = machine.snapshot();
        auto count = machine.step(fields);
        if constexpr (!std::is_same_v<Audit,dd::NoAudit>)
            audit(reverse,fields,old,machine.snapshot());
        result.peak_nodes = std::max(result.peak_nodes,count);
        result.calls += machine.calls;
        result.peak_calls = std::max(result.peak_calls,machine.calls);
    };

    // Forward rows end just after the row containing the selected item.
    auto prefix = machine.levels;
    for (size_t i = 0; i < cut; ++i)
        advance(false,left.compile(plan.steps,i ? ends[i-1] : 0,ends[i]));
    prefix.swap(machine.levels);

    // Reverse diagonals. Delay wide items by one diagonal within this
    // half to put octagons at the symmetric data position. This is only
    // an order choice and cannot move an item across the cut.
    vector<int> order, delayed;
    vector<size_t> boundaries;
    for (size_t i = ends.size(); i-- > cut;) {
        order.insert(order.end(),delayed.begin(),delayed.end());
        delayed.clear();
        for (size_t j = ends[i-1]; j < ends[i]; ++j) {
            if (i > cut && plan.steps.packed[j].edits.size() > 4) delayed.push_back(int(j));
            else order.push_back(int(j));
        }
        boundaries.push_back(order.size());
    }
    require(delayed.empty() && order.size() == ends.back()-ends[cut-1], "incomplete reverse order");

    // Recompute lifetimes in reverse order. A crossing check stays live
    // until the join. Only one batch of packed edits is copied at a time.
    vector<int> first(right.parity,-1), last(right.parity,-1);
    for (int j = 0; j < int(order.size()); ++j) {
        const auto& item = plan.steps.packed[order[j]];
        for (size_t k = 1; k < item.edits.size(); ++k) {
            int f = item.edits[k].level.face;
            if (first.at(f) < 0) first[f] = j;
            if (left.flags[f] != Compiler::Live) last[f] = j;
        }
    }
    dd::StepSequence batch;
    size_t begin = 0;
    for (size_t end : boundaries) {
        batch.packed.resize(end-begin);
        for (size_t j = begin; j < end; ++j) {
            auto& item = batch.packed[j-begin];
            item = plan.steps.packed[order[j]];
            for (size_t k = 1; k < item.edits.size(); ++k) {
                auto& v = item.edits[k].level;
                v.open = first[v.face] == int(j);
                v.close = last[v.face] == int(j);
            }
        }
        right.compile(batch,0,batch.size());
        if constexpr (!std::is_same_v<Audit,dd::NoAudit>) {
            for (auto& field : right.fields) if (field.item >= 0)
                field.item = order.at(begin+field.item);
        }
        advance(true,right.fields);
        begin = end;
    }
    require(left.active == right.active && left.max_cost+right.max_cost < INT_MAX/2,
            "crossing frontier");
    for (int f = 0; f < left.parity; ++f) {
        int a = left.flags[f], b = right.flags[f];
        require((a == Compiler::Closed && !b) || (b == Compiler::Closed && !a) ||
                (a == Compiler::Live && b == Compiler::Live), "nonpartitioning checks");
    }
    result.distance = join(machine,prefix,machine.levels);
    return result;
}

inline dd::BoundedResult bounded(const Plan& plan, const Geometry& g, size_t pivot,
                                 size_t per_level = 1024, bool* used = nullptr) {
    if (used) *used = false;
    const size_t limit = per_level*size_t(plan.width);
    try {
        auto result = evaluate(plan,g,pivot,limit);
        if (used) *used = true;
        return {result,false,limit};
    } catch (...) {
        return dd::bounded(plan,g,per_level);
    }
}
}  // namespace bidirectional
