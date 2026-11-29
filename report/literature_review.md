# Literature review: two-flag syndrome extraction for weight-8 checks of the 4.8.8 color code

*Compiled 2026-11-29. BibTeX keys refer to `report/references.bib`.*

## How this review was compiled

- **Sources.** The review merges four literature sweeps: (i) the Duke / Pato–Tansuwannont–Brown line, (ii) the foundations of flag fault tolerance, (iii) hook errors and circuit distance, and (iv) proof-technique theory. It then rechecks the claims they disagreed on against primary text.
- **arXiv ids.** All 52 arXiv ids in the bibliography were checked against the arXiv export API on 2026-11-29 for title, authors, journal reference and DOI.
- **Full texts read.** The definitions and theorems quoted below come from the full texts of:
  - Chamberland–Beverland (1708.02246);
  - Pato et al. (2306.12862 and 2403.09978);
  - Tansuwannont–Leung (2106.02649);
  - Chamberland–Kubica–Yoder–Zhu (1911.00355);
  - Liou–Lai (2407.00607);
  - the Shutty HTML (2609.21376v3).
- **Not read.** Du et al., Adv. Quantum Technol. 7, 2300291 (2024) has no arXiv version, and the publisher page returned HTTP 403. See the Novelty check.
- **On the request's wording.** "Balance papers" is read as Balint Pato's papers. "UCC" matches no code family, group or venue in this literature, so it is read as "QEC", i.e. the relevant QEC literature.

### Corrections to the input sweeps (resolved against primary text)

| Sweep claim | Status | Evidence |
|---|---|---|
| CB "only list [[17,1,5]] in a table and do not check it" (hook-distance sweep) | **Wrong** | CB §2.3: "For the 19-qubit and 17-qubit color codes, we verified that the flag 2-FTEC condition was satisfied by enumerating all errors". |
| CB flag 2-FTEC condition is "Def. 11" | **Imprecise** | Def. 10 is the flag 2-FTEC condition. Def. 11 is the general flag t-FTEC condition. |
| The 4.8.8 single-flag impossibility claim in 2403.09978 "has an empty citation" | **Resolved** | The intro points to the paper's own Appendix B, which contains the full proof. The empty reference was an HTML rendering artifact. |
| Liou–Lai "did not find a [2 2 2 2] scheme" is evidence about two flags per octagon | **Misread** | `[2 2 2 2]` is their notation for how many stabilizers share a stage, not flag counts. Their weight-8 check uses **three** flags (Fig. 3c; Fig. 20: "g8 uses the flag qubits f4, f5, and f6"). The conclusion "Liou–Lai use 3 flags on the octagon" still stands. |
| Shutty covers d = 4m−1 only | **Confirmed** | §4 says the construction "covers d=4m−1=3,7,11,…" and that d=4m+1=5,9,13,… is "an open question". Table 7: "Checked at distances 3, 7, 11, 15". The abstract's wording is "appear to preserve the full distance". |

---

## 1. Headline conclusions

1. **No prior work establishes our result.** Nothing we found shows that schedules with **two flag qubits** on each weight-8 check of the 4.8.8 color code preserve fault distance at d = 5, 7 or 9. Nothing gives counts of such schedules. One d=5 reference, Du et al. 2024, could not be read and must be checked (§5).
2. **The direct baseline is a no-go.** Pato–Tansuwannont–Brown (arXiv:2403.09978), Appendix B, prove that **one** flag ancilla per generator cannot preserve distance for any 4.8.8 code with d ≥ 5. Two flags on the octagon is the minimal case they leave open. Their text says "more flags are required".
3. **The closest positive precedent is d=5 with three flags, in a different framework.**
   - Chamberland–Beverland (arXiv:1708.02246) build a CB-sense 2-flag circuit for Z⊗8 with **three** flag qubits (Fig. 7b).
   - They verified their flag 2-FTEC condition for the 17-qubit (d=5) 4.8.8 code by enumeration.
   - Their generic theorem does not reach full t for weight-8 checks: it gives t′ = t/⌊v/2⌋, which is t/2 for octagons.
   - Liou–Lai (arXiv:2407.00607) also use three flags on the octagon, at d=5 only.
4. **Our two-flag circuits cannot be CB "2-flag circuits".**
   - We enumerated every way to place two flag qubits (one CNOT pair each) in a weight-8 gadget: 2970 event sequences. **None** satisfies CB Def. 6 with t = 2.
   - The failures are: 2358 already fail at v = 1; the other 612 fail at v = 2. Among these 612, a hook plus one flag-measurement fault violates the condition for 512, and two hooks for 610 (510 have both kinds, 2 only the first, 100 only the second). These are presence counts, so they overlap. An earlier draft gave an exclusive split of 460 and 152, which the recomputation does not reproduce.
   - With three flags, 1056 of 270270 sequences satisfy CB Def. 6. This is consistent with CB's Fig. 7b.
   - The model has ancilla-location (suffix) faults, single data faults and flag flips. The permanent check is `proof/checks/cb_contrast.py` (Prop. cb of report/proof); the first version of the script lived in a temporary folder.
   - **Consequence:** distance preservation for our schedules is necessarily a global property of the code plus the schedule. CB's framework cannot certify it.
