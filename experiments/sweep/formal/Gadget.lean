/-
  Local, one-sector octagon pricing. A selection has one bit per pre-event
  location, including location zero. A selected bit toggles the ancilla
  before its event. Flag readout corrections have their own two locations.
  For a fixed mask, only the four flag-event ancilla levels are free.
-/
import Raw

namespace TwoFlag.Chain

inductive Target where
  | data (i : Sharp.Slot)
  | flag (f : Bool)
  deriving DecidableEq, Repr

/-- Every data target occurs once and each flag target twice.
No additional placement restrictions are needed here. -/
structure Gadget where
  events : List Target
  layout : events.Perm (Sharp.slots.map Target.data ++
    [.flag false, .flag false, .flag true, .flag true])

namespace Gadget

theorem width (S : Gadget) : S.events.length = 12 :=
  S.layout.length_eq.trans (by decide)

theorem data_count (S : Gadget) (i : Sharp.Slot) : S.events.count (.data i) = 1 := by
  rw [S.layout.count_eq]
  cases i <;> decide

theorem flag_count (S : Gadget) (f : Bool) : S.events.count (.flag f) = 2 := by
  rw [S.layout.count_eq]
  cases f <;> decide

/-- The parity of the appearances of t in this suffix. -/
def suffix : List Target → Target → Bool
  | [], _ => false
  | e :: es, t => decide (e = t) ^^ suffix es t

/-- The XOR of all selected suffixes, with each location used at most once. -/
def columns : List Target → List Bool → Target → Bool
  | e :: es, b :: bs, t => (b && suffix (e :: es) t) ^^ columns es bs t
  | _, _, _ => false

/-- Running ancilla level starts at a. A toggle at the current event
affects the current target and every later event until the next toggle. -/
def scan : List Target → List Bool → Bool → Target → Bool
  | e :: es, b :: bs, a, t =>
    let u := a ^^ b
    (u && decide (e = t)) ^^ scan es bs u t
  | _, _, _, _ => false

private theorem scan_aux (es : List Target) (bs : List Bool)
    (len : bs.length = es.length) (a : Bool) (t : Target) :
    scan es bs a t = ((a && suffix es t) ^^ columns es bs t) := by
  induction es generalizing bs a with
  | nil => cases bs <;> simp [scan, suffix, columns]
  | cons e es ih =>
    cases bs with
    | nil => simp at len
    | cons b bs =>
      rw [scan, columns, suffix, ih bs (by simpa using len)]
      exact (by decide : ∀ a b c d z : Bool,
        (((a ^^ b) && c) ^^ (((a ^^ b) && d) ^^ z)) =
        ((a && (c ^^ d)) ^^ ((b && (c ^^ d)) ^^ z))) _ _ _ _ _

theorem scan_suffix (S : Gadget) (bs : List Bool)
    (len : bs.length = S.events.length) (t : Target) :
    scan S.events bs false t = columns S.events bs t := by
  simp [scan_aux _ _ len]

def mask (S : Gadget) (bs : List Bool) : Mask :=
  ⟨scan S.events bs false (.data .v0), scan S.events bs false (.data .v1),
   scan S.events bs false (.data .v2), scan S.events bs false (.data .v3),
   scan S.events bs false (.data .v4), scan S.events bs false (.data .v5),
   scan S.events bs false (.data .v6), scan S.events bs false (.data .v7)⟩

theorem mask_slot (S : Gadget) (bs : List Bool) (i : Sharp.Slot) :
    (S.mask bs).atSlot i = scan S.events bs false (.data i) := by
  cases i <;> rfl

private theorem mask_ext {m n : Mask} (h : ∀ i, m.atSlot i = n.atSlot i) : m = n := by
  cases m
  cases n
  simp only [Mask.mk.injEq]
  exact ⟨h .v0, h .v1, h .v2, h .v3, h .v4, h .v5, h .v6, h .v7⟩

