///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 19/08/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "../error_correction/lut_decoder.h"
#include "../lib/config.h"
#include "../lib/flags.h"
#include "../lib/r8.h"
#include "../experiments/distance_profiles.h"
#include "../schema/schema.h"
#include "../testing/fake_syndrome_measurer.h"
#include "./single_flag_time_decoder.h"
#include "./time_decoder.h"
#include "./two_flag_layouts.h"
#include "./two_flag_time_decoder.h"
#include "stim.h"
#include <gtest/gtest.h>
#include <algorithm>

using namespace std;
using namespace codez;
using namespace codez_testing;

class TimeDecoderTests : public testing::Test {};

class SpyDetectorTimeDecoder : public DetectorTimeDecoder {
public:
  SpyDetectorTimeDecoder(vector<bool> accept_responses, int n_faults = 0)
      : DetectorTimeDecoder(n_faults), accept_responses(accept_responses),
        is_clear(true) {}
  virtual ~SpyDetectorTimeDecoder(){};
  virtual string decoderId() { return "spy"; }
  // TODO: in the final version refactor this to be vector<bool>
  // trusted_syndrome()
  virtual bool accept() {
    bool response = accept_responses.front();
    accept_responses.erase(accept_responses.begin());
    return response;
  }
  virtual void ensure_clear(){};
  virtual bool empty() { return last_syndrome.empty(); };
  virtual string str() { return ""; };
  virtual vector<bool> add_generator_bits(vector<bool> syn1,
                                          vector<bool> syn2) override {
    return add_evens(syn1, syn2);
  }

private:
  vector<bool> accept_responses;
  bool is_clear;
};

TEST_F(TimeDecoderTests, DetectorShotProcessorTests) {
  SpyDetectorTimeDecoder acc({false, true}, 2);
  // clang-format off
  OfflineDecodingDetectorShotIterator shot{
      {   

          1, 0, 1, 1, 0, 0, 1, 0, // gauge round
          1,                      // logical gauge
          0, 0, 0, 0, 0, 0, 0, 0, // all zero round 
          0,                       // logical should be 0 too

          1, 0, 1, 1, 0, 0, 0, 0, // noisy D1
          0,                      // logical
          0, 0, 0, 0, 1, 0, 0, 0, // ideal D1 with the residual error
          0,                       // logical should be 0

          0, 0, 0, 0, 1, 0, 1, 0, // noisy D2 with type II + logical
          1,                      // logical 
          0, 0, 0, 0, 0, 0, 0, 0, // ideal D2
          0                       // logical should be 0
      }, 9};
  // clang-format on
  auto result = acc.syndromes_for_offline_decoding_shot(&shot);

  vector<AccumulatedOfflineDecodingRound> rounds{{
      1,                        // index
      {1, 0, 1, 1, 1, 0, 1, 0}, // noisy syndrome
      {0, 0, 0, 0, 0, 0, 0, 0}, // ideal residual syndrome
      1                         // the true logical observable
  }};
  OfflineTimeDecoderResult expected(rounds, {
                                                {"rounds", 2},
                                            });
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, OfflineCodeCapacityDecoderTest) {
  CodeCapacityShotDecoder acc;
  // clang-format off
  OfflineDecodingDetectorShotIterator shot{
      {   

          1, 0, 1, 1, 0, 0, 1, 0, // gauge round
          1,                      // logical gauge
          0, 0, 0, 0, 0, 0, 0, 0, // all zero round 
          0,                       // logical should be 0 too

          1, 0, 1, 1, 0, 0, 0, 0, // noisy D1
          0,                      // logical
          0, 0, 0, 0, 0, 0, 0, 0, // ideal D1 with the residual error
          0,                       // logical should be 0
      }, 9};
  // clang-format on
  auto result = acc.syndromes_for_offline_decoding_shot(&shot);

  vector<AccumulatedOfflineDecodingRound> rounds{{
      0,                        // index
      {1, 0, 1, 1, 0, 0, 0, 0}, // noisy syndrome
      {0, 0, 0, 0, 0, 0, 0, 0}, // ideal residual syndrome
      0                         // the true logical observable
  }};
  OfflineTimeDecoderResult expected(rounds, {
                                                {"rounds", 1},
                                            });
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, Counters) {
  ASSERT_EQ(count({}), 0);
  ASSERT_EQ(count({0}), 0);
  ASSERT_EQ(count({0, 0}), 0);
  ASSERT_EQ(count({1, 0}), 1);
  ASSERT_EQ(count({1, 1}), 2);
  ASSERT_EQ(count({1, 1, 1, 0, 1}), 4);

  ASSERT_EQ(count_even({}), 0);
  ASSERT_EQ(count_even({0}), 0);
  ASSERT_EQ(count_even({0, 0}), 0);
  ASSERT_EQ(count_even({1, 0}), 1);
  ASSERT_EQ(count_even({1, 1}), 1);
  ASSERT_EQ(count_even({1, 1, 1, 0, 1}), 3);
  ASSERT_EQ(count_even({1, 1, 1, 0, 1, 1}), 3);
  ASSERT_EQ(count_even({1, 1, 1, 0, 1, 1, 1}), 4);

  ASSERT_EQ(count_one_ones_from_difference_vector({}, 0, 0), 0);
  ASSERT_EQ(count_one_ones_from_difference_vector({1}, 0, 1), 0);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 1}, 0, 2), 1);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 0, 1}, 0, 3), 0);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 0, 1, 1}, 0, 4), 1);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 0, 1, 1, 0, 1}, 0, 6), 1);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 0, 1, 1, 1}, 0, 5), 1);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 0, 1, 1, 1, 1}, 0, 6), 2);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 1, 1, 1, 1}, 0, 5), 2);
  ASSERT_EQ(count_one_ones_from_difference_vector({1, 1, 1, 1, 1, 1}, 0, 5), 3);
}

TEST_F(TimeDecoderTests, ShorEmpty) {
  SingleFlagShorDetectorDecoder acc(2, DeltaBits::WithFlags);

  ASSERT_FALSE(acc.accept());
  ASSERT_TRUE(acc.empty());
  acc.accumulate({0, 0});
  ASSERT_FALSE(acc.empty());
  acc.clear();
  ASSERT_TRUE(acc.empty());
}

TEST_F(TimeDecoderTests, ShorShort) {
  SingleFlagShorDetectorDecoder acc(2, DeltaBits::WithFlags);

  acc.accumulate({0, 0, 0, 0});
  ASSERT_FALSE(acc.accept());

  acc.accumulate({0, 0, 0, 0});
  ASSERT_FALSE(acc.accept());

  acc.accumulate({0, 0, 0, 0});
  ASSERT_TRUE(acc.accept());
}

