import Round
open TwoFlag.Chain

def gp (a b : Int) (typ : Nat) : Sharp.Face :=
  if typ == 0 then .oct a b else .sq a b

def fromPos (xs : Array Nat) (j : Nat) := (xs[j]?.getD 0)

def parseTrace (es : List Target) (x : Bool) (xs : Array Nat) : Active es :=
  let b := if x then 0 else 1
  { prep := (fromPos xs 2).testBit b
    gates := (List.range es.length).map (fun j =>
      ⟨(fromPos xs (8+j)).testBit b, (fromPos xs (8+j)).testBit (2+b)⟩)
    width := by simp
    ready := fun f => (fromPos xs (3+f.toNat)).testBit b
    readout := fun f => fromPos xs (6+f.toNat) == 1 }

def half (S : Gadget) (order : Layout) (faces : Array Sharp.Face)
    (x : Bool) (src : List (Array Nat)) : Half S × Nat := Id.run do
  let mut h : Half S := ⟨[],[],[]⟩
  let mut flags := 0
  for xs in src do
    let j := fromPos xs 0
    if (fromPos xs 1 == 1) == x then
      let F := faces[j]?.getD (.sq 0 0)
      let qs := order F
      let events := if qs.length == 8 then S.events else six
      let act := parseTrace events x xs
      for k in List.range events.length do
        if (fromPos xs (8+k)).testBit (if x then 3 else 2) then
          match events[k]? with
          | some (.data i) =>
            let p := if qs.length == 8 then
                match F with
                | .oct a b => Sharp.atOct a b i
                | _ => ⟨0,0,.s0⟩
              else (qs[slot4 i]?).getD ⟨0,0,.s0⟩
            h := {h with passive := (F,p) :: h.passive}
          | _ => pure ()
      for ff in [false,true] do
        if act.output (.flag ff) then flags := flags + 2^(2*j+ff.toNat)
      if qs.length == 8 then
        match F with
        | .oct a b => h := {h with large := ⟨a.toNat,b.toNat,parseTrace S.events x xs⟩ :: h.large}
        | _ => pure ()
      else h := {h with small := ⟨F,parseTrace six x xs⟩ :: h.small}
  return (h,flags)

def maskPoints (sites : List Sharp.Point) (qs : Points) : Nat :=
  (qs.map fun q => 2^(sites.findIdx (· == q))).sum

def main : IO Unit := do
  let raw ← IO.FS.readFile "frame_inputs.txt"
  let rows := raw.trim.splitOn "\n"
  let mut L := 0
  let mut sites : Points := []
  let mut faces : Array Sharp.Face := #[]
  for r in rows do
    let parts := r.splitOn " "
    match parts with
    | "L"::l::_ =>
      L := l.toNat!
      sites := []
      faces := #[]
    | "P"::a::b::c::_ =>
      let side := match c.toNat! with
        | 0 => Sharp.Side.s0 | 1 => .s1 | 2 => .s2 | _ => .s3
      sites := sites ++ [⟨a.toInt!,b.toInt!,side⟩]
    | "F"::a::b::c::_ => faces := faces.push (gp a.toInt! b.toInt! c.toNat!)
    | _ =>
      let S := Examples.allD
      let layout := fun F => (Sharp.checkPoints L F).mergeSort (fun x y =>
        decide (sites.findIdx (· == x) ≤ sites.findIdx (· == y)))
      let a := ((parts[0]?).getD "0").toNat!
      let b := ((parts[1]?).getD "0").toNat!
      let xs := sites.filter fun p => a.testBit (sites.findIdx (· == p))
      let zs := sites.filter fun p => b.testBit (sites.findIdx (· == p))
      let src := (parts.drop 2).map fun bits => ((bits.splitOn ",").map String.toNat!).toArray
      let (h, xf) := half S layout faces true src
      let (g, zf) := half S layout faces false src
      let xd := maskPoints sites (h.result layout (flip xs g.outgoing))
      let zd := maskPoints sites (g.result layout (flip zs h.outgoing))
      let w := startCost xs zs + h.weight layout + g.weight layout
      IO.println s!"{xd} {zd} {xf} {zf} {w}"
