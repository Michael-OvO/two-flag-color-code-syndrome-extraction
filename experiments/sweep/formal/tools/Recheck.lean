import Lean.Replay

/- Read each compiled proof module as data, in dependency order.
The checked environment starts with Init, Std and no project declarations. -/
open Lean

def main (args : List String) : IO Unit := do
  if args.isEmpty then throw (IO.userError "No modules to replay")
  let mut env ← importModules #[{ module := `Init }, { module := `Std }] {}
  let mut checked := 0
  let mut theorems := 0
  let mut repeats := 0
  let mut helpers := 0
  for arg in args do
    let (d, _) ← readModuleData (← findOLean arg.toName)
    let mut delta : Std.HashMap Name ConstantInfo := {}
    for c in d.constants do
      if c matches .axiomInfo _ then
        throw (IO.userError s!"Unexpected axiom {c.name} in {arg}")
      if c.isPartial && c.name == .str c.name.getPrefix "_unsafe_rec" then
        helpers := helpers + 1
        continue
      if c.isUnsafe || c.isPartial || c.getUsedConstantsAsSet.contains `sorryAx then
        throw (IO.userError s!"Unexpected dependency or definition {c.name} in {arg}")
      if c matches .thmInfo _ then theorems := theorems + 1
      let mut entry := c
      if let some prior := env.constants.find? c.name then
        -- Sibling modules may independently generate the same equation theorem.
        -- Require identical statements and check every additional proof too.
        let .thmInfo thm := c | throw (IO.userError s!"Duplicate constant {c.name}")
        unless (prior matches .thmInfo _) && prior.type == thm.type &&
            prior.levelParams == thm.levelParams do
          throw (IO.userError s!"Conflicting declarations of {c.name}")
        entry := .thmInfo { thm with name := `Recheck ++ arg.toName ++ c.name }
        repeats := repeats + 1
      if delta.contains entry.name then throw (IO.userError s!"Duplicate {entry.name}")
      delta := delta.insert entry.name entry
    -- Reset the elaborator name trie at each module boundary. Private
    -- names in different modules may share the same user-facing name.
    env := Environment.ofKernelEnv (← env.replay delta).toKernelEnv
    checked := checked + delta.size
    for (name, _) in delta do
      unless env.constants.contains name do
        throw (IO.userError s!"Missing replayed declaration {name}")
  IO.println s!"Replayed {checked} declarations including {theorems} theorem proofs in {args.length} modules over Init and Std."
  IO.println s!"Rechecked {repeats} repeated theorem proofs. Excluded {helpers} compiler-generated _unsafe_rec helpers."
