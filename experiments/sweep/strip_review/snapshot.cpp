#include "../../../twoflag/cpp/frontier_dd.hpp"
#include <iostream>
int main(int argc, char** argv) {
    if (argc != 3) return 2;
    const int d = std::atoi(argv[1]), mode = std::atoi(argv[2]);
    dd::Geometry g(d);
    dd::Plan p(g, static_cast<dd::Moves>(mode));
    dd::evaluate(p,[&](const auto& s, const auto&, const auto& now) {
        std::cout << now.root.id << ' ' << now.root.cost << ' ' << now.nodes.size()-2;
        for (size_t k=2;k<now.nodes.size();++k)
            for (auto [id,c]:now.nodes[k])
                std::cout << ' ' << id << ' ' << c;
        for (auto l:s.levels) if (!l.close && l.face != int(g.faces.size())) {
            auto [a,b]=g.faces[l.face].order;
            std::cout << ' ' << -b << ' ' << -a;
        }
        std::cout << '\n';
    });
}
