/-
  Projected CNOT traces in one sector of one aligned round. Affected
  checks are listed once. Unlisted checks have no active faults.
-/
import Columns
import Difference
import Eight
import Six
import Normalize
import Realize

namespace TwoFlag.Chain

structure LongTrace (S : Gadget) where
  a : Nat
  b : Nat
  run : Active S.events

structure ShortTrace where
  face : Sharp.Face
  run : Active six

variable {S : Gadget}

def LongTrace.valid (L : Nat) (t : LongTrace S) : Prop :=
  t.a + t.b < L ∧ t.run.quiet

def LongTrace.sites (t : LongTrace S) := eightPoints t.a t.b t.run.data

def ShortTrace.valid (L : Nat) (order : Layout) (t : ShortTrace) : Prop :=
  Sharp.actual L 0 t.face ∧ (order t.face).Perm (Sharp.checkPoints L t.face) ∧
    (order t.face).length = 4 ∧ t.run.quiet ∧ unused t.run

def ShortTrace.sites (order : Layout) (t : ShortTrace) :=
  fourPoints (order t.face) t.run.data

def Move.sites (m : Move) := eightPoints m.a m.b m.error

theorem effect_sites (ms : List Move) (qs : List Points) (xs : Points) :
    (ms.map Move.sites ++ qs).foldl flip xs = effect ms qs xs := by
  induction ms generalizing xs with
  | nil => rfl
  | cons u us ih =>
    rw [List.map_cons, List.cons_append, List.foldl_cons, ih]
    change effect us qs (flip xs (eightPoints u.a u.b u.error)) = _
    rw [eight_move]
    rfl

theorem long_reduce {L : Nat} (ts : List (LongTrace S))
    (hv : ∀ t ∈ ts, LongTrace.valid L t) :
    ∃ es : List (Execution S),
      ((es.map Execution.move).map fun u => (u.a,u.b)) = ts.map (fun t => (t.a,t.b)) ∧
      (∀ u ∈ es.map Execution.move, u.a + u.b < L) ∧
      Diff L (ts.map LongTrace.sites) ((es.map Execution.move).map Move.sites)
        ((ts.map fun t => t.run.amount).sum - (es.map fun e => e.fault.price).sum) := by
  induction ts with
  | nil => exact ⟨[],rfl,by simp,by simpa using Diff.nil L⟩
  | cons t ts ih =>
    obtain ⟨es, hm, legal, diff⟩ := ih (fun t ht => hv t (List.mem_cons_of_mem _ ht))
    obtain ⟨loc, silent⟩ := hv t (by simp)
    obtain ⟨bs, len, bound⟩ := normalize_active t.run silent
    let e : Execution S := ⟨t.a, t.b, LocalFault.clear S bs len⟩
    have key : e.fault.price + (mismatch t.run.data e.fault.error).weight ≤ t.run.amount := bound
    have one : Diff L [t.sites] [e.move.sites] (t.run.amount - e.fault.price) := by
      let d := mismatch t.run.data e.fault.error
      apply Diff.single (eight_nodup t.a t.b d) (eight_phys loc d) _
        (eight_mismatch t.a t.b t.run.data e.fault.error)
      rw [eight_weight]
      unfold d
      omega
    refine ⟨e :: es, ?_, ?_, ?_⟩
    · simp only [List.map_cons, hm]; rfl
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | hu
      · exact loc
      · exact legal _ hu
    · apply one.join diff
      simp only [List.map_cons, List.sum_cons]
      omega

theorem short_reduce {L : Nat} {order : Layout} (ts : List ShortTrace)
    (hv : ∀ t ∈ ts, ShortTrace.valid L order t) :
    ∃ rs : List Short,
      rs.map Short.face = ts.map ShortTrace.face ∧
      (∀ u ∈ rs, Short.valid L order u) ∧
      Diff L (ts.map (ShortTrace.sites order)) (rs.map (Short.data order))
        ((ts.map fun t => t.run.amount).sum - ((rs.map fun r => r.fault.price).sum : Nat)) := by
  induction ts with
  | nil => exact ⟨[],rfl,by simp,by simpa using Diff.nil L⟩
  | cons t ts ih =>
    obtain ⟨rs, hm, legal, diff⟩ := ih (fun t ht => hv t (List.mem_cons_of_mem _ ht))
    obtain ⟨loc, perm, sz, silent, _⟩ := hv t (by simp)
    obtain ⟨bs, len, bound⟩ := normalize_active t.run silent
    obtain ⟨s, data, price⟩ := six_four bs len
    let r : Short := ⟨t.face, s⟩
    have one : Diff L [ShortTrace.sites order t] [Short.data order r] (t.run.amount - s.price) := by
      let d := mismatch t.run.data (switched six bs)
      obtain ⟨nd, ph, _⟩ := check_closed loc
      have hd := perm.nodup_iff.mpr nd
      have sub := four_sub (order t.face) d
      have val : Short.data order r = fourPoints (order t.face) (switched six bs) := (data _).symm
      rw [val]
      apply Diff.single (sub.nodup hd) _ _ (four_mismatch hd _ _)
      · exact fun p hp => ph p (perm.mem_iff.mp (sub.subset hp))
      · have hw := four_weight (order t.face) d
        unfold d at hw ⊢
        omega
    refine ⟨r :: rs, ?_, ?_, ?_⟩
    · simp only [List.map_cons, hm]; rfl
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | hu
      · exact ⟨loc, perm, sz⟩
      · exact legal _ hu
    · apply one.join diff
      simp only [List.map_cons, List.sum_cons, Int.natCast_add]
      change _ ≤ _ - ((s.price : Int) + _)
      omega