TEST_F(TimeDecoderTests, ShorShortStartsWith1) {
  SingleFlagShorDetectorDecoder acc(2, DeltaBits::WithFlags);

  acc.accumulate({1, 0, 0, 0});
  ASSERT_FALSE(acc.accept());

  acc.accumulate({0, 0, 0, 0});
  ASSERT_FALSE(acc.accept());

  acc.accumulate({0, 0, 0, 0});
  ASSERT_TRUE(acc.accept());
}

TEST_F(TimeDecoderTests, ShorAccumulatorLogic) {
  SingleFlagShorDetectorDecoder acc(2, DeltaBits::WithFlags);

  auto syn = acc.accumulate({0, 0, 0, 0});
  vector<bool> expected({0, 0, 0, 0});
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 1, 0});
  expected = {0, 0, 1, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 1, 0});
  expected = {0, 0, 0, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 0, 0});
  expected = {0, 0, 0, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 0, 0});
  expected = {0, 0, 0, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_TRUE(acc.accept());
}

TEST_F(TimeDecoderTests, ShorNoFlagsAccumulatorLogic) {
  SingleFlagShorDetectorDecoder acc(2, DeltaBits::WithoutFlags);

  auto syn = acc.accumulate({0, 0, 0, 0});
  vector<bool> expected({0, 0, 0, 0});
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 1, 0});
  expected = {0, 0, 1, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 1, 0});
  expected = {0, 0, 0, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 1, 0, 0});
  expected = {0, 1, 0, 0};
  ASSERT_EQ(syn, expected);
  ASSERT_FALSE(acc.accept());

  syn = acc.accumulate({0, 0, 0, 1});
  expected = {0, 1, 0, 1};
  ASSERT_EQ(syn, expected);
  ASSERT_TRUE(acc.accept());
}

TEST_F(TimeDecoderTests, TailedSFAEmpty) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  ASSERT_FALSE(acc.accept());
  ASSERT_TRUE(acc.empty());

  acc.accumulate({0, 0});
  ASSERT_FALSE(acc.empty());

  acc.clear();
  ASSERT_TRUE(acc.empty());
}

TEST_F(TimeDecoderTests, TwoFlagDecoderFactoryRegistration) {
  auto ids = supportedDecoderIds();
  ASSERT_NE(find(ids.begin(), ids.end(),
                 "twotail2.sfa.delta_no_flags.exit_early"),
            ids.end());
  ASSERT_NE(find(ids.begin(), ids.end(), "twotail2.sfa.delta_flags.exit_early"),
            ids.end());

  auto *decoder = newTimeDecoder(2, "twotail2.sfa.delta_no_flags.exit_early");
  ASSERT_EQ(decoder->decoderId(), "twotail2.sfa.delta_no_flags.exit_early");
  delete decoder;
}

TEST_F(TimeDecoderTests, TwoFlagDecoderFactoryAcceptsCustomLayout) {
  TwoFlagBitLayoutSpec custom_layout{
      {0}, // generator bits
      {1}, // flag bits
      {},  // z-tail defaults to flag bits
      {2}, // ignored bits
  };

  auto *decoder =
      newTimeDecoder(2, "twotail2.sfa.delta_no_flags.exit_early", custom_layout);
  ASSERT_EQ(decoder->decoderId(), "twotail2.sfa.delta_no_flags.exit_early");

  // axis_bits = 3 for this custom layout, so total syndrome length is 6.
  EXPECT_NO_THROW(decoder->accumulate({0, 0, 0, 0, 0, 0}));
  EXPECT_NO_THROW(decoder->accumulate({1, 1, 0, 0, 0, 0}));
  delete decoder;
}

TEST_F(TimeDecoderTests, D5LayoutConstantsSharedAcrossRuntimePaths) {
  auto default_layout = d5_two_flag_time_layout(true);
  auto profile_layout = D5DistanceProfile::two_flag_time_layout(true);

  ASSERT_EQ(default_layout.generator_layout_bits,
            profile_layout.generator_layout_bits);
  ASSERT_EQ(default_layout.flag_layout_bits, profile_layout.flag_layout_bits);
  ASSERT_EQ(default_layout.z_tail_flag_layout_bits,
            profile_layout.z_tail_flag_layout_bits);
  ASSERT_EQ(default_layout.ignored_layout_bits,
            profile_layout.ignored_layout_bits);

  auto legacy_layout = d5_two_flag_time_layout(false);
  auto profile_legacy_layout = D5DistanceProfile::two_flag_time_layout(false);
  ASSERT_EQ(legacy_layout.flag_layout_bits,
            profile_legacy_layout.flag_layout_bits);
  ASSERT_EQ(legacy_layout.ignored_layout_bits,
            profile_legacy_layout.ignored_layout_bits);
}

TEST_F(TimeDecoderTests, SteaneL1LayoutConstantMatchesExpectedBits) {
  auto layout = steane_l1_two_flag_time_layout();
  ASSERT_EQ(layout.generator_layout_bits, (vector<int>{0, 2, 4}));
  ASSERT_EQ(layout.flag_layout_bits, (vector<int>{1, 3, 5}));
  ASSERT_TRUE(layout.z_tail_flag_layout_bits.empty());
  ASSERT_TRUE(layout.ignored_layout_bits.empty());
}

TEST_F(TimeDecoderTests, CodeCapacityDecoderUsesRequestedTolerance) {
  auto *decoder = newTimeDecoder(2, "codecap");
  ASSERT_EQ(decoder->tolerance(), 2);
  delete decoder;
}

TEST_F(TimeDecoderTests, TwoFlagAccumulatorUsesConfiguredBitRoles) {
  TwoFlagTwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                                     ExitType::Early, {0, 2}, {1, 3, 4});
  acc.accumulate({0, 0, 0, 0, 0, 0, 0, 0, 0, 0});
  acc.accumulate({0, 0, 0, 0, 1, 0, 0, 0, 0, 1});

  ASSERT_EQ(acc.flag_bits, (vector<int>{0, 2}));
  ASSERT_EQ(acc.difference, (vector<bool>{false}));

  TwoFlagTwoTailedSFATimeDecoder with_flags(2, false, DeltaBits::WithFlags,
                                            ExitType::Early, {0, 2},
                                            {1, 3, 4});
  with_flags.accumulate({0, 0, 0, 0, 0, 0, 0, 0, 0, 0});
  with_flags.accumulate({0, 0, 0, 0, 1, 0, 0, 0, 0, 1});
  ASSERT_EQ(with_flags.difference, (vector<bool>{true}));
}