private theorem scan_absent (es : List Target) (bs : List Bool) (a : Bool)
    (t : Target) (h : t ∉ es) : scan es bs a t = false := by
  induction es generalizing bs a with
  | nil => cases bs <;> rfl
  | cons e es ih =>
    have he : e ≠ t := fun h' => h (List.mem_cons.mpr (.inl h'.symm))
    have ht : t ∉ es := fun h' => h (List.mem_cons.mpr (.inr h'))
    cases bs with
    | nil => rfl
    | cons b bs => simp [scan, he, ih bs _ ht]

/-- Enumerate toggles by the resulting ancilla levels. At a data event
the requested mask forces a unique level. Both levels remain legal at a flag. -/
def choices (m : Mask) : List Target → Bool → List (List Bool)
  | [], _ => [[]]
  | .data i :: es, a =>
    let u := m.atSlot i
    (choices m es u).map (List.cons (a ^^ u))
  | .flag _ :: es, a =>
    (choices m es false).map (List.cons a) ++ (choices m es true).map (List.cons (!a))

private theorem choices_length (m : Mask) (es : List Target) (a : Bool) :
    (choices m es a).length =
      2 ^ (es.count (.flag false) + es.count (.flag true)) := by
  induction es generalizing a with
  | nil => rfl
  | cons e es ih =>
    cases e with
    | data i => simp [choices, ih]
    | flag f =>
      cases f <;> simp [choices, ih]
      · rw [Nat.add_right_comm, Nat.pow_succ]; omega
      · rw [← Nat.add_assoc, Nat.pow_succ]; omega

theorem sixteen (S : Gadget) (m : Mask) :
    (choices m S.events false).length = 16 := by
  rw [choices_length, S.flag_count, S.flag_count]

/-- Different level choices always produce distinct location selections. -/
theorem choices_nodup (m : Mask) (es : List Target) (a : Bool) :
    (choices m es a).Nodup := by
  have prepend (b : Bool) (xs : List (List Bool)) (hx : xs.Nodup) :
      (xs.map (List.cons b)).Nodup := by
    apply hx.map
    intro x y hne h
    exact hne (List.cons.inj h).2
  induction es generalizing a with
  | nil => simp [choices]
  | cons e es ih =>
    cases e with
    | data i => exact prepend _ _ (ih _)
    | flag f =>
      rw [choices]
      refine List.nodup_append.mpr ⟨prepend _ _ (ih false), prepend _ _ (ih true), ?_⟩
      intro u hu v hv
      obtain ⟨x, _, rfl⟩ := List.mem_map.mp hu
      obtain ⟨y, _, rfl⟩ := List.mem_map.mp hv
      intro h
      have bad := (List.cons.inj h).1
      cases a <;> contradiction

private def Fits (m : Mask) (es : List Target) (bs : List Bool) (a : Bool) : Prop :=
  bs.length = es.length ∧
    ∀ i, Target.data i ∈ es → scan es bs a (.data i) = m.atSlot i

private theorem fits_data (m : Mask) (es : List Target) (bs : List Bool) (a b : Bool)
    (j : Sharp.Slot) (absent : Target.data j ∉ es) :
    Fits m (.data j :: es) (b :: bs) a ↔
      b = (a ^^ m.atSlot j) ∧ Fits m es bs (m.atSlot j) := by
  constructor
  · rintro ⟨len, h⟩
    have hj := h j (by simp)
    simp [scan, scan_absent es bs _ (.data j) absent] at hj
    refine ⟨?_, by simpa using len, ?_⟩
    · rw [← hj]
      cases a <;> cases b <;> rfl
    · intro i hi
      have hne : j ≠ i := fun h' => absent (h'.symm ▸ hi)
      simpa [scan, hne, hj] using h i (by simp [hi])
  · rintro ⟨rfl, len, h⟩
    refine ⟨by simpa using len, ?_⟩
    intro i hi
    have xor : (a ^^ (a ^^ m.atSlot j)) = m.atSlot j :=
      (by decide : ∀ x y : Bool, (x ^^ (x ^^ y)) = y) _ _
    by_cases same : j = i
    · subst i
      simp [scan, xor, scan_absent es bs _ (.data j) absent]
    · have ht : Target.data i ∈ es := by simpa [Ne.symm same] using hi
      simpa [scan, xor, same] using h i ht

