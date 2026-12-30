/- Full Pauli frames for one X or Z check. Boolean true denotes an X
check. A Post error acts after the CNOT and can be any of the 16 pairs,
with the identity denoting a location without a fault. -/
import Decision

namespace TwoFlag.Chain.Clifford

structure Pauli where
  x : Bool
  z : Bool

def Pauli.get (p : Pauli) (b : Bool) : Bool := if b then p.x else p.z
def Pauli.nonzero (p : Pauli) : Bool := p.x || p.z
def Pauli.plus (p q : Pauli) : Pauli := ⟨p.x ^^ q.x, p.z ^^ q.z⟩
def clean : Pauli := ⟨false, false⟩
def axis (b a : Bool) : Pauli := if b then ⟨a,false⟩ else ⟨false,a⟩

structure Post where
  anc : Pauli
  tgt : Pauli

def Post.project (g : Post) (b : Bool) : Gate := ⟨g.anc.get b, g.tgt.get b⟩
def Post.charge (g : Post) := bit (g.anc.nonzero || g.tgt.nonzero)
def Post.lift (b : Bool) (g : Gate) : Post := ⟨axis b g.anc, axis b g.tgt⟩

/-- Binary symplectic CNOT in control, target order. -/
def cnot (c t : Pauli) : Pauli × Pauli :=
  (⟨c.x, c.z ^^ t.z⟩, ⟨t.x ^^ c.x, t.z⟩)

/-- Arguments and output are in ancilla, partner order in both bases. -/
def step (b : Bool) (g : Post) (a t : Pauli) : Pauli × Pauli :=
  let (u,v) := if b then cnot a t else (cnot t a).swap
  (u.plus g.anc, v.plus g.tgt)

def propagate (b : Bool) : List Target → List Post → Pauli → (Target → Pauli) → (Target → Pauli)
  | e :: es, g :: gs, a, s =>
    let (u,v) := step b g a (s e)
    propagate b es gs u (fun t => if e = t then v else s t)
  | _, _, _, s => s

structure Run (es : List Target) where
  prep : Pauli
  gates : List Post
  width : gates.length = es.length
  ready : Bool → Pauli
  readout : Bool → Bool
  syndrome : Bool

namespace Run
variable {es : List Target}

def active (r : Run es) (b : Bool) : Active es :=
  ⟨r.prep.get b, r.gates.map (fun g => g.project b), by simp [r.width],
    fun f => (r.ready f).get b, r.readout⟩

def lift (b : Bool) (u : Active es) : Run es :=
  ⟨axis b u.prep, u.gates.map (Post.lift b), by simp [u.width],
    fun f => axis b (u.ready f), u.readout, false⟩

def weight (r : Run es) : Int :=
  bit r.prep.nonzero + (r.gates.map Post.charge).sum +
  bit (r.ready false).nonzero + bit (r.ready true).nonzero +
  bit (r.readout false) + bit (r.readout true) + bit r.syndrome

def initial (r : Run es) (d : Sharp.Slot → Pauli) : Target → Pauli
  | .data i => d i
  | .flag f => r.ready f

def output (r : Run es) (b : Bool) (d : Sharp.Slot → Pauli) :=
  propagate b es r.gates r.prep (r.initial d)

def observed (r : Run es) (b : Bool) (d : Sharp.Slot → Pauli) (f : Bool) :=
  ((r.output b d (.flag f)).get b ^^ r.readout f)

def quiet (r : Run es) (b : Bool) : Prop :=
  ∀ f, r.observed b (fun _ => clean) f = false

def spare (r : Run es) : Prop := r.ready true = clean ∧ r.readout true = false

end Run

/-- Opposite components on data partners are paid at the original
location, even when the same Post also contains an active error. -/
def hits (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point) (b : Bool) :
    List Target → List Post → List Hit
  | e :: es, g :: gs =>
    let tail := hits F atData b es gs
    match e with
    | .flag _ => tail
    | .data i =>
      match atData i with
      | none => tail
      | some p => if g.tgt.get (!b) then (F,p) :: tail else tail
  | _, _ => []

end TwoFlag.Chain.Clifford
