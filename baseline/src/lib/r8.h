#if !defined(CODEZ_R8_H)
#define CODEZ_R8_H

#include "./format.h"
#include <filesystem>
#include <fstream>
#include <iostream>

namespace codez {

namespace fs = std::filesystem;

using namespace std;
using namespace codez;

inline static void
for_r8_shots(const char *inputFile, size_t num_bits_in_shot,
             std::function<std::string(std::vector<bool>, long)> fun) {

  if (!fs::is_regular_file(inputFile)) {
    throw std::invalid_argument(fmt::format("Can't find  file {}", inputFile));
  }

  ifstream file(inputFile, ios::in | ios::binary | ios::ate);
  if (!file.is_open()) {
    throw std::invalid_argument(fmt::format("Can't open file {}", inputFile));
  }

  streampos size;
  char *memblock;
  size = file.tellg();
  memblock = new char[size];
  file.seekg(0, ios::beg);
  file.read(memblock, size);
  file.close();

  std::cout << "Success: size is " << N((long)size) << " bytes\n";

  std::vector<bool> shot;
  shot.reserve(num_bits_in_shot);
  long n_shot = 0;

  for (long i = 0; i < size; i++) {
    unsigned char data = memblock[i];
    for (int j = 0; j < data; j++) {
      shot.emplace_back(0);
    }
    if (data != 255) {
      shot.emplace_back(1);
    }
    if (shot.size() > num_bits_in_shot) {
      if (shot.size() != num_bits_in_shot + 1) {
        throw std::logic_error(
            "Expected " + std::to_string(num_bits_in_shot + 1) +
            " bits in shot, but got: " + std::to_string(shot.size()));
      }
      assert(shot.back());
      shot.pop_back();
      n_shot++;

      std::string reason = fun(shot, n_shot);
      if (reason != "") {
        std::cout << "Early exit: " << reason << "\n";
        break;
      };
      shot.clear();
    }
  }
}

} // namespace codez

#endif // CODEZ_R8_H