TEST_F(TimeDecoderTests, TwoFlagSyndromeFlowUsesCustomLayout) {
  TwoFlagTwoTailedSFATimeDecoder acc(1, false, DeltaBits::WithoutFlags,
                                     ExitType::Early, {0, 2}, {1, 3, 4});

  SyndromeMeasurer *measurer = new FakeSyndromeMeasurer(
      {
          {0, 0, 0, 0, 1},
          {0, 1, 0, 1, 1},
      },
      {
          {0, 1, 0, 0, 1},
          {0, 1, 0, 1, 1},
      },
      {
          {0, 0, 0, 0, 0},
      },
      {
          {0, 0, 0, 0, 0},
      });

  auto result = acc.syndromes_for_css_measurer(measurer);
  OnlineTimeDecoderResult expected(
      {
          {0, 1, 0, 1, 0, 0, 1, 0, 0, 1},
      },
      {
          {0, 1, 0, 1, 0, 0, 0, 0, 1, 0},
      },
      {
          {"rounds", 2},
          {"faults", 0},
          {"bitflips", 0},
          {"depol1", 0},
          {"depol2", 0},
      },
      "round 1\nround 2\n");
  ASSERT_EQ(result, expected);
}

using ZS = TwoTailedSFATimeDecoder::ZeroSequence;

TEST_F(TimeDecoderTests, TailedSFASNoZeroSequence) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // clang-format off
  TwoTailedSFATimeDecoder::ZeroSequenceIterator it = 
  acc.iterate_zero_sequences(
    {}, // delta
    {}  // flags  
  );
  // clang-format on
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences({}, // delta
                                  {1} // flags
  );
  // clang-format on
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {}, // delta
    {0}  // flags  
  );
  // clang-format on
  ASSERT_FALSE(it.has_next());

  it = acc.iterate_zero_sequences({1},   // delta
                                  {0, 0} // flags
  );
  // clang-format on

  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
     {1}, // delta
    {0, 1}  // flags  
  );
  // clang-format on

  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,1,1}, // delta
   {1,2,3,4}  // flags  
  );
  // clang-format on

  ASSERT_FALSE(it.has_next());
}

TEST_F(TimeDecoderTests, TailedSFASingleZeroSequences) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);

  // clang-format off
    TwoTailedSFATimeDecoder::ZeroSequenceIterator it  =  acc.iterate_zero_sequences(
     {0}, // delta
    {0,1}  // flags  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          0, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          0  // omega
                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,0}, // delta
   {0,2,0}  // flags  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(1, // index
                          0, // alpha,
                          0, // beta
                          1, // gamma
                          0, // mu
                          1, // nu_prime
                          0  // omega
                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,1,0}, // delta
   {1,2,3,4}  // flags  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          1, // alpha,
                          0, // beta
                          1, // gamma
                          3, // mu
                          5, // nu_prime
                          0  // omega
                          ));
  ASSERT_FALSE(it.has_next());

  it = acc.iterate_zero_sequences({0, 1},   // delta
                                  {0, 1, 0} // flags
  );
  // clang-format on

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          0, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          0  // omega
                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {0,1,1}, // delta
   {0,1,0,1}  // flags  
  );
  // clang-format on

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          1  // omega
                          ));

  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,0,1}, // delta
   {1,2,0,3}  // flags  
  );
  // clang-format on

  ASSERT_TRUE(it.has_next());

  ASSERT_EQ(it.next(), ZS(1, // index
                          0, // alpha,
                          0, // beta
                          1, // gamma
                          1, // mu
                          1, // nu_prime
                          3  // omega
                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {0,1,1}, // delta
   {1,2,3,4}  // flags  
  );
  // clang-format on

  ASSERT_TRUE(it.has_next());

  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1, // gamma
                          0, // mu
                          1, // nu_prime
                          7  // omega
                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(TimeDecoderTests, TailedSFATwoZeroSequences) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);

  // clang-format off
    TwoTailedSFATimeDecoder::ZeroSequenceIterator it = acc.iterate_zero_sequences(
    {0,1,0}, // delta
   {0,1,0,1}  // flags  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          0, // alpha,
                          0, // beta
                          1, // gamma
                          1, // mu
                          0, // nu_prime
                          0  // omega
                          ));

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          0, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          1  // omega
                          ));
  ASSERT_FALSE(it.has_next());
  // clang-format off
 it  = acc.iterate_zero_sequences(
    {0,1,0,0,1}, // delta
   {0,1,2,0,3,4}  // flags  
  );
  // clang-format on
  // ASSERT_TRUE(it.has_next());

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          0, // alpha,
                          0, // beta
                          2, // gamma
                          1, // mu
                          3, // nu_prime
                          4  // omega
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          9  // omega
                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(TimeDecoderTests, TailedSFAThreeZeroSequences) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);

  // clang-format off
    TwoTailedSFATimeDecoder::ZeroSequenceIterator it  = acc.iterate_zero_sequences(
    {0,1,0,0,1,0}, // delta
   {0,1,2,0,3,4,0}  // flags  
  );
  // clang-format on  

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(5, // index
                          1, // alpha,
                          0, // beta
                          1, // gamma
                          6, // mu
                          3, // nu_prime
                          0  // omega
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          0, // alpha,
                          0, // beta
                          2, // gamma
                          1, // mu
                          3, // nu_prime
                          4  // omega
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          9  // omega
                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(TimeDecoderTests, TailedSFALongerZeroSequences) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,ExitType::Early);
  // clang-format off
    TwoTailedSFATimeDecoder::ZeroSequenceIterator it  = acc.iterate_zero_sequences(
    {0,1,1,1,0,0,1,1,0,0,0,1,0,0,0,0}, // delta
   {0,1,2,0,3,4,5,6,7,0,1,2,3,4,5,6,7}  // flags  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(12,      // index
                          3,       // alpha,
                          0,       // beta
                          4,       // gamma
                          56 - 25, // mu
                          20,      // nu_prime
                          0        // omega
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(8,  // index
                          3,  // alpha,
                          0,  // beta
                          3,  // gamma
                          21, // mu
                          7,  // nu_prime
                          25  // omega
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(4,          // index
                          1,          // alpha,
                          2,          // beta
                          2,          // gamma
                          3,          // mu
                          9,          // nu_prime
                          56 - 12 - 3 // omega
                          ));

  ASSERT_TRUE(it.has_next());

  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          3, // beta
                          1, // gamma
                          0, // mu
                          0, // nu_prime
                          55 // omega
                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(TimeDecoderTests, TailedSFANoZeroAcceptanceLogic) {
  // delta: {0,1,1}
  // flags:{0,0,0,0}
  // eta_1 is good with alpha 0, beta 1, gamma 1, all flag counters are 0
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  ASSERT_FALSE(acc.accept());
  acc.accumulate({1, 0, 1, 0}); // this will be our trusted syndrome
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 0, 0}); // starting delta with a 0
  ASSERT_FALSE(acc.accept()) << acc.str() << " should NOT accept";

  acc.accumulate({1, 0, 0, 0}); // then a 1
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 1, 0});                               // and another 1
  ASSERT_TRUE(acc.accept()) << acc.str() << " should accept"; // which we accept
}

