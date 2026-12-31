import Cheap

/-! Different schedules in different rounds. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

/-! ### Adding rounds -/

theorem fine_large (last : Bool) {n : Nat} (hn : 4 ≤ n) (v : Mask) : fine last n v = true := by
  have p (v : Mask) (l : Bool) : Pays v n l := fun m _ i => by
    have := score_small v m i
    omega
  exact (fine_iff _ _ _).mpr ⟨⟨p _ _,p _ _⟩,.inl (by omega)⟩

theorem fine_plus {last : Bool} {n m : Nat} {u v : Mask} (hu : fine last n u = true) (hv : fine last m v = true) :
    fine last (n+m) (plus u v) = true := by
  by_cases large : 4 ≤ n+m
  · exact fine_large last large _
  · by_cases le : n ≤ m
    · exact Closure.combine_light hu hv (by omega) le
    · rw [plus_comm, Nat.add_comm]
      exact Closure.combine_light hv hu (by omega) (by omega)

theorem fine_sum {last : Bool} (l : List (Nat × Mask)) (h : ∀ x ∈ l, fine last x.1 x.2 = true) :
    fine last (l.map (·.1)).sum (l.foldr (fun x v => plus x.2 v) TwoFlag.Chain.zeroMask) = true := by
  induction l with
  | nil => cases last <;> decide
  | cons x l ih =>
    rw [List.map_cons, List.sum_cons, List.foldr_cons]
    exact fine_plus (h x (by simp)) (ih fun y hy => h y (List.mem_cons_of_mem _ hy))

/-- the last octagon of the condition at distance `2L+3` -/
theorem valid_fine {S : Schedule} (h : S.flags = 2) {L : Nat} (hL : 2 ≤ L) (v : S.Valid L) {A : List Loc} (on : ∀ k ∈ A, k.On S)
    (quiet : ∀ i, effect A (.f i) = false) : fine (decide (L = 2)) A.length (errors A) = true := by
  have p := (valid_passes S L).mp v
  have p0 := p 0 (by omega)
  have p1 := p 1 (by omega)
  rw [show boundary L 0 = false by simp [boundary]; omega] at p0
  rw [show boundary L 1 = decide (L = 2) by simp only [boundary]; exact decide_eq_decide.mpr (by omega)] at p1
  rw [fine_iff]
  refine ⟨⟨p0 A on quiet,p1 A on quiet⟩,?_⟩
  by_cases two : 2 ≤ A.length
  · exact .inl two
  · exact .inr (no_split p0 (Nat.le_of_eq h) on quiet (by omega))

theorem fine_pays {L r : Nat} (hr : r < L) {n : Nat} {v : Mask} (h : fine (decide (L = 2)) n v = true) :
    Pays (orient r v) n (boundary L r) := by
  obtain ⟨⟨h0,h1⟩,_⟩ := (fine_iff _ _ _).mp h
  unfold orient
  split
  · exact fun m _ i => h0 m (by intro e; cases e) i
  · refine fun m hm i => h1 m (fun e => hm ?_) i
    simp only [boundary, decide_eq_true_eq] at e ⊢
    omega

/-- Group the columns of an octagon by gadget. Each group is quiet, its
length contributes to the total cost, and its mask contributes by XOR.
The row parameter lets us do this before or after reflecting the slots. -/
theorem execution_sum {P : Plan} {L R a b : Nat} {s : Bool} {A : List Column} (row : Nat)
    (own : ∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a,b)) (quiet : Silent A) :
    ∃ groups : List (Nat × Mask),
      (groups.map Prod.fst).sum = A.length ∧
      groups.foldr (fun x v => plus x.2 v) TwoFlag.Chain.zeroMask = orient row (maskOf A a b) ∧
      ∀ x ∈ groups, ∃ r < R, ∃ U, Quiet (P.octagon r s a b) U ∧
        x = (U.length,orient row (errors U)) := by
  induction size : A.length using Nat.strongRecOn generalizing A with
  | ind n ih =>
    by_cases empty : A = []
    · subst A
      exact ⟨[],size,by unfold orient; split <;> rfl,by simp⟩
    obtain ⟨k,hk⟩ := List.exists_mem_of_ne_nil A empty
    obtain ⟨r,_,hr,tag,_⟩ := col_loc (own k hk).1 (own k hk).2
    let select (u : Option Gadget) := decide (u = some ⟨r,s,.octagon a b⟩)
    let keep (k : Column) := select k.gadget
    let B := A.filter keep
    let C := A.filter fun k => !keep k
    obtain ⟨U,q,len,mask⟩ := quiet_execution (fun k hk => (own k hk).1) quiet select
      (fun _ _ h => of_decide_eq_true h)
    change errors U = maskOf B a b at mask
    have count : B.length + C.length = n := (split_length keep A).trans size
    have pos : 0 < B.length := List.length_pos_of_mem (List.mem_filter.mpr ⟨hk,decide_eq_true tag⟩)
    obtain ⟨rest,cost,parity,parts⟩ := ih C.length (by omega) (A := C)
      (fun k h => own k (List.mem_filter.mp h).1) (silent_by_gadget quiet fun u => !select u) rfl
    refine ⟨(U.length,orient row (errors U)) :: rest,?_,?_,?_⟩
    · rw [List.map_cons,List.sum_cons,cost]
      exact len.symm ▸ count
    · have bits (q : Qubit) : total A q = (total B q ^^ total C q) := xors_filter keep _ _
      rw [List.foldr_cons,parity]
      change plus (orient row (errors U)) _ = _
      rw [mask]
      unfold orient
      split <;> simp only [maskOf,bits,plus,Mask.swap]
    · intro x hx
      rcases List.mem_cons.mp hx with rfl | hx
      · exact ⟨r,hr,U,q,rfl⟩
      · exact parts x hx

/-- **Changing schedules** (from `d = 7` on): the rounds together leave no error too cheaply. -/
theorem changing_robust {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} (hL : 2 ≤ L) (hl : a+b < L)
    (h : ∀ r, r < R → (P.octagon r s a b).flags = 2 ∧ (P.octagon r s a b).Valid L) : Robust P L R s a b := by
  intro A own quiet
  obtain ⟨groups,cost,mask,parts⟩ := execution_sum 0 own quiet
  have sum := fine_sum (last := decide (L = 2)) groups (by
    intro x hx
    obtain ⟨r,hr,U,q,rfl⟩ := parts x hx
    obtain ⟨on,off⟩ := (quiet_iff _ _).mp q
    exact valid_fine (h r hr).1 hL (h r hr).2 on off)
  rw [cost,mask] at sum
  exact fine_pays hl sum

/-- Reversing a schedule preserves the distances. -/
theorem valid_reverse {S : Schedule} {L : Nat} (h : S.Valid L) : S.reverse.Valid L :=
  (valid_passes _ L).mpr fun r hr => passes_reverse ((valid_passes _ L).mp h r hr)

/-- **Changing schedules**: from `d = 7` on, every gadget in every round may use a valid schedule of its own. -/
theorem changing_schedules {c : List Op} {P : Plan} {L R : Nat} (hL : 2 ≤ L) (h : Measures c P L R) (hR : 0 < R)
    (prep : Prepares L c) (x : Bool)
    (valid : ∀ r a b, r < R → a+b < L → (P.octagon r x a b).flags = 2 ∧ (P.octagon r x a b).Valid L) :
    Distance (MemoryError L R x c) (2*L+3) :=
  memory_robust h hR prep x fun a b hl => changing_robust hL hl fun r hr => valid r a b hr hl

end Spec
