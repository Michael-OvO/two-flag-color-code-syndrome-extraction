import Reverse

/-! Restore the convention that the first flag is false after reversal.
    Both nonempty flag windows are preserved, with their data in reverse order. -/
namespace TwoFlag.Chain.Census

private def dataMark : Target → Bool
  | .data _ => true
  | .flag _ => false

private def first (es : List Target) := (es.dropWhile dataMark).head?

private def window (es : List Target) (f : Bool) : Bool :=
  let tail := (es.dropWhile (· != .flag f)).drop 1
  (tail.takeWhile (· != .flag f)).any dataMark

private theorem valid_iff (S : Gadget) :
    Examples.admissible S = true ↔ first S.events = some (.flag false) ∧
      ∀ f, window S.events f = true := by
  change ((first S.events == some (.flag false)) && window S.events false &&
    window S.events true) = true ↔ _
  simp only [Bool.and_eq_true, beq_iff_eq, and_assoc, Bool.forall_bool]

-- Split the list immediately before the first occurrence of the given flag.
private theorem split_first {t : Target} {es : List Target} (h : t ∈ es) :
    ∃ a b, es = a ++ t :: b ∧ t ∉ a := by
  induction es with
  | nil => cases h
  | cons e es ih =>
    by_cases he : t = e
    · subst e
      exact ⟨[], es, rfl, by simp⟩
    obtain ⟨a, b, rfl, hn⟩ := ih ((List.mem_cons.mp h).resolve_left he)
    exact ⟨e :: a, b, rfl, by simp [he, hn]⟩

private theorem window_parts (f : Bool) (a m c : List Target)
    (ha : .flag f ∉ a) (hm : .flag f ∉ m) :
    window (a ++ .flag f :: (m ++ .flag f :: c)) f = m.any dataMark := by
  have away {xs : List Target} (h : .flag f ∉ xs) :
      ∀ t ∈ xs, (t != .flag f) = true := by
    intro t ht
    exact bne_iff_ne.mpr (fun he => h (he ▸ ht))
  simp only [window, List.dropWhile_append_of_pos (away ha), List.dropWhile_cons,
    bne_self_eq_false, Bool.false_eq_true, if_false, List.drop_succ_cons, List.drop_zero,
    List.takeWhile_append_of_pos (away hm), List.takeWhile_cons, List.append_nil]

private theorem window_reverse (S : Gadget) (f : Bool) :
    window S.events.reverse f = window S.events f := by
  have hc := S.flag_count f
  obtain ⟨a, tail, he, ha⟩ := split_first (List.count_pos_iff.mp (show
      0 < S.events.count (.flag f) by omega))
  rw [he, List.count_append, List.count_eq_zero.mpr ha, List.count_cons_self] at hc
  obtain ⟨m, c, ht, hm⟩ := split_first (List.count_pos_iff.mp (show
      0 < tail.count (.flag f) by omega))
  rw [ht, List.count_append, List.count_cons_self] at hc
  have hn : .flag f ∉ c := List.count_eq_zero.mp (by omega)
  rw [he, ht, window_parts f a m c ha hm]
  simp only [List.reverse_append, List.reverse_cons, List.append_assoc,
    List.cons_append, List.nil_append]
  rw [window_parts f c.reverse m.reverse a.reverse (by simpa using hn) (by simpa using hm),
      List.any_reverse]

private theorem data_swap (b : Bool) : dataMark ∘ swapFlag b = dataMark := by
  funext t
  cases t <;> rfl

private theorem window_backward (b : Bool) (S : Gadget) (f : Bool) :
    window (backward b S).events f = window S.events (f ^^ b) := by
  have eq : (fun t => t != Target.flag f) ∘ swapFlag b =
      fun t => t != Target.flag (f ^^ b) := by
    funext t
    cases t with
    | data => rfl
    | flag g => cases f <;> cases b <;> cases g <;> rfl
  rw [← window_reverse S (f ^^ b)]
  simp only [backward, window, List.dropWhile_map, eq, ← List.map_drop,
      List.takeWhile_map, List.any_map, data_swap]

private theorem first_swap (b : Bool) (es : List Target) :
    first (es.map (swapFlag b)) = (first es).map (swapFlag b) := by
  rw [first, List.dropWhile_map, data_swap, List.head?_map, first]

/-- Exchange flag labels precisely when the last flag was true. -/
def swapNeeded (S : Gadget) : Bool := first S.events.reverse == some (.flag true)

def rev (S : Gadget) := backward (swapNeeded S) S

private theorem last_flag (S : Gadget) :
    first S.events.reverse = some (.flag (swapNeeded S)) := by
  have exists_flag (es : List Target) (h : .flag false ∈ es) :
      ∃ f, first es = some (.flag f) := by
    induction es with
    | nil => cases h
    | cons t es ih =>
      cases t with
      | flag b => exact ⟨b, rfl⟩
      | data i => exact ih (by simpa using h)
  have hm : .flag false ∈ S.events.reverse := by
    rw [List.mem_reverse, ← List.count_pos_iff, S.flag_count]
    decide
  obtain ⟨f, hf⟩ := exists_flag _ hm
  rw [swapNeeded, hf]
  cases f <;> rfl

theorem rev_admissible {S : Gadget} (h : Examples.admissible S = true) :
    Examples.admissible (rev S) = true := by
  apply (valid_iff _).mpr
  constructor
  · change first (S.events.reverse.map (swapFlag (swapNeeded S))) = _
    rw [first_swap, last_flag]
    simp [swapFlag]
  · intro f
    rw [rev, window_backward]
    exact ((valid_iff _).mp h).2 _

theorem rev_rev {S : Gadget} (h : Examples.admissible S = true) : rev (rev S) = S := by
  have same : swapNeeded (rev S) = swapNeeded S := by
    change (first (S.events.reverse.map (swapFlag (swapNeeded S))).reverse ==
      some (.flag true)) = _
    rw [List.map_reverse, List.reverse_reverse, first_swap, ((valid_iff _).mp h).1]
    cases swapNeeded S <;> rfl
  rw [rev, same, rev, backward_twice]

end TwoFlag.Chain.Census
