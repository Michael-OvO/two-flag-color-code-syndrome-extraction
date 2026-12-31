"""Check the theorems of the article by program.  Nothing in the repository is changed.

    .venv/bin/python experiments/formal_spec/check.py --lean PATH/TO/lean-4.24.0/bin/lean

It compiles Theorems.lean and every module it needs, from source, in an empty folder, and lists the axioms of every
theorem.  Then it compares the definitions of Spec.lean with other programs: the codes with those of the article, the effect
of every single fault of a two-round circuit with Stim, and the valid schedules with the certified lists.  It
puts errors into Spec.lean, one at a time (the proofs must stop compiling each time), and feeds every compiled proof to
the Lean kernel again.  About five minutes with eight processes.
"""
import argparse
import gzip
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FOLDERS = (HERE, HERE / "proofs", HERE.parent / "sweep" / "formal")
JOBS = 8
STANDARD = {"propext", "Classical.choice", "Quot.sound"}
SLOW = ("Cheap", "Closure", "Minimal", "Shapes", "Census", "Words")
MUTANTS = {
    "square misplaced": ("(8-10*a,5-10*b)", "(8-10*a,6-10*b)"),
    "checks on the upper side at the wrong parity": ("a ≤ L ∧ a % 2 = 1", "a ≤ L ∧ a % 2 = 0"),
    "weight-4 gadget without flag": (
        "[.data w, .flag 0, .data x, .data y, .flag 0, .data z]", "[.data w, .data x, .data y, .data z]"),
    "a gadget may run more CNOTs than planned": (
        "c.filterMap (Op.of g) = P.cnots g", "(P.cnots g).Sublist (c.filterMap (Op.of g))"),
    "a CNOT copies X errors only": ("(f control).z ^^ (f target).z⟩", "(f control).z⟩"),
    "the ancilla is the control in every gadget": (
        "(if g.isX then copy (.ancilla g) (p.wire g) f else copy (p.wire g) (.ancilla g) f)",
        "(copy (.ancilla g) (p.wire g) f)"),
    "no errors on the partner of the ancilla": ("(hit (p.wire g) e.2", "(hit (p.wire g) .one"),
    "no faults outside the CNOTs": (".other w => hit w e.1 f", ".other _ => f"),
    "errors on the partner alone for free": ("e ≠ (.one, .one)", "e.1 ≠ .one"),
    "flags ignored": ("Bool := (f (.flag g i)).part g.isX", "Bool := (f (.flag g i)).part g.isX && false"),
    "violated checks allowed": (
        "  (∀ (a : Face) x, a.On L → parity (final c F) x a.qubits = false) ∧\n", ""),
    "even errors count as logical": (
        "(∀ q, q ∈ e ↔ (f (.data q)).part x = true) ∧ odd e.length = true",
        "(∀ q, q ∈ e ↔ (f (.data q)).part x = true) ∧ odd e.length = false"),
    "rounds not compared with each other": (
        "  (∀ (a : Face) t r, a.On L → r+1 < R → outcome f ⟨r+1, t, a⟩ = outcome f ⟨r, t, a⟩) ∧\n", ""),
    "first round not compared with the prepared state": ("  (∀ a : Face, a.On L → outcome f ⟨0, !x, a⟩ = false) ∧\n", ""),
    "last round not compared with the readout": (
        " ∧\n  (∀ a : Face, a.On L → outcome f ⟨R-1, !x, a⟩ = parity f x a.qubits)", ""),
    "crossing condition with odd numbers": ("&& before c h g q) = false", "&& before c h g q) = true"),
    "data prepared in the other basis": ("(∀ q, (f (.data q)).part x = false)", "(∀ q, (f (.data q)).part (!x) = false)"),
    "other gadgets may run during the separate part": (
        "(∀ p, .cnot g p ∉ u) ∨ ∀ p, .cnot g p ∉ w", "(∀ p, .cnot g p ∉ u) ∨ True"),
    "critical patterns of longer logical operators": ("Logical L e ∧ e.length = 2*L+3 ∧", "Logical L e ∧ e.length = 2*L+5 ∧"),
    "flags ignored in one gadget": (" ∧ ∀ i, odd (A.countP (·.hits (.f i))) = false", ""),
    "columns with the CNOTs before the fault": ("ps <:+ P.cnots g", "ps <+: P.cnots g"),
    "flags ignored in bad sets": (" ∧ (∀ g i, odd (C.countP (·.hits (.flag g i))) = false)", ""),
}
AXIOMS = """import Lean
import Theorems
open Lean
#eval show CoreM Unit from do
  for (n, c) in (← getEnv).constants.toList do
    if (`Article).isPrefixOf n && !n.isInternal && c matches .thmInfo _ then
      IO.println s!"{n}: {(← collectAxioms n).toList}"
"""
CODES = """import Spec
open Spec
instance (L : Nat) (a : Face) : Decidable (a.On L) := by cases a <;> unfold Face.On <;> infer_instance
#eval show IO Unit from do
  for L in [0, 1, 2, 3, 4] do
    let n := List.range (L+3)
    for a in (n.flatMap fun a => n.flatMap fun b => [Face.octagon a b, .square a b, .hypotenuse a b]) ++ n.map Face.top ++ n.map Face.right do
      if a.On L then IO.println s!"{2*L+3} {" ".intercalate (a.qubits.map fun q => s!"{q.1},{q.2}")}"
"""
FAULTS = """import Five
open Spec
def wire : Wire → String
  | .data q => s!"d{q.1},{q.2}"
  | .ancilla g => s!"a{g.round}{g.isX}{g.face.qubits}".replace " " ""
  | .flag g i => s!"f{i}{g.round}{g.isX}{g.face.qubits}".replace " " ""
def letter (p : Pauli) : String := if p.x then (if p.z then "Y" else "X") else if p.z then "Z" else "I"
def paulis : List Pauli := [⟨false,false⟩, ⟨true,false⟩, ⟨true,true⟩, ⟨false,true⟩]
#eval show IO Unit from do
  for o in circuit5 do
    match o with
    | .cnot g p => IO.println s!"{if g.isX then "X" else "Z"} {wire (.ancilla g)} {wire (p.wire g)}"
    | .other w => IO.println s!"I {wire w}"
  for (o, k) in circuit5.zipIdx do
    for a in paulis do
      for b in (match o with | .cnot _ _ => paulis | .other _ => [⟨false,false⟩]) do
        let l := runL circuit5 (List.replicate k nofault ++ (a, b) :: List.replicate (circuit5.length - k - 1) nofault) []
        IO.println s!"F {k} {letter a}{letter b} {" ".intercalate (l.map fun (w, p) => wire w ++ ":" ++ letter p)}"
"""
LISTS = """import Counts
open Spec
def steps (s : String) : List Step :=
  match s.splitOn " " with
  | [p, q] => (p.toList.foldl (fun (acc : List Step × List Char) c =>
      if c = 'D' then (Step.d ((acc.2.headD '9').toNat - 48) :: acc.1, acc.2.drop 1)
      else (Step.f (if c == '2' then 1 else 0) :: acc.1, acc.2)) ([], q.toList)).1.reverse
  | _ => []
/-- `S.Listed`, and `S.Valid L` by the test of `valid_two` -/
def good (L : Nat) (s : String) : Bool :=
  if h : (steps s).Perm ([0,1,2,3,4,5,6,7].map .d ++ (List.range 2 ++ List.range 2).map .f) then
    let S : Schedule := ⟨2, steps s, h⟩
    (S.first && S.opens 0 && S.opens 1) && TwoFlag.Chain.Examples.compact21 L (S.pair rfl)
  else false
#eval show IO Unit from do
  let some (L : Nat) := (← IO.FS.readFile "size.txt").trim.toNat? | return
  IO.println ((← IO.FS.lines "list.txt").toList.countP (good L))
"""


