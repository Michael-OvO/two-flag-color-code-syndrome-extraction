/-
  From the raw path representation and sharp one-block costs to V_L.
  The two interfaces are geometric statements, not assumed in Chain or Pairs.
-/
import Pairs

namespace TwoFlag.Chain

def Mask.swap (v : Mask) : Mask :=
  ⟨v.v1, v.v0, v.v3, v.v2, v.v5, v.v4, v.v7, v.v6⟩

theorem swap_swap (v : Mask) : v.swap.swap = v := rfl

abbrev Prices := Mask → Int
abbrev Bad := Int → Prop

def dist (L : Nat) : Int := 2 * (L : Int) + 3
def orient (r : Nat) (v : Mask) := if r % 2 = 0 then v else v.swap
def boundary (L r : Nat) : Bool := decide (r+1 = L)

def criterion (L : Nat) (K : Prices) : Prop :=
  ∀ r : Nat, r < L → ∀ v, Pays v (K (orient r v)) (boundary L r)

-- The local cost in a raw path is at least the price for some actual row.
-- This relaxation does not require a list of the coordinates of the faces.
def fits (L : Nat) (K : Prices) (ps : List Path) : Prop :=
  ∀ p ∈ ps, ∀ f ∈ p.blocks, ∃ r : Nat, r < L ∧
    f.lastRow = boundary L r ∧ K (orient r f.error) ≤ f.cost

theorem pass_paths {L : Nat} {K : Prices} {ps : List Path}
    (hc : criterion L K) (hf : fits L K ps) : ∀ p ∈ ps, Path.good p := by
  intro p hp f h
  obtain ⟨r, hr, hb, he⟩ := hf p hp f h
  unfold Block.good
  rw [hb]
  intro n hn i
  have := hc r hr f.error n hn i
  omega

/-- Each bad set can be written in path coordinates with no larger cost.
The endpoint permutation concerns labels of individual slots. -/
def expands (L : Nat) (K : Prices) (B : Bad) : Prop :=
  ∀ w, B w → ∃ (ps : List Path) (off : List Pair),
    ps.length = L + 1 ∧ fits L K ps ∧
    (ends off).Perm (loose ps ++ List.replicate (2*(L+2)) false) ∧
    onCost ps + weight off ≤ w

/-- Both signs of each shape are realized by weight-d logicals on the
prescribed block. Apply one local error and the remaining single-site flips. -/
def sharp (L : Nat) (K : Prices) (B : Bad) : Prop :=
  ∀ r : Nat, r < L → ∀ (v : Mask) (n : Bool), (boundary L r = true → n = true) →
    ∀ i : Slot, B (dist L + K (orient r v) - score v n i) ∧
                B (dist L + K (orient r v) + score v n i)

def preserves (L : Nat) (B : Bad) : Prop := ∀ w, B w → dist L ≤ w

theorem sufficient {L : Nat} {K : Prices} {B : Bad}
    (h : expands L K B) (hc : criterion L K) : preserves L B := by
  intro w hw
  obtain ⟨ps, off, legs, hf, hp, ht⟩ := h w hw
  exact Int.le_trans (physical_bound L ps off (pass_paths hc hf) legs hp) ht

theorem necessary {L : Nat} {K : Prices} {B : Bad}
    (h : sharp L K B) (hp : preserves L B) : criterion L K := by
  intro r hr v n hn i
  obtain ⟨a,b⟩ := h r hr v n hn i
  have h₁ := hp _ a
  have h₂ := hp _ b
  omega

theorem reduce_to_prices {L : Nat} {K : Prices} {B : Bad}
    (e : expands L K B) (s : sharp L K B) : preserves L B ↔ criterion L K :=
  ⟨necessary s, sufficient e⟩

theorem Pays.weaken {v : Mask} {p : Int} (h : Pays v p false) (last : Bool) :
    Pays v p last := by
  intro n _ i
  exact h n (by simp) i

theorem large {L : Nat} (hL : 3 ≤ L) (K : Prices) :
    criterion L K ↔ (∀ v, Pays v (K v) false) ∧ (∀ v, Pays v (K v.swap) false) := by
  constructor
  · intro h
    have h₀ : boundary L 0 = false := by simp [boundary]; omega
    have h₁ : boundary L 1 = false := by simp [boundary]; omega
    exact ⟨fun v => by simpa [h₀, orient] using h 0 (by omega) v,
           fun v => by simpa [h₁, orient] using h 1 (by omega) v⟩
  · intro h r _ v
    unfold orient
    split
    · exact (h.1 v).weaken _
    · exact (h.2 v).weaken _

theorem nested (K : Prices) : criterion 3 K → criterion 2 K := by
  intro h
  obtain ⟨a,b⟩ := (large (L := 3) (by decide) K).mp h
  intro r _ v
  unfold orient
  split
  · exact (a v).weaken _
  · exact (b v).weaken _

theorem small (K : Prices) : criterion 2 K → criterion 1 K := by
  intro h r hr v
  have he : r = 0 := by omega
  subst r
  have h₀ : Pays v (K (orient 0 v)) false := h 0 (by decide) v
  exact h₀.weaken _

theorem all_distances (K : Prices) : (∀ L, 1 ≤ L → criterion L K) ↔ criterion 3 K := by
  constructor
  · exact fun h => h 3 (by decide)
  · intro h L hL
    by_cases h₃ : 3 ≤ L
    · exact (large h₃ K).mpr ((large (L := 3) (by decide) K).mp h)
    · rcases (show L = 1 ∨ L = 2 by omega) with rfl | rfl
      · exact small K (nested K h)
      · exact nested K h

theorem stabilization {K : Prices} {B : Nat → Bad}
    (e : ∀ L, 1 ≤ L → expands L K (B L)) (s : ∀ L, 1 ≤ L → sharp L K (B L)) :
    ((∀ L, 1 ≤ L → preserves L (B L)) ↔ preserves 3 (B 3)) ∧
    (∀ L, 3 ≤ L → (preserves L (B L) ↔ preserves 3 (B 3))) := by
  have equiv (L : Nat) (h : 1 ≤ L) := reduce_to_prices (e L h) (s L h)
  constructor
  · constructor
    · exact fun h => h 3 (by decide)
    · intro h L hL
      have hc := (equiv 3 (by decide)).mp h
      exact (equiv L hL).mpr ((all_distances K).mpr hc L hL)
  · intro L hL
    rw [equiv L (by omega), equiv 3 (by decide), large hL K, large (L := 3) (by decide) K]

#print axioms stabilization
end TwoFlag.Chain