5. **Our definition is exactly the Duke / Tansuwannont–Leung definition.** Our criterion is equivalent to distinguishability of F_t (Tansuwannont–Leung Prop. 1, with d−1 = 2t for odd d). It is weaker per circuit than CB's t-flag requirement. It is a decoder-specific notion that requires the decoder to see the **full flag vector**, not just "flagged / unflagged". It is sufficient for, but not obviously equivalent to, circuit distance d of a detector-based memory circuit (§4).
6. **The main competitor is at d=7 only.**
   - Shutty (arXiv:2609.21376) gives full-distance 4.8.8 superdense circuits with no dedicated flags, checked at d = 3, 7, 11, 15.
   - d = 5 and 9 are explicitly open there.
   - At d=7 our result is therefore not the first full-distance 4.8.8 circuit, but it is the first in the flag-FTEC (Pato) setting.
   - At d = 5 and 9 we found no full-distance 4.8.8 circuit of any kind.

---

## 2. Annotated bibliography (deduplicated)

### A. Direct predecessors (Duke group and Tansuwannont–Leung)

**[Pato2024ConcatenatedSteane]** B. Pato, T. Tansuwannont, K. R. Brown, "Concatenated Steane code with single-flag syndrome checks", *Phys. Rev. A* **110**, 032411 (2024). arXiv:2403.09978, DOI 10.1103/PhysRevA.110.032411.
- **Main result.** Distance-preserving flag FTEC for [[49,1,9]] with one syndrome and one flag per generator. It needs the F₄-distinguishable CNOT orderings of the weight-12 level-2 generators.
- **Sensitivity to ordering.** Swapping two qubits in the ordering drops the effective distance from 9 to 8 (Fig. 6).
- **Definition.** §III defines distance preservation as "the fault set F_t with t = τ = ⌊(d−1)/2⌋ is distinguishable … or equivalently, none of the fault combinations from up to d−1 faults can lead to a non-trivial logical error on data qubits with trivial flag information".
- **Appendix B (the no-go).**
  - At d=5 the weight-4 checks get the best flag circuit (Fig. 2b), so their ordering is irrelevant.
  - They search all 8! = 40320 octagon orderings × all flag-CNOT pairs (s,e), 0≤s<e≤8.
  - Every case loses distance, through one of two witness types:
    - W2L: one unflagged fault gives a weight-2 piece, plus 3 more faults.
    - W4L: two faults give a weight-3 or weight-4 piece, plus 2 or 1 more faults.
  - The witnesses extend to d = 5+2i by connecting them to the boundary.
  - Andrew Landahl is credited with suggesting the 4.8.8 code.
- **Relation to us.** Parent paper, definition source, and the no-go we improve on. We should reproduce Appendix B with our verifier as a regression test (all 40320 × 36 single-flag cases must fail at d=5).

**[Pato2024OptimizationTools]** B. Pato, T. Tansuwannont, S. Huang, K. R. Brown, "Optimization tools for distance-preserving flag fault-tolerant error correction", *PRX Quantum* **5**, 020336 (2024). arXiv:2306.12862, DOI 10.1103/PRXQuantum.5.020336.
- **Definitions.** Def. 2: the cumulative flag vector is F(Λ) = Σ f(λᵢ) **mod 2**. Def. 3: a distinguishable fault set; "the cases of faulty flag qubit measurements are included". Def. 4: revised fault-count FTEC (ECCP/ECRP).
- **Round count.** Thm. 1: if F_t is distinguishable, t(t+3)/2+2 rounds make Protocol 3 strongly t-fault tolerant.
- **Verification method.** An exhaustive lookup table of radius t "is equivalent to verifying the distinguishability of F_t".
- **Other contributions.** Compact tables, MIM decoding, and separate X/Z counting.
- **Scope.** Only 6.6.6 codes are studied. The paper states that single-flag circuits preserve distance for 6.6.6 regardless of gate order.
- **Relation to us.** Source of the definitions and of the protocol theorem our criterion feeds into.

**[TansuwannontLeung2022Capped]** T. Tansuwannont, D. Leung, "Achieving fault tolerance on capped color codes with few ancillas", *PRX Quantum* **3**, 030322 (2022). arXiv:2106.02649, DOI 10.1103/PRXQuantum.3.030322.
- **Origin.** This paper introduces distinguishable fault sets and fault-count FTEC.
- **Prop. 1.** "F_t is distinguishable if and only if a fault combination corresponding to a nontrivial logical operator and the zero cumulative flag vector is not in F_{2t}." This is the key equivalence lemma for us.
- **Thm. 2.** For 2D color codes measured with one-flag circuits, no d−1 faults give an unflagged logical, regardless of CNOT order. It was first proven in CKYZ. The argument uses weight-6 faces: two unflagged faults on one face leave weight ≤3 modulo the face. That fails for weight 8, where the residue can have weight 4 (the W4L mechanism).
- **Relation to us.** Cite for the definitions and Prop. 1. Also cite its claim that the threshold theorem holds under the fault-count definition.

**[TansuwannontLeung2021WeightParity]** T. Tansuwannont, D. Leung, *Phys. Rev. A* **104**, 042410 (2021). arXiv:2006.03068.
- Weight-parity error correction: for suitable CSS codes, a zero-syndrome error's logical class is fixed by its weight parity.
- This justifies our "parity of a zero-syndrome error = logical value" test with the all-ones logical. Pato 2403.09978 Lemma 2 states a generalized version.

**[Tansuwannont2023Adaptive]** T. Tansuwannont, B. Pato, K. R. Brown, *Quantum* **7**, 1075 (2023). arXiv:2208.05601.
- Adaptive Shor-style repetition with at most (t+3)²/4−1 rounds.
- Background for the time decoder; no flags.

