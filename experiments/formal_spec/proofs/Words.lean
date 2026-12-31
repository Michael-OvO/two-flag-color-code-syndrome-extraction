import Single
import Closure

/-! Cut a schedule's word next to a data coupling. A suffix is the effect
of one ancilla fault, and the interval between two cuts is their XOR.
Measure that interval by its width, endpoints and red labels. -/
set_option autoImplicit false
namespace Spec.Cut
open TwoFlag.Chain (Mask bit orient)

/-- The number of selected endpoints of the edge between slots 6 and 7. -/
def endWeight (v : Mask) : Int := bit v.v6 + bit v.v7

abbrev size (u : List Step) := u.countP Step.isData
abbrev tips (u : List Step) := u.count (.d 6) + u.count (.d 7)

/-- Red labels are 3,5,7 after orienting the row. -/
def red (r : Nat) (u : List Step) : Nat :=
  if r % 2 = 0 then u.count (.d 3) + u.count (.d 5) + u.count (.d 7)
  else u.count (.d 2) + u.count (.d 4) + u.count (.d 6)

theorem size_eq {S : Schedule} {u : List Step} (hu : u ⊆ S.steps) :
    size u = u.count (.d 0) + u.count (.d 1) + u.count (.d 2) + u.count (.d 3) +
      u.count (.d 4) + u.count (.d 5) + u.count (.d 6) + u.count (.d 7) := by
  induction u with
  | nil => rfl
  | cons s u ih =>
    have e := ih (fun _ h => hu (List.mem_cons_of_mem _ h))
    cases s with
    | f => simpa [size,Step.isData] using e
    | d k =>
      have hk := steps_corner S (hu (List.mem_cons_self (a := Step.d k) (l := u)))
      unfold size at *
      rcases k with _|_|_|_|_|_|_|_|k <;>
        first | omega | simp [Step.isData,e] <;> omega

/-- Within any window each data slot occurs at most once. -/
theorem measure (r : Nat) {S : Schedule} {u : List Step} (hu : u.Sublist S.steps)
    {A : List Loc} (he : ∀ k, effect A (.d k) = odd (u.count (.d k))) :
    (orient r (errors A)).weight = size u ∧ endWeight (orient r (errors A)) = tips u ∧
    let v := orient r (errors A)
    bit v.v3 + bit v.v5 + bit v.v7 = red r u := by
  have count (i : Nat) (hi : i < 8) : bit (effect A (.d i)) = (u.count (.d i) : Int) := by
    have h := hu.count_le (.d i)
    rw [count_corner S hi] at h
    rw [he]
    have : u.count (.d i) = 0 ∨ u.count (.d i) = 1 := by omega
    rcases this with e | e <;> rw [e] <;> rfl
  rw [size_eq hu.subset]
  unfold orient red
  split <;> simp (disch := decide) only [Mask.swap,Mask.weight,endWeight,errors,tips,count] <;> omega

theorem full_size (S : Schedule) : size S.steps = 8 := by
  have h := size_eq (S := S) (u := S.steps) (fun _ t => t)
  simp (disch := decide) only [count_corner S] at h
  exact h

/-- At any data event we have cuts of widths n+1 and n, both
with the same flag parities. -/
theorem cut_at {u : List Step} {n : Nat} (h : n < size u) :
    ∃ k t, (.d k :: t) <:+ u ∧ size t = n := by
  induction u with
  | nil => simp [size] at h
  | cons s u ih =>
    by_cases lt : n < size u
    · obtain ⟨k,t,e,w⟩ := ih lt
      exact ⟨k,t,e.trans (List.suffix_cons _ _),w⟩
    cases s with
    | f => exact absurd (by simpa [size,Step.isData] using h) lt
    | d k =>
      simp only [size,List.countP_cons,Step.isData,if_true] at h
      exact ⟨k,u,List.suffix_refl _,by unfold size at *; omega⟩

theorem cut {u : List Step} {n : Nat} (h : size u = n+1) :
    ∃ k t, (.d k :: t) <:+ u ∧ size t = n := cut_at (by omega)

abbrev level (u : List Step) (i : Nat) := odd (u.count (.f i))

/-- A cut of width two, four or six must raise some flag. -/
theorem active_cut {S : Schedule} {r : Nat} {last : Bool} (p : Passes S r last)
    {u : List Step} (hu : u <:+ S.steps) (w : size u = 2 ∨ size u = 4 ∨ size u = 6) :
    ∃ i, .f i ∈ u ∧ level u i = true := by
  apply Classical.byContradiction
  intro h
  have silent (i : Nat) : effect [.ancilla u] (.f i) = false := by
    simp only [effect,Loc.hits,List.map_cons,List.map_nil,xors_cons,xors_nil,Bool.xor_false]
    by_cases e : .f i ∈ u
    · exact Bool.eq_false_iff.mpr (fun bad => h ⟨i,e,bad⟩)
    · rw [List.count_eq_zero.mpr e]; rfl
  have paid := p [.ancilla u] (by simpa [Loc.On] using hu) silent
  have := (measure r (A := [.ancilla u]) hu.sublist (by simp [effect,Loc.hits])).1
  have odd := Closure.short_core paid (.inl (by simp)) (by omega) (by omega) true (by simp)
  omega