TEST_F(TimeDecoderTests, TailedSFAAllOnes) {
  // delta: {1,1,1,1}
  // flags:{0,0,0,0,0}
  // eta_4 is good with alpha 2, beta 0, gamma 0, all flag counters are 0
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  ASSERT_FALSE(acc.accept());
  acc.accumulate({1, 0, 1, 0});
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 1, 0}); // starting delta with a 1
  ASSERT_FALSE(acc.accept()) << acc.str() << " should NOT accept";

  acc.accumulate({1, 0, 0, 0}); // then a 1
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 1, 0}); // and another 1
  ASSERT_FALSE(acc.accept());
  acc.accumulate({1, 0, 0, 0});                               // and another 1
  ASSERT_TRUE(acc.accept()) << acc.str() << " should accept"; // which we accept
}

TEST_F(TimeDecoderTests, TailedSFAWithNuPrimeAcceptance) {
  // delta: {0}
  // flags:{2,0}
  // eta_1 is good with alpha 0, beta 0, gamma 1, nu_prime=1
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  ASSERT_FALSE(acc.accept());
  acc.accumulate({1, 1, 1, 1}); // this will be our trusted syndrome
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 0, 0}); // starting delta with a 0
  ASSERT_TRUE(acc.accept()) << acc.str() << " should accept";
}

TEST_F(TimeDecoderTests, TailedSFADeltaFlagsAcceptanceLogicOnlyZerosExit) {
  // delta: {0,1,1,0}
  // flags:{0,0,0,2}
  // eta_1 is almost good with alpha 0, beta 1, gamma 1, omega 1
  TwoTailedSFATimeDecoder acc(3, false, DeltaBits::WithFlags,
                              ExitType::OnlyZeros);
  ASSERT_FALSE(acc.accept());
  acc.accumulate({1, 0, 1, 0}); // this will be our trusted syndrome
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 0, 0}); // starting delta with a 0
  ASSERT_FALSE(acc.accept()) << acc.str() << " should NOT accept";

  acc.accumulate({1, 0, 0, 0}); // then a 1
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 1, 0, 1}); // and another 1 - flags matter!
  ASSERT_TRUE(acc.accept()) << acc.str() << " should accept";
}

class FakeFaultCountingSyndromeMeasurer : public SyndromeMeasurer {
public:
  FakeFaultCountingSyndromeMeasurer(
      vector<ResultWithFaultCount> noisy_x_syndromes,
      vector<ResultWithFaultCount> noisy_z_syndromes,
      vector<ResultWithFaultCount> ideal_x_syndromes,
      vector<ResultWithFaultCount> ideal_z_syndromes,
      map<string, vector<int>> fake_indices = {})
      : noisy_x_syndromes(noisy_x_syndromes),
        noisy_z_syndromes(noisy_z_syndromes),
        ideal_x_syndromes(ideal_x_syndromes),
        ideal_z_syndromes(ideal_z_syndromes), fake_indices(fake_indices) {}

  virtual vector<bool> measure(string function_name) override {
    return measure_and_count_faults(function_name).measurement;
  }
  bool supports_fault_counting() override { return true; }
  ResultWithFaultCount measure_and_count_faults(string function_name) override {
    if (function_name == "noisy_measure_x") {
      return pop_first(&noisy_x_syndromes, function_name);
    } else if (function_name == "noisy_measure_z") {
      return pop_first(&noisy_z_syndromes, function_name);
    } else if (function_name == "ideal_measure_x") {
      return pop_first(&ideal_x_syndromes, function_name);
    } else if (function_name == "ideal_measure_z") {
      return pop_first(&ideal_z_syndromes, function_name);
    }
    NOT_IMPLEMENTED();
  }

  virtual vector<int> indices(string label) override {
    return fake_indices[label];
  }

private:
  ResultWithFaultCount pop_first(vector<ResultWithFaultCount> *responses,
                                 string function_name) {
    if (responses->empty()) {
      throw logic_error("Ran out of responses for " + function_name);
    }
    auto result = responses->front();
    responses->erase(responses->begin());
    return result;
  }
  vector<ResultWithFaultCount> noisy_x_syndromes;
  vector<ResultWithFaultCount> noisy_z_syndromes;
  vector<ResultWithFaultCount> ideal_x_syndromes;
  vector<ResultWithFaultCount> ideal_z_syndromes;
  map<string, vector<int>> fake_indices;
};

