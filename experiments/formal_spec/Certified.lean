import Spec
import Columns
import Decide

namespace Spec

open TwoFlag.Chain (Gadget Points Move Execution Short Four Mask LocalFault Layout bit)
abbrev P := Sharp.Point
abbrev T := TwoFlag.Chain.Target

def slot : Nat → Sharp.Slot
  | 0 => .v0 | 1 => .v1 | 2 => .v2 | 3 => .v3 | 4 => .v4 | 5 => .v5 | 6 => .v6 | _ => .v7

theorem xy_vertex (a b : Int) (k : Nat) : Sharp.xy (Sharp.atOct a b (slot k)) = vertex a b k := by
  rw [Sharp.oct_coordinates]
  rcases k with _|_|_|_|_|_|_|k <;> rfl

theorem slot_onto (i : Sharp.Slot) : ∃ k, slot k = i := by
  cases i
  · exact ⟨0,rfl⟩
  · exact ⟨1,rfl⟩
  · exact ⟨2,rfl⟩
  · exact ⟨3,rfl⟩
  · exact ⟨4,rfl⟩
  · exact ⟨5,rfl⟩
  · exact ⟨6,rfl⟩
  · exact ⟨7,rfl⟩

theorem atOct_inj {a b : Int} {i j : Sharp.Slot} (h : Sharp.atOct a b i = Sharp.atOct a b j) : i = j := by
  cases i <;> cases j <;> simp [Sharp.atOct] at h ⊢ <;> omega

/-- The checks of the specification are the checks of the other files. -/
theorem check_iff {L : Int} (c : List Qubit) :
    Check L c ↔ ∃ F, Sharp.actual L 0 F ∧ c = (Sharp.checkPoints L F).map Sharp.xy := by
  constructor
  · intro h
    cases h with
    | octagon a b ha hb hl =>
      refine ⟨.oct a b, Or.inl ⟨ha, hb, by omega⟩, ?_⟩
      have h1 : b ≠ -1 := by omega
      have h2 : a ≠ -1 := by omega
      simp [Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, hl, ← xy_vertex, slot]
    | square a b ha hb hl =>
      exact ⟨.sq a b, ⟨ha, hb, hl⟩, by simp [Sharp.checkPoints, Sharp.square, Sharp.xy]⟩
    | hypotenuse a b ha hb hl =>
      refine ⟨.oct a b, Or.inl ⟨ha, hb, by omega⟩, ?_⟩
      have h1 : b ≠ -1 := by omega
      have h2 : a ≠ -1 := by omega
      simp [Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, hl, ← xy_vertex, slot]
    | top a ha hl ho =>
      refine ⟨.oct a (-1), Or.inr (Or.inl ⟨rfl, ha, hl, by omega⟩), ?_⟩
      simp [Sharp.checkPoints, Sharp.slots, Sharp.kept, ← xy_vertex, slot]
    | right b hb hl he =>
      refine ⟨.oct (-1) b, Or.inr (Or.inr ⟨rfl, hb, hl, he⟩), ?_⟩
      have h1 : b ≠ -1 := by omega
      simp [Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, ← xy_vertex, slot]
  · rintro ⟨F, hF, rfl⟩
    cases F with
    | sq a b =>
      obtain ⟨ha, hb, hl⟩ := hF
      simpa [Sharp.checkPoints, Sharp.square, Sharp.xy] using Check.square a b ha hb hl
    | oct a b =>
      rcases hF with ⟨ha, hb, hl⟩ | ⟨rfl, ha, hl, ho⟩ | ⟨rfl, hb, hl, he⟩
      · have h1 : b ≠ -1 := by omega
        have h2 : a ≠ -1 := by omega
        by_cases h : a + b < L
        · simpa [Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, h, ← xy_vertex, slot]
            using Check.octagon a b ha hb h
        · simpa [Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, h2, h, ← xy_vertex, slot]
            using Check.hypotenuse a b ha hb (by omega)
      · simpa [Sharp.checkPoints, Sharp.slots, Sharp.kept, ← xy_vertex, slot]
          using Check.top a ha hl (by omega)
      · have h1 : b ≠ -1 := by omega
        simpa [Sharp.checkPoints, Sharp.slots, Sharp.kept, h1, ← xy_vertex, slot]
          using Check.right b hb hl he

theorem on_check {L : Nat} {q : Qubit} :
    (∃ c, Check L c ∧ q ∈ c) ↔ ∃ p, Sharp.physical L 0 p ∧ Sharp.xy p = q := by
  constructor
  · rintro ⟨c, hc, hq⟩
    obtain ⟨F, hF, rfl⟩ := (check_iff c).mp hc
    obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hq
    exact ⟨p, (Sharp.physical_iff L 0 p (by omega)).mpr ⟨F, hF, hp⟩, rfl⟩
  · rintro ⟨p, hp, rfl⟩
    obtain ⟨F, hF, h⟩ := (Sharp.physical_iff L 0 p (by omega)).mp hp
    exact ⟨_, (check_iff _).mpr ⟨F, hF, rfl⟩, List.mem_map.mpr ⟨p, h, rfl⟩⟩


/-! ### A run of a gadget as ancilla flips before CNOTs, data flips and flag flips -/

theorem odd_succ (n : Nat) : odd (n+1) = !odd n := by
  unfold odd
  rcases Nat.mod_two_eq_zero_or_one n with h | h
  · have : (n+1) % 2 = 1 := by omega
    simp [h, this]
  · have : (n+1) % 2 = 0 := by omega
    simp [h, this]

theorem odd_add (m n : Nat) : odd (m+n) = (odd m ^^ odd n) := by
  induction m with
  | zero => simp [odd]
  | succ m ih => rw [Nat.succ_add, odd_succ, odd_succ, ih]; cases odd m <;> cases odd n <;> rfl

theorem odd_le (n : Nat) : (odd n).toNat ≤ n := by
  cases n with
  | zero => decide
  | succ n => cases odd (n+1) <;> simp

theorem odd_cons (c t : Target) (D : List Target) :
    odd ((c :: D).count t) = (decide (c = t) ^^ odd (D.count t)) := by
  by_cases h : c = t
  · subst h; rw [List.count_cons_self, odd_succ]; simp
  · rw [List.count_cons_of_ne h]; simp [h]

/-- Ancilla flips before the CNOTs, only. -/
def pre : List Target → List Bool → Bool → Target → Bool
  | c :: cs, b :: bs, a, t => (decide (c = t) && (a ^^ b)) ^^ pre cs bs (a ^^ b) t
  | _, _, _, _ => false