**[Tansuwannont2020Cyclic]** T. Tansuwannont, C. Chamberland, D. Leung, *Phys. Rev. A* **101**, 012342 (2020). arXiv:1803.09758.
- Flag FTEC for distance-3 cyclic CSS codes. Part of the lineage only.

### B. Flag fault-tolerance foundations

**[ChaoReichardt2018TwoExtra]** R. Chao, B. W. Reichardt, *PRL* **121**, 050502 (2018). arXiv:1705.02329.
- The original flag scheme, for distance 3. Shows that CNOT ordering decides fault tolerance (e.g. [[15,7,3]]).
- Cite as the origin of flags.

**[ChaoReichardt2020AnyCode]** R. Chao, B. W. Reichardt, *PRX Quantum* **1**, 010302 (2020). arXiv:1912.09549.
- Flag FTEC for any distance-d stabilizer code with d+1 extra qubits and fast reset.
- Its per-circuit notion (k ≤ t faults leave at most k data errors after flag-based correction) is reported as stronger than CB's t-flag notion. We did not verify this claim.
- A generic upper bound: 6/8/10 ancillas at d = 5/7/9, versus our 3 per octagon (1 syndrome + 2 flags).

**[ChamberlandBeverland2018]** C. Chamberland, M. E. Beverland, "Flag fault-tolerant error correction with arbitrary distance codes", *Quantum* **2**, 53 (2018). arXiv:1708.02246, DOI 10.22331/q-2018-02-08-53.
- **Definitions.** Def. 3: weight-based t-FTEC. Def. 4: bad location. Def. 6: t-flag circuit. Def. 9: flag error set. Def. 10: flag 2-FTEC. Def. 11: flag t-FTEC.
- **Protocol.** Adaptive, with at most (t²+3t+2)/2 rounds.
- **Weight-8 constructions.** Fig. 7b: a 2-flag circuit for Z⊗8 "requiring only three flag qubits". Fig. 10b: a 3-flag Z⊗8 circuit "using the smallest number of flag qubits".
- **4.8.8 at d=5.** The 17-qubit code's flag 2-FTEC condition was verified by enumeration.
- **Generic limit.** For checks of weight ≤ 2v, (v−1)-flag circuits give only t′ = t/⌊v/2⌋.
- **Relation to us.** The primary definitional reference. It must be contrasted with ours (§4).

**[ChamberlandKubicaYoderZhu2020]** C. Chamberland, A. Kubica, T. J. Yoder, G. Zhu, *New J. Phys.* **22**, 023019 (2020). arXiv:1911.00355.
- **Thm. III.1.** "The triangular color code can be decoded with full distance if stabilizers are measured with 1-flag circuits." This is for 6.6.6.
- **App. C reduction.** It suffices that "within a single round … any set of d−1 or fewer faults does not cause a (nontrivial) logical error … without any flag qubits flagging". This is our criterion. They justify it informally for multiple rounds, and the theorem does not promise an efficient decoder.
- The conclusion names the 4.8.8 family as future work.
- **Relation to us.** The 6.6.6 template for our result.

**[Chamberland2020LowDegree]** Chamberland, Zhu, Yoder, Hertzberg, Cross, *PRX* **10**, 011022 (2020). arXiv:1907.09528.
- Heavy-hex and heavy-square codes with flag-aided matching that reaches full distance.
- Precedent for flag-conditioned decoding; weight-4 checks only.

**[PrabhuReichardt2023FewerQubits]** P. Prabhu, B. W. Reichardt, *Quantum* **7**, 1154 (2023). arXiv:2108.02184.
- Measuring a weight-w check while tolerating one fault takes ⌈log₂ w⌉+1 ancillas, i.e. 4 for w = 8.
- One-fault (d=3) comparison only.

**[PrabhuReichardt2024DistanceFour]** *Phys. Rev. A* **110**, 012419 (2024). arXiv:2112.03785.
- Weight-8 checks in even-distance codes with postselection.
- Gives a clean "fault tolerant to distance d" definition. Not 4.8.8.

**[AnkerMarvian2024FlagGadgets]** B. Anker, M. Marvian, "Flag gadgets based on classical codes", arXiv:2212.10738 (PRX Quantum 5, 040340 (2024), per the sweep).
- Flag patterns as classical parity checks.
- A general framework for flag-count comparisons.

**[LiouLai2025FlagSharing]** P.-H. Liou, C.-Y. Lai, *IEEE TQE* **6**, 3101524 (2025). arXiv:2407.00607.
- Flag-sharing and parallel extraction for [[17,1,5]] and [[19,1,5]]. Fault tolerance means all 2-fault events have distinct generalized syndromes.
- The octagon uses **three** flags (Fig. 20).
- Evidence that, as of 2024–25, the d=5 literature still uses 3 flags on the octagon.

**[Du2024ParallelFlagged]** C. Du, Z. Ma, Y. Liu, Q. Duan, Y. Fei, *Adv. Quantum Technol.* **7**, 2300291 (2024). DOI 10.1002/qute.202300291. **Not read.**
- Parallel flag-sharing schemes ([4 4] for [[17,1,5]]) built on the CB decoder.
- The octagon's flag allocation is unknown. This is the one unresolved d=5 novelty risk.

**[Reichardt2020Steane]**, **[Bhatnagar2023LowDepth]**
- Steane / [[5,1,3]]-level flag and mutual-flag schemes. d=3 background.

### C. 4.8.8 and color-code circuits; competing constructions