private theorem mem_choices_aux (m : Mask) (es : List Target) (bs : List Bool) (a : Bool)
    (uniq : ∀ i, es.count (.data i) ≤ 1) :
    bs ∈ choices m es a ↔ Fits m es bs a := by
  induction es generalizing bs a with
  | nil => simp [choices, Fits]
  | cons e es ih =>
    have sub : ∀ i, es.count (.data i) ≤ 1 := by
      intro i
      have h := uniq i
      rw [List.count_cons] at h
      omega
    cases bs with
    | nil => cases e <;> simp [choices, Fits]
    | cons b bs =>
      cases e with
      | data j =>
        have absent : Target.data j ∉ es := by
          have h := uniq j
          rw [List.count_cons] at h
          simp at h
          exact List.count_eq_zero.mp h
        rw [fits_data m es bs a b j absent]
        simp [choices, ih bs _ sub, eq_comm]
        exact and_comm
      | flag f =>
        cases a <;> cases b <;> simp [choices, ih bs _ sub, Fits, scan]

theorem mem_choices (S : Gadget) (m : Mask) (bs : List Bool) :
    bs ∈ choices m S.events false ↔ bs.length = S.events.length ∧ S.mask bs = m := by
  rw [mem_choices_aux m _ _ _ (fun i => by simp [S.data_count])]
  constructor
  · rintro ⟨len, h⟩
    refine ⟨len, mask_ext ?_⟩
    intro i
    rw [mask_slot]
    apply h
    exact List.count_pos_iff.mp (by simp [S.data_count])
  · rintro ⟨len, rfl⟩
    exact ⟨len, fun i _ => (S.mask_slot bs i).symm⟩

/-- Weight of pre-event fault locations. -/
def flips (bs : List Bool) : Int := (bs.map bit).sum

private theorem flips_nonneg (bs : List Bool) : 0 ≤ flips bs := by
  induction bs with
  | nil => exact Int.le_refl _
  | cons b bs ih =>
    change 0 ≤ bit b + flips bs
    exact Int.add_nonneg (bit_nonneg b) ih

def residual (S : Gadget) (bs : List Bool) (f : Bool) : Bool :=
  scan S.events bs false (.flag f)

def toll (S : Gadget) (bs : List Bool) : Int :=
  flips bs + bit (S.residual bs false) + bit (S.residual bs true)

end Gadget

/-- A subset of the twelve locations and the two flag measurements.
The two independent silent-readout constraints force the correction bits. -/
structure LocalFault (S : Gadget) where
  selection : List Bool
  width : selection.length = S.events.length
  correction : Bool → Bool
  silent : ∀ f, (S.residual selection f ^^ correction f) = false

namespace LocalFault

variable {S : Gadget}

def error (F : LocalFault S) : Mask := S.mask F.selection

def price (F : LocalFault S) : Int :=
  Gadget.flips F.selection + bit (F.correction false) + bit (F.correction true)

theorem nonneg (F : LocalFault S) : 0 ≤ F.price :=
  Int.add_nonneg (Int.add_nonneg (Gadget.flips_nonneg _) (bit_nonneg _)) (bit_nonneg _)

theorem forced (F : LocalFault S) (f : Bool) :
    F.correction f = S.residual F.selection f :=
  (by decide : ∀ a b : Bool, (a ^^ b) = false → b = a) _ _ (F.silent f)

theorem price_toll (F : LocalFault S) : F.price = S.toll F.selection := by
  unfold price Gadget.toll
  rw [F.forced, F.forced]

