import Memory

/-!
# One gadget

`Passes S r last` is the condition of `Robust` for the schedule alone.  It is enough to use a schedule that passes in every
round, and the reversed schedule passes as well.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

theorem count_flag (S : Schedule) (j : Nat) : S.steps.count (.f j) = if j < S.flags then 2 else 0 := by
  have zero : ([0,1,2,3,4,5,6,7].map Step.d).count (.f j) = 0 := List.count_eq_zero.mpr (by simp)
  have one : ((List.range S.flags).map Step.f).count (.f j) = if j < S.flags then 1 else 0 := by
    have nd : ((List.range S.flags).map Step.f).Nodup := List.nodup_range.map _ fun a b ne e => ne (by cases e; rfl)
    rw [nd.count]
    simp
  rw [S.complete.count_eq, List.count_append, zero, List.map_append, List.count_append, one]
  split <;> rfl

theorem count_corner (S : Schedule) {j : Nat} (hj : j < 8) : S.steps.count (.d j) = 1 := by
  have zero : ((List.range S.flags ++ List.range S.flags).map Step.f).count (.d j) = 0 := List.count_eq_zero.mpr (by simp)
  rw [S.complete.count_eq, List.count_append, zero]
  rcases j with _|_|_|_|_|_|_|_|j <;> first | decide | omega

def effect (A : List Loc) (t : Step) : Bool := xors (A.map (·.hits t))

theorem quiet_iff (S : Schedule) (A : List Loc) : Quiet S A ↔ (∀ k ∈ A, k.On S) ∧ ∀ i, effect A (.f i) = false := by
  simp only [Quiet, effect, odd_countP]

def errors (A : List Loc) : Mask :=
  ⟨effect A (.d 0), effect A (.d 1), effect A (.d 2), effect A (.d 3),
   effect A (.d 4), effect A (.d 5), effect A (.d 6), effect A (.d 7)⟩

def Passes (S : Schedule) (r : Nat) (last : Bool) : Prop :=
  ∀ A : List Loc, (∀ k ∈ A, k.On S) → (∀ i, effect A (.f i) = false) → Pays (orient r (errors A)) A.length last

/-! ### Between the gadget of an octagon and its schedule -/

def Step.partner (a b : Nat) : Step → Partner
  | .d k => .data (vertex a b k)
  | .f i => .flag i

theorem octagon_cnots (P : Plan) {g : Gadget} {a b : Nat} (e : g.face = .octagon a b) :
    P.cnots g = (P.octagon g.round g.isX a b).steps.map (Step.partner a b) := by
  unfold Plan.cnots
  split
  · rename_i h; rw [e] at h; cases h
    exact List.map_congr_left fun s _ => by cases s <;> rfl
  · rename_i h; exact absurd e (h _ _)
  · rename_i h _; exact absurd e (h _ _)

theorem steps_flag (S : Schedule) {i : Nat} : .f i ∈ S.steps ↔ i < S.flags := by
  rw [S.complete.mem_iff]
  simp

/-- A column of a gadget and a fault of its schedule with the same effect. -/
def Same (a b : Nat) (g : Gadget) (k : Column) (l : Loc) : Prop :=
  (∀ j, j < 8 → k.hits (.data (vertex a b j)) = l.hits (.d j)) ∧ ∀ i, k.hits (.flag g i) = l.hits (.f i)

theorem same_ancilla (a b : Nat) (g : Gadget) {st : List Step} (h : ∀ k, .d k ∈ st → k < 8) :
    Same a b g (.ancilla g (st.map (Step.partner a b))) (.ancilla st) := by
  constructor <;> intros
  all_goals
    simp only [Column.hits, Loc.hits, List.countP_map, List.count]
    congr 1
    apply List.countP_congr
    intro t ht
    cases t <;> simp [Step.partner, Partner.wire]
  -- The only nontrivial equality is between two data vertices.
  rename_i j hj k
  exact ⟨vertex_inj (h k ht) hj, fun e => by rw [e]⟩

theorem same_flag (a b : Nat) (g : Gadget) (i : Nat) : Same a b g (.flag g i) (.flag i) := by
  simp [Same, Column.hits, Loc.hits]