def source(name):
    return next((d / f"{name}.lean" for d in FOLDERS if (d / f"{name}.lean").exists()), None)


def imports(name):
    return [m for m in re.findall(r"^import ([\w.]+)", source(name).read_text(), re.M) if source(m)]


def closure(name, seen):
    if name not in seen:
        for m in imports(name):
            closure(m, seen)
        seen.append(name)
    return seen


def lean(exe, folder, path, *args):
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, path)))
    r = subprocess.run([exe, *args], cwd=folder, env=env, text=True, capture_output=True)
    return r.returncode, r.stdout + r.stderr


def build(exe, folder, names, *, strict=(), replay_groups=()):
    """Compile after imports. A complete group can be replayed immediately."""
    def compile_one(m):
        flags = ["-DwarningAsError=true"] if m in strict else []
        code, text = lean(exe, folder, [folder], *flags, "-o", f"{m}.olean", f"{m}.lean")
        if code or "declaration uses 'sorry'" in text:
            sys.exit(f"{m}.lean does not compile:\n{text[:2000]}")

    pending = {m: set(imports(m)) for m in sorted(names, key=lambda m: m not in SLOW)}
    groups = list(replay_groups)
    done, running, accepted = set(), {}, 0
    with ThreadPoolExecutor(JOBS) as pool:
        while pending or groups or running:
            for m in [m for m, deps in pending.items() if deps <= done]:
                running[pool.submit(compile_one, m)] = m
                del pending[m]
            for group in [g for g in groups if set(g) <= done]:
                running[pool.submit(replay, exe, folder, group)] = None
                groups.remove(group)
            if not running:
                sys.exit(f"unresolved Lean dependencies: {pending}, {groups}")
            for job in wait(running, return_when=FIRST_COMPLETED).done:
                m = running.pop(job)
                if m is None:
                    accepted += job.result()
                else:
                    job.result()
                    done.add(m)
    return accepted


