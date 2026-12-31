import Single

/-! From circuits to schedules: `S.Valid L` is a condition on one gadget, and it is the same for every `L ≥ 3`. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

/-! ### Every plan has a circuit -/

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
    obtain ⟨r,x,a⟩ := g
    rw [hg]
    cases x <;> simp [hf,Gadget.On]
  refine ⟨qs.map (fun q => .other (.data q)) ++ gs.flatMap fun g => (P.cnots g).map (.cnot g), ⟨fun g og => ?_, fun g p h => ?_,
    fun q h => ?_⟩, qs, _, rfl, ndq, fun a ha q h => (hq q).mpr (List.mem_flatMap.mpr ⟨a, (hf a).mpr ha, h⟩)⟩
  · -- Split at g's unique occurrence. Every other gadget disappears.
    obtain ⟨u,v,e,absent⟩ := List.eq_append_cons_of_mem ((on g).mpr og)
    rw [e] at ndg ⊢
    have later := (List.nodup_cons.mp (List.nodup_append.mp ndg).2.1).1
    have rest (l : List Gadget) (miss : g ∉ l) :
        (l.flatMap fun k => (P.cnots k).map (Op.cnot k)).filterMap (Op.of g) = [] := by
      rw [List.filterMap_eq_nil_iff]
      intro o ho
      obtain ⟨k,hk,m⟩ := List.mem_flatMap.mp ho
      obtain ⟨p,_,rfl⟩ := List.mem_map.mp m
      simp [Op.of, show k ≠ g from fun eq => miss (eq ▸ hk)]
    simp [List.flatMap_append, List.filterMap_append, rest u absent, rest v later,
      List.filterMap_map, Function.comp_def, Op.of]
  · simp [List.mem_flatMap] at h
    exact (on g).mp h.1
  · simp [List.mem_flatMap] at h
    obtain ⟨a,ha,m⟩ := List.mem_flatMap.mp ((hq q).mp h)
    exact ⟨a,(hf a).mp ha,m⟩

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

/-- A row that survives a decrease in distance can only lose tests. -/
theorem valid_mono {S : Schedule} {l L : Nat} (le : l ≤ L) (h : S.Valid L) : S.Valid l := by
  refine (valid_passes S l).mpr fun r hr A on q n hn i =>
    (valid_passes S L).mp h r (by omega) A on q n (fun edge => hn ?_) i
  simp only [boundary,decide_eq_true_eq] at edge ⊢
  omega

theorem valid_nested (S : Schedule) : S.Valid 3 → S.Valid 2 := valid_mono (by decide)

theorem valid_nested' (S : Schedule) : S.Valid 2 → S.Valid 1 := valid_mono (by decide)

theorem valid_zero (S : Schedule) : S.Valid 0 := by
  rw [valid_passes]; intro r hr; omega

theorem every_distance (S : Schedule) : (∀ L, S.Valid L) ↔ S.Valid 3 := by
  refine ⟨fun h => h 3, fun h L => ?_⟩
  by_cases large : 3 ≤ L
  · exact (same_from_nine S large).mpr h
  · exact valid_mono (by omega) h

end Spec
