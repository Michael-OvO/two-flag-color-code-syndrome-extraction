import Single

/-! From circuits to schedules: `S.Valid L` is a condition on one gadget, and it is the same for every `L ≥ 3`. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

/-! ### Every plan has a circuit -/

theorem dedup {α : Type} [DecidableEq α] (l : List α) : ∃ m : List α, m.Nodup ∧ ∀ x, x ∈ m ↔ x ∈ l := by
  induction l with
  | nil => exact ⟨[], List.nodup_nil, fun _ => Iff.rfl⟩
  | cons a l ih =>
    obtain ⟨m, nd, mem⟩ := ih
    by_cases h : a ∈ m
    · refine ⟨m, nd, fun x => ?_⟩
      rw [List.mem_cons, ← mem]
      exact ⟨.inr, fun h' => h'.elim (fun e => e ▸ h) id⟩
    · exact ⟨a :: m, List.nodup_cons.mpr ⟨h, nd⟩, fun x => by rw [List.mem_cons, List.mem_cons, mem]⟩

theorem all_faces (L : Nat) : ∃ l : List Face, ∀ a, a ∈ l ↔ a.On L := by
  let n := List.range (L+1)
  let l : List Face := (n.flatMap fun a => n.flatMap fun b => [.octagon a b, .square a b, .hypotenuse a b]) ++ n.map .top ++ n.map .right
  refine ⟨l.filter fun a => open Classical in decide (a.On L), fun a => ?_⟩
  rw [List.mem_filter]
  simp only [decide_eq_true_eq]
  refine ⟨fun h => h.2, fun h => ⟨?_, h⟩⟩
  cases a <;> simp only [Face.On] at h <;> simp [l, n] <;> omega

theorem exists_circuit (P : Plan) (L R : Nat) : ∃ c, Measures c P L R ∧ Prepares L c := by
  obtain ⟨fs, hf⟩ := all_faces L
  obtain ⟨qs, ndq, hq⟩ := dedup (fs.flatMap Face.qubits)
  obtain ⟨gs, ndg, hg⟩ := dedup ((List.range R).flatMap fun r => fs.flatMap fun a => [(⟨r, true, a⟩ : Gadget), ⟨r, false, a⟩])
  have on (g : Gadget) : g ∈ gs ↔ g.On L R := by
    rw [hg]
    simp only [List.mem_flatMap, List.mem_range, List.mem_cons, List.not_mem_nil, or_false, hf, Gadget.On]
    constructor
    · rintro ⟨r, hr, a, ha, h | h⟩ <;> subst h <;> exact ⟨hr, ha⟩
    · intro h
      refine ⟨g.round, h.1, g.face, h.2, ?_⟩
      obtain ⟨r, x, a⟩ := g
      cases x <;> simp
  refine ⟨qs.map (fun q => .other (.data q)) ++ gs.flatMap fun g => (P.cnots g).map (.cnot g), ⟨fun g og => ?_, fun g p h => ?_,
    fun q h => ?_⟩, qs, _, rfl, ndq, fun a ha q h => (hq q).mpr (List.mem_flatMap.mpr ⟨a, (hf a).mpr ha, h⟩)⟩
  · have a : (qs.map fun q => Op.other (.data q)).filterMap (Op.of g) = [] := by
      rw [List.filterMap_eq_nil_iff]
      intro o ho
      obtain ⟨q, _, rfl⟩ := List.mem_map.mp ho
      rfl
    have own (l : List Partner) : (l.map (Op.cnot g)).filterMap (Op.of g) = l := by
      rw [List.filterMap_map]
      induction l with
      | nil => rfl
      | cons p l ih => simpa [Op.of] using ih
    have other (k : Gadget) (ne : k ≠ g) (l : List Partner) : (l.map (Op.cnot k)).filterMap (Op.of g) = [] := by
      rw [List.filterMap_eq_nil_iff]
      intro o ho
      obtain ⟨p, _, rfl⟩ := List.mem_map.mp ho
      simp [Op.of, ne]
    rw [List.filterMap_append, a, List.nil_append]
    have mem := (on g).mpr og
    clear hg on
    induction gs with
    | nil => cases mem
    | cons k gs ih =>
      obtain ⟨fresh, nd⟩ := List.nodup_cons.mp ndg
      rw [List.flatMap_cons, List.filterMap_append]
      by_cases e : k = g
      · subst e
        have : (gs.flatMap fun g => (P.cnots g).map (Op.cnot g)).filterMap (Op.of k) = [] := by
          rw [List.filterMap_eq_nil_iff]
          intro o ho
          obtain ⟨j, hj, ho⟩ := List.mem_flatMap.mp ho
          obtain ⟨p, _, rfl⟩ := List.mem_map.mp ho
          have : j ≠ k := fun e => fresh (e ▸ hj)
          simp [Op.of, this]
        rw [own, this, List.append_nil]
      · rw [other k e, List.nil_append]
        exact ih nd ((List.mem_cons.mp mem).resolve_left fun h => e h.symm)
  · rcases List.mem_append.mp h with h | h
    · obtain ⟨_, _, e⟩ := List.mem_map.mp h; cases e
    · obtain ⟨k, hk, h⟩ := List.mem_flatMap.mp h
      obtain ⟨_, _, e⟩ := List.mem_map.mp h
      cases e
      exact (on g).mp hk
  · rcases List.mem_append.mp h with h | h
    · obtain ⟨r, hr, e⟩ := List.mem_map.mp h
      cases e
      obtain ⟨a, ha, m⟩ := List.mem_flatMap.mp ((hq q).mp hr)
      exact ⟨a, (hf a).mp ha, m⟩
    · obtain ⟨k, _, h⟩ := List.mem_flatMap.mp h
      obtain ⟨_, _, e⟩ := List.mem_map.mp h
      cases e