theorem reduce (cs : List Target) (gs : List (Bool × Bool)) (len : gs.length = cs.length) (a p : Bool) :
    ∃ (bs : List Bool) (D : List Target), bs.length = cs.length ∧
      (∀ t, spread cs gs (a ^^ p) t = (pre cs bs a t ^^ odd (D.count t))) ∧ (∀ t ∈ D, t ∈ cs) ∧
      bs.count true + D.length ≤ p.toNat + gs.countP (fun g => g.1 || g.2) := by
  induction cs generalizing gs a p with
  | nil =>
    refine ⟨[], [], rfl, fun t => ?_, by simp, by simp⟩
    cases gs <;> simp [spread, pre, odd]
  | cons c cs ih =>
    cases gs with
    | nil => simp at len
    | cons g gs =>
      have len' : gs.length = cs.length := by simpa using len
      obtain ⟨x, y⟩ := g
      cases y with
      | false =>
        obtain ⟨bs, D, h1, h2, h3, h4⟩ := ih gs len' (a ^^ p) x
        refine ⟨p :: bs, D, by simp [h1], fun t => ?_, fun t ht => List.mem_cons_of_mem _ (h3 t ht), ?_⟩
        · rw [spread, pre, h2, Bool.xor_false, Bool.xor_assoc]
        · cases p <;> cases x <;> simp at h4 ⊢ <;> omega
      | true =>
        cases x with
        | false =>
          obtain ⟨bs, D, h1, h2, h3, h4⟩ := ih gs len' (a ^^ p) false
          refine ⟨p :: bs, c :: D, by simp [h1], fun t => ?_, ?_, ?_⟩
          · rw [spread, pre, h2, odd_cons]
            cases decide (c = t) <;> cases a <;> cases p <;> cases pre cs bs _ t <;> cases odd (D.count t) <;> rfl
          · intro t ht
            rcases List.mem_cons.mp ht with rfl | ht
            · simp
            · exact List.mem_cons_of_mem _ (h3 t ht)
          · cases p <;> simp at h4 ⊢ <;> omega
        | true =>
          obtain ⟨bs, D, h1, h2, h3, h4⟩ := ih gs len' (a ^^ !p) false
          simp only [Bool.xor_false] at h2
          refine ⟨(!p) :: bs, D, by simp [h1], fun t => ?_, fun t ht => List.mem_cons_of_mem _ (h3 t ht), ?_⟩
          · have e : (a ^^ p ^^ true) = (a ^^ !p) := by cases a <;> cases p <;> rfl
            rw [spread, pre, e, h2, Bool.xor_assoc]
          · cases p <;> simp at h4 ⊢ <;> omega

theorem embed (cs : List Target) (bs : List Bool) (len : bs.length = cs.length) (a : Bool) :
    ∃ (p : Bool) (gs : List (Bool × Bool)), gs.length = cs.length ∧
      (∀ t, spread cs gs (a ^^ p) t = pre cs bs a t) ∧
      p.toNat + gs.countP (fun g => g.1 || g.2) = bs.count true := by
  induction cs generalizing bs a with
  | nil => cases bs with
    | nil => exact ⟨false, [], rfl, fun _ => rfl, rfl⟩
    | cons => simp at len
  | cons c cs ih =>
    cases bs with
    | nil => simp at len
    | cons b bs =>
      obtain ⟨p, gs, h1, h2, h3⟩ := ih bs (by simpa using len) (a ^^ b)
      refine ⟨b, (p, false) :: gs, by simp [h1], fun t => ?_, ?_⟩
      · rw [spread, pre, h2, Bool.xor_false]
      · cases b <;> cases p <;> simp at h3 ⊢ <;> omega

theorem pre_absent {cs : List Target} {bs : List Bool} {a : Bool} {t : Target} (h : t ∉ cs) :
    pre cs bs a t = false := by
  induction cs generalizing bs a with
  | nil => cases bs <;> rfl
  | cons c cs ih =>
    cases bs with
    | nil => rfl
    | cons b bs =>
      have h' : c ≠ t := fun e => h (by simp [e])
      rw [pre, ih (fun h' => h (List.mem_cons_of_mem _ h'))]
      simp [h']

theorem spread_absent {cs : List Target} {gs : List (Bool × Bool)} {a : Bool} {t : Target} (h : t ∉ cs) :
    spread cs gs a t = false := by
  induction cs generalizing gs a with
  | nil => cases gs <;> rfl
  | cons c cs ih =>
    cases gs with
    | nil => rfl
    | cons b bs =>
      have h' : c ≠ t := fun e => h (by simp [e])
      rw [spread, ih (fun h' => h (List.mem_cons_of_mem _ h'))]
      simp [h']

theorem pre_map {φ : T → Target} (es : List T) (bs : List Bool) (a : Bool) (t : T)
    (inj : ∀ s ∈ es, φ s = φ t → s = t) : pre (es.map φ) bs a (φ t) = Gadget.scan es bs a t := by
  induction es generalizing bs a with
  | nil => cases bs <;> rfl
  | cons e es ih =>
    cases bs with
    | nil => rfl
    | cons b bs =>
      have e1 : decide (φ e = φ t) = decide (e = t) := by
        by_cases h : e = t
        · simp [h]
        · have : φ e ≠ φ t := fun h' => h (inj e (by simp) h')
          simp [h, this]
      rw [List.map_cons, pre, Gadget.scan, e1, ih _ _ (fun s hs => inj s (List.mem_cons_of_mem _ hs)), Bool.and_comm]

/-- The data part of a list of targets. -/
def dataOf : List Target → List Qubit
  | [] => []
  | .data q :: D => q :: dataOf D
  | .flag _ :: D => dataOf D

theorem dataOf_count (D : List Target) (q : Qubit) : (dataOf D).count q = D.count (.data q) := by
  induction D with
  | nil => rfl
  | cons t D ih =>
    cases t with
    | data r =>
      by_cases h : r = q
      · subst h; rw [dataOf, List.count_cons_self, List.count_cons_self, ih]
      · rw [dataOf, List.count_cons_of_ne h, List.count_cons_of_ne (by simpa using h), ih]
    | flag f => rw [dataOf, List.count_cons_of_ne (by simp), ih]

theorem dataOf_length (D : List Target) :
    (dataOf D).length + D.count (.flag false) + D.count (.flag true) = D.length := by
  induction D with
  | nil => rfl
  | cons t D ih =>
    rcases t with r | (_ | _) <;> simp [dataOf] <;> omega

theorem dataOf_mem {D : List Target} {q : Qubit} (h : q ∈ dataOf D) : .data q ∈ D := by
  have := List.count_pos_iff.mpr h
  rw [dataOf_count] at this
  exact List.count_pos_iff.mp this

