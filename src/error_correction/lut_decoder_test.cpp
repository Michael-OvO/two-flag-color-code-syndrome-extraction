///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 03/08/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "../lib/config.h"
#include "../lib/gf2.h"
#include "../schema/schema.h"
#include "./lut_decoder.h"
#include <Eigen/Dense>
#include <gtest/gtest.h>
#include <vector>

using namespace codez;
using namespace std;
using namespace Eigen;
using namespace codez;

class LutDecoderTests : public testing::Test {};

template <int N, int M>
Matrix<GF2, 1, M> sprod(Matrix<GF2, M, N> a, Matrix<GF2, N, 1> b) {
  Matrix<GF2, N, 1> swapped;
  swapped(seq(0, N / 2 - 1)) = b(lastN(N / 2));
  swapped(lastN(N / 2)) = b(seq(0, N / 2 - 1));
  return a * swapped;
}

Matrix<GF2, 3, 7> get_hamming_parity() {
  SyndromeMeasurerWithSchema schema(resolveConfigFilePath("stl1.json"));
  Matrix<GF2, 3, 7> h = schema.dense_parity_check_matrix();
  return h;
}

Matrix<GF2, 6, 14> get_stl1_parity() {
  Matrix<GF2, 6, 14> h;
  h.setZero();
  h.topLeftCorner(3, 7) = get_hamming_parity();
  h.bottomRightCorner(3, 7) = get_hamming_parity();
  return h;
}

TEST_F(LutDecoderTests, TestSteaneL1SingleQubitDataErrors) {

  Matrix<GF2, 3, 7> h = get_hamming_parity();
  Matrix<GF2, 7, 28> h_eff = effective_parity_single_flag<3, 7, 18>(h);

  SpaceDecoder<7> *decoder =
      new StrongCSSLutDecoder<3, 7, 7, 28>(h, h_eff, 1, 0);

  std::cout << pretty_str(h_eff) << "\n";

  for (int i = 0; i < 14; i++) {
    Matrix<GF2, 14, 1> err;
    err.setZero();
    err[i] = 1;
    Matrix<GF2, 1, 6> syn = sprod(get_stl1_parity(), err);

    std::cout << "=========" << i << "===============\n"
              << pretty_blocks(syn.begin(), syn.end(), 3) << "\n";
    vector<bool> syn_flag;
    syn_flag.reserve(12);
    for (int j = 0; j < 6; j++) {
      syn_flag.emplace_back(syn[j]);
      syn_flag.emplace_back(0);
    }
    std::cout << "-------------------\n";
    bitset<14> rec = decoder->recovery(syn_flag);
    std::cout << "Final recovery: \n";
    std::cout << pretty_blocks(rec, 7) << "\n";
    Matrix<GF2, 14, 1> frame;
    frame.setZero();
    int count = 0;
    for (int j = 0; j < 14; j++) {
      frame[j] = err[j] ^ rec.test(j);
      if (j < 7) {
        count += frame[j];
      }
    }
    Matrix<GF2, 1, 6> syn2 = sprod(get_stl1_parity(), frame);
    auto zero_syndrome = Matrix<GF2, 1, 6>::Zero();
    ASSERT_EQ(syn2, zero_syndrome);
    // no logical error
    ASSERT_EQ(count % 2, 0);
  }
}

TEST_F(LutDecoderTests, TestSteaneL1FlagHandling) {

  Matrix<GF2, 3, 7> h = get_hamming_parity();
  Matrix<GF2, 7, 28> h_eff = effective_parity_single_flag<3, 7, 18>(h);

  SpaceDecoder<7> *decoder =
      new StrongCSSLutDecoder<3, 7, 7, 28>(h, h_eff, 1, 0);

  std::cout << pretty_str(get_stl1_parity()) << "\n";
  std::cout << "h_eff: \n";

  std::cout << pretty_str(h_eff) << "\n";

  vector<bool> syn_with_flags = {0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1, 1};
  bitset<14> rec_with_flags = decoder->recovery(syn_with_flags);
  ASSERT_NE(rec_with_flags, bitset<14>(0));

  vector<bool> syn_without_flags = syn_with_flags;
  for (size_t i = 1; i < syn_without_flags.size(); i += 2) {
    syn_without_flags[i] = 0;
  }
  bitset<14> rec_without_flags = decoder->recovery(syn_without_flags);
  // Flag bits should influence at least this representative recovery query.
  ASSERT_NE(rec_with_flags, rec_without_flags);
}

