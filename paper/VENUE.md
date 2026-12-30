# Venue selection for the two-flag 4.8.8 paper

Compiled 2026-11-30. Every external fact below was read on the page whose URL is given in
Section 9 on that date, unless it is marked *not verified*. Journal references of related
papers were taken from the arXiv export API on the same date (Section 2).

**Update, 2026-12-30.** The condition named at the end of Section 1 is met: the classification is proved for every odd
d >= 9 and verified in Lean, and the article has a study of logical error rates and decoders. Weaknesses 1 and 2 of
Section 7 no longer hold in that form (one code family and one kind of gadget remain). Physical Review A stays a safe
choice; PRX Quantum is now the suggested first choice (the closest papers of
this line appeared there; it asks for a popular summary of at most 150 words and charges for publication, Section 6),
Quantum the second. The owner and the co-authors decide. The article is
set in REVTeX. `scripts/make_submission.py` packs the sources.

## 1. Recommendation

| | Journal | Article type | Why |
|---|---|---|---|
| **First choice** | **Physical Review A** | **Regular Article** (not a Letter) | The parent paper, whose Appendix B poses the question this work answers, is Phys. Rev. A 110, 032411 (2024). PRA lists quantum information science in its scope, has no length limit for Regular Articles, has a recent run of flag fault-tolerance papers, charges nothing on the subscription route, and its publisher's current AI policy explicitly permits the kind of substantive AI assistance this project used, provided it is disclosed. |
| **Fallback** | **Quantum** | Research paper | Chamberland-Beverland (the flag framework this work contrasts itself with), Prabhu-Reichardt and Derks et al. are there; its stated criteria weigh reproducibility and an honest statement of scope and limitations, which is the strongest side of this work; the fee is voluntary and can be waived without justification; its AI rule is simple (disclose in the author-contribution statement). Its stated bar ("correct research that incrementally improves a limited technique is below threshold") is the risk. |
| Second fallback | IEEE Transactions on Quantum Engineering | Regular article | Liou-Lai's flag-sharing circuits for the same d = 5 4.8.8 code appeared there in 2025. Use it if both journals above decline on significance rather than on correctness. APC 1,850 USD. |

