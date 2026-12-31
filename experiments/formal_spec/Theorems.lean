import Five
import Change
import Counts
import NoGo
import Reduce
import Shapes
import Noiseless
import Products

/-!
# The theorems of the article

The statements use only the definitions of `Spec.lean`.  The distance is `d = 2L+3`, so `d ≥ 5` is `1 ≤ L` or `a+b < L` for
some octagon `(a,b)`, and `d ≥ 9` is `3 ≤ L`.  Every proof is a reference to another file.
-/
set_option autoImplicit false
namespace Article
open Spec

/-- The code has distance `2L+3`. -/
theorem code_distance (L : Nat) :
    (∃ e, Logical L e ∧ e.length = 2*L+3) ∧ ∀ e, Logical L e → 2*L+3 ≤ e.length :=
  Spec.code_distance L

/-- Every assignment of schedules has a circuit for every number of rounds.  The theorems about circuits are therefore not
empty. -/
theorem circuits_exist (P : Plan) (L R : Nat) : ∃ c, Measures c P L R ∧ Prepares L c :=
  exists_circuit P L R

/-- The set of schedules of the article has 38,465,280 elements. -/
theorem number_of_schedules : ∃ l : List Schedule, l.Nodup ∧ l.length = 38465280 ∧ ∀ S, S ∈ l ↔ S.Listed :=
  total_count

/-- **Proposition 1** (completeness).  A schedule with two flags that preserves some distance `d ≥ 5` is in the set of the
article, up to exchanging the names of the flags.  The names do not matter. -/
theorem completeness {S : Schedule} (two : S.flags = 2) {L : Nat} (hL : 1 ≤ L) (valid : S.Valid L) :
    ∃ T : Schedule, T.Listed ∧ (T.steps = S.steps ∨ T.steps = S.steps.map Step.exchange) :=
  complete two hL valid

theorem names_of_flags {S T : Schedule} (hS : S.flags = 2) (hT : T.flags = 2) (e : T.steps = S.steps.map Step.exchange)
    (L : Nat) : T.Valid L ↔ S.Valid L :=
  valid_rename hS hT e L

/-- An error that violates no check and acts on an even number of qubits is a product of checks.  This is why only the errors of odd weight are
logical errors. -/
theorem even_errors {L : Nat} {e : List Qubit} (nd : e.Nodup) (on : ∀ q ∈ e, OnCode L q)
    (none : ∀ a : Face, a.On L → odd (a.qubits.countP fun q => q ∈ e) = false) (even : odd e.length = false) :
    ∃ fs : List Face, (∀ a ∈ fs, a.On L) ∧ ∀ q, q ∈ e ↔ odd (fs.countP fun a => q ∈ a.qubits) = true :=
  products nd on none even

/-- **Proposition 2** (columns describe the circuit).  For every circuit and each type of error `x`, the least number of faults that cause a
logical error is the size of the smallest bad set of columns. -/
theorem columns {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) (x : Bool) (n : Nat) :
    (∃ F, (RoundError L c F ∧ OddWeight (final c F) x) ∧ cost F ≤ n) ↔ ∃ C, Bad P L x C ∧ C.length ≤ n :=
  bad_columns hc x n

/-- A schedule preserves the distance if and only if it is `d`-valid.  As in the article, only the columns of X errors are needed. -/
theorem columns_valid {P : Plan} {L : Nat} {S : Schedule} (all : ∀ a b, P.octagon 0 true a b = S) :
    S.Valid L ↔ ∀ C, Bad P L true C → 2*L+3 ≤ C.length :=
  valid_columns all

/-- **Proposition 2** (any circuit).  One circuit with the schedule `S` in all octagon gadgets has distance `2L+3` if and only if
all of them do, for every interleaving of the gadgets.  The Z-type gadgets may run in reversed order. -/
theorem any_interleaving {c : List Op} {P : Plan} {L : Nat} {S : Schedule} (hc : Measures c P L 1)
    (hx : ∀ a b, P.octagon 0 true a b = S) (hz : ∀ a b, P.octagon 0 false a b = S ∨ P.octagon 0 false a b = S.reverse) :
    Distance (RoundError L c) (2*L+3) ↔ S.Valid L :=
  valid_any hc hx hz

/-- The CNOTs in the opposite order preserve the same distances. -/
theorem time_reversal {S : Schedule} {L : Nat} (valid : S.Valid L) : S.reverse.Valid L :=
  valid_reverse valid

