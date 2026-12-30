import WireStep

/-! Private flag outcomes in the complete circuit. Distinct keys suffice even
    when checks overlap on data wires and have different bases. -/
namespace TwoFlag.Chain.Clifford

private theorem different {p : Piece} {ps : List Piece} (hd : distinct (p :: ps)) :
    distinct ps ∧ ∀ u ∈ ps, p.key ≠ u.key := by
  rw [distinct, List.map_cons, List.nodup_cons] at hd
  exact ⟨hd.2, fun u hu he => hd.1 (List.mem_map.mpr ⟨u,hu,he.symm⟩)⟩

private def setPrivate (p : Piece) (s : State) : State :=
  ⟨fun k => if p.key = k then p.run.prep else s.anc k,
   fun w => match w with
   | .flag k f => if p.key = k then p.run.ready f else s.partner w
   | _ => s.partner w⟩

/-- Any two prescribed data supports can be combined with all preparations. -/
theorem prepare (ps : List Piece) (hd : distinct ps) (xs zs : Points) :
    ∃ s : State, ready ps s ∧
      (∀ q, s.partner (.data q) = ⟨decide (q ∈ xs), decide (q ∈ zs)⟩) := by
  induction ps with
  | nil =>
    refine ⟨⟨fun _ => clean, fun w => match w with
      | .data q => ⟨decide (q ∈ xs), decide (q ∈ zs)⟩
      | _ => clean⟩, by simp [ready], fun _ => rfl⟩
  | cons p ps ih =>
    obtain ⟨hd',sep⟩ := different hd
    obtain ⟨s,hs,hq⟩ := ih hd'
    refine ⟨setPrivate p s, ?_, hq⟩
    rw [ready, List.forall_mem_cons]
    refine ⟨by simp [Piece.prepared, setPrivate], ?_⟩
    intro u hu
    simpa only [Piece.prepared, setPrivate, if_neg (sep u hu)] using hs u hu

private theorem append_pulses (p : Piece) (ps : List Piece) (s : State) :
    replay basis s (script (p :: ps)) =
      replay basis (replay basis s p.pulses) (script ps) := by
  simp only [script, List.flatMap_cons, replay, List.foldl_append]

private theorem other_pin (p u : Piece) (h : p.key ≠ u.key) (f : Bool) :
    ∀ e ∈ p.es, p.pin e ≠ .flag u.key f := by
  intro e _
  cases e with
  | flag g => simp [Piece.pin,h]
  | data i => cases he : p.atData i <;> simp [Piece.pin, he]

private theorem own_pin (p : Piece) (f : Bool) :
    ∀ e ∈ p.es, p.pin e = .flag p.key f ↔ e = .flag f := by
  intro e _
  cases e with
  | flag g => simp [Piece.pin]
  | data i => cases he : p.atData i <;> simp [Piece.pin, he]

theorem other_ready (p u : Piece) (s : State) (h : p.key ≠ u.key) (hu : u.prepared s) :
    u.prepared (replay basis s p.pulses) := by
  refine ⟨(anc_miss p s u.key h).trans hu.1, ?_⟩
  intro f
  exact (wire_miss p s _ (other_pin p u h f)).trans (hu.2 f)

/-- The selected flag readout agrees with the local active projection,
    independently of the arriving data frame. -/
private theorem own_dark (p : Piece) (s : State) (hs : p.prepared s) :
    p.dark (replay basis s p.pulses) ↔ p.run.quiet p.key.1 := by
  have h (f : Bool) :
      (((replay basis s p.pulses).partner (.flag p.key f)).get p.key.1 ^^
        p.run.readout f) = (p.run.active p.key.1).output (.flag f) := by
    rw [wire_active p s hs _ _ (own_pin p f), hs.2 f]
    simp only [Active.output, Run.active, Bool.xor_comm, Bool.xor_left_comm]
  rw [quiet_iff]
  simp only [Piece.dark, Active.quiet, h]

private theorem stays_dark (p : Piece) (ps : List Piece) (s : State)
    (sep : ∀ u ∈ ps, p.key ≠ u.key) :
    p.dark (replay basis s (script ps)) ↔ p.dark s := by
  induction ps generalizing s with
  | nil => rfl
  | cons u ps ih =>
    rw [List.forall_mem_cons] at sep
    rw [append_pulses, ih _ sep.2]
    have h (f : Bool) := wire_miss u s _ (other_pin u p sep.1.symm f)
    simp only [Piece.dark, h]

theorem script_dark (ps : List Piece) (s : State) (hd : distinct ps) (hr : ready ps s) :
    silent ps (replay basis s (script ps)) ↔ ∀ p ∈ ps, p.run.quiet p.key.1 := by
  induction ps generalizing s with
  | nil => simp [silent]
  | cons p ps ih =>
    obtain ⟨hd',sep⟩ := different hd
    rw [ready, List.forall_mem_cons] at hr
    have hr' : ready ps (replay basis s p.pulses) :=
      fun u hu => other_ready p u s (sep u hu) (hr.2 u hu)
    rw [append_pulses]
    simp only [silent, List.forall_mem_cons]
    rw [stays_dark p ps _ sep, own_dark p s hr.1]
    exact and_congr_right (fun _ => ih _ hd' hr')

end TwoFlag.Chain.Clifford