**[Shutty2026Denser]** N. Shutty, "Denser Planar Color Codes", arXiv:2609.21376 (v3, Sep 2026).
- **Construction.** 4.8.8 brickwork superdense circuits with 12 CNOT layers. Ancillas are shared between squares and octagons, and there are no dedicated flags. Total qubits q = (2d²+5d−5)/2.
- **Distance.** d_circ is "the minimum number of physical fault locations producing an undetected logical error". It is "Checked at distances 3, 7, 11, 15" with r = d rounds and native SI1000 fault locations. The lower-bound method is not named in the text.
- **Coverage.** d = 4m+1 (5, 9, 13, …) is stated as open. The paper cites neither Pato et al. nor CB.
- **Relation to us.** A competing construction at d = 7, in a different setting (detector-based superdense circuits versus flag-FTEC). Not a competitor at d = 5 or 9.

**[TakadaFujii2024]** Y. Takada, K. Fujii, *PRX Quantum* **5**, 030352 (2024). arXiv:2402.13958.
- 4.8.8 with a four-qubit cat-state flag gadget on octagons and flag-conditioned decoder weights. Threshold 0.14% → about 0.27%.
- The fitted effective-distance exponent is α ≈ 0.68–0.69, below 1. There is no distance proof.
- Compare qubit counts. How many of the four gadget qubits are flags is not pinned down.

**[LandahlAndersonRice2011]** arXiv:1108.5738.
- First 4.8.8 circuit-level study, with bare ancillas, a threshold of about 0.08%, and no distance guarantee.
- **[Stephens2014ColorDecoding]** (arXiv:1402.3037) and **[BeverlandKubicaSvore2021]** (PRX Quantum 2, 020341; 6.6.6 only) are background.

**[KishonyFowler2026OffTheHook]** arXiv:2603.28852.
- 6.6.6 with one auxiliary per plaquette. Color-dependent schedules avoid malign bulk hooks, but fractional boundary hooks remain.

**[IssaMartonosi2026Junction]** arXiv:2610.33347.
- Junction hooks give d_circ = d − ⌊(d+3)/6⌋.
- "Every stabilizer … still requires additional protection from hook errors (such as flag qubits)".
- Together with Kishony–Fowler, this supports needing flags for full distance.

**[GidneyJones2023ColorCircuits]**, **[Lacroix2025ColorCodeGoogle]**, **[Baireuther2019NNColor]**
- 6.6.6 superdense, middle-out and Bell-flag circuits.
- Lacroix et al. certify d_circ = d at d = 3, 5, 7 with an **exact** MaxSAT computation. That is the methodological standard to meet.

**[LiuWuLao2025Correlated488]**, **[LeeLiBartlett2025]**, **[Sabo2021Trellis]**
- Decoders and thresholds. Peripheral.

### D. Fault and circuit distance: definitions and verification

**[BeverlandHuangKliuchnikov2024]** M. E. Beverland, S. Huang, V. Kliuchnikov, "Fault tolerance of stabilizer channels", arXiv:2401.12017.
- **Def. III.1 (fault distance).** The minimum weight of a fault configuration in ker A_Σ \ ker A_L.
- **Simple configurations.** The minimum is attained on configurations with no undetectable proper subset.
- **Def. IV.1 (hooks).** Hook, hazardous and brazen faults. If there are no hazardous hook faults, d(F) = d(F_sub).
- **Thm. VI.2 (composition).** Composition of time-local channels lifts distance from finite windows to any number of rounds.

**[Derks2025DEM]** *Quantum* **9**, 1905 (2025). arXiv:2407.13826.
- **Def. 2.11.** Circuit distance is "the minimum number of errors needed to flip at least one observable without violating any detectors".
- **Cor. 8.** Circuit distance does not depend on the choice of detectors.
- **Thm. 23.** Cat-like extraction makes a schedule fault tolerant. It does not cover flag circuits.

**[DelfossePaetznick2023Spacetime]** (arXiv:2304.05943) and **[Bacon2017SparseCircuits]** (arXiv:1411.3334)
- Formal circuit-to-code (spacetime code) view.

**[ChengGuoPan2026Certifying]** arXiv:2611.08247.
- Exact certification of circuit distance.
- The minimum number of DEM mechanisms equals the minimum number of fault locations when each location's faults form a linear space.
- Their audit found overstated distances in 10 of 26 papers.

**[WebsterJacobHiggott2026]** (arXiv:2603.22532), **[Gidney2021Stim]**, **[ShuttyChamberland2022SMT]**, **[Peham2026CatState]**, **[Zhang2026ASC]**, **[McEwenBaconGidney2023]**
- Exact and heuristic distance tools, solver-based fault-tolerance verification, and detector formalism.
- Stim's `search_for_undetectable_logical_errors` is heuristic and gives an upper bound only. `shortest_error_sat_problem` with MaxSAT is exact.

### E. Hook errors and schedule design

**[Dennis2002TopologicalMemory]** (quant-ph/0110143)
- Standard citation for the origin of hook errors.

**[TomitaSvore2014]** (arXiv:1404.3747)
- Surface-code CNOT order that preserves distance.

**[ManesClaes2025HGP]** (arXiv:2308.15520)
- Every valid single-ancilla schedule preserves distance for HGP codes. Color codes lack this property.

**[Strikis2026LeftRight]**, **[Gupta2025BareAncilla]**, **[HuangBrown2020Compass]**, **[Li2017BareAncilla]**
- Schedule and ordering design without flags. Related work.

### F. Round counts and other background

