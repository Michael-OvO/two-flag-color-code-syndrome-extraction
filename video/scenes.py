"""Explainer video: two-flag syndrome extraction for 4.8.8 color codes.

Manim Community Edition.  Render from this directory, e.g.

    ../.venv/bin/manim -ql scenes.py S1Why
    ./render.sh            # all scenes at -qm, stitched into two_flag_explainer.mp4

Every number on screen is taken from the repository:
certify/results/certificate_summary.json, paper/values.tex, README.md or docs/.
The constants are collected in FACTS below, with their source.  Geometry and
check supports come from twoflag/codes.py and twoflag/analysis/geometry.py.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
from manim import (
    DOWN, LEFT, ORIGIN, RIGHT, UP, UL, UR, DL, DR, BOLD,
    AnimationGroup, Arrow, Circle, Create, Dot, FadeIn, FadeOut, GrowFromEdge,
    Indicate, LaggedStart, Line, MoveAlongPath, Polygon, Rectangle,
    ReplacementTransform, RoundedRectangle, Scene, Square, Star,
    SurroundingRectangle, Text, Transform, VGroup, Write, config, rate_functions,
)

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from twoflag.codes import get_code  # noqa: E402
from twoflag.analysis.geometry import patch_layout  # noqa: E402

# --------------------------------------------------------------------------- style
BG = "#0f1218"
INK = "#e8e6e3"
MUTED = "#8d96a8"
FAINT = "#3a4150"
RED = "#e5534b"      # color-code face colours
GREEN = "#57ab5a"
BLUE = "#539bf5"
FACE_COLORS = (RED, GREEN, BLUE)
ERR = "#ff6b5e"      # errors / faults
DATAERR = "#f0a35e"  # ordinary data errors
FLAG1 = "#e3b341"    # flag 1
FLAG2 = "#c297ff"    # flag 2
OK = "#6bd38f"
WARN = "#f2cc60"
FONT = "Helvetica Neue"

config.background_color = BG

# --------------------------------------------------------------------------- facts
# Source in brackets.  cert = certify/results/certificate_summary.json,
# val = paper/values.tex, gl = docs/GLOSSARY.md, bm = docs/block_method.md.
FACTS = dict(
    space="38,465,280",          # cert distances.*.space; val cert.space
    placements="954",            # README, gl
    labelled="2,970",            # val lists.placements.labelled
    admissible="1,908",          # val lists.placements.admissible
    orders="40,320",             # 8!, gl (Lehmer rank 0..40319)
    v5="794,880", v7="17,664", v9="14,592",          # cert counts
    p5="2.07", p7="0.046", p9="0.038",               # val cert.*.percent
    gap="3,072",                 # val cert.gap.n
    diff="777,216", diff5="269,760", diff6="507,456",  # val cert.diff.*
    keys9="187",                 # cert distances.9 max_distinct_nonzero_columns
    mitm9="50,422,494",          # val cert.9.mitmsets
    subsets9="100,608",          # bm section 3
    t_block9="1.18 s", t_plain9="419 s",  # val cert.9.t.block / t.plain (10 threads)
    speedup9="360",              # val cert.9.speedup
    sf_n="1,451,520",            # val ana.sf.n
    sf_hist=(115200, 688320, 648000, 0),          # val ana.sf.5.hist.{2,3,4}
    tf_hist=(1670400, 13962240, 22037760, 794880),  # val cert.5.minhist.{2,3,4}, cert.5.valid
    base_windows="7", base_n="21,000",           # val base.sf.*
    checker_lines="2,177",       # val cert.checker.lines
)
EXAMPLE_PI = (0, 6, 7, 2, 3, 1, 4, 5)   # val lists.example.pi
EXAMPLE_P = "12DDD1DDDD2D"             # val lists.example.placement
HOOK_POS = 7                           # paper Fig. columns: fault before CNOT position 7
EXTRA_DATA = (1, 9, 14)                # paper Fig. columns: data qubits of the bad set


def T(s, size=30, color=INK, weight="NORMAL", **kw):
    return Text(s, font=FONT, font_size=size, color=color, weight=weight, **kw)


# --------------------------------------------------------------------------- geometry
def three_colour(cycles):
    """A proper 3-colouring of the faces (faces sharing an edge differ)."""
    def edges(c):
        return {frozenset((c[i], c[(i + 1) % len(c)])) for i in range(len(c))}
    E = [edges(c) for c in cycles]
    n = len(cycles)
    adj = [[j for j in range(n) if j != i and E[i] & E[j]] for i in range(n)]
    order = sorted(range(n), key=lambda i: -len(adj[i]))
    col = {}

    def solve(k):
        if k == n:
            return True
        i = order[k]
        for c in range(3):
            if all(col.get(j) != c for j in adj[i]):
                col[i] = c
                if solve(k + 1):
                    return True
                del col[i]
        return False

    if not solve(0):  # fall back: never expected for these patches
        return [i % 3 for i in range(n)]
    return [col[i] for i in range(n)]


class Patch(VGroup):
    """The real distance-d patch, from twoflag.analysis.geometry."""

    def __init__(self, d, width=None, height=None, center=ORIGIN, labels=False,
                 dot_r=0.07, label_size=16, fill=0.42):
        super().__init__()
        lay = patch_layout(d)
        self.code = lay.code
        xy = np.array([[x, y, 0.0] for x, y in lay.xy])
        lo, hi = xy.min(0), xy.max(0)
        span = hi - lo
        s = min(width / span[0] if width else 1e9, height / span[1] if height else 1e9)
        self.pts = (xy - (lo + hi) / 2) * s + np.array(center)
        colours = three_colour(lay.face_cycles)
        self.faces = VGroup()
        for f, cyc in enumerate(lay.face_cycles):
            poly = Polygon(*[self.pts[q] for q in cyc], stroke_color=INK, stroke_width=1.5,
                           fill_color=FACE_COLORS[colours[f]], fill_opacity=fill)
            self.faces.add(poly)
        self.dots = VGroup(*[Dot(p, radius=dot_r, color=INK) for p in self.pts])
        self.labels = VGroup()
        if labels:
            c = np.array(center)
            for q, p in enumerate(self.pts):
                v = p - c
                v = v / (np.linalg.norm(v) + 1e-9)
                self.labels.add(T(str(q), label_size, MUTED).move_to(p + 0.22 * v))
        self.add(self.faces, self.dots, self.labels)

    def octagons(self):
        return [self.faces[r] for r in self.code.weight8]


# --------------------------------------------------------------------------- circuit
class Gadget(VGroup):
    """Ancilla wire, optional flag wires, and the CNOTs of a placement word."""

    def __init__(self, word, pi, x0=-0.5, x1=6.3, y_anc=0.0, flags=True, scale=1.0):
        super().__init__()
        self.word = word
        n = len(word)
        self.xs = np.linspace(x0, x1, n + 2)[1:-1]
        self.y_anc = y_anc
        self.y_f = {"1": y_anc + 0.75 * scale, "2": y_anc + 1.45 * scale}
        self.y_data = y_anc - 0.95 * scale
        self.anc = Line([x0, y_anc, 0], [x1, y_anc, 0], color=INK, stroke_width=3)
        self.anc_label = T("ancilla", 22, MUTED).next_to(self.anc, LEFT, buff=0.15)
        self.add(self.anc, self.anc_label)
        self.flag_wires = {}
        if flags:
            for k in "12":
                col = FLAG1 if k == "1" else FLAG2
                w = Line([x0, self.y_f[k], 0], [x1, self.y_f[k], 0], color=col, stroke_width=2.5)
                lab = T(f"flag {k}", 22, col).next_to(w, LEFT, buff=0.15)
                self.flag_wires[k] = VGroup(w, lab)
                self.add(self.flag_wires[k])
        self.cnots = VGroup()
        self.targets = []          # target mobject per position
        self.data_targets = {}     # g -> target
        g = 0
        r = 0.17 * scale
        for p, ch in enumerate(word):
            x = self.xs[p]
            ctrl = Dot([x, y_anc, 0], radius=0.07 * scale, color=INK)
            if ch == "D":
                ty = self.y_data
                tgt = VGroup(Circle(radius=0.24 * scale, color=INK, stroke_width=2,
                                    fill_color=BG, fill_opacity=1).move_to([x, ty, 0]),
                             T(str(pi[g]), int(22 * scale), INK).move_to([x, ty, 0]))
                line = Line([x, y_anc, 0], [x, ty + 0.24 * scale, 0], color=INK, stroke_width=2)
                self.data_targets[g] = tgt
                g += 1
            else:
                ty = self.y_f[ch]
                col = FLAG1 if ch == "1" else FLAG2
                circ = Circle(radius=r, color=col, stroke_width=2.5, fill_color=BG,
                              fill_opacity=1).move_to([x, ty, 0])
                plus = VGroup(Line([x - r, ty, 0], [x + r, ty, 0], color=col, stroke_width=2.5),
                              Line([x, ty - r, 0], [x, ty + r, 0], color=col, stroke_width=2.5))
                tgt = VGroup(circ, plus)
                line = Line([x, y_anc, 0], [x, ty - r, 0], color=INK, stroke_width=2)
            cn = VGroup(line, ctrl, tgt)
            self.cnots.add(cn)
            self.targets.append(tgt)
        self.add(self.cnots)
        # flag windows as shaded bands on the ancilla wire
        self.windows = VGroup()
        if flags:
            for k in "12":
                ps = [p for p, ch in enumerate(word) if ch == k]
                if len(ps) == 2:
                    col = FLAG1 if k == "1" else FLAG2
                    off = 0.09 if k == "1" else -0.09
                    band = Rectangle(width=self.xs[ps[1]] - self.xs[ps[0]], height=0.16,
                                     stroke_width=0, fill_color=col, fill_opacity=0.35)
                    band.move_to([(self.xs[ps[0]] + self.xs[ps[1]]) / 2, y_anc + off, 0])
                    self.windows.add(band)
        self.pos_labels = VGroup(*[T(str(p), 16, MUTED).move_to([self.xs[p], self.y_data - 0.5 * scale, 0])
                                   for p in range(n)])

    def gap_x(self, p):
        """x coordinate just before CNOT position p."""
        return (self.xs[p - 1] + self.xs[p]) / 2 if p > 0 else self.xs[0] - 0.35


# --------------------------------------------------------------------------- base scene
class Explainer(Scene):
    caption = None

    def chapter(self, num, title):
        tag = T(f"{num}", 26, MUTED, weight=BOLD)
        name = T(title, 26, INK, weight=BOLD)
        grp = VGroup(tag, name).arrange(RIGHT, buff=0.25).to_corner(UL, buff=0.4)
        rule = Line(grp.get_left() + DOWN * 0.3, grp.get_left() + DOWN * 0.3 + RIGHT * 13.2,
                    color=FAINT, stroke_width=1.5)
        self.play(FadeIn(grp, shift=RIGHT * 0.2), Create(rule), run_time=0.8)
        self.header = VGroup(grp, rule)
        return self.header

    def say(self, text, hold=3.0, size=26):
        new = T(text, size, INK, line_spacing=0.8)
        if new.width > 12.8:
            new.scale_to_fit_width(12.8)
        new.to_edge(DOWN, buff=0.35)
        if self.caption is None:
            self.play(FadeIn(new, shift=UP * 0.1), run_time=0.5)
        else:
            self.play(FadeOut(self.caption, run_time=0.3), FadeIn(new, shift=UP * 0.1, run_time=0.5))
        self.caption = new
        if hold:
            self.wait(hold)

    def unsay(self):
        if self.caption is not None:
            self.play(FadeOut(self.caption), run_time=0.3)
            self.caption = None

    def clear_all(self, keep_header=False):
        mobs = [m for m in self.mobjects if not (keep_header and m in getattr(self, "header", VGroup()))]
        if mobs:
            self.play(*[FadeOut(m) for m in mobs], run_time=0.6)
        self.caption = None


def fault_star(point, r=0.17):
    return Star(n=7, outer_radius=r, inner_radius=r * 0.45, color=ERR, fill_opacity=1,
                stroke_width=0).move_to(point)


def flip_badge(point, color):
    box = RoundedRectangle(corner_radius=0.08, width=0.42, height=0.36, stroke_width=0,
                           fill_color=color, fill_opacity=1).move_to(point)
    return VGroup(box, T("1", 20, BG, weight=BOLD).move_to(point))


# =========================================================================== scenes
class S1Why(Explainer):
    def construct(self):
        title = T("Two flags are enough", 64, INK, weight=BOLD)
        sub = T("Distance-preserving syndrome extraction for 4.8.8 color codes", 30, MUTED)
        sub2 = T("an explainer for the certified classification at d = 5, 7, 9", 24, MUTED)
        VGroup(title, sub, sub2).arrange(DOWN, buff=0.35)
        self.play(Write(title), run_time=1.5)
        self.play(FadeIn(sub, shift=UP * 0.2), FadeIn(sub2, shift=UP * 0.2))
        self.wait(2.5)
        self.play(FadeOut(VGroup(title, sub, sub2)))

        self.chapter("1", "Why measuring a check is risky")
        xs = np.linspace(-4.5, 4.5, 9)
        data = VGroup(*[Circle(radius=0.28, color=INK, stroke_width=2.5).move_to([x, 1.4, 0]) for x in xs])
        dlab = T("data qubits", 24, MUTED).next_to(data, UP, buff=0.3)
        self.play(LaggedStart(*[Create(c) for c in data], lag_ratio=0.08), FadeIn(dlab))
        self.say("A logical qubit is stored redundantly, spread over many physical data qubits.", 2.5)

        chk = VGroup(*data[2:6])
        brace = SurroundingRectangle(chk, color=GREEN, buff=0.15, corner_radius=0.15)
        blab = T("check: parity of these qubits", 22, GREEN).next_to(brace, DOWN, buff=0.15)
        self.play(Create(brace), FadeIn(blab))
        self.say("Errors are found by measuring checks (stabilizers):\n"
                 "parities of small groups of data qubits. Parity 1 means an error nearby.", 3.5)

        anc = Circle(radius=0.28, color=WARN, stroke_width=3, fill_color=WARN, fill_opacity=0.15).move_to([-0.5, -1.2, 0])
        alab = T("ancilla", 22, WARN).next_to(anc, LEFT, buff=0.2)
        self.play(FadeOut(blab), Create(anc), FadeIn(alab))
        lines = VGroup()
        for c in chk:
            ln = Line(anc.get_center(), c.get_center(), color=INK, stroke_width=2.5)
            ln.put_start_and_end_on(anc.get_center() + 0.28 * ln.get_unit_vector(),
                                    c.get_center() - 0.28 * ln.get_unit_vector())
            lines.add(ln)
        self.say("The check is measured by a small circuit: one ancilla qubit,\n"
                 "a CNOT gate with each data qubit in turn, then a measurement.", 0)
        for ln in lines:
            self.play(Create(ln), run_time=0.45)
            self.play(Indicate(ln, color=WARN, scale_factor=1.0), run_time=0.35)
        self.wait(1.5)

        star = fault_star(anc.get_center() + RIGHT * 0.45 + UP * 0.25, 0.22)
        self.play(FadeIn(star, scale=2.0))
        hit = [data[4], data[5]]
        self.play(*[c.animate.set_fill(ERR, 0.8).set_stroke(ERR) for c in hit],
                  *[lines[i].animate.set_color(ERR) for i in (2, 3)], run_time=1.0)
        self.say("But the circuit is made of the same noisy parts. One fault on the ancilla\n"
                 "can spread to several data qubits: the check creates the errors it should detect.", 4.0)

        self.clear_all(keep_header=True)
        l1 = T("Distance d", 40, INK, weight=BOLD)
        l2 = T("an undetected logical error needs at least d faults", 30, MUTED)
        l3 = T("Goal: keep this true when the check circuits themselves are noisy,", 30, INK)
        l4 = T("using as few extra qubits as possible.", 30, INK)
        grp = VGroup(l1, l2, l3, l4).arrange(DOWN, buff=0.35).shift(UP * 0.5)
        l3.shift(DOWN * 0.3)
        l4.shift(DOWN * 0.3)
        self.play(FadeIn(l1), FadeIn(l2, shift=UP * 0.1))
        self.wait(1.5)
        self.play(FadeIn(l3, shift=UP * 0.1), FadeIn(l4, shift=UP * 0.1))
        self.say("Our question: how cheaply can the weight-8 checks of the 4.8.8 color code\n"
                 "be measured without losing any distance?", 4.0)
        self.clear_all()


class S2ColorCode(Explainer):
    def construct(self):
        self.chapter("2", "The 4.8.8 color code and the hook error")
        patch = Patch(5, height=4.6, center=[0, 0.35, 0], labels=True)
        self.play(LaggedStart(*[FadeIn(f) for f in patch.faces], lag_ratio=0.08), run_time=1.8)
        self.play(FadeIn(patch.dots), FadeIn(patch.labels))
        self.say("The distance-5 patch, drawn from the repository's check supports (twoflag/codes.py).\n"
                 "Qubits sit on vertices; every face is both an X-type and a Z-type check.", 4.0)
        octa = patch.faces[patch.code.weight8[0]]
        stats = VGroup(T("d = 5", 30, INK, weight=BOLD), T("17 qubits", 26, MUTED),
                       T("8 faces", 26, MUTED), T("1 octagon", 26, MUTED)).arrange(DOWN, aligned_edge=LEFT, buff=0.2)
        stats.to_edge(RIGHT, buff=0.9).shift(UP * 0.5)
        self.play(FadeIn(stats, shift=LEFT * 0.2))
        self.play(octa.animate.set_stroke(WARN, width=6), run_time=0.8)
        self.say("Squares (and half-octagons on the boundary) are weight-4 checks.\n"
                 "The octagon is a weight-8 check: that is where the trouble is.", 3.5)

        # D5, D7, D9 side by side
        p5 = Patch(5, width=2.6, center=[-4.6, 0.4, 0], dot_r=0.045, fill=0.45)
        p7 = Patch(7, height=3.2, center=[-0.4, 0.4, 0], dot_r=0.04, fill=0.45)
        p9 = Patch(9, height=3.6, center=[4.3, 0.4, 0], dot_r=0.035, fill=0.45)
        for p in (p5, p7, p9):
            for o in p.octagons():
                o.set_stroke(WARN, width=3.5)
        labs = VGroup(
            T("D5: 17 qubits, 1 octagon", 22, MUTED).next_to(p5, DOWN, buff=0.35),
            T("D7: 31 qubits, 3 octagons", 22, MUTED).next_to(p7, DOWN, buff=0.35),
            T("D9: 49 qubits, 6 octagons", 22, MUTED).next_to(p9, DOWN, buff=0.35),
        )
        labs.align_to(labs[2], DOWN)
        self.play(FadeOut(stats), ReplacementTransform(patch, p5), run_time=1.2)
        self.play(FadeIn(p7), FadeIn(p9), FadeIn(labs))
        self.say("We study the patches of distance 5, 7 and 9 (octagons outlined).\n"
                 "They use few qubits for their distance; the price is the weight-8 checks.", 4.0)
        self.play(FadeOut(VGroup(p5, p7, p9, labs)))

        # hook error on D5, plain (flag-free) gadget
        patch = Patch(5, width=4.5, center=[-4.6, 0.2, 0], labels=True, label_size=14)
        oct_row = patch.code.weight8[0]
        support = patch.code.checks[oct_row]
        self.play(FadeIn(patch))
        loc = VGroup()
        for i, q in enumerate(support):
            loc.add(T(str(i), 18, WARN, weight=BOLD).move_to(patch.labels[q].get_center()))
        g = Gadget("D" * 8, EXAMPLE_PI, x0=-0.6, x1=6.5, y_anc=0.6, flags=False)
        glab = T("weight-8 check, data CNOTs in the order π = 0 6 7 2 3 1 4 5", 22, MUTED)
        glab.next_to(g, UP, buff=0.5).align_to(g.anc, LEFT)
        self.play(Create(g.anc), FadeIn(g.anc_label), FadeIn(glab))
        self.play(LaggedStart(*[FadeIn(c) for c in g.cnots], lag_ratio=0.12), run_time=1.6)
        # show local labels on the octagon briefly
        self.play(*[FadeOut(patch.labels[q]) for q in support], FadeIn(loc))
        self.say("The circuit touches the eight qubits of the octagon one at a time.\n"
                 "Numbers in the circles are local labels 0 to 7 of the octagon.", 3.5)
        self.play(FadeOut(loc), *[FadeIn(patch.labels[q]) for q in support])

        star = fault_star([g.gap_x(4), g.y_anc, 0])
        self.play(FadeIn(star, scale=2.5))
        tracer = Dot([g.gap_x(4), g.y_anc, 0], radius=0.09, color=ERR)
        self.add(tracer)
        hook_q = [support[EXAMPLE_PI[k]] for k in range(4, 8)]
        anims = []
        for k in range(4, 8):
            x = g.xs[k]
            self.play(tracer.animate.move_to([x, g.y_anc, 0]), run_time=0.35, rate_func=rate_functions.linear)
            q = support[EXAMPLE_PI[k]]
            self.play(g.data_targets[k][0].animate.set_fill(ERR, 0.9).set_stroke(ERR),
                      patch.dots[q].animate.set_color(ERR).scale(1.8), run_time=0.35)
        self.play(FadeOut(tracer))
        self.say("One X fault on the ancilla before the 5th CNOT is copied onto all four\n"
                 "later data qubits. One fault, four data errors: a hook error.", 4.0)
        self.say("On a weight-w check a single hook can leave up to w/2 data errors.\n"
                 "For an octagon that is 4: what a distance-5 code expects from 4 faults.", 4.0)

        extra = VGroup(*[fault_star(patch.pts[q], 0.15).set_color(DATAERR) for q in EXTRA_DATA])
        self.play(LaggedStart(*[FadeIn(s, scale=2) for s in extra], lag_ratio=0.3))
        self.say("Add three ordinary data errors (qubits 1, 9, 14). Qubit 9 is hit twice and cancels.\n"
                 "What remains, on qubits 1, 3, 6, 10, 14, has zero syndrome and odd weight.", 4.5)
        final = sorted(set(hook_q) ^ set(EXTRA_DATA))
        rings = VGroup(*[Circle(radius=0.2, color=ERR, stroke_width=4).move_to(patch.pts[q]) for q in final])
        self.play(FadeOut(extra), *[patch.dots[q].animate.set_color(INK).scale(1 / 1.8) for q in hook_q])
        self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.15))
        verdict = T("1 fault + 3 data errors = undetected logical error.   4 < 5.", 28, ERR, weight=BOLD)
        verdict.move_to([2.9, -1.8, 0])
        if verdict.width > 7.4:
            verdict.scale_to_fit_width(7.4)
        self.play(FadeIn(verdict, shift=UP * 0.1))
        self.say("Four faults break a distance-5 code. Without help, the octagon check\n"
                 "destroys the distance it was supposed to protect.", 4.0)
        self.clear_all()


class S3Flags(Explainer):
    def construct(self):
        self.chapter("3", "Flags, and the space of schedules")
        patch = Patch(5, width=3.5, center=[-5.1, -0.1, 0], labels=True, label_size=13)
        support = patch.code.checks[patch.code.weight8[0]]
        g = Gadget(EXAMPLE_P, EXAMPLE_PI, x0=-1.6, x1=6.5, y_anc=-0.2)
        self.play(FadeIn(patch), Create(g.anc), FadeIn(g.anc_label))
        self.play(*[Create(v[0]) for v in g.flag_wires.values()],
                  *[FadeIn(v[1]) for v in g.flag_wires.values()])
        self.play(LaggedStart(*[FadeIn(c) for c in g.cnots], lag_ratio=0.1), FadeIn(g.pos_labels), run_time=2.0)
        self.say("A flag is an extra qubit coupled to the ancilla by two CNOTs.\n"
                 "Here: one ancilla and two flags, 12 CNOTs in all (positions 0 to 11).", 4.0)
        self.play(FadeIn(g.windows))
        self.bring_to_back(g.windows)
        self.say("Each flag's window is the stretch between its two CNOTs (shaded).\n"
                 "An ancilla X fault inside a window reaches only one of the two CNOTs: that flag flips.", 4.5)

        star = fault_star([g.gap_x(HOOK_POS), g.y_anc, 0])
        self.play(FadeIn(star, scale=2.5))
        tracer = Dot([g.gap_x(HOOK_POS), g.y_anc, 0], radius=0.09, color=ERR)
        self.add(tracer)
        data_idx = {p: sum(1 for c in EXAMPLE_P[:p] if c == "D") for p in range(12)}
        badge = None
        for p in range(HOOK_POS, 12):
            self.play(tracer.animate.move_to([g.xs[p], g.y_anc, 0]), run_time=0.3, rate_func=rate_functions.linear)
            ch = EXAMPLE_P[p]
            if ch == "D":
                k = data_idx[p]
                q = support[EXAMPLE_PI[k]]
                self.play(g.targets[p][0].animate.set_fill(ERR, 0.9).set_stroke(ERR),
                          patch.dots[q].animate.set_color(ERR).scale(1.8), run_time=0.3)
            else:
                badge = flip_badge([g.xs[-1] + 0.65, g.y_f[ch], 0], FLAG2)
                self.play(Indicate(g.targets[p], color=FLAG2, scale_factor=1.5), FadeIn(badge, scale=1.5), run_time=0.6)
        self.play(FadeOut(tracer))
        self.say("The fault before CNOT 7 again copies onto four data qubits, but it sits inside\n"
                 "flag 2's window, so flag 2 reads 1. The decoder now knows a hook happened.", 4.5)
        self.say("To stay hidden, the adversary must also flip flag 2's readout. The bad set from before\n"
                 "now needs 5 faults, not 4. For this schedule, 5 is the minimum: d = 5 survives.", 4.5)
        self.play(FadeOut(VGroup(patch, g, g.windows, g.pos_labels, star, badge)))

        # schedules = placement x order
        word = VGroup()
        for ch in EXAMPLE_P:
            col = INK if ch == "D" else (FLAG1 if ch == "1" else FLAG2)
            box = Square(side_length=0.62, stroke_color=col, stroke_width=2.5)
            word.add(VGroup(box, T(ch, 28, col, weight=BOLD).move_to(box)))
        word.arrange(RIGHT, buff=0.1).move_to([0.6, 1.9, 0])
        wl = T("placement P", 26, MUTED).next_to(word, LEFT, buff=0.4)
        perm = VGroup()
        for v in EXAMPLE_PI:
            c = Circle(radius=0.3, color=INK, stroke_width=2.5)
            perm.add(VGroup(c, T(str(v), 26, INK).move_to(c)))
        perm.arrange(RIGHT, buff=0.18).move_to([0.6, 0.8, 0])
        pl = T("data order π", 26, MUTED).next_to(perm, LEFT, buff=0.4)
        pl.align_to(wl, RIGHT)
        self.play(FadeIn(wl), LaggedStart(*[FadeIn(b) for b in word], lag_ratio=0.06))
        self.play(FadeIn(pl), LaggedStart(*[FadeIn(b) for b in perm], lag_ratio=0.06))
        self.say("A schedule is a pair: a placement P (where the four flag CNOTs go among the eight\n"
                 "data CNOTs) and an order π of the data CNOTs. The same schedule is used on every octagon.", 4.5)

        rows = VGroup(
            T("placements:  C(12,4) · C(4,2) = 2,970", 28, INK),
            T("each flag window must contain a data CNOT  →  1,908", 28, INK),
            T("swapping the two flag names changes nothing  →  954", 28, INK),
            T("data orders:  8!  =  40,320", 28, INK),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.28).move_to([0, -1.05, 0])
        for r in rows:
            self.play(FadeIn(r, shift=UP * 0.1), run_time=0.6)
            self.wait(0.6)
        total = T("954 × 40,320  =  38,465,280 schedules", 38, WARN, weight=BOLD).move_to([0, -1.1, 0])
        self.play(FadeOut(rows), FadeIn(total, scale=1.1))
        self.say("Which of these 38,465,280 schedules preserve the distance at d = 5, 7 and 9?\n"
                 "We decide every single one, and we certify the answer.", 4.5)
        self.clear_all()


class S4Columns(Explainer):
    def construct(self):
        self.chapter("4", "Distance as a combinatorial question")
        self.say("Model: one noisy round of all check circuits, then a perfect readout.\n"
                 "Each possible fault is a column: its effect on parity, syndrome, and flags.", 4.0)

        code = get_code(5)
        n = code.n
        oct_row = code.weight8[0]
        support = code.checks[oct_row]
        w4 = list(code.weight4)
        n_syn = code.r
        n_flag = len(w4) + 2
        nrows = 1 + n_syn + n_flag

        def key_data(qs):
            m = sum(1 << q for q in qs)
            par = len(qs) % 2
            syn = [(code.syndrome(m) >> r) & 1 for r in range(n_syn)]
            return [par] + syn + [0] * n_flag

        hook_q = [support[EXAMPLE_PI[k]] for k in range(4, 8)]
        k_g = key_data(hook_q)
        k_g[1 + n_syn + len(w4) + 1] = 1          # flag 2 of the octagon flips
        k_f = [0] * nrows
        k_f[1 + n_syn + len(w4) + 1] = 1          # flag 2 readout flipped
        cols = [("g", "ancilla X\nbefore CNOT 7", k_g, ERR),
                ("f", "flag 2\nreadout", k_f, FLAG2),
                ("q1", "data X", key_data([1]), DATAERR),
                ("q9", "data X", key_data([9]), DATAERR),
                ("q14", "data X", key_data([14]), DATAERR)]
        total = [0] * nrows
        for _, _, k, _ in cols:
            total = [a ^ b for a, b in zip(total, k)]
        assert total == [1] + [0] * (nrows - 1), "example bad set must XOR to parity 1"

        cell = 0.2
        x0, y0 = -1.6, 2.35

        def ypos(i):
            gap = 0.12 * ((i >= 1) + (i >= 1 + n_syn))
            return y0 - i * cell - gap

        def column_mob(bits, x, color):
            g = VGroup()
            for i, b in enumerate(bits):
                sq = Square(side_length=cell * 0.86, stroke_color=FAINT, stroke_width=1.2,
                            fill_color=color if b else BG, fill_opacity=1 if b else 0)
                sq.move_to([x, ypos(i), 0])
                g.add(sq)
            return g

        lab_par = T("parity", 20, WARN).move_to([x0 - 1.6, ypos(0), 0])
        lab_syn = T(f"syndrome\n({n_syn} checks)", 20, MUTED).move_to([x0 - 1.6, (ypos(1) + ypos(n_syn)) / 2, 0])
        lab_flag = T(f"flags\n({n_flag})", 20, MUTED).move_to([x0 - 1.6, (ypos(1 + n_syn) + ypos(nrows - 1)) / 2, 0])
        self.play(FadeIn(VGroup(lab_par, lab_syn, lab_flag)))

        mobs = []
        captions = [
            "g: an X fault on the ancilla before CNOT 7. It leaves the hook on 4 data qubits\n"
            "(even weight, so parity 0), some syndrome bits, and it flips flag 2.",
            "f: flag 2's measurement is flipped. Only that one flag bit.",
            "q1, q9, q14: ordinary X errors on data qubits. Each has parity 1 and its own syndrome.",
        ]
        for j, (name, desc, bits, color) in enumerate(cols):
            x = x0 + j * 0.95
            cm = column_mob(bits, x, color)
            head = T(name, 22, color, weight=BOLD).move_to([x, y0 + 0.42, 0])
            mobs.append(VGroup(cm, head))
            self.play(FadeIn(head), LaggedStart(*[FadeIn(s) for s in cm], lag_ratio=0.02), run_time=0.9)
            if j == 0:
                self.say(captions[0], 3.5)
            elif j == 1:
                self.say(captions[1], 2.5)
            elif j == 4:
                self.say(captions[2], 3.0)
        xs = x0 + 5 * 0.95 + 0.35
        sum_col = column_mob(total, xs + 0.55, WARN)
        sum_head = T("XOR", 22, WARN, weight=BOLD).move_to([xs + 0.55, y0 + 0.42, 0])
        eq = T("=", 26, INK, weight=BOLD).move_to([xs, y0 + 0.42, 0])
        self.play(FadeIn(eq), FadeIn(sum_head))
        self.play(LaggedStart(*[FadeIn(s) for s in sum_col], lag_ratio=0.03), run_time=1.2)
        self.play(Indicate(sum_col[0], color=WARN, scale_factor=1.6))
        self.say("XOR the five columns: syndrome 0, flags 0, parity 1. Nothing is detected,\n"
                 "yet the logical qubit is flipped. Such a set of faults is a bad set.", 4.5)

        table = VGroup(*mobs, eq, sum_col, sum_head, lab_par, lab_syn, lab_flag)
        self.play(table.animate.scale(0.75).to_edge(LEFT, buff=0.5).shift(DOWN * 0.1))
        def block(head, *lines):
            body = VGroup(*[T(x, 24, INK) for x in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
            grp = VGroup(T(head, 28, WARN, weight=BOLD), body).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
            body.shift(RIGHT * 0.3)
            return grp
        defs = VGroup(
            block("bad set", "faults whose keys XOR to", "(parity 1 | syndrome 0 | flags 0)"),
            block("w*(S)", "size of the smallest bad set of schedule S"),
            block("valid at d", "w*(S) ≥ d    (always w* ≤ d: d data errors",
                  "along a logical operator form a bad set)"),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.35)
        defs.move_to([3.35, 0.35, 0])
        self.play(LaggedStart(*[FadeIn(m, shift=LEFT * 0.1) for m in defs], lag_ratio=0.15), run_time=2.5)
        self.say("A schedule preserves distance d exactly when no bad set has fewer than d faults.\n"
                 "For our example schedule the smallest bad set has 5 faults: valid at d = 5.", 5.0)
        self.say("This is a purely combinatorial question about bit vectors, proved equal to the\n"
                 "one-round fault distance of the physical circuit.", 4.0)
        self.clear_all()


class S5Search(Explainer):
    def construct(self):
        self.chapter("5", "How we search: two exact methods")
        # brute force
        l1 = T("At d = 9 a schedule has up to 187 distinct fault keys.", 30, INK)
        l2 = T("A bad set has at most 8 of them.", 30, INK)
        l3 = T("Try every set of ≤ 8 keys, for each of 38,465,280 schedules?", 30, INK)
        bf = VGroup(l1, l2, l3).arrange(DOWN, buff=0.3).shift(UP * 1.0)
        for m in bf:
            self.play(FadeIn(m, shift=UP * 0.1), run_time=0.6)
            self.wait(0.6)
        no = T("hopeless", 40, ERR, weight=BOLD).next_to(bf, DOWN, buff=0.5)
        self.play(FadeIn(no, scale=1.3))
        self.say("Brute force over all small fault sets is far out of reach.\n"
                 "Two ideas make an exact answer cheap.", 3.0)
        self.play(FadeOut(VGroup(bf, no)))

        # meet in the middle
        title = T("Plain search: meet in the middle", 30, WARN, weight=BOLD).move_to([0, 2.6, 0])
        self.play(FadeIn(title))
        rng = np.random.default_rng(7)
        left = VGroup(*[Rectangle(width=1.6, height=0.16, stroke_width=0, fill_color=BLUE,
                                  fill_opacity=0.25 + 0.6 * rng.random()) for _ in range(14)]).arrange(DOWN, buff=0.07)
        right = VGroup(*[Rectangle(width=1.6, height=0.16, stroke_width=0, fill_color=GREEN,
                                   fill_opacity=0.25 + 0.6 * rng.random()) for _ in range(14)]).arrange(DOWN, buff=0.07)
        left.move_to([-4.6, -0.1, 0])
        right.move_to([4.6, -0.1, 0])
        ll = T("half A: ≤ 4 faults", 24, BLUE).next_to(left, UP, buff=0.2)
        rl = T("half B: ≤ 4 faults", 24, GREEN).next_to(right, UP, buff=0.2)
        eq = T("key(A)  =  key(B) ⊕ (1 | 0 | 0)", 28, INK).move_to([0, 1.2, 0])
        self.play(FadeIn(left), FadeIn(right), FadeIn(ll), FadeIn(rl))
        self.play(Write(eq), run_time=1.2)
        link = Line(left[5].get_right(), right[9].get_left(), color=WARN, stroke_width=4)
        self.play(Create(link), left[5].animate.set_fill(WARN, 1), right[9].animate.set_fill(WARN, 1))
        self.say("Split a bad set of ≤ 8 faults into two halves of ≤ 4. List every half-set once,\n"
                 "store the keys in a table, and look for two halves that meet.", 4.5)
        num = T("50,422,494 half-sets per schedule at d = 9", 28, MUTED).move_to([0, -1.9, 0])
        self.play(FadeIn(num))
        self.say("The plain search knows nothing about circuits or gadgets: only keys and XOR.\n"
                 "Simple to trust, but slow at d = 9.", 3.5)
        self.play(FadeOut(VGroup(title, left, right, ll, rl, eq, link, num)))

        # block method
        title = T("Block method: local tables, then a small search", 30, WARN, weight=BOLD).move_to([0, 2.6, 0])
        self.play(FadeIn(title))
        p9 = Patch(9, height=3.3, center=[-4.4, -0.1, 0], dot_r=0.03, fill=0.3)
        for o in p9.octagons():
            o.set_stroke(WARN, width=4).set_fill(opacity=0.75)
        self.play(FadeIn(p9))
        self.say("Each check circuit (gadget) is a block of faults. Its flag bits are private:\n"
                 "only faults of that same gadget can touch them.", 4.0)
        # funnel for one block
        box = RoundedRectangle(corner_radius=0.12, width=2.4, height=1.0, stroke_color=WARN, stroke_width=2.5)
        box.move_to([-0.9, 0.9, 0])
        btxt = T("2¹⁴ subsets of one\noctagon gadget", 18, INK).move_to(box)
        steps = VGroup(
            T("keep: flag-neutral (no flag bit left)", 22, INK),
            T("keep: the cheapest set for each XOR value", 22, INK),
            T("drop: if data errors alone do it as cheaply", 22, INK),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.18).next_to(box, RIGHT, buff=0.35)
        if steps.get_right()[0] > config.frame_width / 2 - 0.3:
            steps.scale_to_fit_width(config.frame_width / 2 - 0.3 - steps.get_left()[0], about_edge=LEFT)
        opt = T("→ the gadget's options", 24, OK, weight=BOLD).next_to(steps, DOWN, buff=0.3).align_to(steps, LEFT)
        self.play(Create(box), FadeIn(btxt))
        self.play(LaggedStart(*[FadeIn(s, shift=LEFT * 0.1) for s in steps], lag_ratio=0.4), run_time=1.8)
        self.play(FadeIn(opt))
        self.say("So the part of a bad set inside each gadget must already be flag-neutral.\n"
                 "Each gadget gets a short table of options.", 3.5)
        # DFS tree
        tree = VGroup()
        root = Dot([0.6, -0.9, 0], color=INK)
        tree.add(root)
        kids = []
        for i, dx in enumerate((-1.6, 0.0, 1.6)):
            k = Dot([0.6 + dx, -1.6, 0], color=OK if i != 1 else INK)
            tree.add(Line(root.get_center(), k.get_center(), color=MUTED, stroke_width=2), k)
            kids.append(k)
        for k in kids:
            for dx in (-0.45, 0.45):
                kk = Dot(k.get_center() + np.array([dx, -0.6, 0]), radius=0.06, color=MUTED)
                tree.add(Line(k.get_center(), kk.get_center(), color=FAINT, stroke_width=1.5), kk)
        tl = T("depth-first search:\nat most one option per gadget,\ntotal ≤ W = 8, then finish with\na table of data-error costs",
               20, MUTED, line_spacing=0.8).next_to(tree, RIGHT, buff=0.4)
        self.play(Create(tree), FadeIn(tl), run_time=1.5)
        self.say("A depth-first search combines at most one option per gadget within the budget\n"
                 "and asks a precomputed table how many data errors finish the job.", 4.0)
        cost = T("100,608 subsets per D9 schedule;  D9 valid list: 1.18 s (block)  vs  419 s (plain)",
                 22, WARN).move_to([0, -2.55, 0])
        if cost.width > 12.6:
            cost.scale_to_fit_width(12.6)
        self.play(FadeIn(cost))
        self.say("Both methods are exact. The block method is about 360 times faster at d = 9\n"
                 "(timings on 10 threads, from the certificate).", 3.5)
        self.play(FadeOut(VGroup(title, p9, box, btxt, steps, opt, tree, tl, cost)))

        # architecture
        def node(txt, col, w=3.2, h=1.3):
            r = RoundedRectangle(corner_radius=0.15, width=w, height=h, stroke_color=col, stroke_width=3)
            return VGroup(r, T(txt, 22, INK, line_spacing=0.8).move_to(r))
        gen = node("generator\n(twoflag, untrusted)", MUTED, w=3.0).move_to([-5.0, 0.7, 0])
        chk = node("checker\ncertcheck (trusted)", OK, w=3.4).move_to([0.0, 0.7, 0])
        out = node("certificate\ncertified: true", WARN, w=3.0).move_to([5.0, 0.7, 0])
        a1 = Arrow(gen.get_right(), chk.get_left(), color=INK, buff=0.1)
        a2 = Arrow(chk.get_right(), out.get_left(), color=INK, buff=0.1)
        s1 = T("one line per schedule:\n“V” or a bad set", 18, MUTED).move_to([-2.6, -0.4, 0])
        rules = VGroup(
            T("bad set claimed  →  XOR its keys and check", 22, INK),
            T("“valid” claimed  →  block method  AND  plain search, must agree", 22, INK),
            T("coverage  →  all 38,465,280 lines, 0 missing, 0 duplicated", 22, INK),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to([0.3, -1.55, 0])
        self.play(FadeIn(gen), GrowFromEdge(a1, LEFT), FadeIn(s1), FadeIn(chk))
        self.say("Two methods, one certificate. A fast program proposes a verdict for every schedule;\n"
                 "it is not trusted. The checker shares no code with it.", 4.0)
        self.play(LaggedStart(*[FadeIn(r, shift=UP * 0.1) for r in rules], lag_ratio=0.5), run_time=2.0)
        self.play(GrowFromEdge(a2, LEFT), FadeIn(out))
        self.say("Every invalid schedule comes with an explicit bad set that is checked by XOR.\n"
                 "Every valid one is proved by both methods, and they agree on all of them.", 5.0)
        self.clear_all()


class S6Results(Explainer):
    def construct(self):
        self.chapter("6", "Results")
        data = [("all schedules", 38465280, FACTS["space"], "", MUTED),
                ("valid at d = 5", 794880, FACTS["v5"], FACTS["p5"] + " %", RED),
                ("valid at d = 7", 17664, FACTS["v7"], FACTS["p7"] + " %", GREEN),
                ("valid at d = 9", 14592, FACTS["v9"], FACTS["p9"] + " %", BLUE)]
        x_left, maxw = -2.2, 7.0
        lmax = np.log10(38465280)
        bars = VGroup()
        for i, (name, v, s, pct, col) in enumerate(data):
            y = 1.7 - i * 0.95
            w = maxw * np.log10(v) / lmax
            bar = Rectangle(width=w, height=0.55, stroke_width=0, fill_color=col, fill_opacity=0.85)
            bar.move_to([x_left + w / 2, y, 0])
            lab = T(name, 24, INK).next_to([x_left, y, 0], LEFT, buff=0.3)
            num = T(s + ("   " + pct if pct else ""), 22, INK, weight=BOLD).next_to(bar, RIGHT, buff=0.2)
            bars.add(VGroup(lab, bar, num))
        scale_note = T("bar length: log scale", 18, MUTED).move_to([x_left + 3.5, -1.85, 0])
        for b in bars:
            self.play(FadeIn(b[0]), GrowFromEdge(b[1], LEFT), run_time=0.8)
            self.play(FadeIn(b[2]), run_time=0.4)
        self.play(FadeIn(scale_note))
        self.say("Certified: 794,880 schedules preserve d = 5, 17,664 preserve d = 7, 14,592 preserve d = 9.\n"
                 "Two flags per octagon are enough, at all three distances. Valid schedules are rare.", 5.0)
        self.play(FadeOut(VGroup(bars, scale_note)))

        # nesting
        c5 = Circle(radius=2.3, color=RED, fill_opacity=0.12, stroke_width=3).move_to([-3.3, 0.0, 0])
        c7 = Circle(radius=1.3, color=GREEN, fill_opacity=0.15, stroke_width=3).move_to([-3.0, -0.35, 0])
        c9 = Circle(radius=0.95, color=BLUE, fill_opacity=0.2, stroke_width=3).move_to([-2.9, -0.55, 0])
        l5 = T("V5", 26, RED, weight=BOLD).move_to(c5.get_top() + DOWN * 0.45)
        l7 = T("V7", 24, GREEN, weight=BOLD).move_to(c7.get_top() + DOWN * 0.22)
        l9 = T("V9", 24, BLUE, weight=BOLD).move_to(c9.get_center())
        self.play(Create(c5), FadeIn(l5))
        self.play(Create(c7), FadeIn(l7))
        self.play(Create(c9), FadeIn(l9))
        txt = VGroup(
            T("V9 ⊂ V7 ⊂ V5", 30, INK, weight=BOLD),
            T("V7 ∖ V9:  3,072 schedules", 26, GREEN),
            T("each has w* = 8 at d = 9, exactly", 24, INK),
            T("they miss distance 9 by a single fault", 24, MUTED),
            T("V5 ∖ V7:  777,216 schedules", 26, RED),
            T("269,760 with w* = 5,  507,456 with w* = 6", 24, INK),
            T("the one-fault-short pattern does not repeat", 24, MUTED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.16).move_to([2.7, 0.2, 0])
        txt[1].shift(DOWN * 0.15)
        txt[2:4].shift(DOWN * 0.15)
        txt[4].shift(DOWN * 0.3)
        txt[5:].shift(DOWN * 0.3)
        self.play(FadeIn(txt[0]))
        self.play(FadeIn(txt[1:4], shift=UP * 0.1))
        self.say("The valid sets are nested. The 3,072 schedules valid at d = 7 but not at d = 9\n"
                 "all have a smallest bad set of exactly 8 faults (certified by both methods).", 4.5)
        self.play(FadeIn(txt[4:], shift=UP * 0.1))
        self.say("One step down the analogue fails: schedules valid at d = 5 but not at d = 7\n"
                 "fall short at d = 7 by one or by two faults (also certified by both methods).", 4.5)
        self.play(FadeOut(VGroup(c5, c7, c9, l5, l7, l9, txt)))

        # one flag vs two flags at d = 5
        head = T("w* at d = 5, share of each family", 26, INK, weight=BOLD).move_to([0, 2.3, 0])
        self.play(FadeIn(head))

        def stacked(hist, y, name):
            tot = sum(hist)
            cols = ["#4a5368", "#7d879b", "#b6bfcf", OK]
            x = -3.6
            W = 8.0
            g = VGroup()
            for k, (h, c) in enumerate(zip(hist, cols)):
                if h == 0:
                    continue
                w = W * h / tot
                r = Rectangle(width=w, height=0.7, stroke_color=BG, stroke_width=1.5, fill_color=c, fill_opacity=1)
                r.move_to([x + w / 2, y, 0])
                g.add(r)
                if w > 0.5:
                    g.add(T(str(k + 2), 20, INK if k < 2 else BG, weight=BOLD).move_to(r))
                x += w
            lab = T(name, 22, INK).next_to([-3.6, y, 0], LEFT, buff=0.3)
            return VGroup(lab, g)

        one = stacked(FACTS["sf_hist"], 1.1, "one flag\n(1,451,520 gadgets)")
        two = stacked(FACTS["tf_hist"], -0.3, "two flags\n(38,465,280)")
        key = T("labels: w* = 2, 3, 4, 5;  green = valid (w* = 5)", 18, MUTED).move_to([0.4, -1.25, 0])
        self.play(FadeIn(one))
        self.play(FadeIn(two), FadeIn(key))
        self.say("Pato, Tansuwannont and Brown (PRA 110, 032411, 2024) proved that one flag per octagon\n"
                 "cannot preserve any d ≥ 5. Reproduced here: no single-flag gadget reaches w* = 5.", 5.0)
        self.say("Their own single-flag generator expresses 7 of the 36 flag windows; all 21,000 gadgets\n"
                 "tested there fail d = 5 as well. With two flags, 2.07 % of schedules succeed.", 4.5)
        self.play(FadeOut(VGroup(head, one, two, key)))

        ex = VGroup(T("An explicit schedule, valid at d = 5, 7 and 9:", 28, INK),
                    T("π = (0, 6, 7, 2, 3, 1, 4, 5),   P = 12DDD1DDDD2D", 34, WARN, weight=BOLD),
                    T("flag 1 encloses the first 3 data CNOTs, flag 2 the first 7", 24, MUTED)).arrange(DOWN, buff=0.35)
        self.play(FadeIn(ex, shift=UP * 0.1))
        self.wait(3.5)
        self.clear_all()


class S7Outlook(Explainer):
    def construct(self):
        self.chapter("7", "What it means, and what is open")
        main = VGroup(
            T("For one-ancilla circuits with flags coupled by two CNOTs each:", 26, MUTED),
            T("two flags per octagon are necessary (Pato et al.)", 32, INK, weight=BOLD),
            T("and sufficient (this work) at d = 5, 7, 9.", 32, INK, weight=BOLD),
        ).arrange(DOWN, buff=0.25).move_to([0, 1.7, 0])
        self.play(FadeIn(main, shift=UP * 0.1))
        self.wait(2.5)
        scope = VGroup(
            T("Scope", 26, WARN, weight=BOLD),
            T("• one noisy round, then a perfect readout", 22, INK),
            T("   (proved: a lower bound for memory experiments", 22, INK),
            T("    with many rounds, under a parity condition)", 22, INK),
            T("• the same schedule on every octagon;  d ≤ 9", 22, INK),
            T("• distance only: no logical error rates yet", 22, INK),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([-3.2, -0.6, 0])
        opn = VGroup(
            T("Open", 26, WARN, weight=BOLD),
            T("• are V9 schedules valid for all d ≥ 9?", 22, INK),
            T("• different schedules for boundary", 22, INK),
            T("   and interior octagons?", 22, INK),
            T("• error rates vs. three-flag circuits?", 22, INK),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([3.7, -0.4, 0])
        self.play(FadeIn(scope, shift=UP * 0.1))
        self.play(FadeIn(opn, shift=UP * 0.1))
        self.say("The classification is exact, but about a specific model and circuit family.", 4.5)
        self.play(FadeOut(VGroup(main, scope, opn)))

        frame = RoundedRectangle(corner_radius=0.2, width=11.5, height=3.2, stroke_color=WARN, stroke_width=3)
        frame.move_to([0, 0.5, 0])
        tag = T("UNREFEREED  ·  CONJECTURAL  ·  NOT CERTIFIED", 24, WARN, weight=BOLD).next_to(frame.get_top(), DOWN, buff=0.3)
        body = VGroup(
            T("Research notes in experiments/beyond_d9 (not yet refereed):", 24, INK),
            T("computations suggest V9 = V11 = V13 = V15 = V17 (14,592 schedules).", 24, INK),
            T("For all larger d this is a conjecture.", 24, MUTED),
        ).arrange(DOWN, buff=0.2).next_to(tag, DOWN, buff=0.35)
        self.play(Create(frame), FadeIn(tag))
        self.play(FadeIn(body, shift=UP * 0.1))
        self.say("Beyond d = 9 there are promising but unrefereed notes; treat them as conjecture.", 5.0)
        self.play(FadeOut(VGroup(frame, tag, body)))

        end = VGroup(
            T("Two flags are enough", 54, INK, weight=BOLD),
            T("794,880  ·  17,664  ·  14,592 valid schedules at d = 5, 7, 9", 28, WARN),
            T("certified by one checker with two exact methods that agree", 26, MUTED),
            T("two-flag-color-code-syndrome-extraction  ·  branch two-flag-proof", 22, MUTED),
        ).arrange(DOWN, buff=0.35)
        self.unsay()
        self.play(FadeIn(end, shift=UP * 0.1))
        self.wait(4.0)
        self.clear_all()


SCENES = ["S1Why", "S2ColorCode", "S3Flags", "S4Columns", "S5Search", "S6Results", "S7Outlook"]
