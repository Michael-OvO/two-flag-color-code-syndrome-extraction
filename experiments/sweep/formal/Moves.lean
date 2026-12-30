import Raw

/-!
A move toggles the sites of one full octagon. At every physical point the
two incident octagons are distinct. With at most one move per face, the
net toggle is therefore the XOR of the two mask bits at the point.
-/

namespace TwoFlag.Chain

private theorem unique_head {u : Move} {us : List Move} (hu : Uniq (u :: us)) :
    u.pos ∉ us.map Move.pos ∧ Uniq us :=
  List.nodup_cons.mp hu

private theorem atFace_missing {ms : List Move} {f : Addr}
    (h : f ∉ ms.map Move.pos) : atFace ms f = zeroMask := by
  induction ms with
  | nil => rfl
  | cons u us ih =>
    simp only [List.map_cons, List.mem_cons, not_or] at h
    rw [atFace, if_neg (Ne.symm h.1)]
    exact ih h.2

theorem atFace_zero {L : Nat} {ms : List Move} (h : Legal L ms) (f : Addr)
    (hc : ¬cell L f) : atFace ms f = zeroMask := by
  apply atFace_missing
  intro hf
  obtain ⟨u, hu, rfl⟩ := List.mem_map.mp hf
  exact hc (h u hu)

private theorem insert_cost {K : Prices} (hk : K zeroMask = 0) {u : Move}
    {us : List Move} (fresh : u.pos ∉ us.map Move.pos) (fs : List Addr) (hd : fs.Nodup) :
    (fs.map fun f => K (atFace (u :: us) f)).sum =
      (if u.pos ∈ fs then K u.error else 0) + (fs.map fun f => K (atFace us f)).sum := by
  induction fs with
  | nil => simp
  | cons f fs ih =>
    obtain ⟨hn, hd⟩ := List.nodup_cons.mp hd
    rw [List.map_cons, List.sum_cons, ih hd, List.map_cons, List.sum_cons]
    by_cases h : u.pos = f
    · subst f
      simp [hn, atFace, atFace_missing fresh, hk]
    · simp only [List.mem_cons, h, false_or, atFace, if_false]
      omega

private theorem empty_cost {K : Prices} (hk : K zeroMask = 0) (fs : List Addr) :
    (fs.map fun f => K (atFace [] f)).sum = 0 := by
  induction fs with
  | nil => rfl
  | cons f fs ih => rw [List.map_cons, List.sum_cons, ih, atFace, hk, Int.zero_add]

theorem cost_sum {K : Prices} (hk : K zeroMask = 0) {L : Nat} {ms : List Move}
    (h : Legal L ms) (hu : Uniq ms) (fs : List Addr) (hd : fs.Nodup)
    (hm : ∀ f, f ∈ fs ↔ cell L f) :
    (fs.map fun f => K (atFace ms f)).sum = (ms.map fun u => K u.error).sum := by
  induction ms with
  | nil => exact empty_cost hk fs
  | cons u us ih =>
    obtain ⟨fresh, hu⟩ := unique_head hu
    have hp := (hm u.pos).mpr (h u (by simp))
    have hl : Legal L us := fun v hv => h v (List.mem_cons_of_mem u hv)
    rw [insert_cost hk fresh fs hd, if_pos hp, ih hl hu, List.map_cons, List.sum_cons]

private theorem twicenorm (f : Addr) (j : Sharp.Slot) : normalize f (normalize f j) = j := by
  unfold normalize
  split
  · rfl
  · cases j <;> rfl

private theorem site_plug (f : Addr) (j : Sharp.Slot) :
    site (plug f j) = Sharp.atOct f.1 f.2 j := by
  simp only [site, plug, twicenorm]

private theorem point_input (p : Sharp.Point) : site (input p) = p := by
  obtain ⟨a,b,k⟩ := p
  cases k <;> simp [input, site_plug, Sharp.atOct]

private theorem point_output (p : Sharp.Point) : site (output p) = p := by
  obtain ⟨a,b,k⟩ := p
  cases k <;> simp [output, site_plug, Sharp.atOct]

private theorem endpoint_ne (p : Sharp.Point) : (input p).f ≠ (output p).f := by
  obtain ⟨a,b,k⟩ := p
  cases k <;> simp [input, output, plug] <;> omega

private def moveBit (u : Move) (s : Socket) :=
  if u.pos = s.f then u.error.atSlot (normalize s.f s.j) else false

private def netBit (ms : List Move) (s : Socket) :=
  (atFace ms s.f).atSlot (normalize s.f s.j)

