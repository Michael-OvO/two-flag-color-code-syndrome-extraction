/-
  Optional consequence for deterministic adaptive algorithms whose
  only access to the schedule is the answer of an accept query.
-/
import Minimal
import Compact21

namespace TwoFlag.Chain.Examples

inductive AcceptTree where
  | answer (verdict : Bool)
  | query (bs : List Bool) (width : bs.length = 12) (yes no : AcceptTree)

namespace AcceptTree

def run (L : Nat) (S : Gadget) : AcceptTree → Bool
  | .answer v => v
  | .query bs _ yes no => if accept L S bs then run L S yes else run L S no

def trace (L : Nat) (S : Gadget) : AcceptTree → List (List Bool)
  | .answer _ => []
  | .query bs _ yes no =>
    bs :: (if accept L S bs then trace L S yes else trace L S no)

private theorem width (L : Nat) (S : Gadget) (T : AcceptTree) :
    ∀ b ∈ T.trace L S, b.length = 12 := by
  induction T with
  | answer => simp [trace]
  | query bs h yes no y n =>
    intro b hb
    rw [trace] at hb
    rcases List.mem_cons.mp hb with eq | mem
    · exact eq.symm ▸ h
    · split at mem
      · exact y b mem
      · exact n b mem

private theorem follow (L : Nat) (S R : Gadget) (T : AcceptTree)
    (same : ∀ b ∈ T.trace L S, accept L S b = accept L R b) :
    T.run L S = T.run L R := by
  induction T with
  | answer => rfl
  | query bs h yes no y n =>
    rw [trace] at same
    have eq := same bs (List.mem_cons_self ..)
    rw [run, run, ← eq]
    split
    · apply y
      intro b hb
      apply same
      exact List.mem_cons_of_mem _ (by rw [if_pos (by assumption)]; exact hb)
    · apply n
      intro b hb
      apply same
      exact List.mem_cons_of_mem _ (by rw [if_neg (by assumption)]; exact hb)

/-- Every accepting path of a sound adaptive tester on an admissible input
visits all twenty-one required queries. Repeats and arbitrary query order
are allowed. This does not restrict algorithms using richer operations. -/
theorem accepting_path {L : Nat} (hl : 1 ≤ L) {T : AcceptTree}
    (sound : ∀ R : Gadget, admissible R = true → T.run L R = true → criterion L (kappa R))
    {S : Gadget} (adm : admissible S = true) (yes : T.run L S = true) :
    final21 ⊆ T.trace L S ∧ 21 ≤ (T.trace L S).length ∧
      ((T.trace L S).length = 21 → (T.trace L S).Perm final21) := by
  have hw := width L S T
  have ok : ∀ R : Gadget, admissible R = true →
      (∀ bs ∈ T.trace L S, accept L R bs = true) → criterion L (kappa R) := by
    intro R ha pass
    apply sound R ha
    rw [← follow L S R T _]
    · exact yes
    · intro b hb
      rw [pass b hb]
      exact accept_complete hl (sound S adm yes) b ((hw b hb).trans S.width.symm)
  exact ⟨minimal21 hl hw ok, minimum21 hl hw ok⟩

/-- In particular every exact tester spends at least twenty-one queries
on the concrete all-distance schedule. -/
theorem allD_lower {L : Nat} (hl : 1 ≤ L) (T : AcceptTree)
    (exactTest : ∀ S : Gadget, admissible S = true →
      (T.run L S = true ↔ criterion L (kappa S))) :
    21 ≤ (T.trace L allD).length := by
  have h : admissible allD = true := by decide
  have good := (exactTest allD h).mpr (allCriterion hl)
  exact (accepting_path hl (fun S hs => (exactTest S hs).mp) h good).2.1

private theorem fixedTests (qs : List (List Bool)) (hw : ∀ bs ∈ qs, bs.length = 12) :
    ∃ T : AcceptTree, ∀ L S, T.run L S = qs.all (accept L S) ∧
      (T.trace L S).length ≤ qs.length := by
  induction qs with
  | nil => exact ⟨.answer true, fun _ _ => ⟨rfl, Nat.le_refl _⟩⟩
  | cons b bs ih =>
    obtain ⟨U, hu⟩ := ih (fun x hx => hw x (List.mem_cons_of_mem _ hx))
    refine ⟨.query b (hw _ (List.mem_cons_self ..)) U (.answer false), ?_⟩
    intro L S
    obtain ⟨eq, le⟩ := hu L S
    cases h : accept L S b <;> simp [run, trace, h, eq, le]

/-- Exact deterministic query complexity in the accept-only model. -/
theorem optimal {L : Nat} (hl : 1 ≤ L) (n : Nat) :
    (∃ T : AcceptTree, ∀ S : Gadget, admissible S = true →
      (T.run L S = true ↔ criterion L (kappa S)) ∧ (T.trace L S).length ≤ n) ↔ 21 ≤ n := by
  constructor
  · rintro ⟨T, ht⟩
    exact Nat.le_trans (allD_lower hl T (fun S hs => (ht S hs).1)) (ht allD (by decide)).2
  · intro hn
    obtain ⟨T, ht⟩ := fixedTests final21 (fun _ h => final21_width h)
    refine ⟨T, fun S _ => ?_⟩
    obtain ⟨eq, le⟩ := ht L S
    rw [eq]
    rw [final21_size] at le
    exact ⟨compact21_iff_criterion hl, Nat.le_trans le hn⟩

end AcceptTree
end TwoFlag.Chain.Examples