TEST_F(TimeDecoderTests, SyndromeMeasurerTest) {
  // the default behavior for a time decoder is to return the last
  // noisy syndrome with its flags and the noiseless final syndrome
  // without merging the flags into the final syndrome. This agrees
  // with the Shor type time decoders.

  SpyDetectorTimeDecoder acc({false, true}, 2);
  // clang-format off
   SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {1, 1, 0, 0},                // noisy X1 - 1 flag 
          {1, 1, 0, 1},                // noisy X2 - 1 flag 
      },
      {
                        {0, 1, 0, 1},  // noisy Z1 - no flag                    
                        {0, 1, 0, 0},  // noisy Z2 - no flag
      },
      {
          {1, 0, 0, 0}                 // ideal X5 - can't have flags
      },                      
      {
                         {0, 0, 1, 0}  // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);

  OnlineTimeDecoderResult expected({{
                                       {1, 0, 0, 1, 0, 0, 0, 1},
                                   }},
                                   {0, 0, 0, 0, 0, 0, 1, 0},
                                   map<string, float>{
                                       {"rounds", 2},
                                       {"faults", 0},
                                       {"bitflips", 0},
                                       {"depol1", 0},
                                       {"depol2", 0},
                                       {"faults", 0},
                                   });

  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, TwoTailedOfflineDeltaWithoutFlags) {
  // this results in a delta with

  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // clang-format off
  OfflineDecodingDetectorShotIterator shot{
      {   

          1, 0, 1, 1, 0, 0, 1, 0, // gauge round
          1,                      // logical gauge
          0, 0, 0, 0, 0, 0, 0, 0, // all zero round 
          0,                       // logical should be 0 too

          0, 0, 0, 1, 0, 0, 0, 0, // noisy D1
          1,                      // logical
          0, 0, 0, 0, 1, 0, 0, 0, // ideal D1 with the residual error
          0,                       // logical should be 0

          0, 0, 0, 0, 0, 0, 0, 0, // noisy D2 with type II + logical
          0,                      // logical 
          0, 0, 0, 0, 0, 0, 0, 0, // ideal D2
          0,                      // logical should be 0

          // delta: [0] ---- decode R1 

          0, 0, 1, 0, 0, 0, 0, 0, // noisy D3 with type II 
          0,                      // logical 
          0, 0, 0, 0, 0, 0, 0, 0, // ideal D3
          0,                       // logical should be 0
          // delta: [0,1]

          1, 1, 0, 0, 0, 0, 0, 0, // noisy D4 with type II
          0,                      // logical 
          0, 0, 0, 0, 1, 0, 1, 0, // ideal D4
          0,                       // logical should be 0
          // delta: [0,1,1]   gamma: 1, omega: 1         

      }, 9};
  // clang-format on
  auto result = acc.syndromes_for_offline_decoding_shot(&shot);
  // clang-format off
  vector<AccumulatedOfflineDecodingRound> rounds{
      {
          1,                        // index
          {0, 0, 0, 1, 0, 0, 0, 0}, // noisy syndrome
          {},                        // ideal residual syndrome --- not used!!!!
          1                         // the true logical observable
      },
      {
          3,                        // index
          {},                       // noisy syndrome - not used!!!
          // real ideal (ideal + noisy syndrome bits (no flags)): 
          // 10001010
          // plus last syndrome flags (cumulated from D1 and D4) (01010000)
          // 11001010
          // plus we need to recover from the noisy syndrome (0010000)
          // 11101010
          {1, 1, 1, 1, 1, 0, 1, 0,}, // ideal residual syndrome
          0  // the true logical observable
      }

  };
  // clang-format on
  OfflineTimeDecoderResult expected(rounds, {
                                                {"rounds", 4},
                                            });
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, TailedSFACSSMeasurerSyndromesExitEarly) {
  TwoTailedSFATimeDecoder acc(2, false, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // we are getting

  // flag bits: {0, 2, 0, 2}
  // delta:     {  0, 1, 1}
  // for the first eta 0: alpha: 0, gamma: 1, beta: 1
  //                      mu: 0,    nu_prime: 1,    omega: 2

  // and we want to see the final ideal syndrome containing all the
  // flags from the last rounds (the measured one won't have it,
  // the time decoder has to add it in)

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {1, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 0, 0, 1},              // noisy X2 - 1 flag  -- usable zero - {1, 1, 0, 1} cumulated
          {0, 0, 1, 0},              // noisy X3 - 0 flag
          {0, 0, 0, 1}               // noisy X4 - 1 flag  -- tail syndrome {0,0,0,1} cumulated
      },
      {
                      {0, 1, 0, 0},  // noisy Z1 - 1 flag                   
                      {0, 0, 0, 0},  // noisy Z2 - 0 flag -- usable zero - {0, 0, 0, 0} cumulated
                      {0, 0, 0, 0},  // noisy Z3 - 1 flag 
                      {0, 1, 1, 0}   // noisy Z4 - 1 flag  -- tail syndrome {0,0,1,0} cumulated
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);
  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          // as we have the Z flags from the round before, X flags from the accepted round
          {1, 0, 0, 1, 0, 1, 0, 0}
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {1, 0, 0, 0, 0, 0, 0, 0} -- generator bits from middle syndrome 
       // {0, 0, 0, 1, 0, 0, 0, 0} -- flag bits from tail syndrome
          {0, 0, 0, 0, 0, 0, 1, 0},      
          {                
            {"rounds", 4},    
            {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},             
          }       , 
          R"(round 1
round 2
round 3
round 4)"      
                 
      );
  // clang-format on
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, TailedWFACSSMeasurerNonTrivialFirstSyndrome) {
  // this shold not have any flags!
  TwoTailedSFATimeDecoder acc(2, true, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // we are getting a non-trivial first syndrome, thus we are in Protocol 4.1

  // originally:
  // flag bits: {0, 0, 0, 0}
  // delta:     {  0, 1, 1}
  // for the first eta 0: alpha: 0, gamma: 1, beta: 1
  //                      mu: 0,    nu: 0,    omega: 0

  // but we have to remove the first bit so:
  // flag bits: {0, 0, 0, 0}
  // delta:     { 1, 1}
  // for the first eta 0: alpha: 1, gamma: 0, beta: 0
  //                      mu: 0,    nu: 0,    omega: 0

  // and we want to see the final ideal syndrome containing all the
  // flags from the last rounds (the measured one won't have it,
  // the time decoder has to add it in)

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {1, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 0, 0, 0},              // noisy X2 - 0 flag  
          {0, 0, 1, 0},              // noisy X3 - 0 flag
          {0, 0, 0, 0}               // noisy X4 - 0 flag  -- usable zero at the very end - {0, 0, 0, 0} cumulated
      },
      {
                      {0, 0, 0, 0},  // noisy Z1 - 0 flag                   
                      {0, 0, 0, 0},  // noisy Z2 - 0 flag 
                      {0, 0, 0, 0},  // noisy Z3 - 0 flag 
                      {0, 0, 1, 0}   // noisy Z4 - 0 flag -- usable zero at the very end - {0, 0, 1, 0} cumulated
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);
  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {1, 0, 0, 0, 0, 0, 0, 0}
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {1, 0, 0, 0, 0, 0, 0, 0} -- generator bits from middle syndrome 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- flag bits from tail syndrome
          {0, 0, 0, 0, 0, 0, 1, 0},      
          {                
            {"rounds", 4},   
                        {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},             
          }       , 
          R"(round 1
round 2
round 3
round 4)"
      );
  // clang-format on
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, TailedWFACSSMeasurerTrivialFirstSyndrome) {
  // this should not have any flags!
  TwoTailedSFATimeDecoder acc(2, true, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // we are getting a non-trivial first syndrome, thus we are in Protocol 4.1

  // originally:
  // flag bits: {0, 0, 0, 0}
  // delta:     {  1, 1, 1}
  // for the first eta 0: alpha: 0, gamma: 1, beta: 1
  //                      mu: 0,    nu: 0,    omega: 0

  // but we have to add an extra first bit so:
  // flag bits: {0, 0, 0, 0}
  // delta:     { 0, 1, 1}
  // for the first eta 0: alpha: 0, gamma: 0, beta: 1
  //                      mu: 0,    nu: 0,    omega: 1

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {0, 0, 0, 0},              // noisy X1 - 0 flag -- usable zero - {0, 0, 0, 0} cumulated
          {0, 0, 1, 0},              // noisy X2 - 0 flag  
          {1, 0, 1, 0},              // noisy X3 - 0 flag 
          {0, 0, 0, 0}               // noisy X4 - 0 flag  
      },
      {
                      {0, 0, 0, 0},  // noisy Z1 - 0 flag  -- usable zero - {0, 0, 0, 0} cumulated                 
                      {0, 0, 0, 0},  // noisy Z2 - 0 flag 
                      {0, 0, 1, 0},  // noisy Z3 - 0 flag  
                      {0, 0, 1, 0}   // noisy Z4 - 0 flag 
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);
  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {1, 0, 1, 0, 0, 0, 1, 0}
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {1, 0, 1, 0, 0, 0, 1, 0} -- generator bits from middle syndrome 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- flag bits from tail syndrome
          {0, 0, 1, 0, 0, 0, 0, 0},      
          {                
            {"rounds", 3},                
                        {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},
          }       
          ,"round 1\n round 2\n round 3\n"
      );
  // clang-format on
  ASSERT_EQ(result, expected) << acc.str() << "\n";
}

