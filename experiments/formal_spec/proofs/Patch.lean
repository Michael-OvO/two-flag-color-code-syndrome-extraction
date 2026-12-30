import Propagate
import Blocks

/-! The code of the specification is the patch of `../../sweep/formal`, and both describe the same logical errors. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points Move)
abbrev P := Sharp.Point

def slot : Nat → Sharp.Slot
  | 0 => .v0 | 1 => .v1 | 2 => .v2 | 3 => .v3 | 4 => .v4 | 5 => .v5 | 6 => .v6 | _ => .v7

def number : Sharp.Slot → Nat
  | .v0 => 0 | .v1 => 1 | .v2 => 2 | .v3 => 3 | .v4 => 4 | .v5 => 5 | .v6 => 6 | .v7 => 7

theorem slot_number (i : Sharp.Slot) : slot (number i) = i := by cases i <;> rfl
theorem number_lt (i : Sharp.Slot) : number i < 8 := by cases i <;> decide
theorem number_slot {k : Nat} (h : k < 8) : number (slot k) = k := by
  rcases k with _|_|_|_|_|_|_|_|k <;> first | rfl | omega

theorem xy_vertex (a b : Int) (k : Nat) : Sharp.xy (Sharp.atOct a b (slot k)) = vertex a b k := by
  rw [Sharp.oct_coordinates]
  rcases k with _|_|_|_|_|_|_|k <;> rfl

theorem xy_number (a b : Int) (i : Sharp.Slot) : Sharp.xy (Sharp.atOct a b i) = vertex a b (number i) := by
  rw [← xy_vertex, slot_number]

theorem vertex_inj {a b : Int} {j k : Nat} (hj : j < 8) (hk : k < 8) (h : vertex a b j = vertex a b k) : j = k := by
  rw [← xy_vertex, ← xy_vertex] at h
  rw [← number_slot hj, ← number_slot hk, Sharp.slot_inj a b _ _ (Sharp.xy_injective _ _ h)]

/-- The faces of the specification are the checks of the other files. -/
theorem to_check {L : Nat} {a : Face} (h : a.On L) :
    ∃ F, Sharp.actual L 0 F ∧ a.qubits = (Sharp.checkPoints L F).map Sharp.xy := by
  cases a with
  | octagon a b =>
    simp only [Face.On] at h
    refine ⟨.oct a b, Or.inl ⟨by omega, by omega, by omega⟩, ?_⟩
    have h1 : (b : Int) ≠ -1 := by omega
    have h2 : (a : Int) ≠ -1 := by omega
    have h3 : (a : Int) + b < L := by omega
    simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, h3, ← xy_vertex, slot]
  | square a b =>
    simp only [Face.On] at h
    exact ⟨.sq a b, ⟨by omega, by omega, by omega⟩, by simp [Face.qubits, Sharp.checkPoints, Sharp.square, Sharp.xy]⟩
  | hypotenuse a b =>
    simp only [Face.On] at h
    refine ⟨.oct a b, Or.inl ⟨by omega, by omega, by omega⟩, ?_⟩
    have h1 : (b : Int) ≠ -1 := by omega
    have h2 : (a : Int) ≠ -1 := by omega
    have h3 : ¬ (a : Int) + b < L := by omega
    simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, h3, ← xy_vertex, slot]
  | top a =>
    simp only [Face.On] at h
    refine ⟨.oct a (-1), Or.inr (Or.inl ⟨rfl, by omega, by omega, by omega⟩), ?_⟩
    simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, ← xy_vertex, slot]
  | right b =>
    simp only [Face.On] at h
    refine ⟨.oct (-1) b, Or.inr (Or.inr ⟨rfl, by omega, by omega, by omega⟩), ?_⟩
    have h1 : (b : Int) ≠ -1 := by omega
    simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, ← xy_vertex, slot]

theorem of_check {L : Nat} {F : Sharp.Face} (h : Sharp.actual L 0 F) :
    ∃ a : Face, a.On L ∧ a.qubits = (Sharp.checkPoints L F).map Sharp.xy := by
  cases F with
  | sq a b =>
    obtain ⟨ha, hb, hl⟩ := h
    obtain ⟨a, rfl⟩ := Int.eq_ofNat_of_zero_le ha
    obtain ⟨b, rfl⟩ := Int.eq_ofNat_of_zero_le hb
    exact ⟨.square a b, by simp only [Face.On]; omega, by simp [Face.qubits, Sharp.checkPoints, Sharp.square, Sharp.xy]⟩
  | oct a b =>
    rcases h with ⟨ha, hb, hl⟩ | ⟨rfl, ha, hl, ho⟩ | ⟨rfl, hb, hl, he⟩
    · obtain ⟨a, rfl⟩ := Int.eq_ofNat_of_zero_le ha
      obtain ⟨b, rfl⟩ := Int.eq_ofNat_of_zero_le hb
      have h1 : (b : Int) ≠ -1 := by omega
      have h2 : (a : Int) ≠ -1 := by omega
      by_cases h3 : (a : Int) + b < L
      · refine ⟨.octagon a b, by simp only [Face.On]; omega, ?_⟩
        simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, h3, ← xy_vertex, slot]
      · refine ⟨.hypotenuse a b, by simp only [Face.On]; omega, ?_⟩
        simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, h3, ← xy_vertex, slot]
    · obtain ⟨a, rfl⟩ := Int.eq_ofNat_of_zero_le ha
      refine ⟨.top a, by simp only [Face.On]; omega, ?_⟩
      simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, ← xy_vertex, slot]
    · obtain ⟨b, rfl⟩ := Int.eq_ofNat_of_zero_le hb
      refine ⟨.right b, by simp only [Face.On]; omega, ?_⟩
      have h1 : (b : Int) ≠ -1 := by omega
      simp [Face.qubits, Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, ← xy_vertex, slot]

