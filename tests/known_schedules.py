"""Reference schedules with known verdicts, shared by the test suites.

Plain data only: this module imports no package, so every suite can use it
without giving up its independence.  ``min_bad_weight[d]`` is the exact
minimum bad-set weight on the distance-d code, capped at d; the schedule
preserves distance d iff the value equals d.
"""
from typing import NamedTuple


class KnownSchedule(NamedTuple):
    placement: str  # canonical 12-character placement string
    pi: str  # data order as a digit string
    placement_id: int
    legacy714_index: int | None  # config index in the legacy714 encoding, if the placement has one
    min_bad_weight: dict[int, int]


D9_VALID = KnownSchedule("1DDDD2DD1DD2", "51436720", 306, 7606505, {5: 5, 7: 7, 9: 9})
D9_VALID_ID34 = KnownSchedule("12DDD1DDDD2D", "06723145", 34, 2907270, {5: 5, 7: 7, 9: 9})
D9_INVALID_D7_VALID = KnownSchedule("1DDD2DD1DD2D", "31254067", 264, 6184974, {5: 5, 7: 7, 9: 8})
D7_INVALID_D5_VALID = KnownSchedule("12DD1DDDDD2D", "03152476", 21, 1573969, {5: 5, 7: 5, 9: 7})
D7_INVALID_D5_VALID_TWISTED = KnownSchedule("1DD21DDDDD2D", "03152476", 188, 25846609, {5: 5, 7: 5, 9: 7})
D5_INVALID = KnownSchedule("12D12DDDDDDD", "01234567", 0, None, {5: 3, 7: 5, 9: 5})