private theorem net_nil (s : Socket) : netBit [] s = false := by
  unfold netBit
  rw [atFace]
  cases normalize s.f s.j <;> rfl

private theorem net_cons {u : Move} {us : List Move} (fresh : u.pos ∉ us.map Move.pos)
    (s : Socket) : netBit (u :: us) s = (moveBit u s ^^ netBit us s) := by
  unfold netBit moveBit
  rw [atFace]
  by_cases h : u.pos = s.f
  · rw [if_pos h, if_pos h, atFace_missing (h ▸ fresh)]
    cases normalize s.f s.j <;> simp [Mask.atSlot, zeroMask]
  · rw [if_neg h, if_neg h, Bool.false_xor]

private def affected (u : Move) :=
  (Sharp.slots.filter u.error.atSlot).map (Sharp.atOct u.a u.b)

private theorem moveBit_spec (u : Move) (s : Socket) :
    moveBit u s = true ↔ u.pos = s.f ∧ u.error.atSlot (normalize s.f s.j) = true := by
  by_cases h : u.pos = s.f <;> simp [moveBit, h]

private theorem moveBit_site (u : Move) (s : Socket) (h : moveBit u s = true) :
    site s ∈ affected u := by
  obtain ⟨hf, he⟩ := (moveBit_spec u s).mp h
  apply List.mem_map.mpr
  refine ⟨normalize s.f s.j, List.mem_filter.mpr ⟨?_, he⟩, ?_⟩
  · cases normalize s.f s.j <;> decide
  · unfold site
    rw [← hf]
    rfl

private theorem affected_iff (u : Move) (p : Sharp.Point) :
    p ∈ affected u ↔ moveBit u (input p) = true ∨ moveBit u (output p) = true := by
  constructor
  · intro h
    obtain ⟨j, hj, rfl⟩ := List.mem_map.mp h
    have he := (List.mem_filter.mp hj).2
    cases j <;> simp [Sharp.atOct, input, output, moveBit_spec, plug, twicenorm, Move.pos, he]
  · rintro (h | h)
    · simpa only [point_input] using moveBit_site u _ h
    · simpa only [point_output] using moveBit_site u _ h

private theorem affected_xor (u : Move) (p : Sharp.Point) :
    decide (p ∈ affected u) = (moveBit u (input p) ^^ moveBit u (output p)) := by
  apply Bool.eq_iff_iff.mpr
  rw [decide_eq_true_eq, affected_iff]
  have disjoint : ¬(moveBit u (input p) = true ∧ moveBit u (output p) = true) := by
    intro h
    have left := ((moveBit_spec u _).mp h.1).1
    have right := ((moveBit_spec u _).mp h.2).1
    exact endpoint_ne p (left.symm.trans right)
  exact (by decide : ∀ a b : Bool, ¬(a = true ∧ b = true) →
    (a = true ∨ b = true ↔ (a ^^ b) = true)) _ _ disjoint

private theorem act_bit (u : Move) (ps : List Sharp.Point) (p : Sharp.Point) :
    decide (p ∈ Move.act ps u) =
      (decide (p ∈ ps) ^^ (moveBit u (input p) ^^ moveBit u (output p))) := by
  rw [← affected_xor]
  apply Bool.eq_iff_iff.mpr
  rw [decide_eq_true_eq, Move.act, Sharp.xorBlock_mem]
  change (p ∈ ps ∧ p ∉ affected u) ∨ (p ∉ ps ∧ p ∈ affected u) ↔ _
  by_cases h : p ∈ ps <;> by_cases g : p ∈ affected u <;> simp [h, g]

private theorem fold_bit {ms : List Move} (hu : Uniq ms) (ps : List Sharp.Point)
    (p : Sharp.Point) : decide (p ∈ ms.foldl Move.act ps) =
      (decide (p ∈ ps) ^^ netBit ms (input p) ^^ netBit ms (output p)) := by
  induction ms generalizing ps with
  | nil => simp [net_nil]
  | cons u us ih =>
    obtain ⟨fresh, hu⟩ := unique_head hu
    rw [List.foldl_cons, ih hu, act_bit, net_cons fresh, net_cons fresh]
    exact (by decide : ∀ a i o j q : Bool,
      (a ^^ (i ^^ o) ^^ j ^^ q) = (a ^^ (i ^^ j) ^^ (o ^^ q))) _ _ _ _ _