theorem data_columns (F : LocalFault S) (i : Sharp.Slot) :
    F.error.atSlot i = Gadget.columns S.events F.selection (.data i) := by
  rw [error, Gadget.mask_slot, S.scan_suffix _ F.width]

theorem flag_columns (F : LocalFault S) (f : Bool) :
    F.correction f = Gadget.columns S.events F.selection (.flag f) := by
  rw [F.forced, Gadget.residual, S.scan_suffix _ F.width]

def clear (S : Gadget) (bs : List Bool) (len : bs.length = S.events.length) :
    LocalFault S :=
  ⟨bs, len, S.residual bs, fun _ => Bool.xor_self _⟩

end LocalFault

namespace Gadget

def prices (S : Gadget) (m : Mask) : List Int :=
  (choices m S.events false).map S.toll

theorem prices_length (S : Gadget) (m : Mask) : (S.prices m).length = 16 := by
  rw [prices, List.length_map, S.sixteen]

theorem mem_prices (S : Gadget) (m : Mask) (p : Int) :
    p ∈ S.prices m ↔ ∃ F : LocalFault S, F.error = m ∧ F.price = p := by
  constructor
  · intro h
    obtain ⟨bs, hb, hp⟩ := List.mem_map.mp h
    obtain ⟨len, value⟩ := (S.mem_choices m bs).mp hb
    let F := LocalFault.clear S bs len
    exact ⟨F, value, F.price_toll.trans hp⟩
  · rintro ⟨F, rfl, rfl⟩
    exact List.mem_map.mpr ⟨F.selection, (S.mem_choices _ _).mpr ⟨F.width, rfl⟩,
      F.price_toll.symm⟩

private theorem empty_scan (es : List Target) (t : Target) :
    scan es (List.replicate es.length false) false t = false := by
  induction es with
  | nil => rfl
  | cons e es ih => simp [List.replicate_succ, scan, ih]

private theorem empty_flips (n : Nat) : flips (List.replicate n false) = 0 := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [List.replicate_succ]
    change (0 : Int) + flips (List.replicate n false) = 0
    rw [ih, Int.zero_add]

theorem empty_fault (S : Gadget) :
    ∃ F : LocalFault S, F.error = zeroMask ∧ F.price = 0 := by
  let bs := List.replicate S.events.length false
  let F := LocalFault.clear S bs List.length_replicate
  refine ⟨F, mask_ext ?_, ?_⟩
  · intro i
    change (S.mask bs).atSlot i = _
    rw [mask_slot, empty_scan]
    cases i <;> rfl
  · rw [F.price_toll]
    change S.toll bs = 0
    simp [toll, bs, empty_flips, residual, empty_scan, bit]

end Gadget

/-- Exact price over the sixteen compatible location selections,
including the forced flag measurement faults. -/
def kappa (S : Gadget) : Prices := fun m => (S.prices m).min?.getD 0

theorem kappa_min (S : Gadget) (m : Mask) :
    kappa S m ∈ S.prices m ∧ ∀ p, p ∈ S.prices m → kappa S m ≤ p := by
  apply List.min?_eq_some_iff.mp
  unfold kappa
  cases he : (S.prices m).min? with
  | none =>
    have h := S.prices_length m
    rw [List.min?_eq_none_iff.mp he] at h
    contradiction
  | some p => rfl

theorem kappa_attained (S : Gadget) (m : Mask) :
    ∃ F : LocalFault S, F.error = m ∧ F.price = kappa S m :=
  (S.mem_prices m _).mp (kappa_min S m).1

theorem kappa_lower {S : Gadget} (F : LocalFault S) : kappa S F.error ≤ F.price :=
  (kappa_min S F.error).2 _ ((S.mem_prices _ _).mpr ⟨F, rfl, rfl⟩)

theorem kappa_nonneg (S : Gadget) (m : Mask) : 0 ≤ kappa S m := by
  obtain ⟨F, _, hp⟩ := kappa_attained S m
  rw [← hp]
  exact F.nonneg

