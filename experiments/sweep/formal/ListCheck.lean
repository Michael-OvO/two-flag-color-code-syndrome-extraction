import Screen

/-! Export all decisions to list_fixtures.py for comparison against the
independently certified lists. No census theorem depends on this cross-check. -/

namespace TwoFlag.Chain.Census.Export

-- Evaluate each of the 8 × 8 rank words once per process.
private def tab {α : Type} (f : Vertex → α) : Array α :=
  #[f .v0, f .v1, f .v2, f .v3, f .v4, f .v5, f .v6, f .v7]

private theorem get_tab {α : Type} [Inhabited α] (f : Vertex → α) (i : Vertex) :
    (tab f)[number i]! = f i := by
  cases i <;> rfl

private def words := tab (fun i => tab (timeMap i))
private def cached (i j : Vertex) := (words[number i]!)[number j]!
private theorem cached_eq : cached = timeMap := by
  funext i j
  simp only [cached, words, get_tab]

private def bits (m : Mask) (v : Vertex) : Nat :=
  (if m.v0 then cached v .v0 else 0) ||| (if m.v1 then cached v .v1 else 0) |||
  (if m.v2 then cached v .v2 else 0) ||| (if m.v3 then cached v .v3 else 0) |||
  (if m.v4 then cached v .v4 else 0) ||| (if m.v5 then cached v .v5 else 0) |||
  (if m.v6 then cached v .v6 else 0) ||| (if m.v7 then cached v .v7 else 0)

private theorem bits_eq : bits = pack := by
  funext m v
  unfold bits
  rw [cached_eq]
  rfl

private def fastLookup (L p : Nat) (x : Nat × Int) : Nat :=
  let m := readMask p x.1
  laneFees L (bits m) m.weight (readCost p x.1 x.2)

private theorem fastLookup_eq : fastLookup = lookup := by
  funext L p x
  unfold fastLookup
  rw [bits_eq, lookup, query_eq]
  rfl

def fastScreen (L : Nat) (S : Gadget) :=
  walk (fastLookup L (allTraces S)) allBits plan

theorem fastScreen_eq : fastScreen = screen := by
  funext L S
  rw [fastScreen, fastLookup_eq]
  rfl

private def symbol : Target → Char
  | .flag false => '1'
  | .flag true => '2'
  | .data _ => 'D'

-- Little-endian 64-bit chunks keep rendering and parsing linear in length.
-- No truncation is permitted, even above rank 40319.
private def limbs (n : Nat) : String := Id.run do
  if n = 0 then return "0"
  let mut word := n
  let mut parts : Array String := #[]
  for _ in [:630] do
    if word = 0 then break
    parts := parts.push (toString (word &&& ((1 <<< 64) - 1)))
    word := word >>> 64
  if word ≠ 0 then return "overflow"
  return String.intercalate "," parts.toList

def emit : IO Unit := do
  for S in placements do
    unless dataList S.events == Sharp.slots do
      throw (IO.userError "unexpected data order in placement")
    let p := String.mk (S.events.map symbol)
    IO.println s!"{p} {limbs (fastScreen 1 S)} {limbs (fastScreen 2 S)} {limbs (fastScreen 3 S)}"

end TwoFlag.Chain.Census.Export