def evaluate(exe, tmp, name, text, extra={}):
    """Run a Lean file on top of the compiled modules, in a folder of its own."""
    folder = tmp / f"run_{name}"
    folder.mkdir()
    (folder / "Run.lean").write_text(text)
    for file, content in extra.items():
        (folder / file).write_text(content)
    code, out = lean(exe, folder, [tmp], "Run.lean")
    if code:
        sys.exit(f"{name}: {out[:1000]}")
    return out.splitlines()


def standard_axioms(exe, tmp):
    stated = re.findall(r"^theorem (\w+)", (tmp / "Theorems.lean").read_text(), re.M)
    found = dict(re.findall(r"Article\.(\w+): \[(.*)\]", "\n".join(evaluate(exe, tmp, "axioms", AXIOMS))))
    return len(stated), set(found) == set(stated) and all(set(a.split(", ")) <= STANDARD for a in found.values())


def same_codes(exe, tmp):
    """The checks of Spec.lean are those of twoflag/codes.py, up to the names of the qubits.  The labels 0,...,7 agree too."""
    import networkx as nx

    sys.path.insert(0, str(ROOT))
    from twoflag.codes import get_code

    def graph(faces):
        g = nx.Graph()
        for i, face in enumerate(faces):
            for k, q in enumerate(face):
                g.add_edge(f"check {i}", ("qubit", q), label=k if len(face) == 8 else None)
        return nx.set_node_attributes(g, {v: isinstance(v, str) for v in g}, "check") or g

    faces = {}
    for line in evaluate(exe, tmp, "codes", CODES):
        d, *qubits = line.split()
        faces.setdefault(int(d), []).append(qubits)
    same = {"node_match": nx.isomorphism.categorical_node_match("check", None),
            "edge_match": nx.isomorphism.categorical_edge_match("label", None)}
    return sorted(faces) == [3, 5, 7, 9, 11] and all(
        nx.is_isomorphic(graph(f), graph(get_code(d).checks), **same) for d, f in faces.items())


def same_as_stim(exe, tmp):
    """Every Pauli error at every operation of a circuit with two rounds at d = 5 spreads as in Stim."""
    import stim

    lines = [x.split() for x in evaluate(exe, tmp, "faults", FAULTS)]
    ops = [x for x in lines if x[0] != "F"]
    wires = sorted({w for x in ops for w in x[1:]})
    assert Counter(w[0] for w in wires) == {"d": 17, "a": 32, "f": 36}  # 7 weight-4 checks and one octagon, two types, two rounds
    index = {w: i for i, w in enumerate(wires)}
    gates = ["I 0" if x[0] == "I" else "CX {} {}".format(*(index[w] for w in (x[1:] if x[0] == "X" else x[:0:-1]))) for x in ops]
    rest = [stim.Circuit("\n".join([f"I {len(wires)-1}", *gates[k+1:]])) for k in range(len(ops))]
    faults = [x for x in lines if x[0] == "F"]
    for _, k, letters, *errors in faults:
        p = stim.PauliString(len(wires))
        for w, e in zip(ops[int(k)][1:], letters):
            p[index[w]] = e
        q = stim.PauliString(len(wires))
        for e in errors:
            w, letter = e.rsplit(":", 1)
            q[index[w]] = letter
        after = p.after(rest[int(k)])
        if any(after[i] != q[i] for i in range(len(wires))):
            return 0
    return len(faults) - len(ops) if len(faults) == sum(4 if x[0] == "I" else 16 for x in ops) else 0  # without the identity


