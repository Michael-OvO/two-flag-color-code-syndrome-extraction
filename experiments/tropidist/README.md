# Check with tropidist (2026-12-25)

[tropidist](https://github.com/Fanerst/tropidist) (Cheng, Guo, Pan, arXiv:2611.08247; MIT; commit `6dfdc65`) computes exact distances. We give it matrices and it returns the minimum with its dense Rank DP (`cdist.auto.dp_distance`). Its code is not copied here.

`common.py` builds the matrices from the definitions in the article. It does not import `twoflag/` or `certify/`; the codes come from the generator of the d ≤ 33 review, and the valid schedules from the certified lists. So the search is foreign code, and the input is ours.

## Single schedules, from all fault columns (`schedules.py`, logs/sets.log, random.log, v5.log)

Every schedule of V5 at d = 7, of V7 at d = 7, 9, 11 and of V9 at d = 9, 11; 100,000 of V5 at d = 5; random schedules: 200,000 at d = 5 and 100,000 each at d = 7 and 9. No verdict differs from the certified lists. The minimum weights agree with the certified counts: 8 on all 3,072 schedules of V7 \ V9 at d = 9; see v5.log for V5 \ V7 at d = 7.

## All of V9 at once (`worst.py`, logs/worst.log)

The worst price over V9 is taken for each error pattern on an octagon, and each pattern of price t becomes a chain of t columns. Every schedule of V9 costs at least as much, so a minimum of d means V9 ⊆ V_d. This uses that flags are private, but not the completion weights, Theorem T9, or Lemma S4.5 (the weight-4 gadgets keep all their fault columns).

Minimum = d for every odd d from 5 to 33; up to 27 on one laptop thread (d = 27: 102 s, logs/worst27.log). The schedule of Eq. (1), from all its fault columns, also gives d for every odd d ≤ 25. Controls: with V7 in place of V9 the minimum is d − 1 at d = 9 and 11; lowering one price by one gives d − 1 for 81 or 94 of the 117 patterns tried on each octagon, never less.

d = 29, 31, 33 ran on the cluster (`hpc/tropidist.sbatch`, logs/trop-w*.log): minimum 29, 31, 33. The table has 2^(d+5) entries of one byte, 256 GB at d = 33 (52 minutes on 48 cores).

## All 38,465,280 schedules (`sweep.py`, logs/trop-s*.log, logs/sweep_d*.jsonl.gz)

At d = 5, 7 and 9 every schedule was decided one by one: 794,880, 17,664 and 14,592 are valid, and no verdict differs from the certified lists. The minimum weights at d = 5 and 7 have the same distribution as the certificate's minimum bad sets. 71 core-hours in total on the cluster (32 processes per job).

## Speed

At d = 9 one schedule takes about 0.6 ms on one thread, of which 0.13 ms is the C kernel and the rest is Python: building our columns and tropidist's own planning step (`timing.py`, logs/timing.json). On the same laptop and one thread, our plain search takes 0.2 s and our block method 1.7 ms for a valid schedule, and the toll-table search takes 16 s for all 38,465,280 schedules (`paper/scripts/measure_timing.py`, `paper/scripts/search_timing.json`; 2026-12-30). So the toll-table search is about 300 times faster than the kernel alone and 1,300 times faster with the Python steps. The factor 240 given here and in the article before used the sweep time of a loaded machine on 18 threads.

## Run

    export TROPIDIST=/path/to/tropidist
    python worst.py run 5 7 9 11 13 15 17 19 21 23
    python worst.py control 9
    python schedules.py 9 V7 0 4
