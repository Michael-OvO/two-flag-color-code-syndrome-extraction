/-
  Both CSS sectors in the aligned one-round Pauli-frame model.
  Only bits affecting residual data or the observed flags are stored.
  A common Pauli location has weight one even if it affects both sectors.
-/
import Charge
import Passive

namespace TwoFlag.Chain

def closedSupport (L : Nat) (ps : Points) : Prop :=
  ps.Nodup ∧ (∀ p ∈ ps, Sharp.physical L 0 p) ∧
  ∀ F, Sharp.actual L 0 F → Sharp.dot (Sharp.unit F) ps % 2 = 0

/-- The passive hits of the opposite checks add to this sector's data
support. The readout used is the perfect later syndrome. Private flag
constraints are imposed in Half.valid. The noisy ancilla readouts are
irrelevant. Input data locations can be allowed or omitted. -/
def roundCosts (S : Gadget) (L : Nat) (order : Layout) (inputs : Bool) (w : Int) : Prop :=
  ∃ (xs zs : Points) (x z : Half S),
    (inputs = false → xs = [] ∧ zs = []) ∧
    xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
    zs.Nodup ∧ (∀ p ∈ zs, Sharp.physical L 0 p) ∧
    Half.valid L order x ∧ Half.valid L order z ∧
    (let a := x.result order (flip xs z.outgoing)
     let b := z.result order (flip zs x.outgoing)
     (Sharp.logical L 0 a ∧ closedSupport L b) ∨
     (closedSupport L a ∧ Sharp.logical L 0 b)) ∧
    w = startCost xs zs + x.weight order + z.weight order

/-- Project either nontrivial sector. Cancellations between a passive data
hit and an earlier input hit, or between repeated data hits, cost nothing. -/
theorem project_round {S : Gadget} {L : Nat} {order : Layout} {inputs : Bool} {w : Int}
    (h : roundCosts S L order inputs w) :
    ∃ v, gateCosts S L order v ∧ v ≤ w := by
  obtain ⟨xs, zs, x, z, _, xd, xp, zd, zp, hx, hz, logical, rfl⟩ := h
  obtain ⟨sx, sz⟩ := start_bound (xs := xs) zd
  have xa := half_active order x
  have za := half_active order z
  have xi := half_passive order x hx.2.2.2.2.2
  have zi := half_passive order z hz.2.2.2.2.2
  unfold Half.activeCost at xa za
  rcases logical with ⟨log, _⟩ | ⟨_, log⟩
  · have := flip_length xs z.outgoing
    exact ⟨_, ⟨_, x.large, x.small, flip_nodup xd _, flip_phys xp (outgoing_phys hz),
      hx.1, hx.2.1, hx.2.2.1, hx.2.2.2.1, log, rfl⟩, by omega⟩
  · have := flip_length zs x.outgoing
    exact ⟨_, ⟨_, z.large, z.small, flip_nodup zd _, flip_phys zp (outgoing_phys hx),
      hz.1, hz.2.1, hz.2.2.1, hz.2.2.2.1, log, rfl⟩, by omega⟩

/-- Realize a bad X-sector trace with no Z-sector effect. Each ordinary
data bit is applied after a different Z-check data CNOT. This uses no
optional input locations. -/
theorem realize_round {S : Gadget} {L : Nat} {order : Layout} {w : Int} (inputs : Bool)
    (h : gateCosts S L order w) : roundCosts S L order inputs w := by
  obtain ⟨xs, ts, us, hd, hp, tv, td, uv, ud, log, rfl⟩ := h
  obtain ⟨hs, here, distinct, bits⟩ := passive_realize hd hp
  let x : Half S := ⟨ts,us,[]⟩
  let z : Half S := ⟨[],[],hs⟩
  have hx : Half.valid L order x := ⟨tv, td, uv, ud, by simp [x], by simp [x]⟩
  have hz : Half.valid L order z := ⟨by simp [z], by simp [z], by simp [z], by simp [z],
    here, distinct⟩
  have perm : (flip [] z.outgoing).Perm xs := by
    change (flip [] (hs.map Prod.snd)).Perm xs
    rw [bits]
    exact flip_empty_perm hd
  have plen : hs.length = xs.length := by simpa using congrArg List.length bits
  refine ⟨[], [], x, z, by simp, by simp, by simp, by simp, by simp, hx, hz, .inl ⟨?_, ?_⟩, ?_⟩
  · exact logical_of_perm (half_lift hx _ _ perm) log
  · change closedSupport L []
    simp [closedSupport, Sharp.dot]
  · simp [startCost, Half.weight, Half.activeCost, Half.charged, x, z]
    rw [List.filter_eq_self.mpr (by intros; rfl)]
    omega