/-- **Theorem 1** (reduction), for all schedules, valid or not, and for each type of error `x` separately.  At most `n` faults can cause a
logical error in one round if and only if there are data errors `e` and, for every octagon, faults of its gadget of type `x` that raise no
flag, together at most `n`, which add up to a logical operator.  The right side depends on the circuit only through the schedules of the
gadgets of type `x`, so both types of error have the same least number of faults if both gadgets of every octagon use the same schedule. -/
theorem reduction {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) (x : Bool) (n : Nat) :
    (∃ F, (RoundError L c F ∧ OddWeight (final c F) x) ∧ cost F ≤ n) ↔
      ∃ (A : Nat × Nat → List Loc) (e y : List Qubit),
        (∀ f ∈ octagons L, Quiet (P.octagon 0 x f.1 f.2) (A f)) ∧ (∀ q ∈ e, OnCode L q) ∧
        Logical L y ∧ Adds (e ++ (octagons L).flatMap fun f => left f.1 f.2 (A f)) y ∧
        e.length + ((octagons L).map fun f => (A f).length).sum ≤ n :=
  Spec.reduction hc x n

/-- **Theorem 2(a)** (critical patterns).  Faults of one gadget on one octagon and data errors cause no logical error with fewer than
`2L+3` faults if and only if no critical pattern of the octagon is produced by fewer than four faults, where the data errors are on the octagon. -/
theorem one_octagon (S : Schedule) {L a b : Nat} (hl : a+b < L) :
    (∀ (A : List Loc) (e y : List Qubit), Quiet S A → (∀ q ∈ e, OnCode L q) →
        Logical L y → Adds (left a b A ++ e) y → 2*L+3 ≤ A.length + e.length) ↔
      ∀ (A : List Loc) (e Y : List Qubit), Quiet S A → (∀ q ∈ e, q ∈ (Face.octagon a b).qubits) →
        Critical L a b Y → Adds (left a b A ++ e) Y → 4 ≤ A.length + e.length :=
  single_octagon S hl

/-- A pattern is critical if and only if its complement on the octagon is, so that both can be counted as one. -/
theorem complement {L a b : Nat} (h : a+b < L) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔ Critical L a b (([0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ p)).map (vertex a b)) :=
  critical_complement h hp

/-- **Theorem 2(b)**.  A boundary octagon has five critical patterns, and an interior octagon with the same orientation of the labels
(the same parity of `a+b`) has these five and four more.  A pattern is given by its labels; of a pattern and its complement,
the one with label 0 is counted. -/
theorem boundary_and_interior (r : Nat) (hr : r < 2) :
    ∃ A B : List (List Nat), A.Nodup ∧ B.Nodup ∧ A.length = 5 ∧ B.length = 5+4 ∧ (∀ p ∈ A, p ∈ B) ∧
      ∀ L a b, a+b < L → (a+b) % 2 = r → ∀ p,
        (a+b+1 = L → (p ∈ A ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)))) ∧
        (a+b+1 < L → (p ∈ B ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)))) :=
  pattern_kinds r hr

/-- The two orientations, at the same or at different distances, differ by the reflection that exchanges the labels 0 and 1, 2 and 3, 4 and 5, 6 and 7. -/
theorem orientation {L L' a b a' b' : Nat} (h : a+b < L) (h' : a'+b' < L') (side : a+b+1 = L ↔ a'+b'+1 = L')
    (parity : (a+b) % 2 ≠ (a'+b') % 2) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔ Critical L' a' b'
      (([0,1,2,3,4,5,6,7].filter fun k => decide ((if k % 2 = 0 then k+1 else k-1) ∈ p)).map (vertex a' b')) :=
  critical_reflect h h' side parity hp

/-- **Theorem 2(c)**.  There are 5 critical patterns at `d = 5`, 12 at `d = 7`, and the same 14 at all larger distances.  Each set
contains the preceding one. -/
theorem number_of_patterns : ∃ A B C : List (List Nat), A.Nodup ∧ B.Nodup ∧ C.Nodup ∧
    A.length = 5 ∧ B.length = 12 ∧ C.length = 14 ∧ (∀ p ∈ A, p ∈ B) ∧ (∀ p ∈ B, p ∈ C) ∧
    (∀ p, p ∈ A ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < 1 ∧ Critical 1 a b (p.map (vertex a b))) ∧
    (∀ p, p ∈ B ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < 2 ∧ Critical 2 a b (p.map (vertex a b))) ∧
    ∀ L, 3 ≤ L → ∀ p, p ∈ C ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < L ∧ Critical L a b (p.map (vertex a b)) :=
  pattern_counts

