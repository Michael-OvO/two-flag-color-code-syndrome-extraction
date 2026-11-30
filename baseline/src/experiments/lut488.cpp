///////////////////////////////////////////////////////////////////////////////
// lut488: lookup table for one two-flag schedule of the d = 9 4.8.8 code
// (two-flag project, 2026; not part of the original release).
//
//   lut488 --in schema.json [--t 4] [--no-write]
//
// Builds the effective parity matrix from the schema's event lists and the
// lookup table of every fault combination of size <= t. generate_lookup_table
// throws if two such combinations share a syndrome-and-flag pattern but differ
// in logical class, so a run that finishes with t = 4 shows that every
// combination of at most 4 faults (in the one-round model) is decoded
// correctly. An invalid schedule must make it throw.
///////////////////////////////////////////////////////////////////////////////
#include "../error_correction/two_flag_488.h"
#include "../schema/schema.h"
#include <tclap/CmdLine.h>

using namespace codez;

int main(int argc, char **argv) {
  TCLAP::CmdLine cmd("Two-flag 4.8.8 d = 9 lookup table", ' ', "0.1");
  TCLAP::ValueArg<std::string> inArg("i", "in", "schema JSON", true, "", "string", cmd);
  TCLAP::ValueArg<int> tArg("t", "t", "max faults", false, 4, "int", cmd);
  TCLAP::SwitchArg noWrite("w", "no-write", "do not write the table", cmd, false);
  cmd.parse(argc, argv);

  SyndromeMeasurerWithSchema schema(inArg.getValue());
  Matrix<GF2, 24, 49> h = schema.dense_parity_check_matrix();
  auto info = TwoFlagSchemaInfo::read(inArg.getValue());
  auto h_eff = effective_parity_events<24, 49, 30, 180>(h, info);
  std::cout << "schedule " << info.placement << " " << info.pi << ", t = "
            << tArg.getValue() << "\n";
  try {
    auto lut = generate_lookup_table(h_eff, tArg.getValue());
    std::cout << "entries: " << lut.size() << "\n";
    if (!noWrite.getValue()) {
      write_to_file<54>(info.lut_filename(), lut);
      std::cout << "wrote " << info.lut_filename() << "\n";
    }
    std::cout << "RESULT distinguishable t=" << tArg.getValue() << "\n";
  } catch (std::logic_error &e) {
    std::cout << "RESULT NOT distinguishable t=" << tArg.getValue() << ": "
              << e.what() << "\n";
    return 2;
  }
  return 0;
}