TEST_F(TimeDecoderTests, TailedWFACSSMeasurerTrivialFirstSyndromeDistance3) {
  // this should not have any flags!
  TwoTailedSFATimeDecoder acc(1, true, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // we are getting a trivial first syndrome, thus we are in Protocol 3.2, just
  // simply returning 0 (this is equivalent to "stop and do nothing") and then
  // we also return the ideal syndrome as it is

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {0, 0, 0, 0},              // noisy X1 - 0 flag -- usable zero - {0, 0, 0, 0} cumulated
          {0, 0, 1, 0},              // noisy X2 - 0 flag  
          {1, 0, 1, 0},              // noisy X3 - 0 flag 
          {0, 0, 0, 0}               // noisy X4 - 0 flag  
      },
      {
                      {0, 0, 0, 0},  // noisy Z1 - 0 flag  -- usable zero - {0, 0, 0, 0} cumulated                 
                      {0, 0, 0, 0},  // noisy Z2 - 0 flag 
                      {0, 0, 1, 0},  // noisy Z3 - 0 flag  
                      {0, 0, 1, 0}   // noisy Z4 - 0 flag 
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);
  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {0, 0, 0, 0, 0, 0, 0, 0}
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- generator bits from middle syndrome 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- flag bits from tail syndrome
          {1, 0, 0, 0, 0, 0, 1, 0},      
          {                
            {"rounds", 1},                
          }       
      );
  // clang-format on
  ASSERT_EQ(result, expected) << acc.str() << "\n";
}

TEST_F(TimeDecoderTests,
       TailedWFACSSMeasurerNonTrivialFirstEqualSecondSyndromeDistance3) {
  // this should not have any flags!
  TwoTailedSFATimeDecoder acc(1, true, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // we are getting a non-trivial first syndrome, thus we are in Protocol 3.1,
  // and s1=s2 - so we return s1 for error correction
  // and then we return the ideal syndrome as usual

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {1, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 0, 0, 0},              // noisy X2 - 0 flag  
          {1, 0, 1, 0},              // noisy X3 - 0 flag 
          {0, 0, 0, 0}               // noisy X4 - 0 flag  
      },
      {
                      {1, 0, 0, 0},  // noisy Z1 - 0 flag  
                      {1, 0, 0, 0},  // noisy Z2 - 0 flag 
                      {0, 0, 1, 0},  // noisy Z3 - 0 flag  
                      {0, 0, 1, 0}   // noisy Z4 - 0 flag 
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);
  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {1, 0, 0, 0, 1, 0, 0, 0}
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- generator bits from middle syndrome 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- flag bits from tail syndrome
          {0, 0, 0, 0, 1, 0, 1, 0},      
          {                
            {"rounds", 2},                
          }       
      );
  // clang-format on
  ASSERT_EQ(result, expected) << acc.str() << "\n";
}

TEST_F(TimeDecoderTests,
       TailedWFACSSMeasurerNonTrivialFirstDifferentSecondSyndromeDistance3) {
  // this should not have any flags!
  TwoTailedSFATimeDecoder acc(1, true, DeltaBits::WithoutFlags,
                              ExitType::Early);
  // we are getting a non-trivial first syndrome, thus we are in Protocol 3.1,
  // and s1!=s2 - so we return all-0 for error correction (stop and do nothing)
  // and then we return the ideal syndrome as usual

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {1, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 0, 0, 0},              // noisy X2 - 0 flag  
          {1, 0, 1, 0},              // noisy X3 - 0 flag 
          {0, 0, 0, 0}               // noisy X4 - 0 flag  
      },
      {
                      {1, 0, 0, 0},  // noisy Z1 - 0 flag  
                      {0, 0, 0, 0},  // noisy Z2 - 0 flag  - this is why s2 != s1
                      {0, 0, 1, 0},  // noisy Z3 - 0 flag  
                      {0, 0, 1, 0}   // noisy Z4 - 0 flag 
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {1, 0, 0, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  auto result = acc.syndromes_for_css_measurer(measurer);
  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {0, 0, 0, 0, 0, 0, 0, 0}
      },
       // {1, 0, 0, 0, 1, 0, 0, 0} measured 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- generator bits from middle syndrome 
       // {0, 0, 0, 0, 0, 0, 0, 0} -- flag bits from tail syndrome
          {1, 0, 0, 0, 1, 0, 0, 0},      
          {                
            {"rounds", 2},                
          }       
      );
  // clang-format on
  ASSERT_EQ(result, expected) << acc.str() << "\n";
}

