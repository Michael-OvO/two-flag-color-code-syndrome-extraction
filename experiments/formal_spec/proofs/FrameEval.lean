import Spec

/-! Evaluate the frame once per fault history. The list holds only nonidentity
errors. This avoids re-evaluating the functional frame at every backward
branch of a CNOT. The final equality is pointwise on every physical wire. -/
set_option autoImplicit false
namespace Spec

abbrev Errors := List (Wire × Pauli)

def find (l : Errors) (w : Wire) : Pauli :=
  match l with
  | [] => .one
  | (v, p) :: l => if v = w then p else find l w

def put (l : Errors) (w : Wire) (p : Pauli) : Errors :=
  if p = .one then l.filter (·.1 ≠ w) else (w, p) :: l.filter (·.1 ≠ w)

theorem find_filter (l : Errors) (w v : Wire) : find (l.filter (·.1 ≠ w)) v = if v = w then .one else find l v := by
  induction l with
  | nil => simp [find]
  | cons e l ih =>
    obtain ⟨u, p⟩ := e
    by_cases h : u = w
    · rw [List.filter_cons_of_neg (by simpa using h), ih, find, h]
      by_cases h' : v = w
      · rw [if_pos h', if_pos h']
      · rw [if_neg h', if_neg h', if_neg (Ne.symm h')]
    · rw [List.filter_cons_of_pos (by simpa using h), find, find, ih]
      by_cases h' : u = v
      · rw [if_pos h', if_pos h', if_neg (h' ▸ h)]
      · rw [if_neg h', if_neg h']

theorem find_put (l : Errors) (w v : Wire) (p : Pauli) : find (put l w p) v = if v = w then p else find l v := by
  unfold put
  split
  · rename_i h; rw [find_filter, h]
  · rw [find, find_filter]
    by_cases h : v = w
    · simp [h]
    · simp [h, Ne.symm h]

def copyL (control target : Wire) (l : Errors) : Errors :=
  let c := find l control
  let t := find l target
  put (put l target ⟨t.x ^^ c.x, t.z⟩) control ⟨c.x, c.z ^^ t.z⟩

def hitL (v : Wire) (e : Pauli) (l : Errors) : Errors := if e = .one then l else put l v (e.mul (find l v))

def actL (e : Fault) (l : Errors) : Op → Errors
  | .cnot g p => hitL (.ancilla g) e.1 (hitL (p.wire g) e.2
      (if g.isX then copyL (.ancilla g) (p.wire g) l else copyL (p.wire g) (.ancilla g) l))
  | .other w => hitL w e.1 l

def runL : List Op → List Fault → Errors → Errors
  | o :: c, e :: es, l => runL c es (actL e l o)
  | _, _, l => l

theorem copyL_eq (c t : Wire) (l : Errors) : find (copyL c t l) = copy c t (find l) := by
  funext w
  simp only [copyL, find_put, copy]

theorem hitL_eq (v : Wire) (e : Pauli) (l : Errors) : find (hitL v e l) = hit v e (find l) := by
  funext w
  unfold hitL hit
  split
  · rename_i h; subst h
    split
    · simp [Pauli.mul, Pauli.one]
    · rfl
  · rw [find_put]
    split
    · rename_i h; rw [h]
    · rfl

theorem runL_eq (c : List Op) (F : List Fault) (l : Errors) : find (runL c F l) = run c F (find l) := by
  induction c generalizing F l with
  | nil => cases F <;> rfl
  | cons o c ih =>
    cases F with
    | nil => rfl
    | cons e F =>
      rw [runL, ih, run]
      congr 1
      cases o with
      | other w => exact hitL_eq _ _ _
      | cnot g p =>
        simp only [actL, Op.act, hitL_eq]
        congr 2
        split <;> exact copyL_eq _ _ _

theorem final_eq (c : List Op) (F : List Fault) : final c F = find (runL c F []) := (runL_eq c F []).symm

theorem find_mem {l : Errors} {w : Wire} (h : find l w ≠ .one) : (w, find l w) ∈ l := by
  induction l with
  | nil => exact absurd rfl h
  | cons e l ih =>
    obtain ⟨u, p⟩ := e
    unfold find at h ⊢
    split
    · rename_i e; subst e; simp
    · rename_i e
      rw [if_neg e] at h
      exact List.mem_cons_of_mem _ (ih h)

end Spec