TEST_F(LutDecoderTests, TestCacheSerialization) {
  // Testing with different bit sizes to ensure correct behavior for all bit
  // lengths 4/8 is 0.5, so right on the boundary
  {
    tsl::sparse_map<std::bitset<4>, uint8_t> map1;
    map1[std::bitset<4>(3)] = 1 ^ 128;
    map1[std::bitset<4>(6)] = 4;

    write_to_file<4>(std::string("test.dat"), map1);

    auto map1_out = read_from_file<4>("test.dat");

    ASSERT_EQ(map1_out.at(std::bitset<4>(3)), 1 ^ 128);
    ASSERT_EQ(map1_out.at(std::bitset<4>(6)), 4);
  }
  // 22/8 is 2.75, so rounds up
  {
    tsl::sparse_map<std::bitset<22>, uint8_t> map1;
    map1[std::bitset<22>(3)] = 1 ^ 128;
    map1[std::bitset<22>(6)] = 4;

    write_to_file<22>(std::string("test.dat"), map1);

    auto map1_out = read_from_file<22>("test.dat");

    ASSERT_EQ(map1_out.at(std::bitset<22>(3)), 1 ^ 128);
    ASSERT_EQ(map1_out.at(std::bitset<22>(6)), 4);
  }
  // 16 is divisible by 8
  {
    tsl::sparse_map<std::bitset<16>, uint8_t> map1;
    map1[std::bitset<16>(3)] = 1 ^ 128;
    map1[std::bitset<16>(6)] = 4;

    write_to_file<16>(std::string("test.dat"), map1);

    auto map1_out = read_from_file<16>("test.dat");

    ASSERT_EQ(map1_out.at(std::bitset<16>(3)), 1 ^ 128);
    ASSERT_EQ(map1_out.at(std::bitset<16>(6)), 4);
  }

  // 18/8 - 2.25
  {
    tsl::sparse_map<std::bitset<18>, uint8_t> map1;
    map1[std::bitset<18>(3)] = 1 ^ 128;
    map1[std::bitset<18>(6)] = 4;

    write_to_file<18>(std::string("test.dat"), map1);

    auto map1_out = read_from_file<18>("test.dat");

    ASSERT_EQ(map1_out.at(std::bitset<18>(3)), 1 ^ 128);
    ASSERT_EQ(map1_out.at(std::bitset<18>(6)), 4);
  }

  // big one with some non trivial bit pattern
  {
    tsl::sparse_map<std::bitset<122>, uint8_t> map1;
    map1[std::bitset<122>(3)] = 1 ^ 128;
    map1[std::bitset<122>(6)] = 4;
    std::bitset<122> key(0);
    for (int i = 0; i < 122; i += 2) {
      key.set(i);
    }
    map1[key] = 25 ^ 128;

    write_to_file<122>(std::string("test.dat"), map1);

    auto map1_out = read_from_file<122>("test.dat");

    ASSERT_EQ(map1_out.at(std::bitset<122>(3)), 1 ^ 128);
    ASSERT_EQ(map1_out.at(std::bitset<122>(6)), 4);
    ASSERT_EQ(map1_out.at(key), 25 ^ 128);
  }
}