/-- Realize octagon columns by a pair of flips at each selected CNOT
location and by readout flips at exactly the required flags. -/
theorem long_realize {L : Nat} (es : List (Execution S))
    (hv : ∀ u ∈ es.map Execution.move, u.a + u.b < L) :
    ∃ ts : List (LongTrace S),
      ts.map (fun t => (t.a,t.b)) = ((es.map Execution.move).map fun u => (u.a,u.b)) ∧
      (∀ t ∈ ts, LongTrace.valid L t) ∧
      ts.map LongTrace.sites = (es.map Execution.move).map Move.sites ∧
      (ts.map fun t => t.run.amount).sum = (es.map fun e => e.fault.price).sum := by
  induction es with
  | nil => exact ⟨[], rfl, by simp, rfl, rfl⟩
  | cons e es ih =>
    obtain ⟨ts, hm, legal, sites, amt⟩ := ih (fun u hu => hv u (List.mem_cons_of_mem _ hu))
    have loc := hv e.move (by simp)
    obtain ⟨T, quiet, mask, cost, _⟩ := realize_active _ _ e.fault.width
    let t : LongTrace S := ⟨e.a, e.b, T⟩
    have bits : t.sites = e.move.sites := by
      change eightPoints e.a e.b T.data = _
      rw [mask]
      rfl
    have pay : t.run.amount = e.fault.price := cost.trans e.fault.price_toll.symm
    refine ⟨t :: ts, ?_, ?_, ?_, ?_⟩
    · simp only [List.map_cons, hm]; rfl
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | hu
      · exact ⟨loc, quiet⟩
      · exact legal _ hu
    · simp only [List.map_cons, bits, sites]
    · simp only [List.map_cons, List.sum_cons, pay, amt]

theorem short_realize {L : Nat} {order : Layout} (rs : List Short)
    (hv : ∀ u ∈ rs, Short.valid L order u) :
    ∃ ts : List ShortTrace,
      ts.map ShortTrace.face = rs.map Short.face ∧
      (∀ t ∈ ts, ShortTrace.valid L order t) ∧
      ts.map (ShortTrace.sites order) = rs.map (Short.data order) ∧
      (ts.map fun t => t.run.amount).sum = ((rs.map fun r => r.fault.price).sum : Nat) := by
  induction rs with
  | nil => exact ⟨[], rfl, by simp, rfl, rfl⟩
  | cons r rs ih =>
    obtain ⟨ts, hm, legal, sites, amt⟩ := ih (fun u hu => hv u (List.mem_cons_of_mem _ hu))
    obtain ⟨loc, perm, sz⟩ := hv r (by simp)
    obtain ⟨bs, len, data, price⟩ := four_six r.fault
    obtain ⟨T, quiet, mask, cost, zero⟩ := realize_active _ _ len
    let t : ShortTrace := ⟨r.face, T⟩
    have bits : ShortTrace.sites order t = Short.data order r := by
      change fourPoints (order r.face) T.data = _
      rw [mask]
      exact data _
    have pay : t.run.amount = (r.fault.price : Int) := cost.trans price
    refine ⟨t :: ts, ?_, ?_, ?_, ?_⟩
    · simp only [List.map_cons, hm]; rfl
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | hu
      · exact ⟨loc, perm, sz, quiet, zero true (by decide)⟩
      · exact legal _ hu
    · simp only [List.map_cons, bits, sites]
    · simp only [List.map_cons, List.sum_cons, pay, amt, Int.natCast_add]

end TwoFlag.Chain