theorem on_code {L : Nat} {q : Qubit} : OnCode L q ↔ ∃ p, Sharp.physical L 0 p ∧ Sharp.xy p = q := by
  constructor
  · rintro ⟨a, ha, hq⟩
    obtain ⟨F, hF, e⟩ := to_check ha
    rw [e] at hq
    obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hq
    exact ⟨p, (Sharp.physical_iff L 0 p (by omega)).mpr ⟨F, hF, hp⟩, rfl⟩
  · rintro ⟨p, hp, rfl⟩
    obtain ⟨F, hF, h⟩ := (Sharp.physical_iff L 0 p (by omega)).mp hp
    obtain ⟨a, ha, e⟩ := of_check hF
    exact ⟨a, ha, by rw [e]; exact List.mem_map.mpr ⟨p, h, rfl⟩⟩

theorem qubits_nodup {L : Nat} {a : Face} (h : a.On L) : a.qubits.Nodup := by
  obtain ⟨F, hF, e⟩ := to_check h
  rw [e]
  exact (TwoFlag.Chain.check_closed hF).1.map _ fun _ _ hne e => hne (Sharp.xy_injective _ _ e)

/-! ### Logical errors as sets of points -/

/-- The error `T` is the logical operator `ys`. -/
def Is (L : Nat) (T : Qubit → Bool) (ys : Points) : Prop :=
  Sharp.logical L 0 ys ∧ ∀ q, T q = true ↔ q ∈ ys.map Sharp.xy

theorem mem_xy {ys : Points} {p : P} : Sharp.xy p ∈ ys.map Sharp.xy ↔ p ∈ ys := by
  constructor
  · intro h
    obtain ⟨r, hr, e⟩ := List.mem_map.mp h
    exact Sharp.xy_injective _ _ e ▸ hr
  · exact fun h => List.mem_map.mpr ⟨p, h, rfl⟩

theorem sub_length {α : Type} [DecidableEq α] {ps qs : List α} (hn : ps.Nodup) (hs : ∀ p ∈ ps, p ∈ qs) :
    ps.length ≤ qs.length := by
  induction ps generalizing qs with
  | nil => simp
  | cons p ps ih =>
    obtain ⟨fresh, hn⟩ := List.nodup_cons.mp hn
    have mem : p ∈ qs := hs p (by simp)
    have pos := List.length_pos_of_mem mem
    have h := ih hn (qs := qs.erase p) (fun q hq =>
      (List.mem_erase_of_ne (fun (he : q = p) => fresh (he ▸ hq))).mpr (hs q (List.mem_cons_of_mem _ hq)))
    rw [List.length_erase_of_mem mem] at h
    rw [List.length_cons]
    omega

theorem same_length {α : Type} [DecidableEq α] {ps qs : List α} (hp : ps.Nodup) (hq : qs.Nodup)
    (h : ∀ p, p ∈ ps ↔ p ∈ qs) : ps.length = qs.length :=
  Nat.le_antisymm (sub_length hp fun p => (h p).mp) (sub_length hq fun p => (h p).mpr)

theorem xy_nodup {ys : Points} (h : ys.Nodup) : (ys.map Sharp.xy).Nodup :=
  h.map _ fun _ _ hne e => hne (Sharp.xy_injective _ _ e)

theorem is_cut {L : Nat} {T : Qubit → Bool} {ys : Points} (nd : ys.Nodup)
    (h : ∀ q, T q = true ↔ q ∈ ys.map Sharp.xy) {F : Sharp.Face} (hF : Sharp.actual L 0 F) :
    ((Sharp.checkPoints L F).map Sharp.xy).countP T = (Sharp.intersection L F ys).length := by
  rw [List.countP_eq_length_filter, ← List.length_map (f := Sharp.xy) (as := Sharp.intersection L F ys)]
  apply same_length ((xy_nodup (TwoFlag.Chain.check_closed hF).1).filter _) (xy_nodup (nd.filter _))
  intro q
  simp only [List.mem_filter, h, List.mem_map, decide_eq_true_eq]
  constructor
  · rintro ⟨⟨p, hp, rfl⟩, r, hr, e⟩
    rw [Sharp.xy_injective _ _ e] at hr
    exact ⟨p, ⟨hr, hp⟩, rfl⟩
  · rintro ⟨p, ⟨hp, hr⟩, rfl⟩
    exact ⟨⟨p, hr, rfl⟩, p, hp, rfl⟩

