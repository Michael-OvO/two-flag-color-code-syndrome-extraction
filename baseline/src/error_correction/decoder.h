//
// Created by Balint Pato on 5/11/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef CODEZ_DECODER_H
#define CODEZ_DECODER_H

#include <bitset>

namespace codez {

template <int N_DATA> class SpaceDecoder {
public:
  virtual std::bitset<2 * N_DATA> recovery(std::vector<bool> syn) = 0;
};

} // namespace codez

#endif