theorem round_budget (S : Gadget) (L : Nat) (order : Layout) (inputs : Bool) (b : Int) :
    (∃ w, roundCosts S L order inputs w ∧ w ≤ b) ↔
    (∃ w, costs (kappa S) L w ∧ w ≤ b) := by
  rw [← gate_budget S L order b]
  constructor
  · rintro ⟨w, hw, hb⟩
    obtain ⟨v, hv, le⟩ := project_round hw
    exact ⟨v, hv, Int.le_trans le hb⟩
  · rintro ⟨w, hw, hb⟩
    exact ⟨w, realize_round inputs hw, hb⟩

/-- Equality of the minimum with d, including attainment. -/
def exactRound (S : Gadget) (L : Nat) (order : Layout) (inputs : Bool) : Prop :=
  roundCosts S L order inputs (dist L) ∧ preserves L (roundCosts S L order inputs)

theorem round_iff (S : Gadget) (L : Nat) (order : Layout) (inputs : Bool) :
    exactRound S L order inputs ↔ preserves L (costs (kappa S) L) := by
  rw [← preserves_columns _ _ order, ← gate_preserves]
  constructor
  · exact fun h w hw => h.2 w (realize_round inputs hw)
  · intro h
    refine ⟨realize_round inputs (gate_attained S L order), ?_⟩
    intro w hw
    obtain ⟨v, hv, le⟩ := project_round hw
    exact Int.le_trans (h v hv) le

theorem round_three (S : Gadget) (order : Layout) (inputs : Bool) :
    exactRound S 0 order inputs :=
  (round_iff _ _ _ _).mpr (distance_three _).2

theorem round_test (S : Gadget) (L : Nat) (order : Layout) (inputs : Bool) (hL : 1 ≤ L) :
    exactRound S L order inputs ↔ Examples.test L S = true := by
  rw [round_iff, local_iff _ (kappa_zero S) L hL, Examples.test_iff_criterion hL]

/-- The central theorem. Every shared twelve-event order with eight
distinct data targets and two flags used twice qualifies as an input.
L = 0, 1, 2, 3, ... indexes distance 3, 5, 7, 9, ... respectively. -/
theorem all_distances_round (S : Gadget) (order : Nat → Layout) (inputs : Nat → Bool) :
    ((∀ L, exactRound S L (order L) (inputs L)) ↔ exactRound S 3 (order 3) (inputs 3)) ∧
    (∀ L, 3 ≤ L → (exactRound S L (order L) (inputs L) ↔
        exactRound S 3 (order 3) (inputs 3))) := by
  simp only [round_iff]
  obtain ⟨a, b⟩ := all_odd (kappa S) (kappa_zero S)
  refine ⟨⟨fun h => h 3, ?_⟩, b⟩
  intro h L
  cases L with
  | zero => exact (distance_three _).2
  | succ l => exact a.mpr h _ (by omega)

/-- Three explicit admissible schedules. The first works at every size.
The other two prove both inclusions between five, seven and nine strict. -/
theorem concrete_profiles (L : Nat) (order : Layout) (inputs : Bool) :
    exactRound Examples.allD L order inputs ∧
    (exactRound Examples.fiveOnly L order inputs ↔ L ≤ 1) ∧
    (exactRound Examples.sevenOnly L order inputs ↔ L ≤ 2) := by
  cases L with
  | zero => simp [round_three]
  | succ l =>
    have h : 1 ≤ l + 1 := by omega
    simp only [round_iff, ← preserves_kappa]
    rw [Examples.fiveProfile h, Examples.sevenProfile h]
    exact ⟨(Examples.allExact h).2, by omega, Iff.rfl⟩

#print axioms round_budget
#print axioms all_distances_round
#print axioms concrete_profiles
end TwoFlag.Chain
