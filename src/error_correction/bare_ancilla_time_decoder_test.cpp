///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 19/08/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "../error_correction/lut_decoder.h"
#include "../lib/bare_ancilla.h"
#include "../lib/config.h"
#include "../lib/r8.h"
#include "../schema/schema.h"
#include "../testing/fake_syndrome_measurer.h"
#include "./bare_ancilla_time_decoder.h"
#include "stim.h"
#include <gtest/gtest.h>

using namespace std;
using namespace codez;
using namespace codez_testing;

class BareAncillaTimeDecoderTests : public testing::Test {};

TEST_F(BareAncillaTimeDecoderTests, TailedSFAEmpty) {
  TwoTailedBareAncilla acc(2, false, ExitType::Early);
  ASSERT_FALSE(acc.accept());
  ASSERT_TRUE(acc.empty());

  acc.accumulate({0, 0});
  ASSERT_FALSE(acc.empty());

  acc.clear();
  ASSERT_TRUE(acc.empty());
}

using ZS = TwoTailedBareAncilla::ZeroSequence;

TEST_F(BareAncillaTimeDecoderTests, TailedSFASNoZeroSequence) {
  TwoTailedBareAncilla acc(2, false, ExitType::Early);
  TwoTailedBareAncilla::ZeroSequenceIterator it =
      acc.iterate_zero_sequences({} // delta
      );
  ASSERT_FALSE(it.has_next());

  it = acc.iterate_zero_sequences({1});

  ASSERT_FALSE(it.has_next());

  it = acc.iterate_zero_sequences({1});

  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,1,1}
  );
  // clang-format on

  ASSERT_FALSE(it.has_next());
}

