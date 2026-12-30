"""Check the all-distance theorem by program.  Nothing in the repository is changed.

    .venv/bin/python experiments/formal_spec/check.py --lean PATH/TO/lean-4.24.0/bin/lean

It compiles Spec, Certified, Separate and every module they need, from source, in an empty folder, and lists
the axioms.  Then it compares the gadget of Spec.lean with Stim, fault by fault, for Eq. (1) of the article;
puts an error into Spec.lean, ten times (the proof must stop compiling each time); and feeds every compiled
proof to the Lean kernel again.  With --count it also checks that exactly 14,592 of the 38,465,280 schedules
have distance d at every odd d, and that they are the certified list for d = 9.  One to three minutes.
"""
import argparse
import gzip
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "sweep" / "formal"
STANDARD = "[propext, Classical.choice, Quot.sound]"
THEOREMS = ("every_distance", "same_from_nine", "article_every_distance", "seven_separates")
MUTANTS = {
    "square misplaced": ("(8-10*a,5-10*b)", "(8-10*a,6-10*b)"),
    "boundary checks at the wrong parity": ("a ≤ L → a % 2 = 1", "a ≤ L → a % 2 = 0"),
    "flag readout faults for free": ("\n    (r.flagRead false).toNat + (r.flagRead true).toNat", "\n    0"),
    "a CNOT that flips both qubits costs 2": (
        "r.gates.countP (fun g => g.1 || g.2)",
        "r.gates.countP (fun g => g.1) + r.gates.countP (fun g => g.2)"),
    "target flips for free": ("(fun g => g.1 || g.2)", "(fun g => g.1)"),
    "flags ignored": ("(r.flipped (.flag f) ^^ r.flagPrep f ^^ r.flagRead f) = false", "(r.flagPrep f || true) = true"),
    "even errors count as logical": ("e.length % 2 = 1 ∧", "e.length % 2 = 0 ∧"),
    "weight-4 gadget without flag": (
        "[.data w, .flag false, .data x, .data y, .flag false, .data z]", "[.data w, .data x, .data y, .data z]"),
    "octagons measured more than once": ("  octagon_once : (F.octagons.map fun r => r.1).Nodup\n", ""),
    "checks may be violated": (
        " ∧\n    ∀ c, Check L c → (e.filter fun q => decide (q ∈ c)).length % 2 = 0", ""),
}
LISTS = """import Count
open Spec
def steps (s : String) : List Step :=
  match s.splitOn " " with
  | [p, q] => (p.toList.foldl (fun (acc : List Step × List Char) c =>
      if c = 'D' then (Step.d ((acc.2.headD '9').toNat - 48) :: acc.1, acc.2.drop 1)
      else (Step.f (c == '2') :: acc.1, acc.2)) ([], q.toList)).1.reverse
  | _ => []
def good (s : String) : Bool :=
  if h : (steps s).Perm [.d 0,.d 1,.d 2,.d 3,.d 4,.d 5,.d 6,.d 7,.f false,.f false,.f true,.f true] then
    let S : Schedule := ⟨steps s, h⟩
    S.allowed && TwoFlag.Chain.Examples.compact21 3 S.gadget
  else false
#eval show IO Unit from do
  for f in ["nine.txt", "rest.txt"] do IO.println ((← IO.FS.lines f).toList.countP good)
"""
EVAL = """import Spec
open Spec
def row (gs : List (Bool × Bool)) (p : Bool) : String :=
  let o (t : Target) := if spread (article.steps.map (Step.target 0 0)) gs p t then "1" else "0"
  String.join (([0,1,2,3,4,5,6,7].map fun k => o (.data (vertex 0 0 k))) ++ [o (.flag false), o (.flag true)])
def one (k : Nat) (g : Bool × Bool) := (List.range 12).map fun i => if i = k then g else (false,false)
#eval IO.println (row (one 99 (false,false)) true)
#eval for k in List.range 12 do for g in [(true,false),(false,true),(true,true)] do IO.println (row (one k g) false)
"""


def source(name):
    return next(p for p in (HERE / f"{name}.lean", BASE / f"{name}.lean") if p.exists())


def imports(name):
    return [m for m in re.findall(r"^import ([\w.]+)", source(name).read_text(), re.M)
            if any((d / f"{m}.lean").exists() for d in (HERE, BASE))]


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


def build(exe, folder, names):
    """Compile the modules, each after its imports, and return the output of each."""
    out, jobs = {}, {}
    with ThreadPoolExecutor(4) as pool:
        def one(m):
            code, text = lean(exe, folder, [folder], "-o", f"{m}.olean", f"{m}.lean")
            if code:
                sys.exit(f"{m}.lean does not compile:\n{text[:2000]}")
            out[m] = text
        while len(out) < len(names):
            for m in names:
                if m not in jobs and all(x in out for x in imports(m)):
                    jobs[m] = pool.submit(one, m)
            for j in list(jobs.values()):
                if j.done():
                    j.result()
            time.sleep(0.05)
    return out


