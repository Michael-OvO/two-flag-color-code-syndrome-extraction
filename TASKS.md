# Pending tasks

One shared queue for the two Claude sessions and the owner. RESEARCH_LOG.md
remains the record of what we believe and why. This file only says who does
what next.

## Lanes

| Lane | Session | Owns |
|---|---|---|
| **Research** | "Two-flag Steam code color proof" | proofs, certcheck, d = 11 and general d, RESEARCH_LOG.md claims, paper science and text (`paper/`, `certify/`, `twoflag/`, `proof/`, `experiments/d11`, `experiments/beyond_d9`) |
| **Ops** | "Balint outreach / 4.8.8 vs Steane" | collaborator outreach, `baseline/` and the 4.8.8-vs-Steane simulation (`experiments/488_vs_steane`), DCC setup and job scripts (`hpc/`, except `hpc/certify_d11.sbatch` and other certcheck jobs, which belong to research), submission logistics |
| **Owner** | Michael | every decision below marked **owner**; moving main, sending messages, approving DCC bulk runs. (Sessions commit and push to `two-flag-proof` regularly, as the owner asked; `main` moves only with the owner's yes.) |

Rules:
- Each session edits only its own lane's rows and files.
- A result crosses lanes as a note in the other lane's rows, or as a message between sessions. It doesn't cross by one session editing the other's files.
- Results from the ops lane reach the paper only through the research lane, which adds the claim to RESEARCH_LOG.md before any text cites it.
- Nothing is called certified unless certcheck certifies it. d = 11 and general d stay preliminary until the research lane says otherwise.
- Status values: `todo`, `doing`, `blocked (reason)`, `done (date, evidence)`.

## Owner decisions (blocking)

| # | Decision | Unblocks | Status |
|---|---|---|---|
| O1 | Confirm the old D9 Stim runs and D5 SAT solution (C9, C10) were joint work with Balint | sending the WhatsApp message (S1) | done (2026-12-02, owner: "This is mostly my work but he did have some suggestions on it." Credit as owner's work with suggestions from Balint) |
| O2 | Send the WhatsApp message to Balint | S2, S3 | todo (owner; O1 done 2026-12-02) |
| O3 | Approve the d = 11 certcheck DCC run (measured: about 2,440 core-hours plain search + 6 block) | R2 | done (2026-11-30, owner: "Yes, submit both") |
| O4 | Author block: Balint Pato and Kenneth R. Brown added (2026-11-30, commit 6907902); confirm author order (Wang, Pato, Brown) and all three affiliations | R9 | doing (names done; order and affiliations open) |
| O5 | Supply TODO-AUTHOR facts: affiliation, e-mail, funding, licence, Zenodo DOI, AI-tool versions, author contributions | R9 | todo |
| O6 | Commit the untracked ops files (`TASKS.md`, `experiments/488_vs_steane/`, `hpc/baseline_*.sbatch`) | none | done (2026-11-30, committed to `two-flag-proof` under the standing commit-and-push instruction) |
| O7 | Resolve "UCC papers" (read as QEC so far) | none | todo |

## Research lane

| # | Task | Status |
|---|---|---|
| R1 | certcheck 2.1 for d = 11 on branch `certcheck-d11` (pushed, 01453d5): d <= 9 regression on DCC 135/135 fields identical; d = 11 smoke test passes | done (2026-11-30) |
| R2 | d = 11, V9 ⊆ V11 by both methods: SLURM arrays 63030539 (block, 16 shards) and 63030540 (mitm, 912 shards, %25) on scavenger, outputs /work/jw927/twoflag-d11/run; 16 shards timed out on two slow nodes and were resubmitted with 2 h and NSHARDS=912 as job 63058235 (both nodes excluded; an earlier resubmission, 63053607, lacked NSHARDS and was cancelled before doing any work); then `d11_shards merge`. The other inclusion needs R12 | done (2026-12-01, `certify/results/d11/merged.json` on `certcheck-d11` 05b5ed4: block and mitm agree on all 14,592, certified; claim C34) |
| R3 | Fable audit of the certcheck 2.1 extension before calling d = 11 certified (owner chose: Opus writes now, Fable audits), planned for 2026-12-04 | done (2026-12-06): pass with fixes. No soundness bug; 60,000 wide-path brute-force cases, 11 mutants, malicious-stream and negative-control runs clean. Fixed on certcheck-d11 (80e5ae4, regression evidence next commit): shard records committed and merge reproduces merged.json; merge hardened; README. Open before the paper calls d = 11 certified: recorded negative control on V7∖V9 at d = 11 (DCC, ~2 core-hours, owner OK needed); one checker version (re-certify d ≤ 9 with 2.1) or cite 2.0/2.1 with the regression; paper trust-base wording (128-bit keys, W ≤ 10, pass partition in the plain search, hash data table, d11_shards in the trusted Python, mutation figure is 2.0-only) |
| R4 | Independent referee (Fable, after 2026-12-04) of C31 (`experiments/beyond_d9`) and C32 (`experiments/d11`): port the scripts to the current tree and re-run d = 5 to 17 on DCC | todo |
| R5 | All-d proof of V_d = V9 for odd d >= 9 (Fable): missing pieces are the subadditivity lemma SUB for d >= 19 and a typeset proof of the ladder Lemma L; candidate route is a fixed point of the frontier DP under adding one lattice period | doing (2026-12-02, owner: "Try the proof first" — proof attempted before submission, ahead of R4; Fable agent working from experiments/beyond_d9/README.md) Fable attempt stopped at usage limit (resets 2026-12-04). Meanwhile, owner: "Yes, run d = 19": SUB(D_19) frontier DP on DCC, job 63116371 (hpc/d19_frontier.sbatch; d=17 regression, d=19 sub, d=19 control; plans experiments/beyond_d9/logs/plan_19_*.txt, 36 state bits, ~128 GB). Done: result 19, control 18, d=17 regression 17; SUB now open only for d >= 21). In the paper as Observation obs:larger (uncertified; R4 to run before submission). Proof attempt resumes with Fable after 2026-12-04. |
| R6 | Toll tables for a different schedule on each block type (does it enlarge V9 or ease the all-d proof?) | todo |
| R7 | Open items from earlier: structural proof of D9 ⊆ D7; d_circ = w* for arbitrary crossing-valid interleavings | todo |
| R8 | Supplemental Material file (does not exist yet) | todo |
| R9 | Fill in TODO-AUTHOR items and the author block | blocked (O4, O5) |
| R11 | Paper finishing: Fig. 4(b) and the architecture figure show Result 3 (V5∖V7, w* in {5,6}) and Fig. 4's caption cites it; abstract trimmed to about 255 words with the Steane comparison (2026-12-01). Left: final hostile read (Fable, with R3/R4 after 2026-12-04) | doing |
| R12 | d = 11 witness stream (other inclusion, V11 ⊆ V9): on branch `certcheck-d11` (0f8a871, b189267) kdp11 adopted as the untrusted generator (`twoflag/cpp/kdp11.cpp`), `d11_shards stream` stage, `hpc/certify_d11_stream.sbatch`. DCC: cross-check against the certified d = 5, 7, 9 lists passed (job 63053898, 2026-12-01: accepted at all three, valid lists 794,880 / 17,664 / 14,592 identical to the certified ones), then the d = 11 stream (job 63053903, after the cross-check passes); `merge` then reports `v11_equals_v9_certified` | done (2026-12-01, stream 63053903 accepted in 160 s; `v11_equals_v9_certified: true`; claim C34, preliminary until R3) |
| R13 | Optional, owner to choose: blind second checker from the written definitions (proposed by the "Lean for proof verification" session, which also offered DRAT/LRAT lower-bound proofs and Lean for the reduction lemmas); near-MLE decoder for the memory experiment (physics referee) | todo (owner) |
| R10 | 4.8.8-vs-Steane result (S8, cd081be) recorded as claim C33 (`supported`, Monte Carlo) and, on the owner's yes, added to the paper as Sec. `sec:steane` (one paragraph in 08_related.tex, values `s8.*` generated from the S8 result files) plus one sentence in the conclusion. S9 (d4a5d95) added on 2026-12-01: C33 amended, the paragraph reports the low-p tail and wi100 idle curve (values `s9.*`), abstract and conclusion now say the valid schedules fall behind Steane below threshold. Reopened 2026-12-01: S10 found a decoder bug affecting every 4.8.8 curve (fix 7cb9ad6); C33 provisional, paper text flagged; rewrite after the ops rerun (about 40 core-hours, owner's OK needed)  S10 (ec87ccb) in on 2026-12-01: C33 restored, paragraph rewritten from the fixed-decoder curves (values `s10.*`), abstract and conclusion say tie near threshold and within statistics below it; PROVISIONAL flags removed. Optional: wi100 idle rerun (~20 core-hours, owner) | done (2026-12-01) |
| R14 | Scope of certification beyond d = 11 (2026-12-01). Key width: d = 13 needs 112 key bits and 97 data bits, inside certcheck 2.1 (125) and kdp11 (syndrome key 49 <= 52); d = 15 (148) and d = 17 (189) need 256-bit keys in both. Timing (DCC 63082899, kdp11 df74e770, 16 threads): d = 13 setup 4 s, 200 V9 schedules all valid in 159 s = 12.7 core-s each (d = 11: about 0.14), so the d = 13 generator side is about 50 core-hours, dominated by the 14,592 survivors; the full sweep did not finish in 45 min, consistent with that. certcheck's block method at d = 13 is untimed (needs the d = 13 table first). Plain search beyond d = 11 is out of reach. Per-schedule cost grows about 90x per distance step, so this route ends at d = 13 (maybe 15); the frontier DP of C31 (d = 17 in 2 min) is the scalable route and feeds R5 | todo (owner: certify d = 13 block-only, or invest in the frontier DP as a trusted method) |