theorem kappa_zero (S : Gadget) : kappa S zeroMask = 0 :=
  Int.le_antisymm ((kappa_min S _).2 _ ((S.mem_prices _ _).mpr S.empty_fault))
    (kappa_nonneg S _)

/-- One local selection at the block indexed by (a,b). -/
structure Execution (S : Gadget) where
  a : Nat
  b : Nat
  fault : LocalFault S

def Execution.move {S : Gadget} (e : Execution S) : Move := ⟨e.a, e.b, e.fault.error⟩

/-- The price of any list of actual silent selections dominates the sum
of the corresponding local minima. -/
theorem executions_lower {S : Gadget} (es : List (Execution S)) :
    ((es.map Execution.move).map fun u => kappa S u.error).sum ≤
      (es.map fun e => e.fault.price).sum := by
  induction es with
  | nil => exact Int.le_refl _
  | cons e es ih =>
    simp only [List.map_cons, List.sum_cons]
    exact Int.add_le_add (kappa_lower e.fault) ih

/-- Every list of local masks is attained at its summed minimum. The exact
list equality preserves block coordinates, order, and any distinctness conditions. -/
theorem realize_moves (S : Gadget) (ms : List Move) :
    ∃ es : List (Execution S), es.map Execution.move = ms ∧
      (es.map fun e => e.fault.price).sum = (ms.map fun u => kappa S u.error).sum := by
  induction ms with
  | nil => exact ⟨[], rfl, rfl⟩
  | cons u ms ih =>
    obtain ⟨es, hm, hp⟩ := ih
    obtain ⟨F, hv, hk⟩ := kappa_attained S u.error
    let e : Execution S := ⟨u.a, u.b, F⟩
    have he : e.move = u := by simp [e, Execution.move, hv]
    refine ⟨e :: es, ?_, ?_⟩
    · rw [List.map_cons, he, hm]
    · simp only [List.map_cons, List.sum_cons, hp]
      exact congrArg (fun p => p + (ms.map fun u => kappa S u.error).sum) hk

/-- One sector with explicit silent location/readout selections on distinct
octagons. As in costs, ordinary data flips pay for the remaining support. -/
def localCosts (S : Gadget) (L : Nat) (w : Int) : Prop :=
  ∃ (ps : List Sharp.Point) (es : List (Execution S)),
    Sharp.logical L 0 ps ∧
    (∀ u ∈ es.map Execution.move, u.a + u.b < L) ∧
    ((es.map Execution.move).map fun u => (u.a,u.b)).Nodup ∧
    w = (((es.map Execution.move).foldl Move.act ps).length : Int) +
      (es.map fun e => e.fault.price).sum

theorem realize_costs {S : Gadget} {L : Nat} {w : Int}
    (hw : costs (kappa S) L w) : localCosts S L w := by
  obtain ⟨ps, ms, log, legal, uniq, eqn⟩ := hw
  obtain ⟨es, hm, hp⟩ := realize_moves S ms
  refine ⟨ps, es, log, ?_⟩
  rw [hm, hp]
  exact ⟨legal, uniq, eqn⟩

theorem minimize_costs {S : Gadget} {L : Nat} {w : Int}
    (hw : localCosts S L w) : ∃ v, costs (kappa S) L v ∧ v ≤ w := by
  obtain ⟨ps, es, log, legal, uniq, rfl⟩ := hw
  refine ⟨_, ⟨ps, es.map Execution.move, log, legal, uniq, rfl⟩, ?_⟩
  exact Int.add_le_add (Int.le_refl _) (executions_lower es)

theorem preserves_kappa (S : Gadget) (L : Nat) :
    preserves L (localCosts S L) ↔ preserves L (costs (kappa S) L) := by
  constructor
  · exact fun h w hw => h w (realize_costs hw)
  · intro h w hw
    obtain ⟨v, hv, le⟩ := minimize_costs hw
    exact Int.le_trans (h v hv) le

end TwoFlag.Chain