/-- **Theorem 3** (critical patterns decide validity), for circuits in which every octagon and each of its two checks has a schedule of
its own, with any number of flags.  The distance is `2L+3` if and only if no critical pattern of any octagon is produced by fewer than
four faults.  The faults are those of one gadget, and data errors on its octagon. -/
theorem patterns_decide {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) :
    Distance (RoundError L c) (2*L+3) ↔
      ∀ x a b, a+b < L → ∀ (A : List Loc) (e Y : List Qubit), Quiet (P.octagon 0 x a b) A →
        (∀ q ∈ e, q ∈ (Face.octagon a b).qubits) → Critical L a b Y → Adds (left a b A ++ e) Y → 4 ≤ A.length + e.length :=
  each_octagon hc

/-- The same with faults anywhere in the circuit. -/
theorem patterns_in_circuit {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) :
    Distance (RoundError L c) (2*L+3) ↔
      ∀ a b Y, a+b < L → Critical L a b Y → ∀ x F, Leaves L c F x Y → 4 ≤ cost F :=
  critical_patterns hc

/-- Different schedules on different octagons: it is enough that each of them, or its reverse, is valid. -/
theorem different_schedules {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1)
    (h : ∀ x a b, a+b < L → (P.octagon 0 x a b).Valid L ∨ (P.octagon 0 x a b).reverse.Valid L) :
    Distance (RoundError L c) (2*L+3) :=
  valid_mixed hc h

/-- **Corollary 1** (all distances), for schedules with any number of flags: the valid schedules are the same for all `d ≥ 9`, and
they are valid at `d = 7` and `d = 5`, hence at every distance. -/
theorem all_distances (S : Schedule) :
    (∀ L, 3 ≤ L → (S.Valid L ↔ S.Valid 3)) ∧ (S.Valid 3 → S.Valid 2) ∧ (S.Valid 2 → S.Valid 1) ∧
      ((∀ L, S.Valid L) ↔ S.Valid 3) :=
  ⟨fun _ hL => same_from_nine S hL, valid_nested S, valid_nested' S, every_distance S⟩

/-- The numbers of valid schedules at `d = 5`, `7` and `9`. -/
theorem numbers_of_valid :
    (∃ l : List Schedule, l.Nodup ∧ l.length = 794880 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid 1) ∧
    (∃ l : List Schedule, l.Nodup ∧ l.length = 17664 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid 2) ∧
    (∃ l : List Schedule, l.Nodup ∧ l.length = 14592 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid 3) :=
  ⟨count_five, count_seven, count_nine⟩

/-- Exactly 14,592 schedules of the set preserve every distance. -/
theorem number_for_all_distances :
    ∃ l : List Schedule, l.Nodup ∧ l.length = 14592 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ ∀ L, S.Valid L :=
  let ⟨l, nd, len, h⟩ := count_all
  ⟨l, nd, len, fun S => (h S).1⟩

/-- The schedule of Eq. (1) preserves every distance. -/
theorem example_schedule : article.Listed ∧ ∀ L, article.Valid L :=
  ⟨⟨rfl, by decide⟩, article_valid⟩

/-- Some schedule preserves `d = 7` but no distance from 9 on. -/
theorem seven_is_not_enough : ∃ S : Schedule, S.Listed ∧ S.Valid 2 ∧ ∀ L, 3 ≤ L → ¬ S.Valid L :=
  ⟨seven, ⟨rfl, by decide⟩, seven_valid.1, seven_valid.2⟩

/-- **Theorem 4** (necessity).  If one gadget of one octagon has at most one flag, fewer than `d` faults cause a logical error.  The other
gadgets may have any schedules. -/
theorem necessity {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) {x : Bool} {a b : Nat} (hl : a+b < L)
    (one : (P.octagon 0 x a b).flags ≤ 1) : ∃ F, RoundError L c F ∧ cost F < 2*L+3 :=
  one_flag hc hl one

