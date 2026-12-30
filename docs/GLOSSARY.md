# Glossary

One meaning per term. Where the code or the proof once used a word in two
senses, the second table says so and says how it was resolved. Symbols are
those of `report/proof`; identifiers are those of the current tree.

## Terms

| term | meaning | symbol in the proof | where defined in code |
|---|---|---|---|
| **code** D_d | The 4.8.8 color code of odd distance d: n = (d² + 2d − 1)/2 data qubits (7, 17, 31, 49, 71 for d = 3, 5, 7, 9, 11) and (d − 1)(d − 3)/8 weight-8 checks (0, 1, 3, 6, 10). Self-dual CSS, k = 1. Given by its check supports, whose listed order matters (see *local index*). | D_d | `twoflag/codes.py` (`SUPPORTS`); own copies in `certify/certcheck.cpp` §3, `twoflag_stim/circuits.py`, `proof/checks/lib/codes.py` |
| **local index** | Position i of a qubit in the listed support of a check: local index i of a weight-8 check is `support[i]`. All counts are relative to this labelling. | – | `twoflag/schedule.py` |
| **placement** | The time order of the 12 CNOTs of a weight-8 gadget: 8 data CNOTs and two per flag, written as a 12-character string over `D`, `1`, `2`. Admissible: each flag's window (between its two CNOTs) encloses at least one data CNOT. Counted up to swapping the labels `1` and `2`; the canonical string has `1` as its first flag character. There are **954**. The *placement id* is the index in the ASCII-sorted list (`1` < `2` < `D`). | P | `twoflag/placements.py`; `certcheck.cpp` §4 (filter of all 3^12 strings) |
| **π (pi)** | The order of the data CNOTs, a permutation of 0..7: the g-th data CNOT in time acts on local index π[g]. Written as 8 digits, e.g. `06723145`; numbered by its Lehmer (lexicographic) rank, 0..40319. | π | `twoflag/permutations.py` |
| **schedule** | A pair (placement, π), used on **every** weight-8 check of the code. 954 × 8! = 38,465,280 schedules. The weight-4 checks always use the fixed single-flag gadget `d0 F d1 d2 F d3`. | S = (π, P) | `twoflag/schedule.py` (`Schedule`) |
| **fault** | One elementary error of the one-round model, counted with weight 1: `q<i>` (X on data qubit i), `f<row>.<k>` (flipped measurement of flag k of check `row`), `g<row>.<p>` (X on the syndrome ancilla of check `row` just before its CNOT number p). These names are defined in the header of `certcheck.cpp`. | column | `certcheck.cpp` §5; `twoflag/columns.py` |
| **key** | The effect of a fault, or of a set of faults, packed into one word: data parity, syndrome bits, flag bits. Keys add by XOR. | key(·), with flags | `certcheck.cpp` §5 (`Fault.key`) |
| **bad set** | A set of distinct faults whose keys XOR to exactly "parity 1, syndrome 0, flags 0": an undetected error with a nontrivial logical effect. | bad set | `certcheck.cpp` header and §6 (`is_bad_set`) |
| **w\*** | w\*(S): the minimum size of a bad set of schedule S at a given d (the *minimum bad-set weight*). It is at most d, because a weight-d logical of data errors is always a bad set. | w\*(S) | `twoflag/verify.py`; `min_bad_weight_capped` in the CLI |
| **valid** | A schedule is valid at d (*preserves distance d*, *Dd-valid*) if it has no bad set of fewer than d faults, i.e. w\*(S) ≥ d. certcheck generalises this to a bound W: valid for W means no bad set of at most W faults; "preserves d" is W = d − 1. | S ∈ V_d | `certcheck.cpp` header |
| **V_d** | The set of schedules valid at d. \|V_5\| = 794,880, \|V_7\| = 17,664, \|V_9\| = 14,592, and V_9 ⊂ V_7 ⊂ V_5. V_d = V_9 for every odd d ≥ 9 (Theorem T10). | V_d | `certify/results/d{5,7,9}_valid.txt.gz` |
| **witness** | An explicit bad set of fewer than d faults, given as a list of fault names; the proof that a schedule is *not* valid. In the stream, a `W` line. A *minimum witness* is one of size w\*(S) according to the generator; certcheck verifies that it is a bad set, which makes its size an upper bound on w\*. | – | stream format in `certify/README.md` |
| **block** | One weight-8 check of the code, together with its gadget. D5 has 1 block, D7 has 3, D9 has 6. (For the other use of the word, see *block of the block method* and the collisions below.) | block b | `twoflag/verify.py` |
| **toll, κ (kappa)** | κ_S(E): the least number of faults inside one weight-8 gadget under schedule S that leave the data error E on that check with all of its flags silent (flag-measurement faults included in the count). E is an 8-bit *local pattern*. κ_{π,P}(E) = κ_{id,P}(T) with T_g = E_{π[g]}, so a placement has one *base table* and π only relabels it. | κ_S(E) | `twoflag/tables.py` (`kappa_table`, `schedule_kappa`) |
| **μ (mu)** | μ_d(s): the *coset-weight table* of the code, the least weight of a data error with key s (syndrome and parity). It does not depend on the schedule. | μ_d | `proof/checks/lib/tables.py` (`mu_table`) |
| **fixed-part table M** | M_d(s): the least number of *fixed* faults (data faults and the faults of the weight-4 gadgets) that produce key s with all weight-4 flags silent. The weight-4 lemma of the proof shows M_d = μ_d. | M_d | `twoflag/tables.py` (`fixed_cost_table`) |
| **danger profile** | m_d^b(E) = M_d(key of E on block b, plus the logical): how many more data errors turn the local error E into an undetected logical. A block alone is safe iff κ_S(E) + m_d^b(E) ≥ d for every E. | m_d^b | `twoflag/analysis/common.py` |
| **type profile** | The danger profile with its distance dependence removed, m_d^b − (d − 5), read in a reference labelling. Only two exist: boundary and interior octagons. | μ_type | `twoflag/analysis/structure.py` (`type_profiles`) |
| **legacy714** | The 714 of the 954 placements that the earlier search covered, and its way of addressing a schedule by one integer, the *config index* = pair · 40320 + Lehmer rank of π. 714 × 8! = 28,788,480 schedules. | Definition "legacy" | `twoflag/legacy714.py` |
| **gap (in a placement)** | A slot between data CNOTs: gap g is the slot after g data CNOTs, g = 0..8. A flag window is a gap interval. Used by the legacy714 encoding and by claim C24. | – | `twoflag/legacy714.py`, `twoflag/placements.py` (`flag_gaps`) |
| **gap schedules, gap stage** | The 3,072 schedules of V_7 ∖ V_9 (valid at d = 7, not at d = 9), and the stage `run_certification gap --distance 9 [--method mitm]` that, run by both methods, certifies w\* = 8 exactly for each of them (claim C27). | V_7 ∖ V_9 | `certify/run_certification.py` (`stage_gap`, `gap_record`) |
| **difference list, difference stage** | The 777,216 schedules of V_5 ∖ V_7, and the stage `run_certification difference --distance 7 [--method mitm]` that, run by both methods, certifies their minimum weights at d = 7: 5 for 269,760 and 6 for 507,456 (claim C30). | V_5 ∖ V_7 | `certify/run_certification.py` (`stage_difference`, `difference_record`) |
| **generator** | `twoflag/cpp/twoflag.cpp` in `--witness-stream` mode: for every schedule it claims `V` (valid) or gives a witness. Untrusted. | – | `twoflag/cpp/twoflag.cpp` |
| **stream** | The generator's output, one line per schedule of the space, piped into certcheck. | – | `certify/README.md` |
| **checker** | `certify/certcheck.cpp`: verifies every witness, proves every `V` claim, counts coverage. Trusted. | – | `certify/certcheck.cpp` |
| **plain search** | certcheck's meet-in-the-middle method for a VALID verdict (`--method mitm`): enumerate every set of at most ⌈W/2⌉ distinct keys and look for two that meet. Shares neither code nor idea with the generator. | – | `certcheck.cpp` §7 |
| **block method** | certcheck's fast method for a VALID verdict (`--method block`, the default): enumerate all fault subsets of each gadget, keep the cheapest flag-neutral ones, combine at most one per gadget through a table of the data-qubit code. Shares no code with the generator but shares its central idea. See [block_method.md](block_method.md). | – | `certcheck.cpp` §8 |
| **block of the block method** | The faults of one gadget in certcheck's fault list: its flag faults and its ancilla faults. Weight-4 gadgets are blocks too (7 faults; a weight-8 gadget has 14). | – | `certcheck.cpp` §8 (`BlockLayout`) |
| **option** | In the block method: a smallest flag-neutral subset of one block for a given XOR value, kept unless as few data faults give the same value. | – | `certcheck.cpp` §8 (`Option`) |
| **certified** | Decided by `certcheck` under the rules of `certify/README.md`: for the counts, a verified witness for every invalid schedule, both methods on every valid one, full coverage; for the gap and difference statements, both methods on every schedule of the list, each recorded in its own stage file. | – | `certify/results/certificate_summary.json` |
| **baseline** | The original code and data release of Pato, Tansuwannont and Brown, at the git tag `archive/with-baseline`. | – | `README.md`, section Baseline |
| **earlier code** | The owner's two-flag code of 2025-06 to 2026-04, removed from the tree and kept at the git tag `archive/pre-cleanup`. | – | `README.md`, "History" |