TEST_F(TimeDecoderTests, TailedSFASeparateXZ_CSSMeasurerSyndromes) {
  TwoTailedTwoPartDecoder acc(3, DeltaBits::WithoutFlags, ColorStrategy::Joint,
                              PartOrder::XZ, ExitType::Early);
  // we are getting for both the X and Z syndromes

  // flag bits: {0, 1, 0, 1, 0, 0}
  // delta:     {  0, 1, 1, 0, 1}
  // for the first eta @ 0: -- usable
  //                      alpha: 0, gamma: 1, beta: 2
  //                      mu: 0,    nu: 1,    omega: 1
  // for the second eta @ 5:
  //                      alpha: 1, gamma: 1, beta: 0
  //                      mu: 1,    nu: 1,    omega: 0
  // alpha_x is then max(2, 2) = 2

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   

          {1, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 1, 0, 0},              // noisy X2 - 1 flag  -- s_x - usable zero - {1, 1, 0, 0} cumulated
          {0, 0, 0, 0},              // noisy X3 - 0 flag
          {1, 0, 0, 1},              // noisy X4 - 1 flag 
          {1, 0, 0, 0},              // noisy X5 - 0 flag  
          {0, 0, 1, 0}               // noisy X6 - 0 flag  -- tail syndrome is "discarded", will be measured next round 
                                     //                        f_x is {0, 1, 0, 1}
      },
      {
                      {1, 0, 0, 0},  // noisy Z1 - 0 flag 
                      {1, 0, 0, 1},  // noisy Z2 - 1 flag -- usable zero - {1, 0, 0, 1} cumulated   
                                     // s_z = {1,0,0,0}
                                     // f_z = {0,0,0,1}          
      },
      {
          {1, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  SCOPED_TRACE("TailedSFASeparateXZ_CSSMeasurerSyndromes");
  OnlineTimeDecoderResult result({}, {});
  ASSERT_NO_THROW({ result = acc.syndromes_for_css_measurer(measurer); });

  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {1, 0, 0, 0, 0, 0, 0, 0}, // return syndrome for s_x, no flags! 
          {0, 1, 0, 1, 1, 0, 0, 0}, // f_x ^ s_z
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {1, 0, 0, 0, 0, 0, 0, 0} -- generator bits from X middle syndrome 
       // {0, 0, 0, 0, 1, 0, 0, 0} -- generator bits from Z middle syndrome              
       // {0, 0, 0, 0, 0, 0, 0, 1} -- flag bits from Z tail syndrome
          {0, 0, 0, 0, 1, 0, 1, 1},
          {            
            {"head_rounds",6},
            {"rounds", 8},           
            {"t_head", 2},
            {"tail_rounds", 2},
                        {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},
          }
      );
  // clang-format on
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, TailedSFASeparateXZ_CSSMeasurerSyndromesFlipped) {
  TwoTailedTwoPartDecoder acc(3, DeltaBits::WithoutFlags, ColorStrategy::Joint,
                              PartOrder::ZX, ExitType::Early);
  // we are getting for both the X and Z syndromes

  // flag bits: {0, 1, 0, 1, 0, 0}
  // delta:     {  0, 1, 1, 0, 1}
  // for the first eta @ 0: -- usable
  //                      alpha: 0, gamma: 1, beta: 2
  //                      mu: 0,    nu: 1,    omega: 1
  // for the second eta @ 5:
  //                      alpha: 1, gamma: 1, beta: 0
  //                      mu: 1,    nu: 1,    omega: 0
  // alpha_x is then max(2, 2) = 2

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(    
      {
          {1, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 0, 0, 1},              // noisy X2 - 1 flag -- usable zero - {1, 0, 0, 1} cumulated   
                                     // s_x = {1,0,0,0}
                                     // f_x = {0,0,0,1}          
      },
        {   

                      {1, 0, 0, 0},  // noisy Z1 - 0 flag 
                      {1, 1, 0, 0},  // noisy Z2 - 1 flag  -- s_z - usable zero - {1, 1, 0, 0} cumulated
                      {0, 0, 0, 0},  // noisy Z3 - 0 flag
                      {1, 0, 0, 1},  // noisy Z4 - 1 flag 
                      {1, 0, 0, 0},  // noisy Z5 - 0 flag  
                      {0, 0, 1, 0}   // noisy Z6 - 0 flag  -- tail syndrome is "discarded", will be measured next round 
                                     //                        f_z is {0, 1, 0, 1}
      },
      {
          {0, 0, 1, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {1, 0, 0, 0}   // ideal Z5 - can't have flags
      }
  );
  // clang-format on
  SCOPED_TRACE("TailedSFASeparateXZ_CSSMeasurerSyndromesFlipped");
  OnlineTimeDecoderResult result({}, {});
  ASSERT_NO_THROW({ result = acc.syndromes_for_css_measurer(measurer); });

  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {0, 0, 0, 0, 1, 0, 0, 0}, // return syndrome for s_z, no flags! 
          {1, 0, 0, 0, 0, 1, 0, 1}, // f_z ^ s_x
      },
       // {0, 0, 1, 0, 1, 0, 0, 0} measured 
       // {0, 0, 0, 0, 1, 0, 0, 0} -- generator bits from Z middle syndrome (s_z without flags)
       // {1, 0, 0, 0, 0, 0, 0, 0} -- generator bits from X middle syndrome (s_x)             
       // {0, 0, 0, 1, 0, 0, 0, 0} -- flag bits from X tail syndrome (f_x)
          {1, 0, 1, 1, 0, 0, 0, 0},
          {            
            {"head_rounds",6},
            {"rounds", 8},           
            {"t_head", 2},
            {"tail_rounds", 2},
                        {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},
          }
      );
  // clang-format on
  ASSERT_EQ(result, expected);
}

