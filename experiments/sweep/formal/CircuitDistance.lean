/-
  One noisy round as an ordered stream of Pauli-frame CNOTs.
  The trial allows either choice about faulty inputs, attaches each
  error to one physical operation and observes private flags and a
  perfect final check. No noisy syndrome readout is a detector here.
-/
import Output
import QuietRows
import Universal

namespace TwoFlag.Chain.Clifford

variable {S : Gadget} {L : Nat} {w : Int} {inputs : Bool}

/-- Every listed row carries all of its CNOTs. Omitted rows have the
identity at every location. The final logical test is membership in
the CSS normalizer outside the stabilizer, in either sector. -/
def circuitCosts (r : Route) (S : Gadget) (L : Nat) (o : Layout) (inputs : Bool) (w : Int) : Prop :=
  ∃ (xs zs : Points) (x z : Rows S) (s : State),
    (inputs = false → xs = [] ∧ zs = []) ∧
    xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
    zs.Nodup ∧ (∀ p ∈ zs, Sharp.physical L 0 p) ∧
    x.wiring L o ∧ z.wiring L o ∧ setup (circuit o x z) xs zs s ∧
    silent (circuit o x z) (finish r (circuit o x z) s) ∧
    logicalResult L (finish r (circuit o x z) s) ∧
    w = startCost xs zs + x.weight + z.weight

theorem replay_iff (r : Route) (S : Gadget) (L : Nat) (o : Layout) (inputs : Bool) (w : Int) :
    circuitCosts r S L o inputs w ↔ faultCosts S L o inputs w := by
  constructor
  · rintro ⟨xs,zs,x,z,s,ok,dx,px,dz,pz,hx,hz,hi,hf,hl,cost⟩
    obtain ⟨vx,vz⟩ := (final_flags r hx hz hi.1).mp hf
    exact ⟨xs,zs,x,z,ok,dx,px,dz,pz,vx,vz,(output_iff r hx hz dx dz hi).mp hl,cost⟩
  · rintro ⟨xs,zs,x,z,ok,dx,px,dz,pz,vx,vz,hl,cost⟩
    have hx := (valid_iff.mp vx).1
    have hz := (valid_iff.mp vz).1
    obtain ⟨s,hr,hq⟩ := prepare _ (circuit_layout hx hz).1 xs zs
    have hi : setup (circuit o x z) xs zs s := ⟨hr,hq⟩
    exact ⟨xs,zs,x,z,s,ok,dx,px,dz,pz,hx,hz,hi,(final_flags r hx hz hr).mpr ⟨vx,vz⟩,
      (output_iff r hx hz dx dz hi).mpr hl,cost⟩

/-- A fault set of weight d exists, and no lighter one exists. -/
def retains (r : Route) (S : Gadget) (o : FourOrder L) (inputs : Bool) : Prop :=
  circuitCosts r S L o.order inputs (dist L) ∧ preserves L (circuitCosts r S L o.order inputs)

theorem retains_iff (r : Route) (S : Gadget) (o : FourOrder L) (inputs : Bool) :
    retains r S o inputs ↔ distance S o inputs := by
  simp only [retains, distance, preserves, replay_iff]

/-- A single test at nine applies to every interleaving and odd size. -/
theorem all_circuits (S : Gadget) :
    (∀ (L : Nat) (o : FourOrder L) (r : Route) (inputs : Bool), retains r S o inputs) ↔
    Examples.compact21 3 S = true := by
  rw [← all_iff]
  exact ⟨fun h L o a => (retains_iff serial S o a).mp (h L o serial a),
         fun h L o r a => (retains_iff r S o a).mpr (h L o a)⟩

theorem explicit_circuit (r : Route) (o : FourOrder L) (inputs : Bool) :
    retains r Examples.allD o inputs :=
  (retains_iff _ _ _ _).mpr (profiles_at L o inputs).1