/-- Normal form of one silent run. -/
theorem reduce_run (r : Run) (h : r.silent) :
    ∃ (bs : List Bool) (D : List Qubit) (corr : Bool → Bool), bs.length = r.cnots.length ∧
      (∀ q, r.flipped (.data q) = (pre r.cnots bs false (.data q) ^^ odd (D.count q))) ∧
      (∀ f, (pre r.cnots bs false (.flag f) ^^ corr f) = false) ∧ (∀ q ∈ D, .data q ∈ r.cnots) ∧
      bs.count true + (corr false).toNat + (corr true).toNat + D.length ≤ r.cost := by
  obtain ⟨len, quiet⟩ := h
  obtain ⟨bs, D, h1, h2, h3, h4⟩ := reduce r.cnots r.gates len false r.prep
  simp only [Bool.false_xor] at h2
  refine ⟨bs, dataOf D, fun f => odd (D.count (.flag f)) ^^ r.flagPrep f ^^ r.flagRead f, h1, ?_, ?_, ?_, ?_⟩
  · intro q; rw [Run.flipped, h2, dataOf_count]
  · intro f
    have := quiet f
    rw [Run.flipped, h2] at this
    simpa only [Bool.xor_assoc] using this
  · exact fun q hq => h3 _ (dataOf_mem hq)
  · have a := dataOf_length D
    have b := odd_le (D.count (.flag false))
    have c := odd_le (D.count (.flag true))
    have x3 (x y z : Bool) : (x ^^ y ^^ z).toNat ≤ x.toNat + y.toNat + z.toNat := by
      cases x <;> cases y <;> cases z <;> decide
    have d := x3 (odd (D.count (.flag false))) (r.flagPrep false) (r.flagRead false)
    have e := x3 (odd (D.count (.flag true))) (r.flagPrep true) (r.flagRead true)
    unfold Run.cost
    dsimp only
    omega

/-! ### Octagons -/

def Step.conv : Step → T
  | .d k => .data (slot k)
  | .f x => .flag x

def Schedule.gadget (S : Schedule) : Gadget :=
  ⟨S.steps.map Step.conv, (S.complete.map Step.conv).trans (by decide)⟩

def φ (a b : Int) : T → Target
  | .data i => .data (Sharp.xy (Sharp.atOct a b i))
  | .flag f => .flag f

theorem φ_inj (a b : Int) : ∀ s t, φ a b s = φ a b t → s = t := by
  intro s t h
  cases s <;> cases t <;> simp only [φ, Target.data.injEq, Target.flag.injEq, reduceCtorEq] at h
  · rw [atOct_inj (Sharp.xy_injective _ _ h)]
  · rw [h]

theorem gadget_target (S : Schedule) (a b : Int) :
    S.steps.map (Step.target a b) = S.gadget.events.map (φ a b) := by
  simp only [Schedule.gadget, List.map_map]
  apply List.map_congr_left
  intro s _
  cases s with
  | d k => simp [Step.target, Step.conv, φ, xy_vertex]
  | f x => rfl

def hits (E : Mask) (a b : Int) (p : P) : Bool :=
  decide (p ∈ (Sharp.slots.filter E.atSlot).map (Sharp.atOct a b))

theorem oct_data (g : Gadget) (a b : Int) (bs : List Bool) (p : P) :
    pre (g.events.map (φ a b)) bs false (.data (Sharp.xy p)) = hits (g.mask bs) a b p := by
  by_cases h : ∃ i, Sharp.atOct a b i = p
  · obtain ⟨i, rfl⟩ := h
    have := pre_map (φ := φ a b) g.events bs false (.data i) (fun s _ => φ_inj a b s _)
    rw [φ] at this
    rw [this, ← g.mask_slot]
    unfold hits
    rw [Bool.eq_iff_iff, decide_eq_true_eq, List.mem_map]
    constructor
    · intro h
      exact ⟨i, List.mem_filter.mpr ⟨by cases i <;> decide, h⟩, rfl⟩
    · rintro ⟨j, hj, e⟩
      rw [← atOct_inj e]
      exact (List.mem_filter.mp hj).2
  · rw [pre_absent]
    · symm
      unfold hits
      rw [decide_eq_false_iff_not, List.mem_map]
      rintro ⟨j, _, e⟩
      exact h ⟨j, e⟩
    · intro hm
      obtain ⟨t, _, ht⟩ := List.mem_map.mp hm
      cases t with
      | data i => exact h ⟨i, Sharp.xy_injective _ _ (Target.data.inj ht)⟩
      | flag f => simp [φ] at ht

theorem oct_flag (g : Gadget) (a b : Int) (bs : List Bool) (f : Bool) :
    pre (g.events.map (φ a b)) bs false (.flag f) = g.residual bs f :=
  pre_map (φ := φ a b) g.events bs false (.flag f) (fun s _ => φ_inj a b s _)

theorem flips_count (bs : List Bool) : Gadget.flips bs = (bs.count true : Int) := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    unfold Gadget.flips at ih ⊢
    rw [List.map_cons, List.sum_cons, ih]
    cases b <;> simp [bit] <;> omega

theorem bit_toNat (b : Bool) : bit b = (b.toNat : Int) := by cases b <;> rfl

def OnCode (L : Nat) (q : Qubit) : Prop := ∃ p, Sharp.physical L 0 p ∧ Sharp.xy p = q

theorem oct_on {L : Nat} {a b : Nat} (h : a + b < L) (i : Sharp.Slot) :
    Sharp.physical L 0 (Sharp.atOct a b i) := by
  cases i <;> simp [Sharp.atOct, Sharp.physical] <;> omega

