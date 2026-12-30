import PauliModel

/-! A list records the rows with faults in one basis. Omitted rows have
identity faults. Preparations and readout are per private ancilla or flag.
The input supports of both bases may overlap. -/
namespace TwoFlag.Chain.Clifford

variable {S : Gadget}

def Run.data {es : List Target} (r : Run es) (b : Bool) : Mask :=
  let f := fun i => (r.output b (fun _ => clean) (.data i)).get b
  ⟨f .v0, f .v1, f .v2, f .v3, f .v4, f .v5, f .v6, f .v7⟩

structure Wide (S : Gadget) where
  a : Nat
  b : Nat
  run : Run S.events

structure Small where
  face : Sharp.Face
  run : Run six

def Wide.ok (L : Nat) (x : Bool) (t : Wide S) : Prop :=
  t.a + t.b < L ∧ t.run.quiet x

def Small.ok (L : Nat) (order : Layout) (x : Bool) (t : Small) : Prop :=
  Sharp.actual L 0 t.face ∧ (order t.face).Perm (Sharp.checkPoints L t.face) ∧
    (order t.face).length = 4 ∧ t.run.quiet x ∧ t.run.spare

def Wide.project (x : Bool) (t : Wide S) : LongTrace S := ⟨t.a,t.b,t.run.active x⟩
def Small.project (x : Bool) (t : Small) : ShortTrace := ⟨t.face,t.run.active x⟩

def Wide.hits (x : Bool) (t : Wide S) : List Hit :=
  Clifford.hits (.oct t.a t.b) (fun i => some (Sharp.atOct t.a t.b i)) x S.events t.run.gates

def Small.hits (order : Layout) (x : Bool) (t : Small) : List Hit :=
  Clifford.hits t.face (fun i => (order t.face)[slot4 i]?) x six t.run.gates

def Wide.sites (x : Bool) (t : Wide S) := eightPoints t.a t.b (t.run.data x)
def Small.sites (order : Layout) (x : Bool) (t : Small) := fourPoints (order t.face) (t.run.data x)

structure Rows (S : Gadget) where
  large : List (Wide S)
  small : List Small

namespace Rows

def hits (order : Layout) (x : Bool) (r : Rows S) : List Hit :=
  r.large.flatMap (Wide.hits x) ++ r.small.flatMap (Small.hits order x)

def weight (r : Rows S) : Int :=
  (r.large.map fun t => t.run.weight).sum + (r.small.map fun t => t.run.weight).sum

def outgoing (order : Layout) (x : Bool) (r : Rows S) : Points :=
  (hits order x r).map Prod.snd

def valid (L : Nat) (order : Layout) (x : Bool) (r : Rows S) : Prop :=
  (∀ t ∈ r.large, Wide.ok L x t) ∧ (r.large.map fun t => (t.a,t.b)).Nodup ∧
  (∀ u ∈ r.small, Small.ok L order x u) ∧ (r.small.map Small.face).Nodup

def project (order : Layout) (x : Bool) (r : Rows S) : Half S :=
  ⟨r.large.map (Wide.project x), r.small.map (Small.project x), hits order x r⟩

def result (order : Layout) (x : Bool) (r : Rows S) (xs : Points) : Points :=
  (r.large.map (Wide.sites x) ++ r.small.map (Small.sites order x)).foldl flip xs

end Rows

/-- Residual Pauli error and private flags after one noisy round with a
perfect syndrome after it. The weight of a Post is its nonidentity bit. -/
def faultCosts (S : Gadget) (L : Nat) (order : Layout) (inputs : Bool) (w : Int) : Prop :=
  ∃ (xs zs : Points) (x z : Rows S),
    (inputs = false → xs = [] ∧ zs = []) ∧
    xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
    zs.Nodup ∧ (∀ p ∈ zs, Sharp.physical L 0 p) ∧
    Rows.valid L order true x ∧ Rows.valid L order false z ∧
    (let a := x.result order true (flip xs (z.outgoing order false))
     let b := z.result order false (flip zs (x.outgoing order true))
     (Sharp.logical L 0 a ∧ closedSupport L b) ∨
     (closedSupport L a ∧ Sharp.logical L 0 b)) ∧
    w = startCost xs zs + x.weight + z.weight

end TwoFlag.Chain.Clifford