def certified(exe, tmp, d, part, parts):
    names = sorted(gzip.open(ROOT / f"certify/results/d{d}_valid.txt.gz", "rt").read().splitlines())
    mine = names[part::parts]
    out = evaluate(exe, tmp, f"list_{d}_{part}", LISTS, {"size.txt": str((d-3)//2), "list.txt": "\n".join(mine)})
    return len(set(mine)), int(out[0])


def replay(exe, tmp, names):
    """Send every declaration of the compiled modules to the kernel again."""
    library = Path(subprocess.run([exe, "--print-libdir"], text=True, capture_output=True).stdout.strip())
    code, text = lean(exe, tmp, [tmp, library], "--run", str(HERE / "Replay.lean"), *names)
    lines = text.splitlines()
    good = not code and len(lines) == len(names) and all(x.endswith("axioms #[]") for x in lines)
    return sum(int(x.split()[1]) for x in lines) if good else sys.exit(text[:500])


def mutant(exe, tmp, name, names):
    """The first module that no longer compiles after the change of Spec.lean."""
    old, new = MUTANTS[name]
    spec = (HERE / "Spec.lean").read_text()
    if spec.count(old) != 1:
        sys.exit(f"mutant '{name}': the text to change occurs {spec.count(old)} times")
    folder = tmp / re.sub(r"\W+", "_", name)
    folder.mkdir()
    (folder / "Spec.lean").write_text(spec.replace(old, new))
    code, text = lean(exe, folder, [folder, tmp], "-o", "Spec.olean", "Spec.lean")
    if code:  # it has to be a correct file that says something wrong
        sys.exit(f"mutant '{name}' is not valid Lean:\n{text[:500]}")
    changed = {"Spec"}
    for m in names:
        if changed & set(imports(m)):
            changed.add(m)
            shutil.copy(source(m), folder)
            if lean(exe, folder, [folder, tmp], "-o", f"{m}.olean", f"{m}.lean")[0]:
                return m
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lean", default="lean")
    exe = ap.parse_args().lean
    code, version = lean(exe, HERE, [], "--version")
    if code or "4.24.0" not in version:
        sys.exit(f"Lean 4.24.0 needed, found: {version}")
    names, ok = closure("Theorems", []), []

    def say(good, text):
        ok.append(bool(good))
        print(("ok    " if good else "FAILED"), text, flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        for m in names:
            shutil.copy(source(m), tmp)
        build(exe, tmp, names)
        n, good = standard_axioms(exe, tmp)
        say(good, f"{len(names)} modules compiled; {n} theorems; axioms: propext, Classical.choice, Quot.sound")
        with ThreadPoolExecutor(JOBS) as pool:
            slow = [pool.submit(replay, exe, tmp, [m]) for m in SLOW]
            codes, stim_ = pool.submit(same_codes, exe, tmp), pool.submit(same_as_stim, exe, tmp)
            lists = {d: [pool.submit(certified, exe, tmp, d, i, k) for i in range(k)] for d, k in ((5, 6), (7, 1), (9, 1))}
            wrong = {m: pool.submit(mutant, exe, tmp, m, names) for m in MUTANTS}
            rest = pool.submit(replay, exe, tmp, [m for m in names if m not in SLOW])
            say(codes.result(), "the codes with their labels are those of the article for d = 3, 5, 7, 9 and 11")
            say(stim_.result(), f"all {stim_.result():,} single faults of a circuit with two rounds spread as in Stim")
            for d, size in ((5, 794880), (7, 17664), (9, 14592)):
                found = [j.result() for j in lists[d]]
                say(sum(a for a, _ in found) == sum(b for _, b in found) == size, f"the {size:,} schedules are the certified list for d = {d}")
            for m, job in wrong.items():
                say(job.result(), f"wrong definition rejected: {m} ({job.result()}.lean)")
            say(True, f"kernel accepts all {sum(j.result() for j in slow) + rest.result():,} declarations again, no axiom added")
    print("ALL PASSED" if all(ok) else "FAILED")
    return not all(ok)


if __name__ == "__main__":
    sys.exit(main())