theorem col_loc {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {k : Column} (v : k.Valid P L R s) (o : k.octagon = some (a, b)) :
    ∃ r l, r < R ∧ k.gadget = some ⟨r, s, .octagon a b⟩ ∧ Loc.On (P.octagon r s a b) l ∧ Same a b ⟨r, s, .octagon a b⟩ k l := by
  obtain _ | ⟨⟨r,x,f⟩,ps⟩ | ⟨⟨r,x,f⟩,i⟩ := k
  · cases o
  all_goals
    obtain ⟨on,t,m⟩ := v
    change x = s at t
    subst x
    cases f <;> simp [Column.octagon] at o
    obtain ⟨ha,hb⟩ := o
    rw [ha,hb] at on m ⊢
    rw [octagon_cnots P rfl] at m
  · obtain ⟨u, e⟩ := m
    obtain ⟨u', st, e1, _, rfl⟩ := List.map_eq_append_iff.mp e.symm
    have sub : st <:+ (P.octagon r s a b).steps := ⟨u', e1.symm⟩
    exact ⟨r, .ancilla st, on.1, rfl, sub, same_ancilla a b _ fun k hk => steps_corner _ (sub.subset hk)⟩
  · refine ⟨r, .flag i, on.1, rfl, ?_, same_flag _ _ _ _⟩
    obtain ⟨st, hst, e⟩ := List.mem_map.mp m
    cases st with
    | d k => cases e
    | f j => cases e; exact (steps_flag _).mp hst

theorem dedup {α : Type} [DecidableEq α] (l : List α) : ∃ m : List α, m.Nodup ∧ ∀ x, x ∈ m ↔ x ∈ l := by
  induction l with
  | nil => exact ⟨[], List.nodup_nil, fun _ => Iff.rfl⟩
  | cons a l ih =>
    obtain ⟨m, nd, mem⟩ := ih
    refine ⟨m.insert a, ?_, fun x => by simp [mem]⟩
    by_cases h : a ∈ m <;> simp [h,nd]

/-- Pooling the same flag over any set of complete gadgets preserves silence. -/
theorem silent_pool {A : List Column} (h : Silent A) (pick : Gadget → Bool) (i : Nat) :
    xors (A.map fun k => k.gadget.any fun g => pick g && k.hits (.flag g i)) = false := by
  obtain ⟨gs, nd, mem⟩ := dedup (A.filterMap Column.gadget)
  rw [partition_bits Column.gadget gs nd _ A fun k hk g e =>
    (mem g).mpr (List.mem_filterMap.mpr ⟨k,hk,e⟩)]
  suffices ∀ g, xors ((A.filter fun k => decide (k.gadget = some g)).map
      fun k => k.gadget.any fun u => pick u && k.hits (.flag u i)) = false by
    rw [xors_false (l := (A.filter _).map _),Bool.false_xor]
    · exact xors_false (by simp [this])
    · intro z hz
      obtain ⟨k,hk,rfl⟩ := List.mem_map.mp hz
      rw [Option.isNone_iff_eq_none.mp (List.mem_filter.mp hk).2]
      rfl
  intro g
  let keep (x : Option Gadget) := decide (x = some g)
  have tag (k : Column) (hk : k ∈ A.filter fun k => keep k.gadget) :
      k.gadget = some g := of_decide_eq_true (List.mem_filter.mp hk).2
  cases e : pick g
  · apply xors_false
    intro z hz
    obtain ⟨k,hk,rfl⟩ := List.mem_map.mp hz
    simp [tag k hk,e]
  · rw [← silent_by_gadget h keep g i]
    exact congrArg xors (List.map_congr_left fun k hk => by simp [tag k hk,e])

/-- Lift a relabelling of individual faults to the whole list. Reversal
may complement the data bits, but it never changes a flag bit. -/
private theorem relabel {α : Type} {S : Schedule} {A : List α}
    (data flags : α → Nat → Bool) (flip : α → Bool)
    (one : ∀ k ∈ A, ∃ l, Loc.On S l ∧ (∀ j, j < 8 → l.hits (.d j) = (data k j ^^ flip k)) ∧
      ∀ i, l.hits (.f i) = flags k i) :
    ∃ B : List Loc, B.length = A.length ∧ (∀ l ∈ B, l.On S) ∧
      (∀ j, j < 8 → effect B (.d j) = (xors (A.map (data · j)) ^^ xors (A.map flip))) ∧
      ∀ i, effect B (.f i) = xors (A.map (flags · i)) := by
  induction A with
  | nil => exact ⟨[],rfl,by simp,fun _ _ => rfl,fun _ => rfl⟩
  | cons k A ih =>
    obtain ⟨l, ok, d, f⟩ := one k (by simp)
    obtain ⟨B, len, on, D, F⟩ := ih fun k hk => one k (List.mem_cons_of_mem _ hk)
    refine ⟨l :: B, by simp [len], by simpa [ok] using on, fun j hj => ?_, fun i => ?_⟩
    · change (l.hits (.d j) ^^ effect B (.d j)) = _
      simp only [d j hj,D j hj,List.map_cons,xors_cons,Bool.xor_assoc,Bool.xor_left_comm]
    · change (l.hits (.f i) ^^ effect B (.f i)) = _
      rw [f,F]
      rfl

/-- Undetected faults on an octagon that uses `S` in all rounds concerned act like as many faults of one gadget. -/
theorem locs_of {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {S : Schedule} {A : List Column}
    (own : ∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) (quiet : Silent A)
    (fixed : ∀ k ∈ A, ∀ g, k.gadget = some g → P.octagon g.round s a b = S) :
    ∃ B : List Loc, B.length = A.length ∧ (∀ l ∈ B, l.On S) ∧ (∀ i, effect B (.f i) = false) ∧ errors B = maskOf A a b := by
  let data (k : Column) (j : Nat) := k.hits (.data (vertex a b j))
  let flags (k : Column) (i : Nat) := k.gadget.any fun g => k.hits (.flag g i)
  obtain ⟨B, len, on, d, f⟩ := relabel (S := S) (A := A) data flags (fun _ => false) (by
    intro k hk
    obtain ⟨r,l,_,hg,ok,u,v⟩ := col_loc (own k hk).1 (own k hk).2
    refine ⟨l,fixed k hk _ hg ▸ ok,fun j hj => by rw [Bool.xor_false]; exact (u j hj).symm,?_⟩
    intro i
    simp [flags,hg,v])
  refine ⟨B,len,on,fun i => ?_,?_⟩
  · rw [f]
    simpa [flags] using silent_pool quiet (fun _ => true) i
  · have z : xors (A.map fun _ => false) = false := xors_false (by simp)
    simp (disch := decide) only [errors,maskOf,d,z,Bool.xor_false]
    rfl

/-- Restrict a silent transcript to one execution. Its private flags
are disjoint from all other executions, so its local actions are quiet. -/
theorem quiet_execution {P : Plan} {L R a b r : Nat} {x : Bool} {A : List Column}
    (valid : ∀ k ∈ A, k.Valid P L R x) (quiet : Silent A) (f : Option Gadget → Bool)
    (same : ∀ k ∈ A, f k.gadget → k.gadget = some ⟨r,x,.octagon a b⟩) :
    let C := A.filter fun k => f k.gadget
    ∃ U, Quiet (P.octagon r x a b) U ∧ U.length = C.length ∧ errors U = maskOf C a b := by
  let C := A.filter fun k => f k.gadget
  have own (k) (m : k ∈ C) :=
    same k (List.mem_filter.mp m).1 (List.mem_filter.mp m).2
  obtain ⟨U, len, on, clear, mask⟩ := locs_of (S := P.octagon r x a b) (a := a) (b := b)
    (fun k m => ⟨valid k (List.mem_filter.mp m).1, octagon_gadget (own k m)⟩)
    (silent_by_gadget quiet f) (fun k m g e => by rw [own k m] at e; cases e; rfl)
  exact ⟨U, (quiet_iff _ _).mpr ⟨on, clear⟩, len, mask⟩

/-- Place local faults in any chosen round. -/
theorem cols_in_round {P : Plan} {L R r : Nat} {s : Bool} {a b : Nat} (hl : a+b < L) (hR : r < R) {B : List Loc}
    (on : ∀ k ∈ B, k.On (P.octagon r s a b)) (quiet : ∀ i, effect B (.f i) = false) :
    ∃ A : List Column, A.length = B.length ∧ (∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) ∧ Silent A ∧
      maskOf A a b = errors B ∧ ∀ k ∈ A, ∀ h, k.gadget = some h → h.round = r := by
  let g : Gadget := ⟨r, s, .octagon a b⟩
  let up : Loc → Column
    | .ancilla st => .ancilla g (st.map (Step.partner a b))
    | .flag i => .flag g i
  have same : ∀ l ∈ B, Same a b g (up l) l := by
    intro l hl
    cases l with
    | ancilla st => exact same_ancilla a b g fun k hk => steps_corner _ ((on _ hl).subset hk)
    | flag i => exact same_flag a b g i
  have tot (j : Nat) (hj : j < 8) : total (B.map up) (vertex a b j) = effect B (.d j) := by
    unfold total effect
    rw [List.map_map]
    exact congrArg xors (List.map_congr_left fun l hl => (same l hl).1 j hj)
  have tag (k) (m : k ∈ B.map up) : k.gadget = some g := by
    obtain ⟨l, _, rfl⟩ := List.mem_map.mp m
    cases l <;> rfl
  refine ⟨B.map up, List.length_map _, ?_, ?_, ?_, ?_⟩
  · intro k hk
    obtain ⟨l, hl', rfl⟩ := List.mem_map.mp hk
    have og : g.On L R := ⟨hR, hl⟩
    cases l with
    | ancilla st =>
      refine ⟨⟨og, rfl, ?_⟩, rfl⟩
      rw [octagon_cnots P (g := g) rfl]
      exact List.IsSuffix.map _ (on _ hl')
    | flag i =>
      refine ⟨⟨og, rfl, ?_⟩, rfl⟩
      rw [octagon_cnots P (g := g) rfl]
      exact List.mem_map.mpr ⟨.f i, (steps_flag _).mpr (on _ hl'), rfl⟩
  · intro g' i
    by_cases e : g' = g
    · subst e
      have : ((B.map up).map fun k => k.hits (.flag g i)) = B.map fun l => l.hits (.f i) := by
        rw [List.map_map]
        exact List.map_congr_left fun l hl => (same l hl).2 i
      rw [this]; exact quiet i
    · apply xors_false
      intro z hz
      obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hz
      exact Bool.eq_false_iff.mpr fun t => e (Option.some.inj ((hits_gadget t).symm.trans (tag k hk)))
  · simp (disch := decide) only [maskOf,errors,tot]
  · intro k hk h eq
    rw [tag k hk] at eq
    cases eq
    rfl

/-- The converse, in the first round. -/
theorem cols_of {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} (hl : a+b < L) (hR : 0 < R) {B : List Loc}
    (on : ∀ k ∈ B, k.On (P.octagon 0 s a b)) (quiet : ∀ i, effect B (.f i) = false) :
    ∃ A : List Column, A.length = B.length ∧ (∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) ∧ Silent A ∧
      maskOf A a b = errors B := by
  obtain ⟨A,len,valid,silent,mask,_⟩ := cols_in_round hl hR on quiet
  exact ⟨A,len,valid,silent,mask⟩

/-- **The same schedule in every round**: the faults of all rounds together act like faults of one
gadget. -/
theorem passes_robust {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {S : Schedule} (fixed : ∀ r, r < R → P.octagon r s a b = S)
    (h : Passes S (a+b) (boundary L (a+b))) : Robust P L R s a b := by
  intro A own quiet
  obtain ⟨B, len, on, q, m⟩ := locs_of (S := S) own quiet fun k hk g e => by
    obtain ⟨r, _, hr, hg, _⟩ := col_loc (own k hk).1 (own k hk).2
    rw [hg] at e; cases e; exact fixed r hr
  rw [← m, ← len]
  exact h B on q

theorem robust_passes {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} (hl : a+b < L) (hR : 0 < R) (h : Robust P L R s a b) :
    Passes (P.octagon 0 s a b) (a+b) (boundary L (a+b)) := by
  intro B on quiet
  obtain ⟨A, len, own, q, m⟩ := cols_of (R := R) hl hR on quiet
  rw [← m, ← len]
  exact h A own q

/-! ### The reversed schedule -/

theorem pays_flip (v : Mask) (w : Int) (last : Bool) : Pays v.flip w last ↔ Pays v w last := by
  unfold Pays
  refine forall_congr' fun n => imp_congr_right fun _ => forall_congr' fun i => ?_
  rw [TwoFlag.Chain.score_flip]
  omega

theorem orient_flip (r : Nat) (v : Mask) : orient r v.flip = (orient r v).flip := by
  unfold orient; split <;> rfl

theorem passes_reverse {S : Schedule} {r : Nat} {last : Bool} (h : Passes S r last) : Passes S.reverse r last := by
  intro A on quiet
  let flip : Loc → Bool
    | .ancilla _ => true
    | .flag _ => false
  -- A reversed suffix corresponds to its complementary suffix in S.
  -- Each data point occurs once and each flag occurs twice.
  obtain ⟨B,len,valid,d,f⟩ := relabel (S := S) (A := A)
      (fun k j => k.hits (.d j)) (fun k i => k.hits (.f i)) flip (by
    intro k hk
    have ok := on k hk
    cases k with
    | flag i => exact ⟨.flag i,ok,fun _ _ => (Bool.xor_false _).symm,fun _ => rfl⟩
    | ancilla st =>
      obtain ⟨u,e⟩ := ok
      have split : S.steps = st.reverse ++ u.reverse := by
        rw [← List.reverse_append,e]
        exact (List.reverse_reverse _).symm
      have cnt (t : Step) :
          odd (u.reverse.count t) = (odd (st.count t) ^^ odd (S.steps.count t)) := by
        rw [split,List.count_append,odd_add,List.count_reverse,List.count_reverse]
        simp
      refine ⟨.ancilla u.reverse,⟨_,split.symm⟩,fun j hj => ?_,fun i => ?_⟩
      · rw [Loc.hits, cnt, count_corner S hj]; rfl
      · rw [Loc.hits, cnt, count_flag]
        split <;> exact Bool.xor_false _)
  have p := h B valid fun i => (f i).trans (quiet i)
  rw [len] at p
  have e : errors B = if xors (A.map flip) then (errors A).flip else errors A := by
    simp (disch := decide) only [errors,d]
    cases xors (A.map flip) <;> simp [Mask.flip,effect]
  rw [e] at p
  split at p
  · rwa [orient_flip,pays_flip] at p
  · exact p

theorem reverse_reverse (S : Schedule) : S.reverse.reverse = S := by
  cases S; simp [Schedule.reverse]

/-- the ends of the gadget, longest first -/
def ends : List Step → List Loc
  | [] => []
  | s :: l => .ancilla (s :: l) :: ends l

theorem ends_length (l : List Step) : (ends l).length = l.length := by
  induction l with
  | nil => rfl
  | cons s l ih => simp [ends, ih]

theorem ends_mem {l st : List Step} (h : st <:+ l) : st = [] ∨ Loc.ancilla st ∈ ends l := by
  induction l with
  | nil => left; simpa using h
  | cons s l ih =>
    rcases List.suffix_cons_iff.mp h with rfl | h
    · right; simp [ends]
    · rcases ih h with h | h
      · exact .inl h
      · right; simp [ends, h]

theorem ends_on {S : Schedule} {l : List Step} (h : l <:+ S.steps) : ∀ k ∈ ends l, k.On S := by
  induction l with
  | nil => intro k hk; cases hk
  | cons s l ih =>
    intro k hk
    rcases List.mem_cons.mp hk with rfl | hk
    · exact h
    · exact ih ((List.suffix_cons s l).trans h) k hk

end Spec