## Ops lane

| # | Task | Status |
|---|---|---|
| S1 | WhatsApp draft to Balint (Balint only; co-authorship; ask how to bring Ken in) | done (2026-11-30, drafted in session); waiting for O1, O2 |
| S2 | First call with Balint: questions on the fault model, multi-round use, author order, the LUT "items" count | blocked (O2) |
| S3 | Bring Ken in, following Balint's advice | blocked (S2) |
| S4 | Baseline on DCC: Zenodo configs, 71/71 C++ tests, `genconf` tables (`tccd9` 67,166,572 entries, matching the README) | done (2026-11-30, jobs 63026423, 63027771) |
| S5 | Reproduce the concatenated Steane curve near 1e-3 to 4e-3; pilot p_L = 1.01e-3 at p = 1.6e-3 | done (2026-11-30, DCC job 63028958: pseudothreshold 1.62e-3 vs the paper's 1.64e-3, points within 1.5 sigma; `experiments/488_vs_steane/baseline_repro.md`) |
| S6 | Schema generator for the D9 two-flag circuits; gates: DEM distance 9 on valid schedules and < 9 on an invalid control, agreement with `twoflag/`, location count | done (2026-11-30, `experiments/488_vs_steane/schema488.py`; `check_schema488.py`: exact circuit distance equals the twoflag w* in both bases on 501 schedules, 0 mismatches (200 valid give 9; invalid give 3–8, including one with certified w* = 8); locations 240 Z / 228 X gates, 108 prep+meas, calibration 216/96 on the baseline schema; log `results/schema_gates.jsonl`) |
| S7 | Multi-flag lookup table and time-decoder bit layout; gate: every combination of at most 4 faults decodes correctly | done (2026-11-30, DCC job 63030962: `lut488` t = 4 table builds on 3 valid schedules (about 34.5M entries, 30 s each) and throws on the w* = 8 control `D1D2DDDD1DD2 47312506`; end-to-end `online_decode -c 488_d9` smoke run, job 63031565: 2/16,000 at p = 1e-3, 170/6,000 at p = 4e-3, smoke only, not a curve; code in `baseline/src/error_correction/two_flag_488.h`, `baseline/src/experiments/lut488.cpp`, `hpc/s7_lut_gate.sbatch`) |
| S8 | Rank valid schedules by number of weight-5 bad sets, run the best, a median one and an invalid control, compare pseudothresholds | done (2026-11-30, `experiments/488_vs_steane/s8_results.md`: ranking over a seeded 200-schedule sample (job 63032518); curves jobs 63035243 to 63035246. Pseudothreshold best 1.603e-3, median 1.620e-3, worst 1.539e-3, w* = 8 control 1.487e-3, against Steane 1.619e-3: a statistical tie near threshold. p_L(1e-3)/Steane: 1.01, 1.13, 1.24, 1.30. Slope p^4 vs p^5 not resolvable at p >= 1e-3; needs S9. Handed to research for R10) |
| S9 | Low-p tail and an idle-noise curve for both codes (DCC; ask the owner about size) | done (2026-12-01, `experiments/488_vs_steane/s9_results.md`; jobs 63044426 (tail), 63044730/63044731 (wi100 idle). No idle noise, p = 5e-4: Steane 5.6e-6, best two-flag 7.4e-6 (ratio 1.33 ± 0.08), w* = 8 control 8.2e-6; local slope 5e-4 to 7e-4: Steane 4.9, best 4.0, control 4.4. Idle wi100: pseudothreshold Steane 6.58e-4, 4.8.8 6.41e-4 (tie); 4.8.8 1.4× worse at 3.2e-4. Tie near threshold, Steane ahead in the tail; the valid schedule shows no p^5, which points at the multi-round protocol/time decoder rather than w*. Proposed S10: inject all ≤ 4-fault sets through the full protocol. Handed to research for R10) |
| S10 | Find why the two-flag tail is p^4: inject faults through the full protocol (owner: "Yes, scope S10", "Yes, rerun", "Yes, add control") | done (2026-12-01, `experiments/488_vs_steane/s10_results.md`. Bug: the time decoder counted each flag bit as a fault, and one fault can raise both octagon flags; fixed in 7cb9ad6 (count flagged gadgets). Fault-counting smoke at 3.2e-3: 0 errors with <= 4 faults for fixed 4.8.8 and Steane. Rerun (jobs 63074151/2, 63081098/9, about 60 core-hours): best p* 1.619e-3 = Steane; p_L(5e-4) 6.05e-6 vs Steane 5.58e-6 (1.09 ± 0.07, was 1.33); slope 4.6 (was 4.0) vs Steane 4.9; w* = 8 control 1.2× the best, p* 1.495e-3. S9 idle curves not rerun. Handed to research for C33) |
| S11 | Idle-noise (wi100) curve for 4.8.8 best with the fixed decoder; Steane's S9 idle numbers stand (decoder unchanged for it) (owner: "Yes, rerun idle") | done (2026-12-02, job 63090194; `s10_results.md` "S11". Fix changes idle numbers little; p* tied 6.41e-4 vs 6.58e-4; Steane ahead below threshold, 1.35 ± 0.10 at 3.2e-4. Owner: "Yes, add a sentence"; added to sec:steane and conclusion) |

See `experiments/488_vs_steane/PLAN.md` for the plan behind S5 to S9.
