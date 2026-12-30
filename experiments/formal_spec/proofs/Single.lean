import Memory

/-!
# One gadget

`Passes S r last` is the condition of `Robust` for the schedule alone.  It is enough to use a schedule that passes in every
round, and the reversed schedule passes as well.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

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
  constructor
  · intro j hj
    simp only [Column.hits, Loc.hits, List.countP_map, List.count]
    congr 1
    apply List.countP_congr
    intro t ht
    cases t with
    | f i => simp [Step.partner, Partner.wire]
    | d k =>
      simp only [Function.comp, Step.partner, Partner.wire, Wire.data.injEq, decide_eq_true_eq, beq_iff_eq, Step.d.injEq]
      exact ⟨fun e => vertex_inj (h k ht) hj e, fun e => by rw [e]⟩
  · intro i
    simp only [Column.hits, Loc.hits, List.countP_map, List.count]
    congr 1
    apply List.countP_congr
    intro t _
    cases t <;> simp [Step.partner, Partner.wire]

theorem same_flag (a b : Nat) (g : Gadget) (i : Nat) : Same a b g (.flag g i) (.flag i) := by
  constructor
  · intro j _; simp [Column.hits, Loc.hits]
  · intro j; simp [Column.hits, Loc.hits]

theorem col_loc {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {k : Column} (v : k.Valid P L R s) (o : k.octagon = some (a, b)) :
    ∃ r l, r < R ∧ k.gadget = some ⟨r, s, .octagon a b⟩ ∧ Loc.On (P.octagon r s a b) l ∧ Same a b ⟨r, s, .octagon a b⟩ k l := by
  have face : ∀ g : Gadget, (match g.face with | .octagon a b => some (a, b) | _ => none) = some (a, b) → g.face = .octagon a b := by
    intro g h
    split at h
    · rename_i e; cases h; exact e
    · cases h
  cases k with
  | data q => cases o
  | flag g i =>
    obtain ⟨on, t, m⟩ := v
    have f := face g o
    obtain ⟨r, x, F⟩ := g
    simp only at t f; subst t f
    refine ⟨r, .flag i, on.1, rfl, ?_, same_flag _ _ _ _⟩
    rw [octagon_cnots P rfl] at m
    obtain ⟨st, hst, e⟩ := List.mem_map.mp m
    cases st with
    | d k => cases e
    | f j => cases e; exact (steps_flag _).mp hst
  | ancilla g ps =>
    obtain ⟨on, t, m⟩ := v
    have f := face g o
    obtain ⟨r, x, F⟩ := g
    simp only at t f; subst t f
    rw [octagon_cnots P rfl] at m
    obtain ⟨u, e⟩ := m
    obtain ⟨u', st, e1, _, rfl⟩ := List.map_eq_append_iff.mp e.symm
    have sub : st <:+ (P.octagon r x a b).steps := ⟨u', e1.symm⟩
    exact ⟨r, .ancilla st, on.1, rfl, sub, same_ancilla a b _ fun k hk => steps_corner _ (sub.subset hk)⟩

/-- Undetected faults on an octagon that uses `S` in all rounds concerned act like as many faults of one gadget. -/
theorem locs_of {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {S : Schedule} {A : List Column}
    (own : ∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) (quiet : Silent A)
    (fixed : ∀ k ∈ A, ∀ g, k.gadget = some g → P.octagon g.round s a b = S) :
    ∃ B : List Loc, B.length = A.length ∧ (∀ l ∈ B, l.On S) ∧ (∀ i, effect B (.f i) = false) ∧ errors B = maskOf A a b := by
  have key : ∀ A : List Column, (∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) →
      (∀ k ∈ A, ∀ g, k.gadget = some g → P.octagon g.round s a b = S) →
      ∃ B : List Loc, B.length = A.length ∧ (∀ l ∈ B, l.On S) ∧
        (∀ j, j < 8 → effect B (.d j) = total A (vertex a b j)) ∧
        ∀ i, effect B (.f i) = xors (A.map fun k => match k.gadget with | some g => k.hits (.flag g i) | none => false) := by
    intro A own fixed
    induction A with
    | nil => exact ⟨[], rfl, by simp, fun _ _ => rfl, fun _ => rfl⟩
    | cons k A ih =>
      obtain ⟨B, b1, b2, b3, b4⟩ := ih (fun k hk => own k (List.mem_cons_of_mem _ hk)) fun k hk => fixed k (List.mem_cons_of_mem _ hk)
      obtain ⟨v, o⟩ := own k (by simp)
      obtain ⟨r, l, _, hg, on, s1, s2⟩ := col_loc v o
      have on : l.On S := fixed k (by simp) _ hg ▸ on
      refine ⟨l :: B, by simp [b1], ?_, fun j hj => ?_, fun i => ?_⟩
      · intro m hm
        rcases List.mem_cons.mp hm with rfl | hm
        · exact on
        · exact b2 m hm
      · have := b3 j hj
        unfold effect total at this ⊢
        rw [List.map_cons, xors_cons, this, List.map_cons, xors_cons, s1 j hj]
      · have := b4 i
        unfold effect at this ⊢
        rw [List.map_cons, xors_cons, this, List.map_cons, xors_cons, hg, ← s2 i]
  obtain ⟨B, b1, b2, b3, b4⟩ := key A own fixed
  refine ⟨B, b1, b2, fun i => ?_, ?_⟩
  · rw [b4, partition_bits Column.gadget ((List.range R).map fun r => ⟨r, s, .octagon a b⟩)
      (List.pairwise_map.mpr (List.Pairwise.imp (fun ne e => ne (by cases e; rfl)) List.nodup_range)) _ A (by
        intro k hk g e
        obtain ⟨v, o⟩ := own k hk
        obtain ⟨r, _, hr, hg, _⟩ := col_loc v o
        rw [hg] at e; cases e
        exact List.mem_map.mpr ⟨r, List.mem_range.mpr hr, rfl⟩)]
    have empty : A.filter (fun k => k.gadget.isNone) = [] := by
      rw [List.filter_eq_nil_iff]
      intro k hk
      obtain ⟨v, o⟩ := own k hk
      obtain ⟨_, _, _, hg, _⟩ := col_loc v o
      simp [hg]
    rw [empty, List.map_nil, xors_nil, Bool.false_xor]
    apply xors_false
    intro z hz
    obtain ⟨g, _, rfl⟩ := List.mem_map.mp hz
    have same : (A.filter fun k => decide (k.gadget = some g)).map
        (fun k => match k.gadget with | some g => k.hits (.flag g i) | none => false) =
        (A.filter fun k => decide (k.gadget = some g)).map (·.hits (.flag g i)) := by
      apply List.map_congr_left
      intro k hk
      have : k.gadget = some g := by simpa using (List.mem_filter.mp hk).2
      simp only [this]
    rw [same, xors_drop _ _ A fun k _ hp => Bool.eq_false_iff.mpr fun e => by
      rw [hits_gadget e] at hp; simp at hp]
    exact quiet g i
  · unfold maskOf errors
    rw [b3 0 (by decide), b3 1 (by decide), b3 2 (by decide), b3 3 (by decide), b3 4 (by decide), b3 5 (by decide),
      b3 6 (by decide), b3 7 (by decide)]

/-- The converse, in the first round. -/
theorem cols_of {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} (hl : a+b < L) (hR : 0 < R) {B : List Loc}
    (on : ∀ k ∈ B, k.On (P.octagon 0 s a b)) (quiet : ∀ i, effect B (.f i) = false) :
    ∃ A : List Column, A.length = B.length ∧ (∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) ∧ Silent A ∧
      maskOf A a b = errors B := by
  let g : Gadget := ⟨0, s, .octagon a b⟩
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
  refine ⟨B.map up, List.length_map _, ?_, ?_, ?_⟩
  · intro k hk
    obtain ⟨l, hl', rfl⟩ := List.mem_map.mp hk
    have og : g.On L R := ⟨hR, hl⟩
    cases l with
    | ancilla st =>
      refine ⟨⟨og, rfl, ?_⟩, rfl⟩
      rw [octagon_cnots P (g := g) rfl]
      obtain ⟨u, e⟩ := on _ hl'
      exact ⟨u.map (Step.partner a b), by rw [← List.map_append, e]⟩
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
      refine Bool.eq_false_iff.mpr fun t => e ?_
      have h1 := hits_gadget t
      obtain ⟨l, _, rfl⟩ := List.mem_map.mp hk
      cases l <;> (cases h1; rfl)
  · unfold maskOf errors
    rw [tot 0 (by decide), tot 1 (by decide), tot 2 (by decide), tot 3 (by decide), tot 4 (by decide), tot 5 (by decide),
      tot 6 (by decide), tot 7 (by decide)]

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
  -- replace the end of the reversed gadget by the end of the original one
  have turn : ∀ A : List Loc, (∀ k ∈ A, k.On S.reverse) → ∃ (B : List Loc) (z : Bool), B.length = A.length ∧ (∀ k ∈ B, k.On S) ∧
      (∀ j, j < 8 → effect B (.d j) = (effect A (.d j) ^^ z)) ∧ ∀ i, effect B (.f i) = effect A (.f i) := by
    intro A on
    induction A with
    | nil => exact ⟨[], false, rfl, by simp, fun _ _ => rfl, fun _ => rfl⟩
    | cons k A ih =>
      obtain ⟨B, z, b1, b2, b3, b4⟩ := ih fun k hk => on k (List.mem_cons_of_mem _ hk)
      have ok := on k (by simp)
      cases k with
      | flag i =>
        refine ⟨.flag i :: B, z, by simp [b1], ?_, fun j hj => ?_, fun j => ?_⟩
        · intro m hm
          rcases List.mem_cons.mp hm with rfl | hm
          · exact ok
          · exact b2 m hm
        · have := b3 j hj
          unfold effect at this ⊢
          rw [List.map_cons, xors_cons, this, List.map_cons, xors_cons, Bool.xor_assoc]
        · have := b4 j
          unfold effect at this ⊢
          rw [List.map_cons, xors_cons, this, List.map_cons, xors_cons]
      | ancilla st =>
        obtain ⟨u, e⟩ := ok
        have split : S.steps = st.reverse ++ u.reverse := by
          have := congrArg List.reverse e
          rw [List.reverse_append] at this
          rw [this]; exact (List.reverse_reverse _).symm
        have cnt (t : Step) : odd (u.reverse.count t) = (odd (st.count t) ^^ odd (S.steps.count t)) := by
          rw [split, List.count_append, odd_add]
          simp only [List.count_reverse]
          cases odd (st.count t) <;> cases odd (u.count t) <;> rfl
        have cd (j : Nat) (hj : j < 8) : odd (S.steps.count (.d j)) = true := by
          have zero : ((List.range S.flags ++ List.range S.flags).map Step.f).count (.d j) = 0 := List.count_eq_zero.mpr (by simp)
          rw [S.complete.count_eq, List.count_append, zero]
          rcases j with _|_|_|_|_|_|_|_|j <;> first | decide | omega
        have cf (i : Nat) : odd (S.steps.count (.f i)) = false := by
          have zero : ([0,1,2,3,4,5,6,7].map Step.d).count (.f i) = 0 := List.count_eq_zero.mpr (by simp)
          rw [S.complete.count_eq, List.count_append, zero, List.map_append, List.count_append, Nat.zero_add, odd_add, Bool.xor_self]
        refine ⟨.ancilla u.reverse :: B, !z, by simp [b1], ?_, fun j hj => ?_, fun j => ?_⟩
        · intro m hm
          rcases List.mem_cons.mp hm with rfl | hm
          · exact ⟨st.reverse, split.symm⟩
          · exact b2 m hm
        · have := b3 j hj
          unfold effect at this ⊢
          rw [List.map_cons, xors_cons, this, List.map_cons, xors_cons, Loc.hits, cnt, cd j hj, Loc.hits]
          cases odd (st.count (.d j)) <;> cases xors _ <;> cases z <;> rfl
        · have := b4 j
          unfold effect at this ⊢
          rw [List.map_cons, xors_cons, this, List.map_cons, xors_cons, Loc.hits, cnt, cf, Loc.hits, Bool.xor_false]
  obtain ⟨B, z, b1, b2, b3, b4⟩ := turn A on
  have := h B b2 fun i => by rw [b4, quiet]
  rw [b1] at this
  have m : errors B = if z then (errors A).flip else errors A := by
    unfold errors
    rw [b3 0 (by decide), b3 1 (by decide), b3 2 (by decide), b3 3 (by decide), b3 4 (by decide), b3 5 (by decide),
      b3 6 (by decide), b3 7 (by decide)]
    cases z <;> simp [TwoFlag.Chain.Mask.flip]
  rw [m] at this
  cases z with
  | false => exact this
  | true =>
    simp only [if_true, orient_flip] at this
    exact (pays_flip _ _ _).mp this

theorem reverse_reverse (S : Schedule) : S.reverse.reverse = S := by
  cases S; simp [Schedule.reverse]

end Spec