**[DelfosseReichardtSvore2022]**, **[DelfosseReichardt2020ShortShor]**, **[DebroyBrown2020ExtendedFlags]**, **[HuangBrown2021BetweenShorSteane]**
- Peripheral.

---

## 3. Definitions alignment

### (a) Circuit-level fault distance and effective distance

| Source | Definition |
|---|---|
| BHK Def. III.1 | d(F) = min weight of a fault configuration in ker(A_Σ) that is not in ker(A_L). A_Σ is the channel check matrix (checks × faults); A_L is the logical-effect matrix. |
| Derks et al. Def. 2.11 | Circuit distance = minimum number of errors that flip ≥ 1 observable without violating any detector. Independent of detector choice (Cor. 8). |
| Shutty | d_circ = minimum number of physical fault locations producing an undetected logical error. |
| Pato 2403.09978 | "Effective distance" is used operationally. Effective distance 9 means no ≤ 8 faults give a nontrivial logical with trivial flags; distance 8 means some 8 do (Fig. 6). |
| Cheng–Guo–Pan | DEM-column weight = number of physical fault locations, provided each location's fault set ∪ {I} is a linear space (true for depolarizing and measurement-flip noise). |

In all of these, a two-qubit Pauli after a CNOT counts as **one** fault. That matches the Pato / AGP noise model: 15 two-qubit Paulis at p/15, single-qubit Paulis at p/3, and prep/measurement flips. Pato uses no idle noise. In our column model an idle fault equals an existing column (a data-qubit error or an ancilla location), so adding idle noise cannot change the distance.

### (b) Distance-preserving flag circuits and flag-FTEC conditions

**Chamberland–Beverland (weight-based, per-circuit framework).**

- **Def. 3 (t-FTEC, t = ⌊(d−1)/2⌋).**
  - (1) Input error weight s₁ and s₂ faults with s₁+s₂ ≤ t: the output decodes to the same codeword as the input.
  - (2) s ≤ t faults: the output differs from a codeword by an error of weight ≤ s.
- **Def. 9.** E_m(g_{i1}…g_{ik}) is the set of errors from exactly m faults spread over circuits that **all flagged**.
- **Def. 10 (flag 2-FTEC).**
  - (1) E, E′ ∈ E₂(gᵢ,gⱼ) ⇒ s(E) ≠ s(E′) or E ∼ E′.
  - (2) E, E′ ∈ E₂(gᵢ) ∪ (E₁(gᵢ) × E₁) ⇒ same.
- **Def. 11 (flag t-FTEC).** For every set of 1 ≤ m ≤ t generators, all E, E′ ∈ ⋃_{j=0}^{t−m} E_{t−j}(g_{i1}…g_{im}) × E_j satisfy s(E) ≠ s(E′) or E ∼ E′.
- **Hypothesis.** All circuits are t-flag circuits (Def. 6). The decoder runs an adaptive repeat-until-agree protocol. Eq. 9 is a refinement that may condition on the exact flag pattern.
- CB never uses the phrase "distance-preserving". Their target is Def. 3.

**Tansuwannont–Leung / Pato (fault-count, global framework).**

- **Def. 2.** E(Λ) = ∏ E(λᵢ) and F(Λ) = Σ f(λᵢ) mod 2, with one bit per flag qubit.
- **Def. 3.** F_t is distinguishable iff for all Λ_p, Λ_q ∈ F_t at least one holds:
  - s(E(Λ_p)) ≠ s(E(Λ_q));
  - F(Λ_p) ≠ F(Λ_q);
  - E(Λ_p) = E(Λ_q)·M for a stabilizer M.

  Flag-measurement faults are included.
- **Def. 4 (fault-count FTEC).** ECCP/ECRP stated in terms of "an error that can arise from r faults … and corresponds to the zero cumulative flag vector", in place of error weight.
- **Distance-preserving (2403.09978 §III).** F_τ is distinguishable, τ = ⌊(d−1)/2⌋.
- **Protocol theorem (2306.12862 Thm. 1).** A distinguishable F_t ⇒ t(t+3)/2+2 rounds give strong t-FT (Def. 4).

### (c) Hook error

- **Origin.** Informal: a single ancilla fault spreads to several data errors (Dennis–Kitaev–Landahl–Preskill).
- **CB Def. 4 (bad location).** "A circuit location in which a single fault can result in a Pauli error E on the data block with wt(E) ≥ 2."
- **BHK Def. IV.1.** A hook fault is defined relative to a fault subset F_sub (e.g. phenomenological faults): a fault no element of F_sub is equivalent to. It is *hazardous* if it lies in some minimum-weight undetectable logical configuration.
- **In our model.** A hook is an ancilla "location" column. It equals the suffix of the gadget's event sequence: the data qubits touched after the fault, XOR the flags toggled after it. Its weight is taken modulo the check, so min(wt, 8 − wt) for an octagon.

### (d) "t-flag circuit" versus number of flag qubits

- **CB Def. 6 (t-flag circuit).** A circuit C(P) for a weight-w Pauli P is t-flag if "for any set of v faults at up to t locations in C(P) resulting in an error E with min(wt(E), wt(EP)) > v, the circuit flags".
  - It is per-circuit and code-independent.
  - It does **not** count flag qubits. CB's 2-flag Z⊗8 circuit uses 3 flag qubits, and their generic construction uses w/2−1 flag qubits for w ≤ 8.
