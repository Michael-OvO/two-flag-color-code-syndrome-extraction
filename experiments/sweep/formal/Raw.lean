/- Common coordinates for the regrouping theorem. All sockets are normalized. -/
import Bridge
import Geometry

namespace TwoFlag.Chain
abbrev Addr := Int × Int

structure Socket where
  f : Addr
  j : Sharp.Slot
  deriving DecidableEq, Repr

def normalize (f : Addr) (j : Sharp.Slot) : Sharp.Slot :=
  if (f.1 + f.2) % 2 = 0 then j else Sharp.rho j

def plug (f : Addr) (j : Sharp.Slot) : Socket := ⟨f, normalize f j⟩
def site (s : Socket) := Sharp.atOct s.f.1 s.f.2 (normalize s.f s.j)

def input (p : Sharp.Point) : Socket :=
  match p.k with
  | .s0 => plug (p.i,p.j) .v0
  | .s1 => plug (p.i,p.j) .v1
  | .s2 => plug (p.i-1,p.j) .v3
  | .s3 => plug (p.i,p.j-1) .v2

def output (p : Sharp.Point) : Socket :=
  match p.k with
  | .s0 => plug (p.i-1,p.j) .v5
  | .s1 => plug (p.i,p.j-1) .v4
  | .s2 => plug (p.i-1,p.j-1) .v6
  | .s3 => plug (p.i-1,p.j-1) .v7

def inner : Sharp.Slot → Bool
  | .v0 | .v1 | .v2 | .v3 => true
  | _ => false

def evenSlot : Sharp.Slot → Bool
  | .v0 | .v2 | .v4 | .v6 => true
  | _ => false

def onPoint (p : Sharp.Point) := evenSlot (input p).j

def cell (L : Nat) (f : Addr) : Prop := 0 ≤ f.1 ∧ 0 ≤ f.2 ∧ f.1+f.2 < L
def realFace (L : Nat) (f : Addr) : Prop := Sharp.actual L 0 (.oct f.1 f.2)
def square (L : Nat) (f : Addr) : Prop := Sharp.actual L 0 (.sq f.1 f.2)

abbrev Grid := Addr → Bool

def Represents (L : Nat) (ys : List Sharp.Point) (x delta : Grid) : Prop :=
  (∀ f, ¬realFace L f → x f = false) ∧
  (∀ f, ¬square L f → delta f = true) ∧
  ∀ p, Sharp.physical L 0 p →
    decide (p ∈ ys) = (delta (p.i,p.j) ^^ x (input p).f ^^ x (output p).f)

def zeroMask : Mask := ⟨false,false,false,false,false,false,false,false⟩
def Move.pos (u : Move) : Addr := (u.a,u.b)
def atFace (ms : List Move) (f : Addr) : Mask :=
  match ms with
  | [] => zeroMask
  | u :: us => if u.pos = f then u.error else atFace us f

def Uniq (ms : List Move) : Prop := (ms.map Move.pos).Nodup
def Legal (L : Nat) (ms : List Move) : Prop := ∀ u ∈ ms, cell L u.pos

def val (x delta : Grid) (ms : List Move) (s : Socket) : Bool :=
  let raw := (atFace ms s.f).atSlot (normalize s.f s.j) ^^ x s.f
  match s.j with
  | .v0 | .v1 => adjust (delta s.f) raw
  | .v6 | .v7 => adjust (delta (s.f.1+1,s.f.2+1)) raw
  | _ => raw

def charges (x delta : Grid) (ms : List Move) (p : Sharp.Point) : Pair :=
  (val x delta ms (output p), val x delta ms (input p))

def atRow (i : Nat) (r : Int) : Addr := ChainGeometry.face i r
def precursor (i : Nat) := atRow i (i-2 : Int)
def legFace (i : Nat) := atRow i (i-1 : Int)
def lastFace (L i : Nat) := atRow i L
def bulk (L i : Nat) : List Addr :=
  (List.range (L-i)).map fun (t : Nat) => atRow i ((i : Int) + (t : Int))

def edgeHeads (f : Addr) : List Socket := [⟨f,.v0⟩,⟨f,.v2⟩]
def freeAt (f : Addr) : List Socket := [⟨f,.v1⟩,⟨f,.v3⟩,⟨f,.v5⟩,⟨f,.v7⟩]

def front (L i : Nat) : List Socket :=
  ⟨legFace i,.v2⟩ :: ((bulk L i ++ [lastFace L i]).flatMap edgeHeads)
def other (L i : Nat) : List Socket :=
  ⟨precursor i,.v7⟩ :: ⟨legFace i,.v7⟩ ::
    ((bulk L i).flatMap freeAt ++ [⟨lastFace L i,.v1⟩,⟨lastFace L i,.v3⟩])

def spare (L : Nat) : List Socket :=
  ((List.range (L+1)).flatMap fun i =>
    [⟨precursor (i+1),.v3⟩, ⟨precursor (i+1),.v5⟩]) ++
      [⟨precursor (L+1),.v7⟩, ⟨precursor (L+2),.v3⟩]

def allCells (L : Nat) := (List.range (L+1)).flatMap (bulk L)
def fronts (L : Nat) := (List.range (L+1)).flatMap (front L)
def others (L : Nat) := (List.range (L+1)).flatMap (other L) ++ spare L

end TwoFlag.Chain