theorem tips_append (a b : List Step) : tips (a ++ b) = tips a + tips b := by
  simp only [tips,List.count_append]; omega

/-- A single fault leaves exactly the indicated suffix and fires just flag i.
For the empty suffix we can use a flip of the flag readout itself. -/
def Marked (S : Schedule) (i n : Nat) (u : List Step) : Prop :=
  u <:+ S.steps ∧ size u = n ∧ ∃ l : Loc, l.On S ∧
    (∀ k, l.hits (.d k) = odd (u.count (.d k))) ∧ ∀ j, l.hits (.f j) = decide (j = i)

theorem mark_empty {S : Schedule} {i : Nat} (hi : i < S.flags) : Marked S i 0 [] :=
  ⟨List.nil_suffix,rfl,.flag i,hi,fun _ => rfl,by simp [Loc.hits]⟩

/-- The two sides of a data coupling have identical flags. The even side
must fire, so if only flag i can fire it marks both widths. -/
theorem mark_pair {S : Schedule} {i r n k : Nat} {last : Bool} (p : Passes S r last)
    {u : List Step} (sv : (.d k :: u) <:+ S.steps) (w : size u = n) (hn : 1 ≤ n ∧ n ≤ 6)
    (off : ∀ j, j ≠ i → level u j = false) :
    i < S.flags ∧ Marked S i n u ∧ Marked S i (n+1) (.d k :: u) := by
  have su := (List.suffix_cons _ _).trans sv
  have w' : size (.d k :: u) = n+1 := by simp [size,Step.isData] at w ⊢; omega
  have active : ∃ j, .f j ∈ u ∧ level u j = true := by
    by_cases e : n = 2 ∨ n = 4 ∨ n = 6
    · exact active_cut p su (by omega)
    · simpa [level] using active_cut p sv (by omega)
  obtain ⟨j,hj,on⟩ := active
  have lt := (steps_flag S).mp (su.subset hj)
  have eq : j = i := Classical.byContradiction fun ne => Bool.noConfusion (on.symm.trans (off j ne))
  subst j
  have fires (j : Nat) : level u j = decide (j = i) := by
    by_cases e : j = i
    · simpa [e] using on
    · rw [decide_eq_false e,off j e]
  exact ⟨lt,⟨su,w,.ancilla u,su,fun _ => rfl,fires⟩,
    sv,w',.ancilla (.d k :: u),sv,fun _ => rfl,by simpa [Loc.hits,level] using fires⟩

/-- Two marked cuts cancel the flag. Three consecutive data couplings
then contain one red label. A five-element interval is the complement
of a cyclic triple and contains two red labels. In an interior row,
testing both orientations shows that the two endpoints agree. -/
theorem arc {S : Schedule} {i r n m : Nat} {last : Bool} (p : Passes S r last)
    {u v : List Step} (a : Marked S i n u) (b : Marked S i m v) (width : n = m+3 ∨ n = m+5) :
    ((n = m+3 ∧ red r u = red r v + 1) ∨ (n = m+5 ∧ red r u = red r v + 2)) ∧
    (last = false → tips u ≠ tips v + 1) := by
  obtain ⟨su,wu,x,ox,dx,fx⟩ := a
  obtain ⟨sv,wv,y,oy,dy,fy⟩ := b
  have sub : v <:+ u := by
    rcases List.suffix_or_suffix_of_suffix su sv with h | h
    · have : size u ≤ size v := h.sublist.countP_le
      unfold size at *
      omega
    · exact h
  obtain ⟨t,rfl⟩ := sub
  have len : size t + size v = n := by simpa [size] using wu
  have count : red r (t ++ v) = red r t + red r v := by
    unfold red
    split <;> simp only [List.count_append] <;> omega
  have paid := p [x,y] (by simp [ox,oy]) (by simp [effect,fx,fy])
  obtain ⟨w,ends,c⟩ := measure r (A := [x,y]) ((List.sublist_append_left t v).trans su.sublist)
    (by simp [effect,dx,dy,List.count_append,odd_add])
  have core := Closure.short_core paid (.inr ⟨by simp,by omega⟩) (by omega) (by omega)
  have pos := core true (by simp)
  simp only [if_true] at pos
  refine ⟨by omega,fun l => ?_⟩
  have neg := core false (by simp [l])
  simp only [Bool.false_eq_true,if_false,endWeight] at neg ends
  rw [tips_append]
  omega

end Spec.Cut
