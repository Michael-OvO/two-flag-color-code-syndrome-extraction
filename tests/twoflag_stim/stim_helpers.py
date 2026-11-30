"""Known schedules and small helpers shared by the twoflag_stim tests."""
import random
from typing import NamedTuple

from twoflag_stim.distance import dem_mechanisms, dem_of, exact_distance
from twoflag_stim.placements import legacy714_placement


class Schedule(NamedTuple):
    pi: list[int]
    placement: str


# Rows of the valid lists, given by their legacy-714 config index.
D5_VALID_CONFIG, D7_VALID_CONFIG = 1573969, 2907270
D5_VALID = Schedule([0, 3, 1, 5, 2, 4, 7, 6], legacy714_placement([0, 2], [0, 7], -1))
D7_VALID = Schedule([0, 6, 7, 2, 3, 1, 4, 5], legacy714_placement([0, 3], [0, 7], -1))
# A D5-valid schedule whose placement is not one of the legacy 714.
D5_VALID_NOT_LEGACY = Schedule([6, 0, 3, 4, 1, 5, 2, 7], "d f1s d d d f2s d d d f2e f1e d")


def capped_distance(circuit, d: int) -> int:
    """Exact fault distance of the circuit, capped at d."""
    return exact_distance(circuit, d - 1, want_witness=False).distance


def random_schedule(rng: random.Random, placements: list[str]) -> Schedule:
    placement = rng.choice(placements)
    pi = list(range(8))
    rng.shuffle(pi)
    return Schedule(pi, placement)


def solver_text(circuit, max_weight: int) -> str:
    """The dem_mindist input for observable 0 of a circuit, written out here and not
    through ``distance.solver_input``, which the package uses."""
    dem = dem_of(circuit)
    mechanisms = dem_mechanisms(dem)
    lines = [f"{dem.num_detectors} {len(mechanisms)} {max_weight}"]
    lines += [f"{int(0 in observables)} {len(detectors)} " + " ".join(map(str, sorted(detectors)))
              for detectors, observables in mechanisms]
    return "\n".join(lines) + "\n"
