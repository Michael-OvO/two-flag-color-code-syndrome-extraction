///////////////////////////////////////////////////////////////////////////////
// Created by Balint Pato on 24/11/2022.
// Copyright (c) 2022 Balint Pato. All rights reserved.
///////////////////////////////////////////////////////////////////////////////

#include "../lib/config.h"
#include "../testing/mock_quantum_device.h"
#include "./schema.h"
#include <filesystem>
#include <fstream>
#include <gtest/gtest.h>
#include <unistd.h>
#include <vector>

using namespace codez;
using namespace std;
using namespace codez_testing;
namespace fs = std::filesystem;

namespace {

class TempSchemaFile {
public:
  explicit TempSchemaFile(const json &content) {
    static int counter = 0;
    path = fs::temp_directory_path() /
           ("schema_test_" + std::to_string(getpid()) + "_" +
            std::to_string(counter++) + ".json");
    std::ofstream out(path);
    out << content.dump();
    out.close();
  }

  ~TempSchemaFile() { fs::remove(path); }

  std::string str() const { return path.string(); }

private:
  fs::path path;
};

json minimal_schema_without_input_noise() {
  return json{
      {"checks", json::array({json::array({0, 1})})},
      {"ideal_measure_x", "M 0"},
      {"ideal_measure_z", "M 0"},
      {"noisy_measure_x", "M 0"},
      {"noisy_measure_z", "M 0"},
  };
}

} // namespace

class SchemaTests : public testing::Test {};

TEST_F(SchemaTests, SteaneL1DepolFromCanonicalConfigTest) {
  QuantumDevice *mock = new MockDevice();
  auto stl1 = resolveConfigFilePath("stl1.json");
  SyndromeMeasurerWithSchema schema(stl1.string(), mock);

  vector<vector<uint32_t>> expected_parity{
      {0, 1, 2, 6},
      {2, 3, 4, 6},
      {4, 5, 0, 6},
  };
  ASSERT_EQ(schema.sparse_parity_with_ordering(), expected_parity);

  Matrix<GF2, 3, 7> expected_h;
  // clang-format off
  expected_h <<
      1, 1, 1, 0, 0, 0, 1,
      0, 0, 1, 1, 1, 0, 1,
      1, 0, 0, 0, 1, 1, 1;
  // clang-format on
  ASSERT_EQ(schema.dense_parity_check_matrix(), expected_h);

  ASSERT_EQ(schema.indices("red"), (vector<int>{0}));
  ASSERT_EQ(schema.indices("green"), (vector<int>{1}));
  ASSERT_EQ(schema.indices("blue"), (vector<int>{2}));

  ((MockDevice *)mock)->measurements = {1, 1, 1, 1, 1, 1, 0, 1};
  ASSERT_EQ(schema.measure("ideal_measure_x"), (vector<bool>{1, 1, 1, 1, 0, 1}));

  ((MockDevice *)mock)->measurements = {1, 1, 1, 1, 1, 0, 1, 1};
  ASSERT_EQ(schema.measure("ideal_measure_z"), (vector<bool>{1, 1, 1, 0, 1, 1}));

  ((MockDevice *)mock)->measurements = {0, 0, 0, 1, 1, 0, 0};
  ASSERT_EQ(schema.measure("input_noise").size(), 0);
}

TEST_F(SchemaTests, StrictModeRejectsMissingInputNoise) {
  TempSchemaFile tmp(minimal_schema_without_input_noise());
  EXPECT_THROW(SyndromeMeasurerWithSchema(tmp.str(),
                                          SchemaCompatibilityMode::StrictCurrent),
               std::logic_error);
}

TEST_F(SchemaTests, BridgeModeNormalizesMissingInputNoise) {
  TempSchemaFile tmp(minimal_schema_without_input_noise());
  QuantumDevice *mock = new MockDevice();
  SyndromeMeasurerWithSchema schema(tmp.str(),
                                    SchemaCompatibilityMode::BridgeLegacy, mock);

  ((MockDevice *)mock)->measurements = {};
  EXPECT_EQ(schema.measure("input_noise").size(), 0);
}

TEST_F(SchemaTests, MissingRequiredCircuitFailsFast) {
  auto schema = minimal_schema_without_input_noise();
  schema.erase("noisy_measure_x");
  TempSchemaFile tmp(schema);
  EXPECT_THROW(
      SyndromeMeasurerWithSchema(tmp.str(), SchemaCompatibilityMode::BridgeLegacy),
      std::logic_error);
}

TEST_F(SchemaTests, MissingIndicesRaisesExplicitError) {
  TempSchemaFile tmp(minimal_schema_without_input_noise());
  SyndromeMeasurerWithSchema schema(tmp.str(), SchemaCompatibilityMode::BridgeLegacy);
  EXPECT_THROW(schema.indices("red"), std::logic_error);
}