theorem octagons {S : Schedule} {L : Nat} (os : List ((Nat × Nat) × Run))
    (on : ∀ r ∈ os, r.1.1 + r.1.2 < L ∧ r.2.cnots = S.steps.map (Step.target r.1.1 r.1.2))
    (quiet : ∀ r ∈ os, r.2.silent) :
    ∃ (es : List (Execution S.gadget)) (D : List Qubit),
      (es.map fun e => (e.a, e.b)) = os.map (fun r => r.1) ∧
      (∀ p, parity (os.map fun r => r.2.flipped (.data (Sharp.xy p))) =
        (parity (es.map fun e => hits e.fault.error e.a e.b p) ^^ odd (D.count (Sharp.xy p)))) ∧
      (∀ q ∈ D, OnCode L q) ∧
      (es.map fun e => e.fault.price).sum + (D.length : Int) ≤ ((os.map fun r => r.2.cost).sum : Nat) := by
  induction os with
  | nil => exact ⟨[], [], rfl, by simp [parity, odd], by simp, by simp⟩
  | cons r os ih =>
    obtain ⟨es, D, h1, h2, h3, h4⟩ := ih (fun x hx => on x (List.mem_cons_of_mem _ hx))
      (fun x hx => quiet x (List.mem_cons_of_mem _ hx))
    obtain ⟨hl, hc⟩ := on r (by simp)
    obtain ⟨bs, D', corr, g1, g2, g3, g4, g5⟩ := reduce_run r.2 (quiet r (by simp))
    rw [hc, gadget_target] at g1 g3 g4
    simp only [hc, gadget_target] at g2
    let F : LocalFault S.gadget := ⟨bs, by simpa using g1, corr, fun f => by
      have := g3 f
      rwa [oct_flag] at this⟩
    refine ⟨⟨r.1.1, r.1.2, F⟩ :: es, D' ++ D, by simp [h1], fun p => ?_, ?_, ?_⟩
    · have a := g2 (Sharp.xy p)
      rw [oct_data] at a
      have b := h2 p
      simp only [List.map_cons, parity, List.foldr_cons, List.count_append, odd_add] at b ⊢
      rw [a, b]
      change ((hits (S.gadget.mask bs) r.1.1 r.1.2 p ^^ _) ^^ _) = ((hits (S.gadget.mask bs) r.1.1 r.1.2 p ^^ _) ^^ _)
      generalize hits (S.gadget.mask bs) r.1.1 r.1.2 p = u
      generalize odd (D'.count (Sharp.xy p)) = v
      generalize odd (D.count (Sharp.xy p)) = w
      generalize List.foldr xor false _ = z
      cases u <;> cases v <;> cases w <;> cases z <;> rfl
    · intro q hq
      rcases List.mem_append.mp hq with hq | hq
      · obtain ⟨t, _, ht⟩ := List.mem_map.mp (g4 q hq)
        cases t with
        | data i => exact ⟨_, oct_on hl i, Target.data.inj ht⟩
        | flag f => simp [φ] at ht
      · exact h3 q hq
    · have e : F.price = (bs.count true : Int) + (corr false).toNat + (corr true).toNat := by
        change Gadget.flips bs + bit (corr false) + bit (corr true) = _
        rw [flips_count, bit_toNat, bit_toNat]
      simp only [List.map_cons, List.sum_cons, List.length_append]
      change F.price + _ + _ ≤ _
      omega

/-! ### Weight-4 checks -/

theorem four_data (s : Four) (w x y z : P) : s.data [w,x,y,z] =
    (if s.d0 then [w] else []) ++ (if s.d0 ^^ s.f0 ^^ s.d1 then [x] else []) ++
    (if s.d0 ^^ s.f0 ^^ s.d1 ^^ s.d2 then [y] else []) ++
    (if s.d0 ^^ s.f0 ^^ s.d1 ^^ s.d2 ^^ s.f1 ^^ s.d3 then [z] else []) := by
  rcases s with ⟨a,b,c,d,e,f⟩
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> rfl

theorem four_price (s : Four) :
    s.price = [s.d0,s.f0,s.d1,s.d2,s.f1,s.d3].count true + (s.d1 ^^ s.d2 ^^ s.f1).toNat := by
  rcases s with ⟨a,b,c,d,e,f⟩
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> decide

theorem xy_dec (p q : P) : decide (Target.data (Sharp.xy p) = Target.data (Sharp.xy q)) = decide (p = q) := by
  by_cases h : p = q
  · simp [h]
  · have : Sharp.xy p ≠ Sharp.xy q := fun e => h (Sharp.xy_injective _ _ e)
    simp [h, this]

theorem four_bit (s : Four) (w x y z p : P) (nd : [w,x,y,z].Nodup) :
    pre (four ([w,x,y,z].map Sharp.xy)) [s.d0,s.f0,s.d1,s.d2,s.f1,s.d3] false (.data (Sharp.xy p)) =
      decide (p ∈ s.data [w,x,y,z]) := by
  simp only [List.map_cons, List.map_nil, four, pre, xy_dec, four_data]
  simp only [List.nodup_cons, List.mem_cons, List.not_mem_nil, or_false, not_or] at nd
  obtain ⟨⟨h1, h2, h3⟩, ⟨h4, h5⟩, h6, _⟩ := nd
  rcases s with ⟨a,b,c,d,e,f⟩
  by_cases e1 : w = p
  · subst e1
    simp only [h1, h2, h3, Ne.symm h1, Ne.symm h2, Ne.symm h3, reduceCtorEq, decide_true, decide_false]
    cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> simp [h1, h2, h3]
  · by_cases e2 : x = p
    · subst e2
      simp only [h1, h4, h5, Ne.symm h4, Ne.symm h5, reduceCtorEq, decide_true, decide_false]
      cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> simp [h4, h5, Ne.symm h1]
    · by_cases e3 : y = p
      · subst e3
        simp only [h2, h4, h6, Ne.symm h6, reduceCtorEq, decide_true, decide_false]
        cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> simp [h6, Ne.symm h2, Ne.symm h4]
      · by_cases e4 : z = p
        · subst e4
          simp only [h3, h5, h6, reduceCtorEq, decide_true, decide_false]
          cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;>
            simp [Ne.symm h3, Ne.symm h5, Ne.symm h6]
        · simp only [e1, e2, e3, e4, reduceCtorEq, decide_false]
          cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;>
            simp [Ne.symm e1, Ne.symm e2, Ne.symm e3, Ne.symm e4]

noncomputable def pt (q : Qubit) : P :=
  open Classical in if h : ∃ p, Sharp.xy p = q then h.choose else ⟨0,0,.s0⟩

theorem pt_xy (p : P) : pt (Sharp.xy p) = p := by
  have h : ∃ q, Sharp.xy q = Sharp.xy p := ⟨p, rfl⟩
  unfold pt
  rw [dif_pos h]
  exact Sharp.xy_injective _ _ h.choose_spec

theorem map_pt (l : List P) : (l.map Sharp.xy).map pt = l := by
  rw [List.map_map]
  have : (pt ∘ Sharp.xy) = id := funext pt_xy
  rw [this, List.map_id]

theorem map_xy_pt {l : List Qubit} (h : ∀ q ∈ l, ∃ p, Sharp.xy p = q) : (l.map pt).map Sharp.xy = l := by
  induction l with
  | nil => rfl
  | cons q l ih =>
    obtain ⟨p, rfl⟩ := h q (by simp)
    rw [List.map_cons, List.map_cons, pt_xy, ih (fun x hx => h x (List.mem_cons_of_mem _ hx))]

/-- The order of a weight-4 check, on the points of the other files. -/
noncomputable def layout (order : List Qubit → List Qubit) (L : Nat) : Layout :=
  fun F => (order ((Sharp.checkPoints L F).map Sharp.xy)).map pt

theorem layout_perm {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) (L : Nat) (F : Sharp.Face) :
    (layout order L F).Perm (Sharp.checkPoints L F) := by
  have := (ho ((Sharp.checkPoints L F).map Sharp.xy)).map pt
  rwa [map_pt] at this

theorem layout_xy {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) (L : Nat) (F : Sharp.Face) :
    (layout order L F).map Sharp.xy = order ((Sharp.checkPoints L F).map Sharp.xy) := by
  apply map_xy_pt
  intro q hq
  obtain ⟨p, _, e⟩ := List.mem_map.mp ((ho _).mem_iff.mp hq)
  exact ⟨p, e⟩

theorem fours {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) {L : Nat}
    (os : List (List Qubit × Run))
    (on : ∀ r ∈ os, Check L r.1 ∧ r.1.length = 4 ∧ r.2.cnots = four (order r.1))
    (quiet : ∀ r ∈ os, r.2.silent) :
    ∃ (rs : List Short) (D : List Qubit),
      (rs.map fun u => (Sharp.checkPoints L u.face).map Sharp.xy) = os.map (fun r => r.1) ∧
      (∀ u ∈ rs, Short.valid L (layout order L) u) ∧
      (∀ p, parity (os.map fun r => r.2.flipped (.data (Sharp.xy p))) =
        (parity (rs.map fun u => decide (p ∈ Short.data (layout order L) u)) ^^ odd (D.count (Sharp.xy p)))) ∧
      (∀ q ∈ D, OnCode L q) ∧
      (rs.map fun u => u.fault.price).sum + D.length ≤ (os.map fun r => r.2.cost).sum := by
  induction os with
  | nil => exact ⟨[], [], rfl, by simp, by simp [parity, odd], by simp, by simp⟩
  | cons r os ih =>
    obtain ⟨rs, D, h1, h0, h2, h3, h4⟩ := ih (fun x hx => on x (List.mem_cons_of_mem _ hx))
      (fun x hx => quiet x (List.mem_cons_of_mem _ hx))
    obtain ⟨hl, h4', hc⟩ := on r (by simp)
    obtain ⟨F, hF, e⟩ := (check_iff r.1).mp hl
    obtain ⟨bs, D', corr, g1, g2, g3, g4, g5⟩ := reduce_run r.2 (quiet r (by simp))
    have perm := layout_perm ho L F
    have xy := layout_xy ho L F
    have four' : (layout order L F).length = 4 := by
      rw [perm.length_eq, ← List.length_map (f := Sharp.xy), ← e, h4']
    have nd : (layout order L F).Nodup := perm.nodup_iff.mpr (TwoFlag.Chain.check_closed hF).1
    rw [hc, e, ← xy] at g1 g3 g4
    simp only [hc, e, ← xy] at g2
    match hw : layout order L F, four' with
    | [w,x,y,z], _ =>
    rw [hw] at g1 g3 g4 nd xy
    simp only [hw] at g2
    match bs, (by simpa [four] using g1 : bs.length = 6) with
    | [d0,f0,d1,d2,f1,d3], _ =>
    let s : Four := ⟨d0,f0,d1,d2,f1,d3⟩
    have sd : Short.data (layout order L) ⟨F, s⟩ = s.data [w,x,y,z] := by simp [Short.data, hw]
    refine ⟨⟨F, s⟩ :: rs, D' ++ D, by simp [h1, e], ?_, fun p => ?_, ?_, ?_⟩
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | hu
      · exact ⟨hF, perm, by simp [hw]⟩
      · exact h0 u hu
    · have a := g2 (Sharp.xy p)
      rw [show [d0,f0,d1,d2,f1,d3] = [s.d0,s.f0,s.d1,s.d2,s.f1,s.d3] from rfl, four_bit s w x y z p nd] at a
      have b := h2 p
      simp only [List.map_cons, parity, List.foldr_cons, List.count_append, odd_add, sd] at b ⊢
      rw [a, b]
      generalize decide (p ∈ s.data [w,x,y,z]) = u
      generalize odd (D'.count (Sharp.xy p)) = v
      generalize odd (D.count (Sharp.xy p)) = w
      generalize List.foldr xor false _ = z
      cases u <;> cases v <;> cases w <;> cases z <;> rfl
    · intro q hq
      rcases List.mem_append.mp hq with hq | hq
      · have := g4 q hq
        simp [four] at this
        have hp : ∃ p ∈ [w,x,y,z], Sharp.xy p = q := by
          rcases this with h | h | h | h
          · exact ⟨w, by simp, h.symm⟩
          · exact ⟨x, by simp, h.symm⟩
          · exact ⟨y, by simp, h.symm⟩
          · exact ⟨z, by simp, h.symm⟩
        obtain ⟨p, hp, rfl⟩ := hp
        rw [← hw] at hp
        exact ⟨p, (TwoFlag.Chain.check_closed hF).2.1 p (perm.mem_iff.mp hp), rfl⟩
      · exact h3 q hq
    · have q := g3 false
      have pr := four_price s
      have : (s.d1 ^^ s.d2 ^^ s.f1).toNat = (corr false).toNat := by
        congr 1
        revert q
        simp only [List.map_cons, List.map_nil, four, pre, reduceCtorEq, decide_true, decide_false, s]
        cases d0 <;> cases f0 <;> cases d1 <;> cases d2 <;> cases f1 <;> cases d3 <;> cases corr false <;> decide
      rw [this] at pr
      change s.price = [d0,f0,d1,d2,f1,d3].count true + _ at pr
      simp only [List.map_cons, List.sum_cons, List.length_append]
      omega

/-! ### Assembly -/

theorem parity_or {l : List Bool} (h : ∀ b ∈ l, b = false) : parity l = false := by
  induction l with
  | nil => rfl
  | cons b l ih =>
    rw [parity, List.foldr_cons, h b (by simp)]
    simpa [parity] using ih (fun x hx => h x (List.mem_cons_of_mem _ hx))

/-- Only qubits of the code can be flipped. -/
theorem error_on {S : Schedule} {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) {L : Nat}
    {F : Faults} (hF : F.Legal S order L) {q : Qubit} (h : F.error q = true) : ∃ p, Sharp.xy p = q := by
  refine Classical.byContradiction fun no => ?_
  have a : F.data.count q = 0 := List.count_eq_zero.mpr fun hq => by
    obtain ⟨p, _, e⟩ := on_check.mp (hF.data_on q hq)
    exact no ⟨p, e⟩
  have b : parity (F.octagons.map fun r => r.2.flipped (.data q)) = false := by
    apply parity_or
    intro x hx
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hx
    apply spread_absent
    rw [(hF.octagon_on r hr).2, gadget_target]
    intro hm
    obtain ⟨t, _, ht⟩ := List.mem_map.mp hm
    cases t with
    | data i => exact no ⟨_, Target.data.inj ht⟩
    | flag f => simp [φ] at ht
  have c : parity (F.fours.map fun r => r.2.flipped (.data q)) = false := by
    apply parity_or
    intro x hx
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hx
    apply spread_absent
    obtain ⟨h1, _, h3⟩ := hF.four_on r hr
    rw [h3]
    intro hm
    have : q ∈ order r.1 := by
      unfold four at hm
      split at hm
      · rename_i heq
        rw [heq]
        simpa using hm
      · simp at hm
    obtain ⟨p, _, e⟩ := on_check.mp ⟨_, h1, (ho _).mem_iff.mp this⟩
    exact no ⟨p, e⟩
  rw [Faults.error, a, b, c] at h
  exact absurd h (by decide)

theorem move_bits (ms : List Move) (xs : Points) (p : P) :
    decide (p ∈ ms.foldl Move.act xs) = (decide (p ∈ xs) ^^ parity (ms.map fun u => hits u.error u.a u.b p)) := by
  induction ms generalizing xs with
  | nil => simp [parity]
  | cons u ms ih =>
    have h : decide (p ∈ Move.act xs u) = (decide (p ∈ xs) ^^ hits u.error u.a u.b p) := by
      unfold hits
      rw [Bool.eq_iff_iff, decide_eq_true_eq, Move.act, Sharp.xorBlock_mem]
      by_cases h1 : p ∈ xs <;>
        by_cases h2 : p ∈ (Sharp.slots.filter u.error.atSlot).map (Sharp.atOct u.a u.b) <;>
        simp only [h1, h2, decide_true, decide_false, not_true, not_false_eq_true] <;> decide
    rw [List.foldl_cons, ih, h, List.map_cons]
    simp only [parity, List.foldr_cons, Bool.xor_assoc]

theorem flip_bits (qs : List Points) (hn : ∀ q ∈ qs, q.Nodup) (xs : Points) (p : P) :
    decide (p ∈ qs.foldl TwoFlag.Chain.flip xs) = (decide (p ∈ xs) ^^ parity (qs.map fun q => decide (p ∈ q))) := by
  induction qs generalizing xs with
  | nil => simp [parity]
  | cons q qs ih =>
    rw [List.foldl_cons, ih (fun x hx => hn x (List.mem_cons_of_mem _ hx)),
      TwoFlag.Chain.flip_bit _ (hn q (by simp)), List.map_cons]
    simp only [parity, List.foldr_cons, Bool.xor_assoc]

/-- Data flips that hit a qubit twice cancel. -/
theorem normal {L : Nat} (l : List Qubit) (h : ∀ q ∈ l, OnCode L q) :
    ∃ xs : Points, xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
      (∀ p, decide (p ∈ xs) = odd (l.count (Sharp.xy p))) ∧ xs.length ≤ l.length := by
  induction l with
  | nil => exact ⟨[], by simp, by simp, by simp [odd], by simp⟩
  | cons q l ih =>
    obtain ⟨xs, h1, h2, h3, h4⟩ := ih (fun x hx => h x (List.mem_cons_of_mem _ hx))
    obtain ⟨r, hr, rfl⟩ := h q (by simp)
    refine ⟨TwoFlag.Chain.flip xs [r], TwoFlag.Chain.flip_nodup h1 _,
      TwoFlag.Chain.flip_phys h2 (by simpa using hr), fun p => ?_, ?_⟩
    · rw [TwoFlag.Chain.flip_bit _ (by simp), h3]
      by_cases e : r = p
      · subst e; rw [List.count_cons_self, odd_succ]; simp
      · have : Sharp.xy r ≠ Sharp.xy p := fun e' => e (Sharp.xy_injective _ _ e')
        rw [List.count_cons_of_ne this]; simp [Ne.symm e]
    · have := TwoFlag.Chain.flip_length xs [r]
      simp only [List.length_cons, List.length_nil] at this ⊢
      omega

theorem sub_length {α} [DecidableEq α] {ps qs : List α} (hn : ps.Nodup) (hs : ∀ p ∈ ps, p ∈ qs) :
    ps.length ≤ qs.length := by
  induction ps generalizing qs with
  | nil => simp
  | cons p ps ih =>
    obtain ⟨fresh, hn⟩ := List.nodup_cons.mp hn
    have mem : p ∈ qs := hs p (by simp)
    have pos := List.length_pos_of_mem mem
    have h := ih hn (qs := qs.erase p) (fun q hq =>
      (List.mem_erase_of_ne (fun (he : q = p) => fresh (he ▸ hq))).mpr (hs q (List.mem_cons_of_mem _ hq)))
    rw [List.length_erase_of_mem mem] at h
    rw [List.length_cons]
    omega

theorem same_length {α} [DecidableEq α] {ps qs : List α} (hp : ps.Nodup) (hq : qs.Nodup)
    (h : ∀ p, p ∈ ps ↔ p ∈ qs) : ps.length = qs.length :=
  Nat.le_antisymm (sub_length hp fun p => (h p).mp) (sub_length hq fun p => (h p).mpr)

theorem xy_nodup {ys : Points} (h : ys.Nodup) : (ys.map Sharp.xy).Nodup :=
  h.map _ fun _ _ hne e => hne (Sharp.xy_injective _ _ e)

/-- The two descriptions of an undetected logical error agree. -/
theorem logical_iff {L : Nat} {ys : Points} (nd : ys.Nodup) (ph : ∀ p ∈ ys, Sharp.physical L 0 p)
    {e : List Qubit} (he : e.Nodup) (mem : ∀ q, q ∈ e ↔ q ∈ ys.map Sharp.xy) :
    Sharp.logical L 0 ys ↔
      (e.length % 2 = 1 ∧ ∀ c, Check L c → (e.filter fun q => decide (q ∈ c)).length % 2 = 0) := by
  have len : e.length = ys.length := by rw [same_length he (xy_nodup nd) mem, List.length_map]
  have cut (F : Sharp.Face) : (e.filter fun q => decide (q ∈ (Sharp.checkPoints L F).map Sharp.xy)).length =
      (Sharp.intersection L F ys).length := by
    have : (Sharp.intersection L F ys).length = ((Sharp.intersection L F ys).map Sharp.xy).length := by simp
    rw [this]
    apply same_length (he.filter _) (xy_nodup (nd.filter _))
    intro q
    simp only [List.mem_filter, decide_eq_true_eq, mem, List.mem_map, Sharp.intersection]
    constructor
    · rintro ⟨⟨p, hp, rfl⟩, r, hr, e⟩
      rw [Sharp.xy_injective _ _ e] at hr
      exact ⟨p, ⟨hp, hr⟩, rfl⟩
    · rintro ⟨p, ⟨hp, hr⟩, rfl⟩
      exact ⟨⟨p, hp, rfl⟩, p, hr, rfl⟩
  constructor
  · intro h
    refine ⟨len ▸ h.2.2.1, fun c hc => ?_⟩
    obtain ⟨F, hF, rfl⟩ := (check_iff c).mp hc
    rw [cut]
    exact Sharp.closed_checks h F hF
  · rintro ⟨h1, h2⟩
    refine ⟨nd, ph, len ▸ h1, fun F hF => ?_⟩
    rw [Sharp.dot_is_intersection hF ph]
    have := h2 _ ((check_iff _).mpr ⟨F, hF, rfl⟩)
    rw [cut] at this
    omega

theorem hits_move {S : Schedule} (es : List (Execution S.gadget)) (p : P) :
    parity ((es.map Execution.move).map fun u => hits u.error u.a u.b p) =
      parity (es.map fun e => hits e.fault.error e.a e.b p) := by
  rw [List.map_map]; rfl

/-- Every undetected logical error of the circuit costs at least as much as one of the other files. -/
theorem lower {S : Schedule} {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) {L : Nat}
    {F : Faults} (h : F.Bad S order L) :
    ∃ w, TwoFlag.Chain.columnCosts S.gadget L (layout order L) w ∧ w ≤ (F.cost : Int) := by
  obtain ⟨hF, q1, q2, e, he, mem, hodd, hc⟩ := h
  obtain ⟨es, D1, a1, a2, a3, a4⟩ := octagons F.octagons hF.octagon_on q1
  obtain ⟨rs, D2, b1, b0, b2, b3, b4⟩ := fours ho F.fours hF.four_on q2
  obtain ⟨xs, c1, c2, c3, c4⟩ := normal (F.data ++ (D1 ++ D2)) (L := L) (by
    intro q hq
    rcases List.mem_append.mp hq with hq | hq
    · exact on_check.mp (hF.data_on q hq)
    · rcases List.mem_append.mp hq with hq | hq
      · exact a3 q hq
      · exact b3 q hq)
  have pos : ((es.map Execution.move).map fun u => (u.a,u.b)) = F.octagons.map (fun r => r.1) := by
    rw [← a1, List.map_map]; rfl
  have legal : ∀ u ∈ es.map Execution.move, u.a + u.b < L := by
    intro u hu
    have : (u.a,u.b) ∈ F.octagons.map (fun r => r.1) := pos ▸ List.mem_map.mpr ⟨u, hu, rfl⟩
    obtain ⟨r, hr, er⟩ := List.mem_map.mp this
    have := (hF.octagon_on r hr).1
    rw [er] at this
    exact this
  have small : ∀ q ∈ rs.map (Short.data (layout order L)), q.Nodup ∧ ∀ p ∈ q, Sharp.physical L 0 p := by
    intro q hq
    obtain ⟨u, hu, rfl⟩ := List.mem_map.mp hq
    exact Short.support (b0 u hu)
  have val := TwoFlag.Chain.effect_valid (TwoFlag.Chain.legal_of_index legal) (fun q h => (small q h).2) c1 c2
  have bits (p : P) : decide (p ∈ TwoFlag.Chain.effect (es.map Execution.move) (rs.map (Short.data (layout order L))) xs)
      = F.error (Sharp.xy p) := by
    rw [TwoFlag.Chain.effect, flip_bits _ (fun q h => (small q h).1), move_bits, hits_move, c3, Faults.error, a2, b2,
      List.count_append, List.count_append, odd_add, odd_add, List.map_map]
    change _ = (_ ^^ _ ^^ (parity (rs.map fun u => decide (p ∈ Short.data (layout order L) u)) ^^ _))
    change (_ ^^ _ ^^ parity (rs.map fun u => decide (p ∈ Short.data (layout order L) u))) = _
    generalize parity (es.map _) = u
    generalize parity (rs.map _) = v
    generalize odd (F.data.count _) = w
    generalize odd (D1.count _) = x
    generalize odd (D2.count _) = y
    cases u <;> cases v <;> cases w <;> cases x <;> cases y <;> rfl
  refine ⟨_, ⟨xs, es, rs, c1, c2, legal, pos ▸ hF.octagon_once, b0, ?_, ?_, rfl⟩, ?_⟩
  · have := hF.four_once
    rw [← b1] at this
    have aux : ∀ l : List Short, (l.map fun u => (Sharp.checkPoints L u.face).map Sharp.xy).Nodup →
        (l.map Short.face).Nodup := by
      intro l
      induction l with
      | nil => simp
      | cons u l ih =>
        simp only [List.map_cons, List.nodup_cons]
        rintro ⟨h1, h2⟩
        refine ⟨fun hm => h1 ?_, ih h2⟩
        obtain ⟨v, hv, e⟩ := List.mem_map.mp hm
        exact List.mem_map.mpr ⟨v, hv, by rw [e]⟩
    exact aux rs this
  · refine (logical_iff val.1 val.2 he fun q => ?_).mpr ⟨hodd, hc⟩
    rw [mem]
    constructor
    · intro hq
      obtain ⟨p, rfl⟩ := error_on ho hF hq
      rw [← bits, decide_eq_true_eq] at hq
      exact List.mem_map.mpr ⟨p, hq, rfl⟩
    · intro hq
      obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hq
      rw [← bits, decide_eq_true_eq]
      exact hp
  · simp only [List.length_append] at c4
    unfold Faults.cost
    omega

/-- Conversely every reduced candidate is a set of faults of the circuit, of the same size. -/
theorem upper {S : Schedule} (order : List Qubit → List Qubit) {L : Nat} {w : Int}
    (h : TwoFlag.Chain.costs (TwoFlag.Chain.kappa S.gadget) L w) :
    ∃ F : Faults, F.Bad S order L ∧ (F.cost : Int) = w := by
  obtain ⟨ps, es, log, legal, uniq, rfl⟩ := TwoFlag.Chain.realize_costs h
  have hm := TwoFlag.Chain.legal_of_index legal
  obtain ⟨xs, hd, hp, hl, len⟩ := (TwoFlag.Chain.inverse_effect hm (qs := []) (by simp) (by simp)
    ((es.map Execution.move).foldl Move.act ps).length).mp ⟨ps, log, rfl⟩
  have runs : ∀ e : Execution S.gadget, ∃ r : Run, r.cnots = S.steps.map (Step.target e.a e.b) ∧ r.silent ∧
      (∀ p, r.flipped (.data (Sharp.xy p)) = hits e.fault.error e.a e.b p) ∧ (r.cost : Int) = e.fault.price := by
    intro e
    obtain ⟨p, gs, h1, h2, h3⟩ := embed (S.gadget.events.map (φ e.a e.b)) e.fault.selection
      (by simpa using e.fault.width) false
    simp only [Bool.false_xor] at h2
    refine ⟨⟨S.gadget.events.map (φ e.a e.b), p, gs, fun _ => false, e.fault.correction⟩,
      (gadget_target S e.a e.b).symm, ⟨h1, fun f => ?_⟩, fun q => ?_, ?_⟩
    · have := e.fault.silent f
      rw [← oct_flag _ e.a e.b, ← h2] at this
      simpa [Run.flipped] using this
    · rw [Run.flipped, h2, oct_data]; rfl
    · change _ = Gadget.flips e.fault.selection + bit (e.fault.correction false) + bit (e.fault.correction true)
      rw [flips_count, bit_toNat, bit_toNat, ← h3]
      simp [Run.cost]
  let run : Execution S.gadget → Run := fun e => Classical.choose (runs e)
  have spec : ∀ e, _ := fun e => Classical.choose_spec (runs e)
  let F : Faults := ⟨xs.map Sharp.xy, es.map fun e => ((e.a, e.b), run e), []⟩
  have hF : F.Legal S order L := by
    refine ⟨?_, ?_, ?_, by simp [F], by simp [F]⟩
    · intro q hq
      obtain ⟨p, h, rfl⟩ := List.mem_map.mp hq
      exact on_check.mpr ⟨p, hp p h, rfl⟩
    · have : (F.octagons.map fun r => r.1) = (es.map Execution.move).map fun u => (u.a,u.b) := by
        simp only [F, List.map_map]; rfl
      rw [this]; exact uniq
    · intro r hr
      obtain ⟨e, he, rfl⟩ := List.mem_map.mp hr
      exact ⟨legal _ (List.mem_map.mpr ⟨e, he, rfl⟩), (spec e).1⟩
  have val := TwoFlag.Chain.effect_valid (qs := []) hm (by simp) hd hp
  have cnt (p : P) : odd ((xs.map Sharp.xy).count (Sharp.xy p)) = decide (p ∈ xs) := by
    by_cases h : p ∈ xs
    · have h' : Sharp.xy p ∈ xs.map Sharp.xy := List.mem_map.mpr ⟨p, h, rfl⟩
      rw [(xy_nodup hd).count, if_pos h']; simp [h, odd]
    · have h' : Sharp.xy p ∉ xs.map Sharp.xy := fun hm => by
        obtain ⟨r, hr, e⟩ := List.mem_map.mp hm
        exact h (Sharp.xy_injective _ _ e ▸ hr)
      rw [List.count_eq_zero.mpr h']; simp [h, odd]
  have bits (p : P) : F.error (Sharp.xy p) = decide (p ∈ TwoFlag.Chain.effect (es.map Execution.move) [] xs) := by
    rw [TwoFlag.Chain.effect, List.foldl_nil, move_bits, hits_move, ← cnt]
    have : (F.octagons.map fun r => r.2.flipped (.data (Sharp.xy p))) =
        es.map fun e => hits e.fault.error e.a e.b p := by
      simp only [F, List.map_map]
      exact List.map_congr_left fun e _ => (spec e).2.2.1 p
    rw [Faults.error, this]
    simp [F, parity]
  refine ⟨F, ⟨hF, ?_, by simp [F], (TwoFlag.Chain.effect (es.map Execution.move) [] xs).map Sharp.xy,
    xy_nodup val.1, fun q => ?_, ?_⟩, ?_⟩
  · intro r hr
    obtain ⟨e, _, rfl⟩ := List.mem_map.mp hr
    exact (spec e).2.1
  · constructor
    · intro hq
      obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hq
      rw [bits, decide_eq_true_eq]; exact hp
    · intro hq
      have on : ∃ p, Sharp.xy p = q := by
        refine Classical.byContradiction fun no => ?_
        have a : F.data.count q = 0 := List.count_eq_zero.mpr fun h => by
          obtain ⟨p, _, e⟩ := List.mem_map.mp h
          exact no ⟨p, e⟩
        have b : parity (F.octagons.map fun r => r.2.flipped (.data q)) = false := by
          apply parity_or
          intro x hx
          obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hx
          apply spread_absent
          rw [(hF.octagon_on r hr).2, gadget_target]
          intro hm
          obtain ⟨t, _, ht⟩ := List.mem_map.mp hm
          cases t with
          | data i => exact no ⟨_, Target.data.inj ht⟩
          | flag f => simp [φ] at ht
        rw [Faults.error, a, b] at hq
        exact absurd hq (by simp [F, parity, odd])
      obtain ⟨p, rfl⟩ := on
      rw [bits, decide_eq_true_eq] at hq
      exact List.mem_map.mpr ⟨p, hq, rfl⟩
  · exact (logical_iff val.1 val.2 (xy_nodup val.1) (fun _ => Iff.rfl)).mp hl
  · have total : ∀ l : List (Execution S.gadget),
        (((l.map fun e => (((e.a, e.b), run e) : (Nat × Nat) × Run)).map fun r => r.2.cost).sum : Nat) =
          (l.map fun e => e.fault.price).sum := by
      intro l
      induction l with
      | nil => rfl
      | cons e l ih =>
        have := (spec e).2.2.2
        rw [List.map_cons, List.map_cons, List.map_cons, List.sum_cons, List.sum_cons, Int.natCast_add, ih]
        exact congrArg (· + _) this
    have := total es
    simp only [Faults.cost, F, List.length_map, List.map_nil, List.sum_nil]
    rw [Int.natCast_add, Int.natCast_add, this, len]
    simp

/-! ## The theorems -/

/-- The distance of the circuit is a finite check of the schedule. -/
theorem distance_iff (S : Schedule) {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) (L : Nat) :
    Distance S order L (2*L+3) ↔
      TwoFlag.Chain.preserves L (TwoFlag.Chain.costs (TwoFlag.Chain.kappa S.gadget) L) := by
  constructor
  · rintro ⟨_, h⟩ w hw
    obtain ⟨F, hF, rfl⟩ := upper order hw
    have := h F hF
    simp only [TwoFlag.Chain.dist]
    omega
  · intro h
    have att : TwoFlag.Chain.costs (TwoFlag.Chain.kappa S.gadget) L (TwoFlag.Chain.dist L) := by
      cases L with
      | zero => exact (TwoFlag.Chain.distance_three _).1
      | succ L => exact TwoFlag.Chain.attained _ (TwoFlag.Chain.kappa_zero _) _ (by omega)
    constructor
    · obtain ⟨F, hF, e⟩ := upper order att
      refine ⟨F, hF, ?_⟩
      simp only [TwoFlag.Chain.dist] at e
      omega
    · intro F hF
      obtain ⟨w, hw, le⟩ := lower ho hF
      obtain ⟨v, hv, le'⟩ := TwoFlag.Chain.columns_reduce hw
      have := h v hv
      simp only [TwoFlag.Chain.dist] at this
      omega

/-- **Every odd distance.**  A schedule has circuit distance `d = 2L+3` at every size exactly when it has
circuit distance 9 on the code of distance 9.  The orders of the weight-4 checks are arbitrary. -/
theorem every_distance (S : Schedule) (order : Nat → List Qubit → List Qubit) (ho : ∀ L c, (order L c).Perm c) :
    (∀ L, Distance S (order L) L (2*L+3)) ↔ Distance S (order 3) 3 9 := by
  have key (L : Nat) := (distance_iff S (ho L) L).trans
    (TwoFlag.Chain.preserves_columns S.gadget L (layout (order L) L)).symm
  constructor
  · exact fun h => h 3
  · intro h L
    exact (key L).mpr (((TwoFlag.Chain.all_sizes S.gadget fun L => layout (order L) L).mpr ((key 3).mp h) L).2)

/-- For one distance: from 9 on, the answer does not depend on the distance. -/
theorem same_from_nine (S : Schedule) (order : Nat → List Qubit → List Qubit) (ho : ∀ L c, (order L c).Perm c)
    (L : Nat) (hL : 3 ≤ L) : Distance S (order L) L (2*L+3) ↔ Distance S (order 3) 3 9 := by
  have key (L : Nat) := (distance_iff S (ho L) L).trans
    (TwoFlag.Chain.preserves_columns S.gadget L (layout (order L) L)).symm
  exact (key L).trans (((TwoFlag.Chain.columns_all_odd S.gadget fun L => layout (order L) L).2 L hL).trans (key 3).symm)

/-- The test that decides a schedule at distance `2L+3`; it can be run. -/
theorem decide_iff (S : Schedule) {order : List Qubit → List Qubit} (ho : ∀ c, (order c).Perm c) (L : Nat)
    (hL : 1 ≤ L) : Distance S order L (2*L+3) ↔ TwoFlag.Chain.check L S.gadget = true := by
  rw [distance_iff S ho, TwoFlag.Chain.check_iff, TwoFlag.Chain.local_iff _ (TwoFlag.Chain.kappa_zero _) L hL]

/-- The schedule of the article has circuit distance `d` on the code of every odd distance `d ≥ 3`. -/
theorem article_every_distance (order : Nat → List Qubit → List Qubit) (ho : ∀ L c, (order L c).Perm c) (L : Nat) :
    Distance article (order L) L (2*L+3) :=
  (every_distance article order ho).mpr ((decide_iff article (ho 3) 3 (by decide)).mpr TwoFlag.Chain.article_nine) L

#print axioms every_distance
#print axioms same_from_nine
#print axioms article_every_distance
end Spec
