# Two-flag schedules at d = 11 (and a first look at d = 13)

**Update (2026-12-30).** V11 = V9 is certified (`certify/results/d11/`), and V_d = V9 is proved for every odd d ≥ 9 (Theorem T10, `report/proof/09_sufficiency.tex`).

**Status: unrefereed research notes. Not certified.** One research agent produced this on 2026-11-30. It finished its computations, but it hit a model usage limit while writing up. No independent referee has checked it, and certcheck does not cover d = 11.

## Headline (as the notes state it)

- **V11 = V9:** over all 954 × 8! = 38,465,280 schedules, exactly the 14,592 D9-valid schedules preserve d = 11 on the [[71,1,11]] patch. Every other schedule has an explicit bad set of 8, 9 or 10 faults.
- **The gap shifts up:** the 3,072 schedules of V7∖V9 have minimum bad-set weight exactly 10 at d = 11.
- **d = 13:** V13 = V9 by one method only (the block method).
- **Conjecture:** V_d = V9 for all odd d ≥ 9.

The summary table with each statement's status (proved, verified by computation, or conjectured) is in `notes/00_summary.md`. `notes/05_certificate.md` lists what a certificate at the d = 9 standard would still need:
- a plain meet-in-the-middle on all 14,592 valid schedules (about 1,100 core-hours, i.e. a DCC job);
- certcheck extended to keys longer than 64 bits and to a half size of 5;
- the D11 supports added to the repository;
- an independent author;
- Stim runs in the Z sector and over several rounds.

## Caveats

- Some notes still contain unfilled placeholders such as `MITM_COST`, `MITM_N`, `STIM_N` and `D13_SUMMARY`. The write-up was cut off before the agent filled them in. The numbers are in `logs/`.
- The code in `src/` was written against a `git archive` of commit 7b9b4ef and has not been run against the current tree. It includes `blk11.cpp` (block method at d = 11), `mitm11.cpp` (plain search, pass-decomposed), `kdp11.cpp`, `gen488.py` (patch generator) and the Python checks.
- Large outputs (17 MB stream files) were left out. Only logs under 500 kB are included.
- This overlaps with `experiments/beyond_d9` (C31), which reached V9 = … = V17 by a different route (an exact frontier DP). The two agree on V11 = V9.