## Naming collisions found by the readability audit

The audit of 2026-11-29 listed words that meant several things, and concepts
that had several names. Resolutions are in the code as of commit `18a6cfb`.

| collision | resolution |
|---|---|
| **`mu`** was (a) the coset-weight table μ_d in `proof/checks`, where it was also passed around as "the fixed-part table"; (b) the d-independent type profile in `twoflag/analysis/structure.py`. Meanwhile `twoflag` called the fixed-part table `M`. | (a) keeps the name: `mu_table` is μ_d. A parameter that receives the fixed-part table is now `fixed_cost` (`proof/checks/lib/dp.py`; `Verifier.fixed_cost` in `twoflag/verify.py`, formerly `Verifier.M`). (b) is `type_profile` in identifiers (`block_type_profile`, `type_profiles`); "mu" survives there only as the symbol μ_type in docstrings and as a column name in printed tables. |
| **"block"** is a weight-8 check in the proof and in `twoflag`; in certcheck's block method it is the fault group of any gadget, weight-4 included. | Not renamed. Each use is defined where it occurs (`twoflag/verify.py`; SETTING of §8 in `certcheck.cpp`; in `report/proof`, a weight-8 row up to Section "The two exact methods for a valid claim" of `06_computation.tex`, and any gadget in that section's block layout). This glossary keeps "block" for the first and writes "block of the block method" for the second. |
| The **12-character placement string** was called `placement`, `seq`, `s`, `P`, and in `twoflag_stim` a "code" (`placement_codes`), which collides with the color code. | `placement` / placement *string* everywhere; `twoflag_stim.placements.placement_strings` (formerly `placement_codes`). Its index is `placement_id`. |
| A **fault** is a "column" (`twoflag`, `proof`), a "fault" with a "key" (certcheck), a "mechanism" with a "symptom" (`twoflag_stim`, from Stim's detector error model). | The words stay, because each follows its source (the proof text, the checker, Stim). The labels are unified: `twoflag/columns.py` now names its columns with the fault names of the stream (`q<i>`, `f<row>.<k>`, `g<row>.<p>`). A DEM mechanism is a different object (one Pauli component of a circuit noise channel), not a renamed column. |
| The **weight bound** was `cap`, `d`, `bound`, `max_weight`, `W`, `h`. | In certcheck it is W in comments and `max_weight` in code and on the command line (`--max-weight`), always meaning "sets of at most W faults". `cap` is kept for capped table entries only; the magic number 13 for "not capped" is the named constant `KAPPA_UNCAPPED` in `twoflag/tables.py`, and `kappa_table` asserts that no entry reaches it. |
| **"legacy"** meant the 714-placement encoding, the pre-cleanup code, and the baseline release. | *legacy714* for the encoding (`twoflag/legacy714.py`, `Schedule.from_legacy714`, `Schedule.legacy714_index`, `--placements legacy714`, `legacy714_placement` in `twoflag_stim`); *earlier code* or `archive/pre-cleanup` for the removed code; *baseline* for Pato's release. This holds for the code, `README.md`, `docs/` and the register. The report (`report/`) was not renamed and still says "legacy" for both of the first two: "legacy space", "legacy placements" and "legacy counts" mean legacy714; "legacy checker", "legacy source" and "legacy port" mean the earlier code. |
| Two different structs were both called **`Model`**, one in the generator and one in the checker. | The generator's is `FixedPart` (`twoflag/cpp/twoflag.cpp`); `Model` is the checker's only. |
| **"exhaustive"** in the certificate's key names. `valid_exhaustively_verified` and the `exhaustive` stage date from certcheck 1, when the plain search was the only method. | The names are kept, because the report cites them, and are explained in `certify/README.md` and in the header of `certcheck.cpp`: in `certificate_summary.json`, `valid_exhaustively_verified` is the number of valid schedules confirmed by the plain search, and `valid_proved_by_block_method` the number proved by the block method. In a raw stream stage file the first key counts the `V` claims proved inline by whichever method ran, which is the block method. |
| **"gap"** is a slot between data CNOTs and also the set V_7 ∖ V_9. | Both stay; see the two glossary entries. Code that means the second says `gap_schedules` or "gap stage". |
| **"witness"** is a bad set in the certificate and, in `twoflag_stim`, the set of mechanisms of a logical error returned by `dem_mindist`. | Same idea at two levels (column model, circuit DEM); the names stay. |

## Status words used in `RESEARCH_LOG.md`

This is the legend of the claims register, copied word for word from
`RESEARCH_LOG.md`; if the two ever differ, the register is right.

- `proved`: a written proof in `report/proof`, unless the status names
  another place (only C29 does: program headers). Where the proof hands a
  finite computation to a program that it names, the status adds the
  proof's own term, "+ finite check" or "computer-assisted".
- `certified`: decided by `certify/certcheck.cpp` under the rules of
  `certify/README.md` (the counts, and the two statements about minimum
  weights; both methods of the checker are required for each).
- `verified`: established by computation over the whole stated set and
  reproduced by independent programs in the repository, which the evidence
  column names.
- `supported`: evidence that is not exhaustive or not independent (samples,
  one implementation, measurements whose scripts are not in the repository).
- `open`, `refuted`, `superseded`.
- "checked by reading the code": used only for statements about the
  repository's own code (part of C29). The evidence column names the files
  and the searches that show it. It is not one of the statuses above.
- "corroborated by Stim": an addition that may follow the status (C2, C3)
  or appear in the evidence column; it is never a status and never changes
  one (see the rule above).

"The rule above" is the register's rule that Stim never carries a claim; see
also [stim_search_audit.md](stim_search_audit.md).