- **Our "two-flag".** Two flag **qubits** on each octagon, each with one pair of flag CNOTs. Weight-4 checks keep a single flag.
- **Our check, enumeration of all 2970 such octagon gadgets.**
  - None is a CB 2-flag circuit.
  - 2358 already fail at v = 1.
  - The other 612 fail at v = 2. For 512 of them, a hook of reduced weight ≥ 3 plus one flag-measurement fault is unflagged. For 610 of them, two hooks cancel each other's flags. 510 have both kinds of violation, 2 only the first, 100 only the second (`proof/checks/cb_contrast.py`, Prop. cb of report/proof).
  - With three flag qubits, 1056 of 270270 gadgets are CB 2-flag circuits.
- **Terminology the paper must use.**
  - Say "two flag qubits per weight-8 check", never "2-flag circuit".
  - Note that "two flag CNOTs" in Pato 2403.09978 means one flag qubit.
  - Note that a CB "t-flag circuit" is a different notion.

### Our definition and how it relates

**Our definition.** A schedule S preserves distance d iff D(S) ≥ d, where

> D(S) = min { |Λ| : s(E(Λ)) = 0 on a later perfect round, F(Λ) = 0, and E(Λ) is a nontrivial logical }

and Λ ranges over sets of single-location faults in one noisy round of extraction of all generators.

**Claim 1: identical to Pato's distance preservation.** This is the "equivalently" clause of 2403.09978 §III, read with d−1 faults. "Non-trivial logical" implies zero syndrome.

**Claim 2: for odd d, D(S) ≥ d ⇔ F_t is distinguishable (t = (d−1)/2).** This is Tansuwannont–Leung Prop. 1 with 2t = d−1. The proof:

- (⇒) Take Λ_p, Λ_q ∈ F_t with equal syndrome, equal flag vector, and E_p E_q ∉ S. Then Λ = Λ_p ⊎ Λ_q has |Λ| ≤ 2t = d−1, s(E(Λ)) = s_p + s_q = 0, F(Λ) = F_p + F_q = 0 (mod 2), and E(Λ) = E_p E_q. That is a nontrivial logical (zero syndrome, not a stabilizer). So D(S) ≤ d−1.
- (⇐) Any Λ with |Λ| ≤ 2t splits as Λ_p ⊎ Λ_q with |Λ_p|, |Λ_q| ≤ t. If Λ is a zero-flag, zero-syndrome logical, then Λ_p and Λ_q have equal syndromes and equal flag vectors, and E_p E_q^{-1} = E(Λ) ∉ S, so F_t is indistinguishable.

**Hypotheses the equivalence needs (check each in our model).**

1. **Linearity.** E(·), s(·) and F(·) must be homomorphisms from fault combinations to Paulis mod phase, F₂ syndromes and F₂ flag vectors.
   - True for Pauli faults propagated through Clifford circuits, provided flags combine by **XOR**. XOR is also the physics: a flag measurement flipped twice reads +1.
   - A verifier that ORs flags is **unsound**. It would call "flagged" a configuration that really gives a trivial flag outcome. Pato Def. 2 is explicit, and our column model is F₂-linear.