TEST_F(TimeDecoderTests, ColorFaultCountingFlagsWin) {
  // clang-format off
  vector<vector<bool>> syndrome_history = {
      // alphas
        {0, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 0}, 
        {0, 0, 1, 0, 1, 1, 1, 1, 0, 0, 0, 0}, 
        {1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0}, 
      //(1  0)(2  0)(1  2)(1  3)(0  1)(0  0)
      //  1,    2,    2,    3,    1,    0
      // flags: 6
      // eta_j with surrounding 1s
        {1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
        {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
        {1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0}, 
      // betas
        {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
        {0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
      //(1  0)(1  0)(0  0)(0  0)(0  0)(0  0)
      //  1,     1,   0,    0,     0,    0    
      // flags: 0
      // end to end fault counts per generator
      //(2  1)(3  1)(1  2)(1  3)(0  1)(0  0)
      //  2,    3,    2,    3,    1,    0    
      // flags: 8
  };
  // clang-format on

  // I want to get back the max(alpha,mu)
  vector<int> alphas = count_faults_per_generator(syndrome_history, 0, 3);
  vector<int> expected_alphas = {1, 2, 2, 3, 1, 0};
  ASSERT_EQ(alphas, expected_alphas);

  // and max(beta,mu) numbers for each generator
  vector<int> betas = count_faults_per_generator(syndrome_history, 6, 8);
  vector<int> expected_betas = {1, 1, 0, 0, 0, 0};
  ASSERT_EQ(betas, expected_betas);

  map<string, vector<int>> indices = {
      {"red", {0, 1}}, {"green", {2, 3}}, {"blue", {4, 5}}};

  // within a color the sum of alphas are
  // red: 3, green: 5, blue: 1
  // sum of betas
  // red: 2, green: 0, blue: 0
  // we'll have to take the max of alphas and their flags
  // max(5, 6) = 6
  // and max of betas and their flags
  // max(2, 0) = 2
  // and sum them:
  // 6+2 = 8

  int faults = count_faults_from_indices(indices, syndrome_history, 3, 6);

  ASSERT_EQ(faults, 8);

  // finally for the total fault count estimate

  vector<int> ts = count_faults_per_generator(syndrome_history, 0, 8);

  vector<int> expected_ts = {2, 3, 2, 3, 1, 0};

  ASSERT_EQ(ts, expected_ts);

  int tx = count_total_faults_from_indices(indices, syndrome_history);
  // flags: 8, per color: red: 5, green: 5, blue: 1
  ASSERT_EQ(tx, 8);
}

TEST_F(TimeDecoderTests, ColorFaultCountingFlagsLose) {
  // clang-format off
  vector<vector<bool>> syndrome_history = {
      // alphas
        {0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0}, 
        {0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0}, 
        {1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0}, 
      //(1  0)(2  0)(1  0)(1  1)(0  1)(0  0)
      //  1,    2,    1,    1,    1,    0
      // flags: 2
      // eta_j with surrounding 1s
        {1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
        {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
        {1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0}, 
      // betas
        {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
        {0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0}, 
      //(1  0)(1  0)(0  0)(0  0)(0  0)(0  0)
      //  1,     1,   0,    0,     0,    0    
      // flags: 0
      // end to end fault counts per generator
      //(2  1)(3  1)(1  0)(1  1)(0  1)(0  0)
      //  2,    3,    1,    1,    1,    0    
      // flags: 4
  };
  // clang-format on

  // I want to get back the max(alpha,mu)
  vector<int> alphas = count_faults_per_generator(syndrome_history, 0, 3);
  vector<int> expected_alphas = {1, 2, 1, 1, 1, 0};
  ASSERT_EQ(alphas, expected_alphas);

  // and max(beta,mu) numbers for each generator
  vector<int> betas = count_faults_per_generator(syndrome_history, 6, 8);
  vector<int> expected_betas = {1, 1, 0, 0, 0, 0};
  ASSERT_EQ(betas, expected_betas);

  map<string, vector<int>> indices = {
      {"red", {0, 1}}, {"green", {2, 3}}, {"blue", {4, 5}}};

  // within a color the sum of alphas are
  // red: 3, green: 3, blue: 1
  // sum of betas
  // red: 2, green: 0, blue: 0
  // we'll have to take the max of alphas and their flags
  // max(3, 3) = 3
  // and max of betas and their flags
  // max(2, 0) = 2
  // and sum them:
  // 3+2 = 5

  int faults = count_faults_from_indices(indices, syndrome_history, 3, 6);

  ASSERT_EQ(faults, 5);

  // finally for the total fault count estimate

  vector<int> ts = count_faults_per_generator(syndrome_history, 0, 8);

  vector<int> expected_ts = {2, 3, 1, 1, 1, 0};

  ASSERT_EQ(ts, expected_ts);

  int tx = count_total_faults_from_indices(indices, syndrome_history);
  // flags: 4, per color: red: 5, green: 2, blue: 1
  ASSERT_EQ(tx, 5);
}

TEST_F(TimeDecoderTests, ColorSeparatedCounter) {
  TwoTailedTwoPartDecoder acc(3, DeltaBits::WithoutFlags,
                              ColorStrategy::Separated, PartOrder::XZ,
                              ExitType::OnlyZeros,
                              {
                                  {"red", {0, 1}},
                                  {"green", {2, 3}},
                                  {"blue", {4, 5}},
                              });
  // clang-format off
  SyndromeMeasurer *measurer = new FakeSyndromeMeasurer(
    {   

          {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},              // noisy X1 - 0 flag 
          {1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},              // noisy X2 - 1 flag  -- s_x - usable zero - {1, 1, 0, 0, zeros...} cumulated
        //(1 1) (0 0) (0 0) (0 0) (0 0) (0 0)
        //  1,    0     0     0     0     0
          {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},              // noisy X3 - 0 flag
                                                                 // f_x is {0, 1, 0, 0, zeros...} 
          {1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0},              // noisy X4 - 1 flag 
      // {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},              // noisy X5 - 0 flag  
       // {0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0}               // noisy X6 - 0 flag  -- tail syndrome is "discarded", will be measured next round 
         //(1 0) (1 1) (0 0) (0 0) (0 0) (0 0)
       //   1,    1     0     0     0     0
                                                            // f_x is {0, 1, 0, 1, zeros...}
        
      },
      {
                      {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0},  // noisy Z1 - 0 flag 
                      {1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0},  // noisy Z2 - 1 flag -- usable zero - {1, 0, 0, 1} cumulated   
                                                             // s_z = {1,0,0,0}
                                                             // f_z = {0,0,0,1}          
      },
      {
          {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}                // ideal X5 - can't have flags
      },                      
      {
                       {0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0}   // ideal Z5 - can't have flags
      },
      {
          {"red", {0, 1}},
          {"green", {2, 3}},
          {"blue", {4, 5}},
      });

  // clang-format on
  SCOPED_TRACE("ColorSeparatedCounter");
  OnlineTimeDecoderResult result({}, {});
  ASSERT_NO_THROW({ result = acc.syndromes_for_css_measurer(measurer); });

  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, // return syndrome for s_x, no flags! 
          {0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}, // f_x ^ s_z
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {1, 0, 0, 0, 0, 0, 0, 0} -- generator bits from X middle syndrome 
       // {0, 0, 0, 0, 1, 0, 0, 0} -- generator bits from Z middle syndrome              
       // {0, 0, 0, 0, 0, 0, 0, 1} -- flag bits from Z tail syndrome
          {0, 0, 0, 0,0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0},
           {            
            {"head_rounds", 4},
            {"rounds", 5},           
            {"t_head", 4},
            {"tail_rounds", 1},
            {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},
          }
      );
  // clang-format on
  ASSERT_EQ(result, expected);
}
