"""The example schedules and the single-block witness shown in the figures."""
from twoflag.analysis.make_figures import example_schedules, witness_on_block
from twoflag.codes import get_code


def test_example_witness_is_a_logical_below_the_distance():
    valid_example, invalid_example = example_schedules()
    assert witness_on_block(valid_example, 9) is None
    assert witness_on_block(invalid_example, 7) is None  # D7-valid
    witness = witness_on_block(invalid_example, 9)
    code = get_code(9)
    error = 0
    for q in witness.hook_qubits + witness.data_errors:
        error ^= 1 << q
    # an undetectable X error of odd weight is a nontrivial logical (every stabilizer has even weight)
    assert code.syndrome(error) == 0 and error.bit_count() % 2 == 1
    assert witness.weight == witness.toll + len(witness.data_errors) == 8