Not recommended as a first submission: **PRX Quantum** (asks for an "exceptional" advance; this
work is exact and complete but narrow: one code family, d <= 9, no logical-error-rate study) and
**Physical Review Research** (same publisher and comparable bar to PRA, but a mandatory APC of
2,910 USD; consider it only if PRA's editors offer a transfer and funds exist).

A Letter in PRA is not appropriate: Letters are limited to 4,500 words and are "reserved for
work of particular importance", while the claim here cannot be stated honestly without the
model, the definition of the schedule space, and the description of the certificate.

The recommendation should be revisited if the parallel research produces a certified d = 11
result or a structural proof that the block conditions are distance-independent. A statement
"valid for all odd d >= 9" would change the significance assessment (Quantum or PRX Quantum
would then be reasonable first choices). As of this writing neither research directory contains
a REPORT.md, so nothing from them is used.

## 2. Where the parent paper and the closest related work were published

Verified against the arXiv export API (`https://export.arxiv.org/api/query?id_list=...`) on
2026-11-30; the first entry was also read on its arXiv abstract page.

| Work | arXiv | Published as | DOI |
|---|---|---|---|
| Pato, Tansuwannont, Brown, "Concatenated Steane code with single-flag syndrome checks" (the parent paper; 13 pages, 12 figures; v3 of 13 Aug 2024 adds the source code) | 2403.09978 | **Phys. Rev. A 110, 032411 (2024)** | 10.1103/PhysRevA.110.032411 |
| Pato, Tansuwannont, Huang, Brown, "Optimization tools for distance-preserving flag fault-tolerant error correction" | 2306.12862 | PRX Quantum 5, 020336 (2024) | 10.1103/PRXQuantum.5.020336 |
| Chao, Reichardt, "Quantum error correction with only two extra qubits" | 1705.02329 | Phys. Rev. Lett. 121, 050502 (2018) | 10.1103/PhysRevLett.121.050502 |
| Chao, Reichardt, "Flag fault-tolerant error correction for any stabilizer code" | 1912.09549 | PRX Quantum 1, 010302 (2020) | 10.1103/PRXQuantum.1.010302 |
| Chamberland, Beverland, "Flag fault-tolerant error correction with arbitrary distance codes" | 1708.02246 | Quantum 2, 53 (2018) | 10.22331/q-2018-02-08-53 |
| Chamberland, Kubica, Yoder, Zhu, "Triangular color codes on trivalent graphs with flag qubits" | 1911.00355 | New J. Phys. 22, 023019 (2020) | 10.1088/1367-2630/ab68fd |
| Chamberland, Zhu, Yoder, Hertzberg, Cross, "Topological and subsystem codes on low-degree graphs with flag qubits" | 1907.09528 | Phys. Rev. X 10, 011022 (2020) | 10.1103/PhysRevX.10.011022 |
| Tansuwannont, Leung, "Achieving fault tolerance on capped color codes with few ancillas" | 2106.02649 | PRX Quantum 3, 030322 (2022) | 10.1103/PRXQuantum.3.030322 |
| Tansuwannont, Leung, "Fault-tolerant quantum error correction using error weight parities" | 2006.03068 | Phys. Rev. A 104, 042410 (2021) | 10.1103/PhysRevA.104.042410 |
| Tansuwannont, Chamberland, Leung, "Flag fault-tolerant error correction, measurement, and quantum computation for cyclic CSS codes" | 1803.09758 | Phys. Rev. A 101, 012342 (2020) | 10.1103/PhysRevA.101.012342 |
| Tansuwannont, Pato, Brown, "Adaptive syndrome measurements for Shor-style error correction" | 2208.05601 | Quantum 7, 1075 (2023) | 10.22331/q-2023-08-08-1075 |
| Reichardt, "Fault-tolerant quantum error correction for Steane's seven-qubit color code with few or no extra qubits" | 1804.06995 | Quantum Sci. Technol. 6, 015007 (arXiv gives "(2020)") | 10.1088/2058-9565/abc6f4 |
| Prabhu, Reichardt, "Fault-tolerant syndrome extraction and cat state preparation with fewer qubits" | 2108.02184 | Quantum 7, 1154 (2023) | 10.22331/q-2023-10-24-1154 |
| Prabhu, Reichardt, "Distance-four quantum codes with combined postselection and error correction" | 2112.03785 | Phys. Rev. A 110, 012419 (2024) | 10.1103/PhysRevA.110.012419 |
| Anker, Marvian, "Flag gadgets based on classical codes" | 2212.10738 | PRX Quantum 5, 040340 (2024). arXiv carries no journal reference; this one comes from a web search (NSF PAR, OSTI and DOAJ records), not from the publisher page | *check DOI at the publisher before citing* |
| Takada, Fujii, "Improving threshold for fault-tolerant color code quantum computing by flagged weight optimization" (4.8.8) | 2402.13958 | PRX Quantum 5, 030352 (2024) | 10.1103/PRXQuantum.5.030352 |
| Liou, Lai, "Reducing quantum error correction overhead with versatile flag-sharing syndrome extraction circuits" ([[17,1,5]] 4.8.8 and [[19,1,5]]) | 2407.00607 | IEEE Trans. Quantum Eng. 6, 3101524 (2025) | 10.1109/TQE.2025.3572764 |
| Derks, Townsend-Teague, Burchards, Eisert, "Designing fault-tolerant circuits using detector error models" | 2407.13826 | Quantum 9, 1905 (2025) | 10.22331/q-2025-11-06-1905 |
| Lacroix et al., "Scaling and logic in the color code on a superconducting quantum processor" | 2412.14256 | Nature 645, 614-619 (2025) | 10.1038/s41586-025-09061-4 |
| Du, Ma, Liu, Duan, Fei, parallel flagged syndrome extraction for [[17,1,5]] | none | Adv. Quantum Technol. 7, 2300291 (2024), as recorded in `report/references.bib`; **not read** (no arXiv version, publisher page inaccessible) | 10.1002/qute.202300291 |
| Landahl, Anderson, Rice, "Fault-tolerant quantum computing with color codes" (first 4.8.8 circuit-level study) | 1108.5738 | preprint only | |
| Beverland, Huang, Kliuchnikov, "Fault tolerance of stabilizer channels" | 2401.12017 | preprint only (per arXiv) | |
| Gidney, Jones, "New circuits and an open source decoder for the color code" | 2312.08813 | preprint only (per arXiv) | |
| Kishony, Fowler, "Color code off-the-hook" | 2603.28852 | preprint only | |
| Shutty, "Denser planar color codes" (4.8.8 superdense circuits, d = 3, 7, 11, 15) | 2609.21376 | preprint only (v3) | |
| Issa, Martonosi, "Junction hook errors in the color code" | 2610.33347 | preprint only | |
| Cheng, Guo, Pan, "Certifying quantum code and circuit distances at scale" | 2611.08247 | preprint only | |

Pattern. The flag fault-tolerance line this work belongs to is split between APS journals
(PRL, PRX, PRX Quantum, **four papers in PRA: 2020, 2021, 2024, 2024**) and Quantum (four
papers), with single papers in NJP, QST and IEEE TQE. The direct predecessor and the two
earlier Tansuwannont papers that supply the weight-parity argument and the cyclic-code flag
schemes are in PRA; the papers that set frameworks (distinguishable fault sets, CB flag
circuits, flags for any code) are in PRX Quantum and Quantum.

Recent PRA activity on the topic, from a site-restricted search (titles from the search
snippets only, pages not read): Phys. Rev. A 113, 042416 (2026), a 3D color-code
fault-tolerance article that mentions flag qubits, and Phys. Rev. A 112, L040401 (2025), a
Letter on fault complexes. The search surfaced no 2025-2026 PRA article on flag circuits for
2D color codes; the comparable PRA articles remain the four listed above.

## 3. Physical Review A: what the journal expects

**Scope.** PRA "covers atomic, molecular, and optical physics, foundations of quantum
mechanics, and quantum science"; "Quantum information science" and "Quantum technologies" are
listed subject areas. (About page.)

**Article types and length.** Regular Articles: no length limit ("takes a flexible approach to
length and welcomes longer papers"). Letters: at most 4,500 words, priority handling, the
submission letter must justify the short format, importance judged on "current interest and
significance of the advance to the field". Comments and Replies: 3,500 words. (Authors page.)
Our target of 12-16 two-column pages plus appendices is in line with the parent paper (13 pages,
12 figures).

**Format.** LaTeX preferred, REVTeX template `apstemplate.tex`; a PDF suffices for review but
proper source files speed up production. American English; titles in references are
encouraged. Current REVTeX is 4.2f; the locally installed TeX Live 2026 has `revtex4-2.cls`
(4.2f), `aps4-2.rtx` with the `pra` and `reprint` options, and `apsrev4-2.bst`. Proposed
preamble: `\documentclass[aps,pra,reprint,superscriptaddress,longbibliography]{revtex4-2}`
(`longbibliography` prints article titles). The REVTeX home page fetched does not list
required options per journal; the class file is the source for the option names.

**Supplemental Material.** The paper "must stand on its own" without it; it is for
non-essential information such as calculation parameters, derivations, computer codes. It is
cited in the reference list with the standard "See Supplemental Material at [URL]" wording, and
every reference cited in the Supplemental Material must also appear in the main reference list.
Editors may ask for material to be moved into the main text or appendices. Consequence for us:
the theorems, the assumptions, the certificate scheme and the block-method lemma must be in
the article or its appendices; the 60-page proof report can be Supplemental Material only as
the *full* version of proofs that are sketched in the article.

**Cover letter.** Context of the results, key findings, relevant submission history, suggested
or excluded referees.

**Data Availability Statement.** Required for all published articles (Section 5).

**AI use.** "Any substantive use of AI tools must be disclosed in the paper" (Section 4).

**Contact author.** The PRX Quantum author page states that a byline footnote must give the
post-publication contact author's e-mail; APS-wide practice is the same. The draft carries no
e-mail address by instruction; **one will have to be added before submission**.

**Cost and speed.** PRA is a hybrid journal: publication is free on the subscription route; the
optional open-access APC is 2,910 USD (2026 list). The arXiv preprint provides open access
without it. 2025 figures on the About page: impact factor 3, 2,579 papers, median 49 days to
first decision after review, 143 days from submission to publication.

**Editorial criteria.** The Authors page says Regular Articles must "meet Physical Review A's
editorial criteria and scope" but the fetched pages do not spell the criteria out beyond the
APS-wide standard of "validity, novelty, importance, and quality of presentation" and the
requirement that a researcher "of reasonable skill" could reproduce the work. *The exact PRA
acceptance wording was not found on the pages read.*

## 4. APS policy on AI tools (in force since 17 June 2026)

URL of the rule: https://journals.aps.org/authors/ai-based-writing-tools (page title
"Appropriate Use of AI Tools"; the same text is served at
https://journals.aps.org/authors/appropriate-use-ai-tools). Announcement of the update, dated
17 June 2026: https://www.aps.org/about/news/2026/06/releases-updated-ai-policy-journals. The
update replaced the earlier rule that allowed AI only to polish, condense and lightly edit.
Third-party summaries (university compliance tables, BioRender's policy checker) still describe
the old rule and should be ignored.

Substance of the rule for authors, as read on the page:

1. AI tools "may be used to assist with aspects of research, manuscript preparation, and peer
   review". Authors must review and refine all AI-generated content.
2. "AI tools cannot replace authors' expertise, judgment, or accountability." An AI program
   "cannot be held accountable and cannot be listed as an author".
3. Authors must keep a record of any AI use.
4. Every *substantive* use must be disclosed. The page lists as substantive: scientific
   reasoning or interpretation; drafting or revising scientific claims, conclusions or
   explanations; literature synthesis beyond routine organisation; figure generation or image
   analysis; derivations, calculations, simulations, numerical or statistical analysis; code
   generation or debugging that materially affects results. Light polishing, condensing or
   editing needs no disclosure.
5. Where: an "AI Use Disclosure" section placed below the Conflicts of Interest statement; AI
   used to conduct the research is also described in the Methods, alongside the other methods;
   AI-generated figures are stated and explained in the figure caption.
6. What: the tool's name and version, how it assisted, and how the authors directed and
   verified its output. Editors may ask for more documentation.
7. Authors must check that the tool's terms claim no rights over their content, and must verify
   that AI-generated figures are accurate and infringe no third-party rights.
8. Confidentiality: peer-review material (referee reports, in whole or in part) may not be
   uploaded to unrestricted AI tools; a tool is acceptable only if its terms state that uploads
   are not used for training. This applies to the authors when they answer referee reports.

What this means for this paper. Every category in item 4 applies: the verifier, the checker,
the Stim pipeline and the analysis code were generated or debugged with AI assistance, the
proof text and the literature synthesis were drafted with it, and so were the figures and (if
the present plan is followed) the manuscript. The disclosure therefore has to be a real
section, not a sentence. It must contain facts that only the owner has:

- the list of tools **with versions** used in each phase (2025-06 to 2026-11). This plan does
  not state them, because the repository does not record them; the session logs do. At least
  the November 2026 iterations in `RESEARCH_LOG.md` were run as AI coding-agent sessions.
- how the work was directed (the owner posed the question, set scope and compute policy, took
  the decisions recorded in `RESEARCH_LOG.md`), and
- how the output was verified. The honest account is the verification architecture itself: no
  count rests on AI-written reasoning; each invalid schedule has an explicit fault set checked
  by XOR, each valid one is proved by two exact searches in a checker that shares no code with
  the generator, and an independent Stim pipeline agrees. But the checker and the proofs were
  also AI-drafted, and the "referee rounds" and "auditor" of the research log were AI agents,
  not people. The disclosure must say so, and the paper must not use "refereed", "audited" or
  "independently reviewed" in a way that suggests human review. **The author must personally
  read and vouch for the short trusted core** (the problem statement and the witness check of
  `certify/certcheck.cpp`, the block-method lemma, the statements and proof sketches printed in
  the article). This is what item 2 requires, and it is also the answer to the first question
  a referee will ask.

A draft of the section belongs in the manuscript from the first version, with `\todo` marks at
the tool names and versions.

## 5. Data and code availability

APS policy (pilot page, policy extended to all Physical Review journals by the end of 2024;
PRA's author page confirms a Data Availability Statement is required for all published
articles):

- Authors choose a pre-scripted statement at submission; it is printed as a separate paragraph
  after the Acknowledgments. Example: "The data that support the findings of this article are
  openly available" followed by the citation.
- "Research data" includes code and software.
- Public sharing is encouraged, not required; if data are not public the reason is published
  and the data must be given to editors, referees and readers on reasonable request.
- A repository with a citable identifier is preferred (Zenodo, Dryad, Figshare, Harvard
  Dataverse, OSF are named for the general case). Supplemental Material files "shouldn't
  replace a repository".

For this work the statement should be the "openly available" one, citing a Zenodo deposit of a
tagged release (code, the three valid lists with their SHA-256 values, the certificate summary,
the Stim result tables). To do before that deposit: add a LICENSE file (the repository has
none); confirm the licence under which the Pato-Tansuwannont-Brown release in `baseline/` may
be redistributed, or drop `baseline/` from the archive and cite their Zenodo record
10.5281/zenodo.13312437 instead; push the branch and tag.

## 6. Comparison

| | Physical Review A | PRX Quantum | Physical Review Research | Quantum | IEEE Trans. Quantum Eng. |
|---|---|---|---|---|---|
| Publisher / model | APS, hybrid | APS, gold OA | APS, gold OA | community non-profit, OA, arXiv-first | IEEE, gold OA |
| Stated bar | Regular Articles meeting the journal's criteria and scope; Letters for "particular importance" | "highly selective"; an exceptional advance, connection, capability or insight | extends knowledge; "high-quality, significant contribution"; "authoritative, substantial addition" | "a very significant technical or conceptual contribution"; incremental work on a limited technique is below threshold; correctness, significance, clarity, reproducibility, honest limits | engineering applications of quantum phenomena; regular, review and tutorial articles |
| Length | no limit (Letter 4,500 words) | no limit for research articles; 150-word popular summary required | not stated on the page read | no constraints; main results and assumptions within the first pages | not stated on the pages read |
| Cost to authors (2026) | 0 (subscription) or 2,910 USD for OA | 3,590 USD | 2,910 USD | voluntary 600 EUR, 100 EUR reduced, full waiver on request | 1,850 USD (one page; DOAJ lists up to 2,160 USD); waivers for low-income countries |
| Speed (publisher figures) | 49 d to first decision after review; 143 d to publication | 58 d; 211 d | 56 d; 165 d | not stated | 19.6 weeks to publication |
| Impact factor (publisher pages) | 3 | 12.3 | 4 | not stated on the pages read | 4.6 |
| AI rule | APS policy of Section 4 | same | same | disclose any AI use in the author-contribution statement; authors fully responsible | AI-generated text disclosed in the acknowledgments, with a citation to the AI system for the affected sections (IEEE policy, read on a sponsoring-society page) |
| Data / code | Data Availability Statement required; code counts as data | same | same | open code and data strongly encouraged; must be given to referees on request | not read |
| LaTeX | REVTeX 4.2, `pra` | REVTeX 4.2 | REVTeX 4.2 | `quantumarticle` encouraged, not required | IEEEtran |
| Precedent in this line | Pato et al. 2024 (parent); Tansuwannont-Leung 2021; Tansuwannont-Chamberland-Leung 2020; Prabhu-Reichardt 2024 | Pato et al. 2024 (tools); Tansuwannont-Leung 2022; Chao-Reichardt 2020; Takada-Fujii 2024; Anker-Marvian 2024 | none found in this line | Chamberland-Beverland 2018; Prabhu-Reichardt 2023; Tansuwannont-Pato-Brown 2023; Derks et al. 2025 | Liou-Lai 2025 |

## 7. Reasons, tied to what this work is

Strengths that matter for the choice.

1. It closes a question stated in a PRA article: one flag per octagon fails for all d >= 5
   (their Appendix B); we settle the two-flag case at d = 5, 7, 9 for the whole schedule space
   of 954 x 8! = 38,465,280 schedules. The readers who care are the readers of that article.
2. The result is exact and individually certified per schedule, with an independent checker
   and a physical-circuit corroboration. A PRA referee from the flag community can assess it;
   no length limit means the model and the certificate scheme can be stated in full.
3. Reproducibility is unusually complete (hashes, one-command certification in minutes), which
   fits both the APS data policy and Quantum's criteria.
4. The comparison with the parent paper's code (0 verdict mismatches on 6,700 schedules; the
   de-duplication issue in `spark_logical`) is of direct interest to the PRA readership, and is
   best published where the parent paper is.

Weaknesses that matter for the choice.

1. Narrow scope: one code family, one gadget family, the same schedule on every octagon,
   d <= 9. No logical-error-rate or threshold study, no decoder beyond the look-up decoder the
   criterion implies. This is below the "exceptional" bar of PRX Quantum and at risk under
   Quantum's "incremental improvement of a limited technique" clause.
2. The headline is computer-assisted; the structural explanation (two block types with
   distance-independent tolls) is supported, not proved. A journal looking for a theorem valid
   for all d will find the result incomplete; PRA regularly publishes exact finite-size
   results of this kind (the parent paper's distance-9 result is one).
3. Shutty's preprint (arXiv:2609.21376) gives full-distance 4.8.8 circuits without dedicated
   flags at d = 3, 7, 11, 15. Our d = 7 result is therefore not the first full-distance 4.8.8
   circuit; d = 5 and d = 9 are open there. This limits the novelty claim a selective journal
   would want, and must be stated plainly in the introduction.
4. Heavy AI assistance. All three publishers allow it with disclosure; APS's rule is the most
   explicit and the most recent, which lowers the risk of an editorial objection on form.
5. Single author with affiliation and funding not yet stated. This is neutral for PRA and
   Quantum formally, but the cost column matters: PRA (0) and Quantum (waivable) need no funds.

Why not a Letter anywhere: the statement "two flags suffice at d = 5, 7, 9" fits a Letter, but
the evidence is a certificate whose scope and trust base need pages; splitting into a Letter
plus a long article would double the refereeing for a result of this size.

## 8. Before submission (venue-related items only)

- [ ] Author list, affiliation(s), funding and compute acknowledgements from the owner. The
      draft uses `\affilTODO`. The relation to the authors of the parent paper (whose code is
      the baseline and whose group's cluster path appears in the research log) should be
      settled with them: co-authorship or acknowledgement is their and the owner's decision.
- [ ] Contact e-mail for the byline footnote (APS requirement).
- [ ] AI Use Disclosure with tool names and versions (Section 4); author's personal reading of
      the trusted core.
- [ ] LICENSE; licence of `baseline/`; Zenodo deposit with DOI; Data Availability Statement.
- [ ] arXiv posting (quant-ph) at or before submission; needed in any case for the Quantum
      fallback.
- [ ] Close the three residual novelty risks named in `report/sections/08_literature.tex`:
      read Du et al. (Adv. Quantum Technol. 7, 2300291), pin down the flag count in the
      Takada-Fujii gadget, look for Pato's PhD thesis; repeat the preprint search on the
      submission date.
- [ ] Check the publisher DOI for Anker-Marvian and the journal status of every "preprint
      only" row of Section 2 again on the submission date.
- [ ] Suggested referees: decide with the owner; the natural experts are authors of the papers
      in Section 2, some of whom may have a conflict of interest through the baseline.

## 9. Sources

Publisher and policy pages (all read 2026-11-30):

- PRA About (scope, metrics, OA): https://journals.aps.org/pra/about
- PRA Information for Authors (article types, length, Supplemental Material, cover letter,
  Data Availability, AI disclosure): https://journals.aps.org/pra/authors
- APS editorial policies and practices (general standards; no PRA-specific criteria on it):
  https://journals.aps.org/pra/authors/editorial-policies-practices
- APS AI policy, "Appropriate Use of AI Tools": https://journals.aps.org/authors/ai-based-writing-tools
  and https://journals.aps.org/authors/appropriate-use-ai-tools
- APS announcement of the updated AI policy (17 June 2026):
  https://www.aps.org/about/news/2026/06/releases-updated-ai-policy-journals
- APS Data Availability Statements: https://journals.aps.org/authors/data-availability-statements-pilot
- APS announcement of the refreshed data policy (Aug 2024; search result, summary only):
  https://aps.org/about/news/2024/08/refreshed-data-availability-journals
- APS article publication charges 2026: https://journals.aps.org/authors/apcs
- REVTeX home page (4.2f current): https://journals.aps.org/revtex
- PRX Quantum About: https://journals.aps.org/prxquantum/about
- PRX Quantum Information for Authors: https://journals.aps.org/prxquantum/authors
- Physical Review Research About: https://journals.aps.org/prresearch/about
- Quantum About: https://quantum-journal.org/about/
- Quantum instructions for authors (arXiv-first, criteria, AI disclosure, code and data):
  https://quantum-journal.org/instructions/authors/
- Quantum editorial policies: https://quantum-journal.org/about/editorial-policies/
- Quantum publication fee: https://quantum-journal.org/payment/
- IEEE TQE home: https://tqe.ieee.org/
- IEEE TQE description on the IEEE Photonics Society site (APC, AI rule, impact factor, time to
  publication): https://ieeephotonics.org/publications/transactions-on-quantum-engineering/
- IEEE TQE in DOAJ (APC figure that differs; search result only): https://www.doaj.org/toc/2689-1808

Papers:

- Parent paper: https://arxiv.org/abs/2403.09978 and https://doi.org/10.1103/PhysRevA.110.032411
- arXiv export API query used for Section 2 (26 identifiers):
  https://export.arxiv.org/api/query?id_list=2403.09978,2306.12862,1705.02329,1912.09549,1708.02246,1911.00355,2106.02649,2006.03068,2407.00607,2402.13958,1804.06995,2609.21376,2212.10738,2112.03785,2108.02184,1907.09528,1108.5738,2401.12017,2407.13826,2412.14256,2312.08813,2603.28852,2610.33347,2611.08247,2208.05601,1803.09758
- Anker-Marvian journal reference (search results): https://arxiv.org/abs/2212.10738,
  https://par.nsf.gov/servlets/purl/10572894,
  https://www.osti.gov/pages/biblio/2480748-flag-gadgets-based-classical-codes
- Recent PRA hits (snippets only): https://journals.aps.org/pra/pdf/10.1103/7cdb-px1d
  (Phys. Rev. A 113, 042416 (2026)); https://journals.aps.org/pra/pdf/10.1103/cjb4-l57n
  (Phys. Rev. A 112, L040401 (2025))
- Baseline dataset: https://doi.org/10.5281/zenodo.13312437

Not verified, stated as such above: the exact wording of PRA's acceptance criteria for Regular
Articles; the publisher DOI of Anker-Marvian; the content of the two recent PRA hits; the
contents of Du et al. 2024; IEEE TQE page limits and its data policy; whether the APS
end-matter order (Acknowledgments, Data Availability, Conflicts of Interest, AI Use Disclosure)
is fixed by the production office or by the author.