def stim_rows():
    import stim
    order = iter([0, 6, 7, 2, 3, 1, 4, 5])
    targets = [next(order) if c == "D" else 8 + (c == "2") for c in "12DDD1DDDD2D"]

    def row(k, *flipped):
        p = stim.PauliString(11)
        for q in flipped:
            p[q] = "X"
        rest = ["I " + " ".join(map(str, range(11)))] + [f"CX 10 {t}" for t in targets[k:]]
        p = p.after(stim.Circuit("\n".join(rest)))
        return "".join(str(p[i]) for i in range(10))

    return [row(0, 10)] + [row(k + 1, *f) for k, t in enumerate(targets) for f in ((10,), (t,), (10, t))]


def replay(exe, tmp, names):
    shutil.copy(HERE / "Replay.lean", tmp)
    library = Path(subprocess.run([exe, "--print-libdir"], text=True, capture_output=True).stdout.strip())
    code, text = lean(exe, tmp, [tmp, library], "--run", "Replay.lean", *names)
    lines = text.splitlines()
    good = not code and len(lines) == len(names) and all(x.endswith("axioms #[]") for x in lines)
    return good, sum(int(x.split()[1]) for x in lines) if good else text[:500]


def same_as_stim(exe, tmp):
    (tmp / "Eval.lean").write_text(EVAL)
    return lean(exe, tmp, [tmp], "Eval.lean")[1].split() == stim_rows()


def same_as_certified(exe, tmp):
    nine, seven = (set(gzip.open(HERE.parents[1] / f"certify/results/d{d}_valid.txt.gz", "rt").read().splitlines())
                   for d in (9, 7))
    (tmp / "nine.txt").write_text("\n".join(sorted(nine)))
    (tmp / "rest.txt").write_text("\n".join(sorted(seven - nine)))
    (tmp / "Lists.lean").write_text(LISTS)
    return len(nine) == 14592 and lean(exe, tmp, [tmp], "Lists.lean")[1].split() == ["14592", "0"]


def mutant(exe, tmp, name):
    old, new = MUTANTS[name]
    spec = (HERE / "Spec.lean").read_text()
    assert spec.count(old) == 1, name
    folder = tmp / re.sub(r"\W+", "_", name)
    folder.mkdir()
    (folder / "Spec.lean").write_text(spec.replace(old, new))
    shutil.copy(HERE / "Certified.lean", folder)
    code, text = lean(exe, folder, [folder, tmp], "-o", "Spec.olean", "Spec.lean")
    if code:  # it has to be a correct file that says something wrong
        sys.exit(f"mutant '{name}' is not valid Lean:\n{text[:500]}")
    return lean(exe, folder, [folder, tmp], "-o", "Certified.olean", "Certified.lean")[0] != 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lean", default="lean")
    ap.add_argument("--count", action="store_true")
    args = ap.parse_args()
    exe = args.lean
    code, version = lean(exe, HERE, [], "--version")
    if code or "4.24.0" not in version:
        sys.exit(f"Lean 4.24.0 needed, found: {version}")
    names, ok, theorems = closure("Separate", []), [], THEOREMS
    if args.count:
        names, theorems = closure("Count", names), (*THEOREMS, "total", "count")

    def say(good, text):
        ok.append(good)
        print(("ok    " if good else "FAILED"), text, flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        for m in names:
            shutil.copy(source(m), tmp)
        text = build(exe, tmp, names)
        found = dict(re.findall(r"'Spec\.(\w+)' depends on axioms: (\[.*?\])", "".join(text.values())))
        say(all(found.get(t) == STANDARD for t in theorems), f"{len(names)} modules compiled; axioms: {STANDARD}")
        heavy = [m for m in ("Decide", "Separate", "Minimal", "Census") if m in names]
        parts = [[m] for m in heavy] + [[m for m in names if m not in heavy]]
        with ThreadPoolExecutor(5) as pool:
            replays = [pool.submit(replay, exe, tmp, p) for p in parts]
            wrong = {m: pool.submit(mutant, exe, tmp, m) for m in MUTANTS}
            say(same_as_stim(exe, tmp), "every single fault of the Eq. (1) gadget spreads as in Stim")
            if args.count:
                say(same_as_certified(exe, tmp), "the 14,592 schedules are the certified list for d = 9")
            for m, job in wrong.items():
                say(job.result(), f"wrong specification rejected: {m}")
            done = [r.result() for r in replays]
            say(all(g for g, _ in done), f"kernel accepts the declarations again, no axiom added: {[n for _, n in done]}")
    print("ALL PASSED" if all(ok) else "FAILED")
    return not all(ok)


if __name__ == "__main__":
    sys.exit(main())
