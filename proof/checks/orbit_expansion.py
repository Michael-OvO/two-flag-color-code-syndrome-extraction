"""Lemma (orbit expansion, used by the C++ sweep) and the table counts of T5.

push(T, s) = T o s^{-1} (= T[time_index(s)]) is an action of S_8 on tables.
For the base table B_P of a placement let R_P be the lexicographically least
table of its orbit and tau_P the permutation with B_P = push(R_P, tau_P).
Then kappa_{pi,P} = push(B_P, pi) = push(R_P, pi o tau_P), so one canonical
representative per orbit and one tau per placement generate every schedule
table.  Checked on random (pi, P).

Counts (compared with twoflag/results/d5_summary.json): 547 distinct base
tables among the 954 placements (471 among the legacy 714; the tables include
location column 0; without it there are 588, and modulo E ~ E + 1_8, the
coarsest invariant the verdict depends on, 508); 470 orbits
(409); the number of distinct tables over all 954 x 8! schedules,
sum over orbits of 8!/|Stab(R)|, is 16,944,480 (14,908,320); the numbers of
distinct tables among the valid schedules are 524,520 / 12,336 / 10,048 for
d = 5 / 7 / 9, capped at d or not (T5, last row)."""
import numpy as np

from common import (IDENTITY, Report, all_perms, base_kappa, canonical_placements, events, kappa,
                    kappa_from_columns, legacy_pairs, legacy_sequence, load_valid, rng, suffix_columns, time_index,
                    time_index_matrix)

SEED = 61
N_RANDOM_SCHEDULES = 3000
EXPECTED_VALID_TABLES = {5: 524520, 7: 12336, 9: 10048}
ALL_ONES = 0xFF             # the local pattern 1_8


def least_rows(matrix: np.ndarray) -> np.ndarray:
    """Indices of all rows equal to the lexicographically least row."""
    candidates = np.arange(len(matrix))
    for column in range(matrix.shape[1]):
        values = matrix[candidates, column]
        candidates = candidates[values == values.min()]
        if len(candidates) == 1:
            break
    return candidates


def compose(a, b) -> tuple:
    """a o b."""
    return tuple(a[b[i]] for i in range(8))


def inverse(a) -> tuple:
    out = [0] * 8
    for i, x in enumerate(a):
        out[x] = i
    return tuple(out)


def n_distinct_rows(rows: np.ndarray) -> int:
    as_records = np.ascontiguousarray(rows.astype(np.int8)).view(np.dtype((np.void, rows.shape[1])))
    return len(np.unique(as_records))


def canonical_forms(base_tables: dict, perms: np.ndarray):
    """For every placement P the orbit representative R_P (as bytes) and tau_P,
    and the orbit size of every representative."""
    pushes = time_index_matrix(perms)           # table[pushes[i]] = push(table, perms[i])
    placements_of_table = {}
    for seq, table in base_tables.items():
        placements_of_table.setdefault(table.tobytes(), []).append(seq)
    representative, tau, orbit_size = {}, {}, {}
    for table_bytes, members in placements_of_table.items():
        orbit = np.frombuffer(table_bytes, dtype=np.int8)[pushes]
        least = least_rows(orbit)               # R = push(B, sigma) for each of these sigma: |Stab(R)| of them
        sigma = tuple(int(x) for x in perms[least[0]])
        key = orbit[least[0]].tobytes()
        orbit_size[key] = len(perms) // len(least)
        for seq in members:
            representative[seq], tau[seq] = key, inverse(sigma)
    return representative, tau, orbit_size, len(placements_of_table)


def main() -> int:
    report = Report("orbit_expansion")
    gen = rng(SEED)
    placements = canonical_placements()
    perms = all_perms()
    base_tables = {seq: base_kappa(seq).astype(np.int8) for seq in placements}
    representative, tau, orbit_size, n_base_tables = canonical_forms(base_tables, perms)

    def representative_table(seq) -> np.ndarray:
        return np.frombuffer(representative[seq], dtype=np.int8).astype(np.int64)

    failures = sum(not np.array_equal(representative_table(seq)[time_index(tau[seq])], base_kappa(seq))
                   for seq in placements)
    report.check("B_P == push(R_P, tau_P) for all 954 placements", failures == 0, f"{failures} failures")
    failures = 0
    for _ in range(N_RANDOM_SCHEDULES):
        seq = placements[int(gen.integers(len(placements)))]
        pi = tuple(int(x) for x in gen.permutation(8))
        failures += not np.array_equal(kappa(pi, seq), representative_table(seq)[time_index(compose(pi, tau[seq]))])
    report.check("kappa_{pi,P} == push(R_P, pi o tau_P)", failures == 0,
                 f"{N_RANDOM_SCHEDULES} random schedules, {failures} failures")

    legacy = {legacy_sequence(i) for i in range(len(legacy_pairs()))}
    legacy_placements = [seq for seq in placements if seq in legacy]
    n_legacy_base_tables = len({base_tables[seq].tobytes() for seq in legacy_placements})
    report.check("547 distinct base tables (471 legacy)", (n_base_tables, n_legacy_base_tables) == (547, 471),
                 f"{n_base_tables}, {n_legacy_base_tables}")
    # How the count depends on conventions.  Location column 0 is sigma_0 = (1_8, 0): zero key, no flags.
    n_without_column0 = len({kappa_from_columns(suffix_columns(events(IDENTITY, seq))[1:]).astype(np.int8).tobytes()
                             for seq in placements})
    complement = np.arange(256) ^ ALL_ONES
    n_modulo_complement = len({np.minimum(table, table[complement]).tobytes() for table in base_tables.values()})
    report.check("588 distinct base tables without location column 0; 508 distinct modulo E ~ E + 1_8",
                 (n_without_column0, n_modulo_complement) == (588, 508), f"{n_without_column0}, {n_modulo_complement}")
    orbits = set(representative.values())
    legacy_orbits = {representative[seq] for seq in legacy_placements}
    report.check("470 orbits (409 legacy)", (len(orbits), len(legacy_orbits)) == (470, 409),
                 f"{len(orbits)}, {len(legacy_orbits)}")
    n_tables = sum(orbit_size[key] for key in orbits)
    n_legacy_tables = sum(orbit_size[key] for key in legacy_orbits)
    report.check("distinct schedule tables 16,944,480 (14,908,320 legacy)",
                 (n_tables, n_legacy_tables) == (16944480, 14908320), f"{n_tables}, {n_legacy_tables}")

    for d, expected in EXPECTED_VALID_TABLES.items():
        valid = load_valid(d)
        if valid is None:
            continue
        tables = np.empty((len(valid), 256), dtype=np.int8)
        for i, (placement_id, pi) in enumerate(valid):
            tables[i] = base_tables[placements[placement_id]][time_index(pi)]
        uncapped, capped = n_distinct_rows(tables), n_distinct_rows(np.minimum(tables, d))
        report.check(f"D{d}: {expected:,} distinct tables among the valid schedules (uncapped and capped at {d})",
                     uncapped == capped == expected, f"uncapped {uncapped}, capped {capped}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
