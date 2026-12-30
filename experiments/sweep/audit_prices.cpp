// Every nonconstant complementary pair on every block is tight. Lowering
// one price by one must lower the joint minimum by exactly one.
#include "../../twoflag/cpp/frontier_dd.hpp"
#include <cstdio>

int main() {
    using namespace dd;
    for (int d : {5,7,9,11}) {
        Geometry patch(d);
        Plan plan(patch,Moves::All);
        require(evaluate(plan).distance == d,"unmodified optimum");
        size_t tests = 0;
        for (auto& step : plan.steps.packed) {
            if (step.options.size() == 1) continue;
            require(step.options.size() == 127,"complement classes");
            for (auto& option : step.options) {
                require(option.cost > 0,"zero price");
                --option.cost;
                require(evaluate(plan).distance == d-1,"price perturbation");
                ++option.cost;
                ++tests;
            }
        }
        require(tests == 127 * patch.blocks.size(),"missing prices");
        std::printf("d=%d all %zu single-price perturbations attained d-1\n",d,tests);
    }
}