TEST_F(BareAncillaTimeDecoderTests, TailedSFASingleZeroSequences) {
  TwoTailedBareAncilla acc(2, false, ExitType::Early);

  // clang-format off
    TwoTailedBareAncilla::ZeroSequenceIterator it  =  acc.iterate_zero_sequences(
     {0}
 
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          0, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,0}
  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(1, // index
                          0, // alpha,
                          0, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,1,0}  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          1, // alpha,
                          0, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());

  it = acc.iterate_zero_sequences({0, 1});
  // clang-format on

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          0, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {0,1,1}
  );
  // clang-format on

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1  // gamma

                          ));

  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {1,0,1} 
  );
  // clang-format on

  ASSERT_TRUE(it.has_next());

  ASSERT_EQ(it.next(), ZS(1, // index
                          0, // alpha,
                          0, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());

  // clang-format off
  it = acc.iterate_zero_sequences(
    {0,1,1} // delta

  );
  // clang-format on

  ASSERT_TRUE(it.has_next());

  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(BareAncillaTimeDecoderTests, TailedSFATwoZeroSequences) {
  TwoTailedBareAncilla acc(2, false, ExitType::Early);

  // clang-format off
    TwoTailedBareAncilla::ZeroSequenceIterator it = acc.iterate_zero_sequences(
    {0,1,0}// delta
  
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          0, // alpha,
                          0, // beta
                          1  // gamma

                          ));

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          0, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());
  // clang-format off
 it  = acc.iterate_zero_sequences(
    {0,1,0,0,1} // delta

  );
  // clang-format on
  // ASSERT_TRUE(it.has_next());

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          0, // alpha,
                          0, // beta
                          2  // gamma

                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(BareAncillaTimeDecoderTests, TailedSFAThreeZeroSequences) {
  TwoTailedBareAncilla acc(2, false, ExitType::Early);

  // clang-format off
    TwoTailedBareAncilla::ZeroSequenceIterator it  = acc.iterate_zero_sequences(
    {0,1,0,0,1,0}
  );
  // clang-format on  

  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(5, // index
                          1, // alpha,
                          0, // beta
                          1 // gamma
                         
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(2, // index
                          0, // alpha,
                          0, // beta
                          2// gamma
                          
                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          1, // beta
                          1// gamma
                         
                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(BareAncillaTimeDecoderTests, TailedSFALongerZeroSequences) {
  TwoTailedBareAncilla acc(2, false,ExitType::Early);
  // clang-format off
    TwoTailedBareAncilla::ZeroSequenceIterator it  = acc.iterate_zero_sequences(
    {0,1,1,1,0,0,1,1,0,0,0,1,0,0,0,0}
  );
  // clang-format on
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(12, // index
                          3,  // alpha,
                          0,  // beta
                          4   // gamma

                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(8, // index
                          3, // alpha,
                          0, // beta
                          3  // gamma

                          ));
  ASSERT_TRUE(it.has_next());
  ASSERT_EQ(it.next(), ZS(4, // index
                          1, // alpha,
                          2, // beta
                          2  // gamma

                          ));

  ASSERT_TRUE(it.has_next());

  ASSERT_EQ(it.next(), ZS(0, // index
                          0, // alpha,
                          3, // beta
                          1  // gamma

                          ));
  ASSERT_FALSE(it.has_next());
}

TEST_F(BareAncillaTimeDecoderTests, TailedSFANoZeroAcceptanceLogic) {
  // delta: {0,1,1}
  // eta_1 is good with alpha 0, beta 1, gamma 1,
  TwoTailedBareAncilla acc(2, false, ExitType::Early);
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

TEST_F(BareAncillaTimeDecoderTests, TailedSFAWithNuPrimeAcceptance) {
  // delta: {0}

  // eta_1 is good with alpha 0, beta 0, gamma 1
  TwoTailedBareAncilla acc(1, false, ExitType::Early);
  ASSERT_FALSE(acc.accept());
  acc.accumulate({1, 1, 1, 1}); // this will be our trusted syndrome
  ASSERT_FALSE(acc.accept());
  acc.accumulate({0, 0, 0, 0}); // starting delta with a 0
  ASSERT_TRUE(acc.accept()) << acc.str() << " should accept";
}

TEST_F(BareAncillaTimeDecoderTests, TwoTailedOnlyZerosVsEarlyExit) {
  // delta: 111111

  TwoTailedBareAncilla acc_only_zero(3, false, ExitType::OnlyZeros);
  TwoTailedBareAncilla acc_early_exit(3, false, ExitType::Early);

  // gets us to 110
  for (vector<bool> syn : vector<vector<bool>>{
           {1, 0, 0, 0},
           {0, 1, 0, 0},
           {1, 1, 0, 0},
           {0, 1, 0, 0},
           {0, 1, 0, 0},
           {0, 1, 0, 0},
       }) {
    acc_only_zero.accumulate(syn);
    acc_early_exit.accumulate(syn);
    ASSERT_FALSE(acc_only_zero.accept());
    ASSERT_FALSE(acc_early_exit.accept());
  }

  // the last 1 should make a difference
  acc_only_zero.accumulate({1, 0, 0, 0});
  acc_early_exit.accumulate({1, 0, 0, 0});
  ASSERT_FALSE(acc_only_zero.accept())
      << acc_only_zero.str() << " should NOT accept";
  ASSERT_TRUE(acc_early_exit.accept())
      << acc_early_exit.str() << " should accept";
}

class BareAncillaFakeOfflineToOnlineSyndromeMeasurer
    : public FakeOfflineToOnlineSyndromeMeasurer {
public:
  BareAncillaFakeOfflineToOnlineSyndromeMeasurer(
      OfflineDecodingDetectorShotIterator *shot)
      : FakeOfflineToOnlineSyndromeMeasurer(shot) {}

  virtual vector<bool> get_syndrome(vector<bool> syn_diff,
                                    vector<bool> last_syn) override {
    return add(syn_diff, last_syn);
  }
};
class BareAncillaTimeDecoderEquivalenceTests
    : public ::testing::TestWithParam<std::string> {};

INSTANTIATE_TEST_SUITE_P(BareAncillaTimeDecoderEquivalenceTests,
                         BareAncillaTimeDecoderEquivalenceTests,
                         ::testing::Values("shor.bare",
                                           "twotail.bare.strong.exit_early"));

TEST_P(BareAncillaTimeDecoderEquivalenceTests,
       OfflineOnlineSampledEquivalenceTest) {
  // GTEST_SKIP();
  auto time_decoder = GetParam();

  bool mim = true;
  Matrix<GF2, 24, 49> h;
  h.setZero();
  SyndromeMeasurerWithSchema schema(
      resolveConfigFilePath("stl2_star_ordering.json"));
  h = schema.dense_parity_check_matrix();
  Matrix<GF2, 25, 49> h_eff =
      effective_parity_bare_ancilla_codecapacity<24, 49>(h);
  SpaceDecoder<49> *space_decoder = new StrongCSSLutDecoder<24, 49, 25, 49>(
      h, h_eff, 4, mim ? 4 : 0, "", new BareAncillaSyndromeBitLayout());

  DetectorTimeDecoder *acc_offline = newTimeDecoder(3, time_decoder);
  DetectorTimeDecoder *acc_online = newTimeDecoder(3, time_decoder);
  int rounds_per_shot = 25;
  int bits_per_round = 49;
  int num_errors = 0;
  bool assertion_errors = false;
  for_r8_shots(
      "../test_data/stl2.bare.pheno.003.r8",
      ((rounds_per_shot + 1) * 2) * bits_per_round,
      [&assertion_errors, &num_errors, &space_decoder, &acc_offline,
       &acc_online, &bits_per_round](std::vector<bool> shot, long shot_id) {
        acc_offline->clear();
        acc_online->clear();
        OfflineDecodingDetectorShotIterator shot_offline{shot, bits_per_round};
        OfflineDecodingDetectorShotIterator shot_for_online{shot,
                                                            bits_per_round};
        // cout << "=================\n";
        // cout << "===>offline\n";
        SyndromeMeasurer *measurer =
            new BareAncillaFakeOfflineToOnlineSyndromeMeasurer(
                &shot_for_online);
        auto result_offline =
            acc_offline->syndromes_for_offline_decoding_shot(&shot_offline);

        codez::OnlineTimeDecoderResult result_online;
        stringstream ss;

        try {
          // cout << "===>online\n";
          result_online = acc_online->syndromes_for_css_measurer(measurer);
        } catch (exception) {
          ss << "\n  === online decoder ===\n"
             << acc_online->str() << "\n === offline decoder ===\n"
             << acc_offline->str() << "\n";
          assertion_errors = true;
        }

        if (result_online.rounds_to_decode[0] !=
            result_offline.rounds_to_decode[0].round.noisy_syndrome) {
          ss << "noisy syndromes are not equal!\n"
             << "online: "
             << pretty_blocks_flagged_syn(result_online.rounds_to_decode[0])
             << "\n"
             << "offline:"
             << pretty_blocks_flagged_syn(
                    result_offline.rounds_to_decode[0].round.noisy_syndrome)
             << "\n";
          assertion_errors = true;
        }
        if (result_online.ideal_syndrome !=
            result_offline.rounds_to_decode.back().round.ideal_syndrome) {
          ss << "ideal syndromes are not equal!\n"
             << "online: "
             << pretty_blocks_flagged_syn(result_online.ideal_syndrome) << "\n"
             << "offline:"
             << pretty_blocks_flagged_syn(
                    result_offline.rounds_to_decode.back().round.ideal_syndrome)
             << "\n";
          assertion_errors = true;
        }

        if (result_online.stats["rounds"] != result_offline.stats["rounds"]) {
          ss << "number of rounds differs, online: "
             << result_online.stats["rounds"]
             << " offline: " << result_offline.stats["rounds"] << "\n";
          assertion_errors = true;
        }

        // does not make sense to decode with assertion errors
        if (assertion_errors) {
          ss << "\n  === online decoder ===\n"
             << acc_online->str() << "\n === offline decoder ===\n"
             << acc_offline->str() << "\n";
          OfflineDecodingDetectorShotIterator shot_debugger{shot,
                                                            bits_per_round};
          for (int i = 0; i < max(result_online.stats["rounds"],
                                  result_offline.stats["rounds"]);
               i++) {
            ss << i << ".round\n" << shot_debugger.nextRound() << "\n";
          }
          return ss.str();
        }
        /// offline decoder

        bitset<49 * 2> noisy_recovery(0);
        bool measured_logical = false;
        for (auto round : result_offline.rounds_to_decode) {
          noisy_recovery ^= space_decoder->recovery(round.round.noisy_syndrome);
          measured_logical ^= round.round.observable;
        }

        auto accepted_round = result_offline.rounds_to_decode.back();

        auto ideal_recovery =
            space_decoder->recovery(accepted_round.round.ideal_syndrome);
        auto recovery = noisy_recovery ^ ideal_recovery;
        bool predicted_logical = false;
        for (int i = 0; i < 49; i++) {
          predicted_logical ^= recovery.test(i);
        }
        bool error = predicted_logical ^ measured_logical;
        num_errors += error;
        /// online decoder

        vector<bool> ideal_syndrome;

        auto recovery_online =
            space_decoder->recovery(result_online.ideal_syndrome);
        for (auto syn : result_online.rounds_to_decode) {
          recovery_online ^= space_decoder->recovery(syn);
        }

        bool online_predicted_logical = false;

        for (int i = 0; i < 49; i++) {
          online_predicted_logical ^= recovery[i];
        }

        if (predicted_logical != online_predicted_logical) {
          ss << "predicted logicals differ: online " << online_predicted_logical
             << " offline: " << predicted_logical << "\n"
             << "\n  === online decoder ===\n"
             << acc_online->str() << "\n === offline decoder ===\n"
             << acc_offline->str() << "\n";
          assertion_errors = true;
        }

        return ss.str();
      });

  cout << "Num errors: " << num_errors << "\n";
  ASSERT_FALSE(assertion_errors);
}

TEST_F(BareAncillaTimeDecoderTests, TailedSFASeparateXZ_CSSMeasurerSyndromes) {
  TwoTailedTwoPartBareAncilla acc(3, PartOrder::XZ, ExitType::Early);

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   
          // x delta: 010111 - should have alpha: 0, beta: 2
          {1, 1, 0, 0},   // ---> accepted syndrome      
          {1, 1, 0, 0},         
          {0, 0, 0, 0},         
          {0, 0, 0, 0},          
          {1, 0, 0, 1},         
          {1, 0, 0, 0},         
          {0, 0, 1, 0}           
                                
      },
      {
                      // z delta: 
                      {1, 0, 0, 0},                                                             
                                     
      },
      {
          {1, 0, 0, 0}                // ideal X 
      },                      
      {
                       {0, 0, 1, 0}   // ideal Z 
      }
  );
  // clang-format on
  SCOPED_TRACE("TailedSFASeparateXZ_CSSMeasurerSyndromes");
  OnlineTimeDecoderResult result({}, {});
  ASSERT_NO_THROW({ result = acc.syndromes_for_css_measurer(measurer); })
      << acc.str() << "\n";

  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          {1, 1, 0, 0, 0, 0, 0, 0}, 
          {0, 0, 0, 0, 1, 0, 0, 0}, 
      },
       // {1, 0, 0, 0, 0, 0, 1, 0} measured 
       // {1, 1, 0, 0, 0, 0, 0, 0} -- X middle syndrome 
       // {0, 0, 0, 0, 1, 0, 0, 0} -- Z middle syndrome              
          {0, 1, 0, 0, 1, 0, 1, 0},
          {            
            {"head_rounds",7},
            {"rounds", 8},           
            {"t_head", 3},
            {"tail_rounds", 1},
                        {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},
          }
      );
  // clang-format on
  ASSERT_EQ(result, expected) << acc.str() << "\n";
}

