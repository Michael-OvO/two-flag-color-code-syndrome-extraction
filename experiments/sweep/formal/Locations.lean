/-
  Pauli locations in both sectors. For an X-check the active trace is the
  X component, and for a Z-check it is the Z component. On the same CNOT
  the opposite component on the data qubit is retained as a passive hit.
-/
import Gates

namespace TwoFlag.Chain

abbrev Hit := Sharp.Face × Sharp.Point

def incidence (L : Nat) (h : Hit) : Prop :=
  Sharp.actual L 0 h.1 ∧ h.2 ∈ Sharp.checkPoints L h.1

def slot4 : Sharp.Slot → Nat
  | .v0 => 0 | .v1 => 1 | .v2 => 2 | .v3 => 3
  | _ => 4

/-- The data CNOTs charged by an active fault. Paired ancilla and target
bits count once. A passive data bit at this location is free. -/
def occupied (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point) :
    List Target → List Gate → List Hit
  | e :: es, g :: gs =>
    let tail := occupied F atData es gs
    match e with
    | .flag _ => tail
    | .data i =>
      match atData i with
      | none => tail
      | some p => if g.anc || g.tgt then (F, p) :: tail else tail
  | _, _ => []

def longHits {S : Gadget} (t : LongTrace S) : List Hit :=
  occupied (.oct t.a t.b) (fun i => some (Sharp.atOct t.a t.b i)) S.events t.run.gates

def shortHits (order : Layout) (t : ShortTrace) : List Hit :=
  occupied t.face (fun i => (order t.face)[slot4 i]?) six t.run.gates

structure Half (S : Gadget) where
  large : List (LongTrace S)
  small : List ShortTrace
  passive : List Hit

namespace Half
variable {S : Gadget}

def valid (L : Nat) (order : Layout) (h : Half S) : Prop :=
  (∀ t ∈ h.large, LongTrace.valid L t) ∧ (h.large.map fun t => (t.a,t.b)).Nodup ∧
  (∀ u ∈ h.small, ShortTrace.valid L order u) ∧ (h.small.map ShortTrace.face).Nodup ∧
  (∀ u ∈ h.passive, incidence L u) ∧ h.passive.Nodup

def charged (order : Layout) (h : Half S) :=
  h.large.flatMap longHits ++ h.small.flatMap (shortHits order)

def activeCost (h : Half S) : Int :=
  (h.large.map fun t => t.run.amount).sum + (h.small.map fun t => t.run.amount).sum

def weight (order : Layout) (h : Half S) : Int :=
  h.activeCost + ((h.passive.filter fun p => decide (p ∉ charged order h)).length : Int)

def outgoing (h : Half S) : Points := h.passive.map Prod.snd

def result (order : Layout) (h : Half S) (xs : Points) : Points :=
  (h.large.map LongTrace.sites ++ h.small.map (ShortTrace.sites order)).foldl flip xs

end Half

/-- X and Z errors at the same input location represent one Y fault. -/
def startCost (xs zs : Points) : Int :=
  (xs.length : Int) + ((zs.filter fun p => decide (p ∉ xs)).length : Int)

end TwoFlag.Chain