/-- The detectors of a memory experiment have fixed values without faults if and only if the order of the gadgets satisfies the crossing
condition, Eq. (6) of the article.  The same holds for each basis `x`. -/
theorem crossing_condition {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (hR : 0 < R) (x : Bool) :
    Crossing c L R ↔ ∀ f, Trivial x f → Undetected L R x (carried c f) :=
  ⟨fun cr _ tr => (trivial_undetected hc hR cr tr).1, crossing_of hc x⟩

/-- Then the logical result has a fixed value too. -/
theorem logical_result {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (hR : 0 < R) (cr : Crossing c L R) (x : Bool)
    {f : Frame} (tr : Trivial x f) : ¬ OddWeight (carried c f) x :=
  (trivial_undetected hc hR cr tr).2

/-- **Theorem 5** (repeated rounds), first part, for all schedules.  If every octagon keeps its schedule, a logical error in `R` rounds takes
at least as many faults as a logical error of the same type in one round. -/
theorem rounds_at_least {c₁ c : List Op} {P : Plan} {L R : Nat} (one : Measures c₁ P L 1) (hc : Measures c P L R) (hR : 0 < R)
    (x : Bool) (fixed : ∀ r a b, r < R → P.octagon r x a b = P.octagon 0 x a b) {F : List Fault} (hF : MemoryError L R x c F) :
    ∃ F₁, (RoundError L c₁ F₁ ∧ OddWeight (final c₁ F₁) x) ∧ cost F₁ ≤ cost F :=
  rounds_to_one one hc hR x fixed hF

/-- If the gadgets of type `x` run in a part of their own in some round, both numbers are equal, also for invalid schedules. -/
theorem rounds_separate {c₁ c : List Op} {P : Plan} {L R r : Nat} (one : Measures c₁ P L 1) (hc : Measures c P L R) (hR : r < R)
    (x : Bool) (fixed : ∀ r a b, r < R → P.octagon r x a b = P.octagon 0 x a b) (sep : Separate c x r) (n : Nat) :
    (∃ F, MemoryError L R x c F ∧ cost F ≤ n) ↔ ∃ F₁, (RoundError L c₁ F₁ ∧ OddWeight (final c₁ F₁) x) ∧ cost F₁ ≤ n :=
  ⟨fun ⟨_, hF, hn⟩ => let ⟨F₁, h, le⟩ := rounds_to_one one hc (by omega) x fixed hF; ⟨F₁, h, Nat.le_trans le hn⟩,
    fun ⟨_, ⟨hF, w⟩, hn⟩ => let ⟨F, h, le⟩ := one_to_rounds one hc hR fixed sep hF w; ⟨F, h, Nat.le_trans le hn⟩⟩

/-- **Theorem 5**, second part.  If one round has distance `2L+3`, the memory experiment has circuit distance `2L+3` for every number of
rounds, in both bases. -/
theorem rounds_exactly {c₁ c : List Op} {P : Plan} {L R : Nat} (one : Measures c₁ P L 1)
    (dist : Distance (RoundError L c₁) (2*L+3)) (fixed : ∀ r x a b, r < R → P.octagon r x a b = P.octagon 0 x a b)
    (hc : Measures c P L R) (hR : 0 < R) (prep : Prepares L c) (x : Bool) : Distance (MemoryError L R x c) (2*L+3) :=
  memory_distance one dist fixed hc hR prep x

/-- **Changing schedules** (Theorem T11 of the Supplemental Material).  From `d = 7` on, every gadget in every round may use another valid
schedule with two flags. -/
theorem changing_schedules {c : List Op} {P : Plan} {L R : Nat} (hL : 2 ≤ L) (hc : Measures c P L R) (hR : 0 < R)
    (prep : Prepares L c) (x : Bool)
    (valid : ∀ r a b, r < R → a+b < L → (P.octagon r x a b).flags = 2 ∧ (P.octagon r x a b).Valid L) :
    Distance (MemoryError L R x c) (2*L+3) :=
  Spec.changing_schedules hL hc hR prep x valid

/-- At `d = 5` this is false: with two valid schedules in two rounds that satisfy the crossing condition, three faults cause a logical error. -/
theorem changing_schedules_five : ∃ (P : Plan) (c : List Op) (F : List Fault), Measures c P 1 2 ∧ Prepares 1 c ∧ Crossing c 1 2 ∧
    (∀ r x a b, (P.octagon r x a b).Listed ∧ (P.octagon r x a b).Valid 1) ∧ MemoryError 1 2 true c F ∧ cost F = 3 :=
  changing_five

end Article