2. **Fault counting under union.** If Λ_p and Λ_q hit the same location, their union must count as ≤ |Λ_p| + |Λ_q| faults. That holds when each location's fault set ∪ {I} is a group: depolarizing two-qubit Paulis, single-qubit Paulis, measurement flips. It is the same linear-space condition as Cheng–Guo–Pan.
3. **Syndrome semantics.** s(·) is the syndrome of the **final data error**, as read by a later perfect round. It is not the noisy in-round measurement record. Our model uses exactly this.
4. **Flag-conditioned decoding: the decoder must see the full flag vector.**
   - The cancellation step F_p + F_q = 0 means the decoder distinguishes every flag **pattern**, i.e. the 2-bit pattern of each octagon gadget, not just "octagon flagged / not flagged".
   - Example: two ≤ t-fault sets on one octagon with patterns (1,0) and (0,1). Their union has pattern (1,1) ≠ 0, so our criterion does not exclude it. A decoder that only knows "the octagon flagged" (CB's Def. 5 / Def. 9 "circuits that all flagged" granularity) would confuse them.
   - So our certificate is valid for a pattern-aware lookup decoder keyed on (s, F), which is what Pato et al. use. It does **not** certify a decoder that coarse-grains flags. CB's Eq. 9 refinement is the pattern-aware analogue in their framework.
5. **Odd d.** For d odd, d−1 = 2t exactly. For even d, distinguishability of F_{d/2−1} corresponds to D ≥ d−1, and detection of d/2-fault events needs a separate argument (cf. Prabhu–Reichardt). That case does not arise here.

**Relation to Chamberland–Beverland "distance preservation" (Def. 3 via Defs. 6 and 11).**

- **Not the same notion.** Neither framework is shown in the literature to imply the other.
  - CB requires t-flag circuits plus a weight-based condition on flag error sets, and certifies the weight-based AGP Def. 3.
  - Ours requires no per-circuit property and certifies the fault-count Def. 4 through Pato Thm. 1 / Tansuwannont–Leung §V B.
- **Weaker in hypotheses.** Ours is weaker on the circuits: our circuits provably cannot be CB 2-flag circuits (§3(d)), yet can pass our test.
- **Different conclusion.** The conclusion is fault-count rather than weight-based. Tansuwannont–Leung argue the threshold theorem holds under Def. 4.
- **What the paper should say.** "Distance-preserving in the sense of Pato et al. / Tansuwannont–Leung", not "in the sense of Chamberland–Beverland".

**Relation to Chao–Reichardt Def. 2.** Theirs is a per-circuit condition (k faults → ≤ k errors after flag correction). It is stronger per circuit; ours is a global code-plus-schedule condition.

**Relation to CKYZ.** Their single-round reduction ("d−1 or fewer faults … without any flag qubits flagging") is our criterion with physical (hence XOR) flag outcomes. Their passage to many rounds is informal.

**Relation to detector-based circuit distance (BHK Def. III.1, Derks Def. 2.11).**

- **One noisy round plus perfect readout.** A detector model also contains the in-round syndrome bits as detectors. Our criterion ignores them, so every detector-undetectable set is undetectable in our sense. Hence D(S) ≤ d_circ(1 round). Our criterion is **sufficient** for one-round circuit distance ≥ d and may be strictly stronger.
- **Why the stronger version is the right one for Pato's decoder.** In the Pato protocol the space decoder uses only the confirmed syndrome and F, not the in-round record.
- **R noisy rounds.** The research log's claim C3 ("one-round pass ⇒ R-round pass") is still *supported*, not proven. The citable tools are:
  - BHK Thm VI.2: time-local composition with middle partitions of size ≥ d;
  - a direct exact multi-round DEM computation, such as MaxSAT as in Lacroix et al. or the Cheng–Guo–Pan certifier.
- **Not equivalent.** A schedule can fail our criterion yet have multi-round d_circ ≥ d. This happens when every short witness flips in-round syndrome bits, which are expensive to cancel across rounds. "Circuit distance d" and "distance-preserving (Pato)" must therefore not be used interchangeably.

**CSS sector split.** We analyse the X sector (X-check gadgets: Z-syndromes plus X-check flags) and the Z sector separately. This is exact as a lower bound:

- the X-sector detectors depend only on X-components of faults;
- a fault with nontrivial X-part counts once in that sector.

Cite Tansuwannont–Leung (proof of Thm. 1: "i faults during the measurements of Z-type generators cannot cause an X-type error of weight more than i"), CKYZ App. C, and Pato 2306.12862 ("separated X/Z fault counting"). For the self-dual 4.8.8 code with mirrored gadgets the two sectors are dual.

---

## 4. Novelty check

**Does prior work establish distance-preserving two-flag-qubit schedules for weight-8 4.8.8 checks at d = 5, 7, 9, or give counts?** We found none.

| Work | 4.8.8? | Flags on the weight-8 check | d covered | Distance claim | Framework |
|---|---|---|---|---|---|
| Pato–Tansuwannont–Brown 2403.09978, App. B | yes | 1 (no-go) | all d ≥ 5 | **impossible** with 1 flag | Pato / TL distinguishability |
| Chamberland–Beverland 1708.02246 | 17-qubit code | 3 (Fig. 7b) | 5 | flag 2-FTEC verified by enumeration | CB t-flag + Def. 10 |
| Liou–Lai 2407.00607 | [[17,1,5]] | 3 (Fig. 20) | 5 | 2-fault events distinguishable | CB-style lookup |
| Du et al. 2024 (AQT) | [[17,1,5]] | **unknown (not read)** | 5 | FT ([4 4] flag sharing) | CB-style |
| Takada–Fujii 2402.13958 | yes | 4-qubit cat gadget | 5, 7, 9 (sims) | none (α ≈ 0.68) | weighted decoder |
| Shutty 2609.21376 | yes | none dedicated (superdense) | 3, 7, 11, 15 | d_circ = d "checked"; 5 and 9 open | detector / SI1000 |
| CKYZ 1911.00355 | no (6.6.6) | 1 | all | full distance | single-round criterion |
| Kishony–Fowler / Issa–Martonosi | no (6.6.6) | 0 | up to 13 | d − ⌊(d+3)/6⌋ | detector |
| Chao–Reichardt 1912.09549 | generic | d flags (d+1 extra qubits) | all | FT | per-circuit |

**What is new in our work** (each item only to the extent the research log marks it *verified*):

1. **Existence beyond the no-go.** Two flag qubits on the octagon suffice for Pato-sense distance preservation at d = 5 and d = 7.
   - Legacy 714 × 8! space: 679,680 schedules (d=5) and 16,128 (d=7). Claims C4 and C5 are verified.
   - d = 9 is **open** (C12): only 3 sampled schedules pass.
   - Counts over the full 954 × 8! space are open (C11).
2. **Counts are new.** No prior work counts distance-preserving schedules for any 4.8.8 flag scheme. Pato App. B counts only failures, all of them.
3. **Outside CB's framework.** Two-flag-qubit octagon gadgets can never be CB 2-flag circuits. So this is a genuinely global, code-dependent result that CB's sufficient conditions cannot produce. It uses fewer flag qubits per octagon (2) than CB, Liou–Lai, Takada–Fujii and Prabhu–Reichardt's one-fault count (3–4).
4. **d = 5 and d = 9.** As far as we found, these would be the first full-distance 4.8.8 extraction circuits at those distances in any setting. Shutty leaves 4m+1 open, and CB/Liou–Lai at d=5 certify a different, CB-style property.
5. **d = 7.** The first in the flag-FTEC / lookup-decoder setting. Shutty already reaches full d_circ at d=7 with superdense circuits, and that must be acknowledged.
6. **Methods, if completed (C14, C7).** The toll-table decomposition and the time-reversal symmetry have no precedent in the literature we found. No source proves that D8, time reversal or lattice symmetries preserve distance, so these must be proven in-project.

**Residual novelty risks to clear before submission:**

- **(i) Read Du et al. 2024** (DOI 10.1002/qute.202300291). Check whether its [4 4] flag-sharing scheme effectively uses fewer than 3 flags on the octagon at d=5.
- **(ii) Takada–Fujii.** Check how many of the four gadget qubits on the octagon are flags.
- **(iii) Pato's PhD thesis** (Duke, defended Feb 2026; no copy located). Check whether it extends App. B to two flags.
- **(iv) Recent arXiv.** Re-run a search for "4.8.8 flag" / "square-octagon flag distance" just before submission.

---

## 5. What the proof must cite

1. **Definitions.**
   - Pato 2306.12862 Defs. 2–4 (mod-2 cumulative flag vector; distinguishable fault set including flag-measurement faults; fault-count FTEC).
   - Pato 2403.09978 §III ("distance-preserving" ⇔ F_τ distinguishable ⇔ no ≤ d−1-fault trivial-flag logical).
2. **Equivalence lemma.** Tansuwannont–Leung 2106.02649 Prop. 1 (F_t distinguishable ⇔ no zero-flag nontrivial logical in F_{2t}). State the linearity and closure hypotheses (§3, items 1–4).
3. **Protocol-level conclusion.**
   - Pato 2306.12862 Thm. 1 (t(t+3)/2+2 rounds suffice given a distinguishable F_t).
   - Tansuwannont–Leung §V B (FTEC from distinguishability; threshold theorem under Def. 4).
   - Our paper should not re-derive these; it should reduce to them.
4. **Logical test by parity.** Tansuwannont–Leung 2006.03068 and 2106.02649 Lemma 1, and Pato 2403.09978 Lemma 2. For the doubly-even self-dual 4.8.8 codes, a zero-syndrome X error is a nontrivial logical iff its weight is odd.
5. **CSS sector reduction.** Tansuwannont–Leung Thm. 1 proof idea, CKYZ App. C, and Pato 2306.12862 separated X/Z counting.
6. **Baseline no-go.** Pato 2403.09978 App. B: 8! × (s,e) at d=5, the W2L/W4L witness classes, and the d → d+2 boundary extension. Reproduce it as a test.
7. **Contrast definitions.**
   - CB Def. 4 (bad location), Def. 6 (t-flag circuit), Defs. 10/11 and the t′ = t/⌊v/2⌋ limitation, Fig. 7b (3 flags).
   - CKYZ Thm. III.1 and its single-round reduction (the 6.6.6 analogue; names 4.8.8 as future work).
   - Tansuwannont–Leung Thm. 2 (weight-6 order-independence and why it fails at weight 8).
8. **Multi-round lifting** (needed if we claim more than Pato's single-round notion):
   - BHK Def. III.1, the simple-configuration lemma, and Thm. VI.2;
   - Derks Def. 2.11 and Cor. 8 (detector-choice independence);
   - Delfosse–Paetznick for the spacetime-code view.
9. **Fault-count model.** Cheng–Guo–Pan (DEM mechanisms = fault locations under the linear-space condition). AGP / Pato noise model: two-qubit Paulis count as one fault, prep/measurement flips are included, idle faults are absorbed.
10. **Verification standards.**
    - Stim: its heuristic search gives an upper bound only.
    - Exact cross-checks: MaxSAT via `shortest_error_sat_problem` (as in Lacroix et al.), Webster–Jacob–Higgott, or Cheng–Guo–Pan.
    - Cheng–Guo–Pan's audit shows why exact certification is expected.
11. **Hook and schedule background.** Dennis–Kitaev–Landahl–Preskill, Tomita–Svore, Manes–Claes (distance-robust contrast), Kishony–Fowler and Issa–Martonosi (schedule-only limits on color codes).
12. **Competing constructions to discuss.** Shutty 2609.21376 (d=7 overlap; d=5 and 9 open there), Takada–Fujii, Liou–Lai, Du et al., Chao–Reichardt 1912.09549 (generic d+1 qubits), Prabhu–Reichardt 2108.02184 (one-fault ancilla count).

---

## 6. Checks the verifier and paper should carry (from this review)

- **XOR flags.** Flags must combine by XOR, per flag qubit, within and across gadgets. The column model is F₂-linear; keep a unit test that two faults flipping the same flag cancel.
- **Fault set coverage.** Flag prep, flag measurement, ancilla prep and ancilla measurement faults must all be in the fault set (Pato Def. 3).
- **Regression test.** Reproduce Pato App. B: every single-flag octagon gadget fails at d=5.
- **CB 2-flag check.** Add the CB-Def.-6 enumeration (0 of 2970 two-flag gadgets) to `tests/` so the terminology claim is reproducible.
- **Decoder statement.** State that the certificate assumes a decoder that conditions on the full flag vector.
- **Scope of the claim.** Keep "distance-preserving (Pato sense, one round)" separate from "circuit distance d over R rounds" until C3 is proven or checked exactly.
- **Configurations beyond two flags.** At d ≥ 7, the 2-flag-type intuition does not cover 3+ faults inside one octagon gadget. Those configurations are handled by the exhaustive / toll-table search, not by any per-circuit property. Say so explicitly.

Sources consulted (primary): arxiv.org/abs/1708.02246, /2306.12862, /2403.09978, /2106.02649, /1911.00355, /2407.00607, arxiv.org/html/2609.21376v3, plus the arXiv export API for all ids. Du et al. listing: [Bohrium](https://www.bohrium.com/paper-details/parallel-flagged-fault-tolerant-error-correction-for-stabilizer-codes-of-distance-5/985484887144267871-57008) (DOI 10.1002/qute.202300291; full text not accessible).
