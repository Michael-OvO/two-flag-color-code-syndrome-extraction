import Lean.Replay
open Lean
/-- lean4checker style: re-check one module with the kernel on top of its imports. -/
unsafe def main (a : List String) : IO Unit := do
  for s in a do
    let m := s.toName
    let (d, _) ← readModuleData (← findOLean m)
    let mut new : Std.HashMap Name ConstantInfo := {}
    let mut ax : Array Name := #[]
    for n in d.constNames, c in d.constants do
      new := new.insert n c
      if c matches .axiomInfo _ then ax := ax.push n
    let env ← importModules d.imports {}
    discard <| env.replay new
    IO.println s!"{m}: {new.size} declarations accepted by the kernel, axioms {ax}"