TEST_F(LutDecoderTests, TestTCCD9SingleQubitDataErrors) {

  SyndromeMeasurerWithSchema schema(resolveConfigFilePath("tccd9-schema.json"));
  auto h = schema.dense_parity_check_matrix();
  auto h_eff = effective_parity_single_flag<30, 61, 216>(
      h, schema.sparse_parity_with_ordering());
  Matrix<GF2, 60, 122> sh;
  sh.setZero();
  sh.topLeftCorner(30, 61) = h;
  sh.bottomRightCorner(30, 61) = h;
  std::cout << pretty_blocks(sh, 30, 61) << "\n";

  StrongCSSLutDecoder<30, 61, 61, 307> decoder(h, h_eff, 4, 0);

  for (int i = 0; i < 122; i++) {
    Matrix<GF2, 122, 1> err;
    err.setZero();
    err[i] = 1;
    Matrix<GF2, 1, 60> syn = sprod(sh, err);

    std::cout << "=========" << i << "===============\n"
              << "err: " << pretty_blocks(Transpose(err), -1, 10) << "\n"
              << "syn: " << pretty_blocks(syn.begin(), syn.end(), 10) << "\n";
    vector<bool> syn_flag;
    syn_flag.reserve(120);
    for (int j = 0; j < 60; j++) {
      syn_flag.emplace_back(syn[j]);
      syn_flag.emplace_back(0);
    }
    std::cout << "-------------------\n";
    bitset<122> rec = decoder.recovery(syn_flag);
    std::cout << "Final recovery: \n";
    std::cout << "rec: " << pretty_blocks(rec, 10) << "\n";
    Matrix<GF2, 122, 1> frame;
    frame.setZero();
    int count = 0;
    for (int j = 0; j < 122; j++) {
      frame[j] = err[j] ^ rec.test(j);
      if (j < 61) {
        count += frame[j];
      }
    }
    std::cout << "Final frame: \n";
    std::cout << "frm: " << pretty_blocks(Transpose(frame), -1, 10) << "\n";
    Matrix<GF2, 1, 60> syn2 = sprod(sh, frame);
    auto zero_syndrome = Matrix<GF2, 1, 60>::Zero();
    ASSERT_EQ(syn2, zero_syndrome);
    // no logical error
    ASSERT_EQ(count % 2, 0);
  }
}

TEST_F(LutDecoderTests, TestTCCD9Mim) {

  SyndromeMeasurerWithSchema schema(resolveConfigFilePath("tccd9-schema.json"));
  auto h = schema.dense_parity_check_matrix();
  auto h_eff = effective_parity_single_flag<30, 61, 216>(
      h, schema.sparse_parity_with_ordering());

  Matrix<GF2, 60, 122> sh;
  sh.setZero();
  sh.topLeftCorner(30, 61) = h;
  sh.bottomRightCorner(30, 61) = h;
  StrongCSSLutDecoder<30, 61, 61, 307> decoder(h, h_eff, 4, 3,
                                               std::string("tccd9.dat"));
  // this is an example error which the LUT decoder can't recover without MIM
  // but can with MIM
  Matrix<GF2, 122, 1> err;
  err.setZero();
  err[1] = 1;
  err[12] = 1;
  err[13] = 1;
  err[24] = 1;
  err[35] = 1;
  err[46] = 1;
  err[56] = 1;

  Matrix<GF2, 1, 60> syn = sprod(sh, err);

  std::cout << "err: " << pretty_blocks(Transpose(err), -1, 10) << "\n"
            << "syn: " << pretty_blocks(syn.begin(), syn.end(), 10) << "\n";
  vector<bool> syn_flag;
  syn_flag.reserve(120);
  for (int j = 0; j < 60; j++) {
    syn_flag.emplace_back(syn[j]);
    syn_flag.emplace_back(0);
  }
  std::cout << "-------------------\n";
  bitset<122> rec = decoder.recovery(syn_flag);
  std::cout << "Final recovery: \n";
  std::cout << "rec: " << pretty_blocks(rec, 10) << "\n";
  Matrix<GF2, 122, 1> frame;
  frame.setZero();
  int count = 0;
  for (int j = 0; j < 122; j++) {
    frame[j] = err[j] ^ rec.test(j);
    if (j < 61) {
      count += frame[j];
    }
  }
  std::cout << "Final frame: \n";
  std::cout << "frm: " << pretty_blocks(Transpose(frame), -1, 10) << "\n";
  Matrix<GF2, 1, 60> syn2 = sprod(sh, frame);
  auto zero_syndrome = Matrix<GF2, 1, 60>::Zero();
  ASSERT_EQ(pretty_str(syn2), pretty_str(zero_syndrome));
  // no logical error
  ASSERT_EQ(count % 2, 0);
}
