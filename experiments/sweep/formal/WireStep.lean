import Circuit

/-! Projection from a row of physical pulses to the active feed of one
local target. No injectivity outside the row's actual events is needed. -/

namespace TwoFlag.Chain.Clifford

private theorem trace_active (p : Piece) (i : Target) (w : Wire) (es : List Target)
    (gs : List Post) (s : State) (h : ∀ e ∈ es, p.pin e = w ↔ e = i) :
    ((replay basis s (List.zipWith (fun e g => ⟨p.key, p.pin e, g⟩ : Target → Post → Pulse)
      es gs)).partner w).get p.key.1 =
      ((s.partner w).get p.key.1 ^^ gateFeed es (gs.map (fun g => g.project p.key.1))
        ((s.anc p.key).get p.key.1) i) := by
  induction es generalizing gs s with
  | nil => simp [replay, gateFeed]
  | cons e es ih =>
    cases gs with
    | nil => simp [replay, gateFeed]
    | cons g gs =>
      have ht : ∀ f ∈ es, p.pin f = w ↔ f = i :=
        fun f hf => h f (List.mem_cons_of_mem _ hf)
      have he := h e (List.mem_cons_self)
      let u : Pulse := ⟨p.key,p.pin e,g⟩
      have ha := push_anc basis s u p.key
      have hw := push_partner basis s u w p.key.1
      simp only [u, basis, ↓reduceIte] at ha hw
      change ((replay basis (push basis s u) _).partner w).get p.key.1 = _
      rw [ih gs (push basis s u) ht, ha, hw]
      simp only [he]
      by_cases hei : e = i <;> simp [gateFeed, Post.project, hei]

theorem wire_active (p : Piece) (s : State) (hs : p.prepared s) (i : Target) (w : Wire)
    (h : ∀ e ∈ p.es, p.pin e = w ↔ e = i) :
    ((replay basis s p.pulses).partner w).get p.key.1 =
      ((s.partner w).get p.key.1 ^^ gateFeed p.es (p.run.active p.key.1).gates
        (p.run.active p.key.1).prep i) := by
  simpa only [Piece.pulses, Run.active, hs.1] using trace_active p i w p.es p.run.gates s h

private theorem untouched (p : Piece) (es : List Target) (gs : List Post) (s : State) :
    let u := replay basis s (List.zipWith (fun e g => ⟨p.key, p.pin e, g⟩ : Target → Post → Pulse)
      es gs)
    (∀ w, (∀ e ∈ es, p.pin e ≠ w) → u.partner w = s.partner w) ∧
    (∀ a, p.key ≠ a → u.anc a = s.anc a) := by
  induction es generalizing gs s with
  | nil => exact ⟨fun _ _ => rfl,fun _ _ => rfl⟩
  | cons e es ih =>
    cases gs with
    | nil => exact ⟨fun _ _ => rfl,fun _ _ => rfl⟩
    | cons g gs =>
      let u : Pulse := ⟨p.key,p.pin e,g⟩
      have hh := ih gs (push basis s u)
      constructor
      · intro w h
        have ht := hh.1 w (fun f hf => h f (List.mem_cons_of_mem _ hf))
        exact ht.trans (by simp [push,u,h e List.mem_cons_self])
      · intro a h
        exact (hh.2 a h).trans (by simp [push,u,h])

theorem wire_miss (p : Piece) (s : State) (w : Wire) (hm : ∀ e ∈ p.es, p.pin e ≠ w) :
    (replay basis s p.pulses).partner w = s.partner w :=
  (untouched p p.es p.run.gates s).1 w hm

theorem anc_miss (p : Piece) (s : State) (a : Key) (h : p.key ≠ a) :
    (replay basis s p.pulses).anc a = s.anc a :=
  (untouched p p.es p.run.gates s).2 a h

end TwoFlag.Chain.Clifford