theorem circuit_stability (S : Gadget) (hL : 3 ≤ L) (o : FourOrder L) (p : FourOrder 3)
    (r t : Route) (a b : Bool) : retains r S o a ↔ retains t S p b := by
  rw [retains_iff, retains_iff, stabilizes S hL o p]

theorem all_circuit_count :
    ∃ ss : List Gadget, ss.Nodup ∧ ss.length = 14592 ∧
      ∀ S : Gadget, S ∈ ss ↔ Examples.admissible S = true ∧
        ∀ (L : Nat) (o : FourOrder L) (r : Route) (inputs : Bool), retains r S o inputs := by
  simp only [all_circuits, ← all_iff]
  exact universal_schedules

theorem circuit_budget (r : Route) (S : Gadget) (o : FourOrder L) (inputs : Bool) (v : Int) :
    (∃ w, circuitCosts r S L o.order inputs w ∧ w ≤ v) ↔
    (∃ w, costs (kappa S) L w ∧ w ≤ v) := by
  simp only [replay_iff]
  exact full_budget S o inputs v

theorem circuit_test (r : Route) (S : Gadget) (o : FourOrder L) (inputs : Bool)
    (hL : 1 ≤ L) : retains r S o inputs ↔ Examples.compact21 L S = true :=
  (retains_iff r S o inputs).trans (test_21 S o inputs hL)

open Census

theorem mem_circuit (r : Route) (S : Gadget) (o : FourOrder L) (inputs : Bool)
    (hL : 1 ≤ L) : S ∈ good L ↔ Examples.admissible S = true ∧ retains r S o inputs := by
  rw [mem_good_at S hL o inputs, retains_iff, full_iff]

/-- The set inclusion is proper at each of the first two transitions. -/
theorem strict_inclusions :
    ((∀ S ∈ good 3, S ∈ good 2) ∧ (∃ S ∈ good 2, S ∉ good 3)) ∧
    ((∀ S ∈ good 2, S ∈ good 1) ∧ (∃ S ∈ good 1, S ∉ good 2)) := by
  have e (S : Gadget) (n : Nat) (hn : 1 ≤ n) :
      S ∈ good n ↔ Examples.admissible S = true ∧ criterion n (kappa S) := by
    rw [good, List.mem_filter, mem_gadgets, Examples.compact21_iff_criterion hn]
  have strict (S : Gadget) (n : Nat) (hn : 1 ≤ n)
      (ha : Examples.admissible S = true)
      (profile : ∀ i, distance S (listed i) false ↔ i ≤ n) :
      ∃ T ∈ good n, T ∉ good (n+1) := by
    refine ⟨S, ?_, ?_⟩
    · rw [mem_circuit serial S (listed n) false hn, retains_iff, profile]
      exact ⟨ha,Nat.le_refl _⟩
    · rw [mem_circuit serial S (listed (n+1)) false (by omega), retains_iff, profile]
      omega
  constructor
  · refine ⟨?_, strict Examples.sevenOnly 2 (by decide) (by decide)
      (fun i => (profiles_at i (listed i) false).2.2)⟩
    intro S h
    obtain ⟨a,c⟩ := (e S 3 (by decide)).mp h
    exact (e S 2 (by decide)).mpr ⟨a, nested _ c⟩
  · refine ⟨?_, strict Examples.fiveOnly 1 (by decide) (by decide)
      (fun i => (profiles_at i (listed i) false).2.1)⟩
    intro S h
    obtain ⟨a,c⟩ := (e S 2 (by decide)).mp h
    exact (e S 1 (by decide)).mpr ⟨a, small _ c⟩

theorem all_circuit_classes :
    ∃ ss : List Gadget, ss.Nodup ∧ ss.length = 7296 ∧
      ∀ S : Gadget, (Examples.admissible S = true ∧
        ∀ (L : Nat) (o : FourOrder L) (r : Route) (inputs : Bool), retains r S o inputs) ↔
        ∃ T ∈ ss, S = T ∨ S = rev T := by
  simp only [all_circuits, ← all_iff]
  exact universal_classes

#print axioms all_circuit_count
end TwoFlag.Chain.Clifford