/-! ### Validity is a condition on the gadget -/

/-- the plan with one schedule for all octagons -/
def uniform (S : Schedule) : Plan := ⟨fun _ _ _ _ => S, fun g => g.face.qubits, fun _ => List.Perm.refl _⟩

theorem valid_passes (S : Schedule) (L : Nat) : S.Valid L ↔ ∀ r, r < L → Passes S r (boundary L r) := by
  constructor
  · intro h r hr
    obtain ⟨c, hc, _⟩ := exists_circuit (uniform S) L 1
    have := robust_passes (s := true) (a := r) (b := 0) (by omega) (by decide)
      ((round_iff hc).mp (h c _ (fun _ _ _ => rfl) hc) true r 0 (by omega))
    exact this
  · intro h c P same hc
    refine (round_iff hc).mpr fun s a b hl => passes_robust (S := S) (fun r hr => ?_) (h _ hl)
    obtain rfl : r = 0 := by omega
    exact same s a b

/-- **Different schedules**: every octagon and each of its two checks may use a valid schedule of its own. -/
theorem valid_mixed {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1)
    (h : ∀ x a b, a+b < L → (P.octagon 0 x a b).Valid L ∨ (P.octagon 0 x a b).reverse.Valid L) :
    Distance (RoundError L c) (2*L+3) := by
  refine (round_iff hc).mpr fun s a b hl => passes_robust (S := P.octagon 0 s a b) (fun r hr => ?_) ?_
  · obtain rfl : r = 0 := by omega
    rfl
  · rcases h s a b hl with h | h
    · exact (valid_passes _ L).mp h _ hl
    · have := passes_reverse ((valid_passes _ L).mp h _ hl)
      rwa [reverse_reverse] at this

/-- **Any interleaving**: one circuit decides for all of them, and the Z-type gadgets may be reversed. -/
theorem valid_any {c : List Op} {P : Plan} {L : Nat} {S : Schedule} (hc : Measures c P L 1)
    (hx : ∀ a b, P.octagon 0 true a b = S) (hz : ∀ a b, P.octagon 0 false a b = S ∨ P.octagon 0 false a b = S.reverse) :
    Distance (RoundError L c) (2*L+3) ↔ S.Valid L := by
  constructor
  · intro h
    rw [valid_passes]
    intro r hr
    have := robust_passes (s := true) (a := r) (b := 0) (by omega) (by decide) ((round_iff hc).mp h true r 0 (by omega))
    rwa [hx] at this
  · intro h
    refine valid_mixed hc fun x a b _ => ?_
    cases x with
    | true => left; rw [hx]; exact h
    | false =>
      rcases hz a b with e | e
      · left; rw [e]; exact h
      · right; rw [e, reverse_reverse]; exact h

