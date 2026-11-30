"""Random schedules for the twoflag tests."""
import random

from twoflag.schedule import Schedule, all_placements


def random_schedule(rng: random.Random) -> Schedule:
    """A uniformly random data order on a uniformly random placement."""
    return Schedule(tuple(rng.sample(range(8), 8)), rng.choice(all_placements()))