/-- Data qubits as points of the plane of the older modules. -/
theorem points_of {L : Nat} : ∀ l : List Qubit, l.Nodup → (∀ q ∈ l, OnCode L q) →
    ∃ ys : Points, ys.Nodup ∧ (∀ p ∈ ys, Sharp.physical L 0 p) ∧ ys.map Sharp.xy = l := by
  intro l
  induction l with
  | nil => exact fun _ _ => ⟨[], by simp, by simp, rfl⟩
  | cons q l ih =>
    intro nd h
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
    obtain ⟨ys, h1, h2, h3⟩ := ih nd fun q hq => h q (List.mem_cons_of_mem _ hq)
    obtain ⟨p, hp, rfl⟩ := on_code.mp (h q (by simp))
    refine ⟨p :: ys, List.nodup_cons.mpr ⟨fun hm => fresh ?_, h1⟩, ?_, by rw [List.map_cons, h3]⟩
    · rw [← h3]; exact mem_xy.mpr hm
    · intro r hr
      rcases List.mem_cons.mp hr with rfl | hr
      · exact hp
      · exact h2 r hr

/-- An error of odd weight that violates no check is a logical operator. -/
theorem is_of_odd {L : Nat} {T : Qubit → Bool} (on : ∀ q, T q = true → OnCode L q)
    (even : ∀ a : Face, a.On L → odd (a.qubits.countP T) = false)
    (weight : ∃ e : List Qubit, e.Nodup ∧ (∀ q, q ∈ e ↔ T q = true) ∧ odd e.length = true) :
    ∃ ys, Is L T ys := by
  obtain ⟨e, nd, mem, w⟩ := weight
  obtain ⟨ys, h1, h2, h3⟩ := points_of e nd fun q hq => on q ((mem q).mp hq)
  have h : ∀ q, T q = true ↔ q ∈ ys.map Sharp.xy := fun q => by rw [h3]; exact (mem q).symm
  refine ⟨ys, ⟨h1, h2, ?_, fun F hF => ?_⟩, h⟩
  · rw [← h3, List.length_map] at w
    simpa [odd] using w
  · rw [Sharp.dot_is_intersection hF h2, ← is_cut h1 h hF]
    obtain ⟨a, ha, e⟩ := of_check hF
    have := even a ha
    rw [e, odd, beq_eq_false_iff_ne] at this
    omega

theorem Is.even {L : Nat} {T : Qubit → Bool} {ys : Points} (h : Is L T ys) {a : Face} (ha : a.On L) :
    odd (a.qubits.countP T) = false := by
  obtain ⟨F, hF, e⟩ := to_check ha
  rw [e, is_cut h.1.1 h.2 hF]
  have := Sharp.closed_checks h.1 F hF
  simp [odd, this]

theorem Is.weight {L : Nat} {T : Qubit → Bool} {ys : Points} (h : Is L T ys) :
    ∃ e : List Qubit, e.Nodup ∧ (∀ q, q ∈ e ↔ T q = true) ∧ odd e.length = true :=
  ⟨ys.map Sharp.xy, xy_nodup h.1.1, fun q => (h.2 q).symm, by simp [odd, h.1.2.2.1]⟩

/-- Multiplying a logical operator by a check gives a logical operator. -/
theorem Is.check {L : Nat} {T : Qubit → Bool} {ys : Points} (h : Is L T ys) {a : Face} (ha : a.On L) :
    ∃ zs, Is L (fun q => T q ^^ decide (q ∈ a.qubits)) zs := by
  obtain ⟨F, hF, e⟩ := to_check ha
  obtain ⟨nd, ph, even, par⟩ := TwoFlag.Chain.check_closed hF
  refine ⟨_, TwoFlag.Chain.flip_logical h.1 nd ph even par, fun q => ?_⟩
  rw [e]
  by_cases on : ∃ p, Sharp.xy p = q
  · obtain ⟨p, rfl⟩ := on
    have t : T (Sharp.xy p) = decide (p ∈ ys) :=
      Bool.eq_iff_iff.mpr ((h.2 _).trans (mem_xy.trans decide_eq_true_iff.symm))
    have u : decide (Sharp.xy p ∈ (Sharp.checkPoints L F).map Sharp.xy) = decide (p ∈ Sharp.checkPoints L F) :=
      decide_eq_decide.mpr mem_xy
    dsimp only
    rw [t, u, ← TwoFlag.Chain.flip_bit _ nd, decide_eq_true_eq]
    exact mem_xy.symm
  · have no : ∀ zs : Points, q ∉ zs.map Sharp.xy := fun zs hm => by
      obtain ⟨p, _, e⟩ := List.mem_map.mp hm
      exact on ⟨p, e⟩
    have : T q = false := Bool.eq_false_iff.mpr fun h' => no _ ((h.2 q).mp h')
    simp [this, no]

end Spec