/-- **Repeated rounds**: if one round has distance `2L+3` and every octagon keeps
its schedule, the memory experiment has circuit distance `2L+3` for every number of rounds, in both bases. -/
theorem memory_distance {c₁ c : List Op} {P : Plan} {L R : Nat} (h₁ : Measures c₁ P L 1)
    (one : Distance (RoundError L c₁) (2*L+3)) (fixed : ∀ r x a b, r < R → P.octagon r x a b = P.octagon 0 x a b)
    (h : Measures c P L R) (hR : 0 < R) (prep : Prepares L c) (x : Bool) : Distance (MemoryError L R x c) (2*L+3) :=
  memory_robust h hR prep x fun a b hl => passes_robust (S := P.octagon 0 x a b) (fun r hr => fixed r x a b hr)
    (robust_passes hl (by decide) ((round_iff h₁).mp one x a b hl))

/-! ### The distances -/

theorem passes_mod (S : Schedule) (r : Nat) (last : Bool) : Passes S r last ↔ Passes S (r % 2) last := by
  unfold Passes orient
  simp only [Nat.mod_mod]

theorem passes_last {S : Schedule} {r : Nat} {last : Bool} (h : Passes S r false) : Passes S r last :=
  fun A on q n _ i => h A on q n (by intro e; cases e) i

/-- the condition for `L ≥ 3`: both orientations of the labels, no boundary -/
theorem valid_large (S : Schedule) {L : Nat} (hL : 3 ≤ L) : S.Valid L ↔ Passes S 0 false ∧ Passes S 1 false := by
  rw [valid_passes]
  constructor
  · intro h
    have h0 := h 0 (by omega)
    have h1 := h 1 (by omega)
    rw [show boundary L 0 = false by simp [boundary]; omega] at h0
    rw [show boundary L 1 = false by simp [boundary]; omega] at h1
    exact ⟨h0, h1⟩
  · rintro ⟨h0, h1⟩ r _
    rw [passes_mod]
    rcases Nat.mod_two_eq_zero_or_one r with e | e <;> rw [e]
    · exact passes_last h0
    · exact passes_last h1

/-- **All distances**, for schedules with any number of flags. -/
theorem same_from_nine (S : Schedule) {L : Nat} (hL : 3 ≤ L) : S.Valid L ↔ S.Valid 3 := by
  rw [valid_large S hL, valid_large S (Nat.le_refl 3)]

theorem valid_nested (S : Schedule) : S.Valid 3 → S.Valid 2 := by
  rw [valid_large S (Nat.le_refl 3), valid_passes]
  rintro ⟨h0, h1⟩ r hr
  have : r = 0 ∨ r = 1 := by omega
  rcases this with rfl | rfl
  · exact passes_last h0
  · exact passes_last h1

theorem valid_nested' (S : Schedule) : S.Valid 2 → S.Valid 1 := by
  rw [valid_passes, valid_passes]
  intro h r hr
  obtain rfl : r = 0 := by omega
  exact passes_last (h 0 (by decide))

theorem valid_zero (S : Schedule) : S.Valid 0 := by
  rw [valid_passes]; intro r hr; omega

theorem every_distance (S : Schedule) : (∀ L, S.Valid L) ↔ S.Valid 3 := by
  refine ⟨fun h => h 3, fun h L => ?_⟩
  have : L = 0 ∨ L = 1 ∨ L = 2 ∨ 3 ≤ L := by omega
  rcases this with rfl | rfl | rfl | hL
  · exact valid_zero S
  · exact valid_nested' S (valid_nested S h)
  · exact valid_nested S h
  · exact (same_from_nine S hL).mpr h

end Spec