TEST_F(BareAncillaTimeDecoderTests,
       TailedSFASeparateXZ_CSSMeasurerSyndromesFlipped) {
  TwoTailedTwoPartBareAncilla acc(3, PartOrder::ZX, ExitType::Early);

  // clang-format off

  SyndromeMeasurer* measurer = new FakeSyndromeMeasurer(
      {   
          // x delta: 010111 - should have alpha: 0, beta: 2
            // ---> accepted syndrome      
                  
             {1, 0, 0, 0}
                                
      },
      {
                      // z delta: 
                      
                       {1, 1, 0, 0},
                       {1, 1, 0, 0},
                       {0, 0, 0, 0},
                       {0, 0, 0, 0},
                       {1, 0, 0, 1},
                       {1, 0, 0, 0},
                       {0, 0, 1, 0}                                                             
                                     
      },
      {
               {0, 0, 1, 0}         // ideal X 
      },                      
      {
           {1, 0, 0, 0}                 // ideal Z 
      }
  );
  // clang-format on
  SCOPED_TRACE("TailedSFASeparateXZ_CSSMeasurerSyndromes");
  OnlineTimeDecoderResult result({}, {});
  ASSERT_NO_THROW({ result = acc.syndromes_for_css_measurer(measurer); })
      << acc.str() << "\n";

  // clang-format off
  OnlineTimeDecoderResult expected(
      {
          { 0, 0, 0, 0, 1, 1, 0, 0}, 
          {1, 0, 0, 0, 0, 0, 0, 0, }, 
      },
       // { 0, 0, 1, 0, 1, 0, 0, 0} measured 
       // { 0, 0, 0, 0, 1, 1, 0, 0} -- z middle syndrome 
       // { 1, 0, 0, 0, 0, 0, 0, 0} -- x middle syndrome              
          { 1, 0, 1, 0, 0, 1, 0, 0},
          {            
            {"head_rounds",7},
            {"rounds", 8},           
            {"t_head", 3},
            {"tail_rounds", 1},
                        {"bitflips", 0},
            {"depol1", 0},
            {"depol2", 0},
            {"faults", 0},
          }
      );
  // clang-format on
  ASSERT_EQ(result, expected) << acc.str() << "\n";
}