private theorem nodup_toggle_all (a b : Int) (rs : List Sharp.Slot)
    (ps : List Sharp.Point) (hn : ps.Nodup) : (Sharp.toggleAll a b rs ps).Nodup := by
  induction rs generalizing ps with
  | nil => exact hn
  | cons j js ih =>
    rw [Sharp.toggleAll]
    apply ih
    unfold Sharp.toggle
    split
    · exact hn.filter _
    · exact List.nodup_cons.mpr ⟨by assumption, hn⟩

private theorem physical_act {L : Nat} {u : Move} (hc : cell L u.pos)
    {ps : List Sharp.Point} (hp : ∀ p ∈ ps, Sharp.physical L 0 p)
    (p : Sharp.Point) (h : p ∈ Move.act ps u) : Sharp.physical L 0 p := by
  rw [Move.act, Sharp.xorBlock_mem] at h
  rcases h with h | h
  · exact hp p h.1
  · obtain ⟨j, _, rfl⟩ := List.mem_map.mp h.2
    simp only [cell, Move.pos] at hc
    cases j <;> simp [Sharp.atOct, Sharp.physical] <;> omega

theorem fold_valid {L : Nat} {ms : List Move} (legal : Legal L ms)
    {ps : List Sharp.Point} (hn : ps.Nodup) (hp : ∀ p ∈ ps, Sharp.physical L 0 p) :
    (ms.foldl Move.act ps).Nodup ∧
      (∀ p ∈ ms.foldl Move.act ps, Sharp.physical L 0 p) := by
  induction ms generalizing ps with
  | nil => exact ⟨hn, hp⟩
  | cons u us ih =>
    rw [List.foldl_cons]
    have tail : Legal L us := fun v hv => legal v (List.mem_cons_of_mem u hv)
    exact ih tail (nodup_toggle_all _ _ _ ps hn) (physical_act (legal u (by simp)) hp)

private theorem net_plug (ms : List Move) (f : Addr) (j : Sharp.Slot) :
    netBit ms (plug f j) = (atFace ms f).atSlot j := by
  simp only [netBit, plug, twicenorm]

private theorem val_plug (x delta : Grid) (ms : List Move) (f : Addr) (j : Sharp.Slot) :
    val x delta ms (plug f j) =
      let raw := (atFace ms f).atSlot j ^^ x f
      match j with
      | .v0 | .v1 => adjust (delta f) raw
      | .v6 | .v7 => adjust (delta (f.1+1, f.2+1)) raw
      | _ => raw := by
  by_cases h : (f.1 + f.2) % 2 = 0 <;>
    cases j <;> simp [val, plug, normalize, h, Sharp.rho]

private theorem adjust_in : ∀ d xi xo i o : Bool,
    (d ^^ xi ^^ xo ^^ i ^^ o) = true ↔ (o ^^ xo) = adjust d (i ^^ xi) := by decide
private theorem adjust_out : ∀ d xi xo i o : Bool,
    (d ^^ xi ^^ xo ^^ i ^^ o) = true ↔ adjust d (o ^^ xo) = (i ^^ xi) := by decide

private theorem charge_eq (x delta : Grid) (ms : List Move) (p : Sharp.Point) :
    (delta (p.i,p.j) ^^ x (input p).f ^^ x (output p).f ^^
      netBit ms (input p) ^^ netBit ms (output p)) = true ↔
      (charges x delta ms p).1 = (charges x delta ms p).2 := by
  obtain ⟨a,b,k⟩ := p
  cases k <;> simp only [charges, input, output, val_plug, net_plug,
    Int.sub_add_cancel] <;> first | exact adjust_in _ _ _ _ _ | exact adjust_out _ _ _ _ _

theorem move_support {L : Nat} {ys : List Sharp.Point} {x delta : Grid} {ms : List Move}
    (hy : Sharp.logical L 0 ys) (rep : Represents L ys x delta)
    (legal : Legal L ms) (hu : Uniq ms) :
    (ms.foldl Move.act ys).Nodup ∧
    (∀ p ∈ ms.foldl Move.act ys, Sharp.physical L 0 p) ∧
    ∀ p, Sharp.physical L 0 p →
      (p ∈ ms.foldl Move.act ys ↔ (charges x delta ms p).1 = (charges x delta ms p).2) := by
  obtain ⟨hd, hp⟩ := fold_valid legal hy.1 hy.2.1
  refine ⟨hd, hp, ?_⟩
  intro p h
  rw [← decide_eq_true_eq (p := p ∈ ms.foldl Move.act ys), fold_bit hu, rep.2.2 p h]
  exact charge_eq x delta ms p

end TwoFlag.Chain
