# Thesis Plan

This file tracks the progress of the thesis project. The research design is in `docs/thesis_proposal_v3.md` (in Vietnamese, the version submitted to the university); this file only tracks what is done, what is next and what is still undecided. 

**Last updated:** 2026-12-06

## How to maintain this file

- Update the status table and the task checkboxes whenever a task is finished or its scope changes.
- A phase is `done` only when its exit criterion is met and the project owner has reviewed the deliverable.
- Record every decision that shapes the project in the decision log, with its date and reason.
- Finished results are logged in `PROGRESS.md` (repository root) with numbers, file paths, decisions and limitations, in enough detail to write the Phase 1 report from it. This file tracks tasks and decisions; `PROGRESS.md` holds the record of what was done.
- The thesis must contribute a solution, not only a comparison. RQ1-RQ3 are diagnostic; RQ4 (Phase 5) is the method contribution.
- Every run before the configurations are frozen is exploratory (proposal Section 6.5). Confirmatory results come only from the test set, run once under an owner-approved protocol in `experiments/` (see `experiments/README.md`).

## Status overview

Status values: `not started`, `in progress`, `in review`, `done`.

The work is organised in rounds. Phase 1 is one complete pass through the whole pipeline at small scale on the existing graph, ending in a progress report submitted to the university. Phase 2 is the full-scale study of proposal Section 10.

| Phase | Deliverable | Status |
|---|---|---|
| 0. Project skeleton | Tooling, schemas, experiment workflow, data sync, model serving | done |
| 1. First complete round on the existing graph | Progress report `docs/phase1_report.md`: reference graph method, 500-question set, M0-M3 with variants, metrics, result tables, preliminary conclusions (RQ1-RQ3 only) | in progress |
| 2. Full-scale study | Thesis-scope graph, about 2,000 questions with development/test split, configuration selection, main experiment and ablations, RQ4 method, manuscript | not started |

**Current focus:** Phase 1. The working procedure for it is still to be agreed with the owner.

## What already exists

Built during the exploratory work of November 2026. None of the accuracy numbers from it are thesis results (decision log, 2026-11-25).

| Item | State | Use in Phase 1 |
|---|---|---|
| Graph pipeline v2 (`graph/`): simplification without merging roads, carriageway labels, junction layer, places, frozen turn restrictions, review cards | Working, tested | Kept; described in the report |
| Reference graph `hcmc_district1_v3_p2` (one rectangle around District 1; 2,169 nodes, 4,651 edges; 528 streets of which 299 regular; 1,247 junctions; every regular street and junction reviewed, 21 streets excluded) | Frozen | Road and street layers kept unchanged; ward membership is added in a new version |
| Coverage survey, name normalization, map rendering | Working | Kept |
| Question generator, benchmark v0.3 (250 questions, 7 templates) | Trial | Generator extended; v0.3 is replaced by the 500-question set |
| Text corpus `hcmc_district1_v3_p2_text_v2` | Has a duplicated "Đường Đường" prefix; no ward information | Replaced by a new corpus version |
| M0, M1, M3, M3N, M3T, M2 (LightRAG); runner, scoring, error stages, cost logging | Trial | Kept; A1 (oracle information) is added |
| Runs EXP-001 and EXP-003 (Ollama, 4-bit weights) | Exploratory | Not reported; Phase 1 results come from new runs on the server |
| vLLM serving on the server, data sync through Google Drive | Working | Kept |

## Phase 1: first complete round on the existing graph

**Scope agreed with the owner (2026-12-06):**

- The graph extent stays as it is; ward boundaries are added so that L5 can ask about a named area.
- 500 questions, 100 per type, with varied templates (about 10 templates per type). Question wording is written by Claude; answers and evidence are always computed from the graph by code.
- The owner reviews 100 questions by hand; this review does not block the other work and its result is added to the report when available.
- Methods: M0, M1, M2 (LightRAG), M3, M3N, M3T, and A1 (oracle information) as the ceiling. One configuration per method. Model: Qwen2.5-7B-Instruct on the project's vLLM. No M4, no RQ4.
- All Phase 1 results are exploratory in the sense of proposal Section 6.5, and the report says so.
- The report is written in Vietnamese as markdown with mermaid diagrams, follows the proposal, and cites sources to the standard of a master's thesis. The owner produces the PDF.

**Exit criterion:** `docs/phase1_report.md` is complete, every number in it is generated from immutable runs or from the frozen data, and the owner has reviewed it.

### 1.1 Reference graph with wards

- [x] Check which ward boundaries OSM carries for the rectangle after the 2025 administrative merger; download and freeze them next to the snapshot (source, date, checksum)
- [x] Rule for assigning a street segment to a ward (segments on a boundary, streets crossing several wards), with unit tests on hand-checked cases
- [x] Ward membership as a separate frozen layer next to `hcmc_district1_v3_p2` (`hcmc_district1_v3_p2_wards_v2`); the graph is not rebuilt (decided 2026-12-06)
- [ ] Map of the wards over the graph for visual checking
- [ ] Numbers for the report: counts per road class and street category, size of the whole graph in tokens against the model context limit, review statistics, turn-restriction statistics

### 1.2 Question set (500 questions)

- [x] Fact inventory: the fact types the graph supports, each with a precise definition
- [x] Template designs, about 10 per type, each with a structured question specification (type, slots, conditions) from which code computes the answer and the evidence; L1 includes non-boolean attributes; L5 asks about a named ward
- [x] Answer, evidence and feature code for every new template, with unit tests on small hand-checked subgraphs
- [x] Capacity table: number of valid candidates per template on this graph
- [x] Sampling with a fixed seed: 100 per type, spread over templates, balanced answers where they would be skewed, excluded streets never asked
- [x] Question wording written by Claude from each specification
- [x] Automatic checks of every question: all slot names present and spelled exactly, required conditions stated, wording consistent with the specification, one unambiguous answer
- [x] Independent second pass: a separate check that re-derives the specification from the wording alone and compares it with the stored one; disagreements are fixed or dropped and counted
- [x] Review sheet of 100 questions (20 per type, random, fixed seed) for the owner, with the three criteria of proposal Section 6.3
- [x] Owner review of the 100 questions (not blocking); result added to the report (2026-12-14: overall judgement, C1 100%, C2 about 80-85%, C3 100%)
- [x] Benchmark version frozen in `data/benchmark/` with a manifest

### 1.3 Knowledge sources for the methods

- [x] New text corpus version: fixes the duplicated prefix, states the ward of each street; bge-m3 embeddings from the server
- [x] LightRAG index over the new corpus, built on the server; time and tokens logged
- [x] M3 family: seeding from a named ward for L5, with truncation rate recorded
- [x] A1: oracle context written from the evidence of each question

### 1.4 Experiment

- [x] Protocol `experiments/EXP-004-.../protocol.md`: methods and settings, model, metrics, tables, what counts as exploratory
- [ ] Owner approval of the protocol
- [x] Runs on the server: M0, M1, M2, M3, M3N, M3T, A1
- [x] Result tables and error analysis generated by script from the runs

### 1.5 Progress report

`docs/phase1_report.md`, in Vietnamese, with the reference list of the proposal.

- [x] Relation to the proposal: which research questions and sections this round covers, and what differs from the proposal
- [x] Reference graph method: each processing step, what it does and why, scope, limits; pipeline diagram in mermaid
- [x] Question generation method: how questions and answers are produced, why an answer is correct, the checks, the reliability evidence, limits of LLM-written questions
- [x] Methods: what each one does and its exact setup
- [x] Metrics
- [x] Result tables: accuracy per method and question type, floor and ceiling, error stages, cost
- [x] Preliminary conclusions for RQ1-RQ3 and what they imply for Phase 2
- [ ] Owner review

## Phase 2: full-scale study (outline)

Follows proposal Section 10; detailed when Phase 1 is closed.

- Graph at the thesis scope: extent, main-road definition, review policy at scale, check against reality on 100-200 segments
- About 2,000 questions with a development/test split by template, independent second reviewer and Cohen's kappa, about 100 free-form questions
- Declared design space and equal tuning budget per representation; M4; HippoRAG 2
- Decision point, main experiment on the test set, ablations A1-A4, RQ4 method, manuscript

## Open questions

| ID | Question | Needed by | Status |
|---|---|---|---|
| Q2 | Which 2-3 open-weight models are used for the thesis experiments? They need good Vietnamese and tool calling; the A1 ceiling is an input. | Phase 2 | open |
| Q4 | M2 framework: the proposal names both LightRAG and HippoRAG 2. Is HippoRAG 2 kept? | Phase 2 | open |
| Q6 | Which RQ4 direction is pursued? Decided at the decision point from the measured headroom. | Phase 2 | open |
| Q7 | Is part of the M1 text rewritten by an LLM into natural prose (proposal Section 9, "if time allows")? | Phase 2 | open |
| Q8 | Extent of the reference graph: which areas, and how large? Must allow nested steps for A4. | Phase 2 | open |
| Q9 | Area unit for L5: wards from OSM, or fixed named polygons? | Phase 1, task 1.1 | wards (2026-12-06); fixed polygons only if OSM has no usable ward boundaries |
| Q10 | Which `highway` classes count as main roads, and are alleys kept in the road layer for routing only or removed entirely? | Phase 2 | open |
| Q11 | Review policy for a larger graph: full review or flagged cards plus a sample? | Phase 2 | open |
| Q12 | Independent source for the real-world check. Google Maps content may not be used to build datasets (decision of 2026-11-24); whether a manual agreement check is permitted, or another source (street-level imagery with an open licence, field check) is used, must be settled. | Phase 2 | open |

Resolved earlier: Q1 (study area for the exploratory work: a fixed rectangle around District 1), Q3 (dedicated serving: the project's own vLLM, `deploy/vllm/`), Q5 (RQ4 survey: `docs/rq4_method_directions_survey.md`).

## Risks

| Risk | Mitigation |
|---|---|
| A larger extent makes the manual graph review too expensive | Decide the review policy (Q11) together with the extent (Q8) |
| Removing alleys disconnects main roads or changes legal routes | Measure in task 1.1 before deciding Q10 |
| No usable ward boundaries on OSM after the 2025 merger | Fixed named polygons (Q9) |
| A weak method reflects a poor implementation | Declared design space, equal tuning budget, sensitivity (proposal Section 6.5) |
| Small models cannot solve hard question types even with the evidence | A1 first; the ceiling decides which cells are compared and which models are used |
| Routing has no headroom (question type decides everything, or M4 dominates on accuracy and cost) | Headroom measured at the decision point; fallback direction |
| M2 index building is expensive | Build on the server (about 15 s per pack); measure on a subset first |
| The shared GPU is needed by other users | Stop the project containers when idle; check GPU memory before loading |

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-11-16 | Code, comments and repository documents are in English; no emoji | Owner requirement |
| 2026-11-16 | Stack: Python 3.12, `uv`, ruff, mypy strict, pytest, pydantic v2 schemas | Explicit, typed, reproducible code |
| 2026-11-16 | Experiments are tracked with files (`experiments/` protocols, immutable `runs/`), without MLflow or DVC for now | Fewer dependencies; sufficient at the planned scale |
| 2026-11-16 | Every experiment needs an owner-approved protocol before any run | Clean and defensible experiments |
| 2026-11-16 | Development and the pilot use the shared vLLM server (Qwen3-32B) as a client only | Final models are not chosen yet; nothing outside the project may be modified |
| 2026-11-16 | Milestone order as listed above | Agreed with the owner |
| 2026-11-16 | Study area is a fixed rectangle around District 1 (west 106.680, south 10.755, east 106.713, north 10.797), drivable network, OSMnx simplification on | The owner does not need the exact administrative boundary; a fixed rectangle is reproducible and independent of how OSM draws district borders |
| 2026-11-16 | RQ4 direction is not ranked in advance; it is chosen by stated conditions after the pilot | The survey shows where gaps exist, but which direction is worth pursuing depends on pilot data |
| 2026-11-16 | Every question records the five items of survey Section 7.2 (directed evidence, direction dependence, structural features, per-representation outcome and cost, entity-linking difficulty) | Keeps all three RQ4 directions open without regenerating the benchmark |
| 2026-11-16 | RQ4 added: design a method from the RQ1-RQ3 findings that is more accurate or cheaper than the best single representation | The thesis must contribute a solution with novelty, not only compare existing methods |
| 2026-11-24 | Primary environment moves to the owner's local Mac; LLMs run locally with Ollama; the vLLM server stays supported through configuration; git-ignored data is synced with the server through Google Drive | The owner works from home; keeps both backends usable |
| 2026-11-24 | No attribute is filled in from other sources (Google Maps) or imputed; questions use attributes only where OSM carries them | Google Maps terms forbid building datasets from its content; ground truth is defined against OSM; imputed values would be guesses, not facts |
| 2026-11-24 | Processed graph = two layers: the OSM road graph reduced to its largest strongly connected component, unchanged otherwise; and a street layer that joins same-name pieces within 200 m along the network, with reviewed overrides for the rest | Routing stays exact on OSM edges, while streets that OSM stores in pieces become one entity; every non-automatic case is an explicit, reasoned decision |
| 2026-11-24 | A second snapshot `hcmc_district1_v2` (same rectangle, 2,026 nodes, 4,451 directed edges, sha256 `94e84d85...`) is downloaded on the local machine and is the one used from now on; `hcmc_district1` stays on the server and is not used further | The first snapshot is not available locally, and re-downloading an existing area id is forbidden. Nothing depended on the first snapshot except its coverage report |
| 2026-11-25 | Phase 1 priority: the processed graph (how OSM data is turned into the reference graph) is the most important Phase 1 output. Graph v2 is built with a documented processing design and a review of every regular street and every junction before any thesis result is produced | The reference graph is a claimed contribution (a large, verified road-network graph), and processing rules found on a small area must scale to larger areas without hidden bugs |
| 2026-11-25 | EXP-001 and EXP-002 on graph `hcmc_district1_v2_p1` / benchmark v0.2 are pipeline trials only. The running LightRAG index is completed and M2 is run once for reference; EXP-002 is not run on the old graph. All Phase 1 experiments are rerun on graph v2 with a regenerated corpus, LightRAG index and benchmark | Map review found modelling gaps (divided roads, junction clusters) that change answers and corpus text |
| 2026-11-25 | A divided road (two parallel one-way carriageways of one street in opposite directions) is a two-way road with a median, not a one-way road; it gets its own direction status | Matches common understanding ("is Nguyễn Huệ one-way?" is answered "no"); OSM models each carriageway as a separate one-way way |
| 2026-11-25 | Two streets meet when they reach the same junction, where a junction may be a cluster of nodes (roundabout, both carriageways of a divided road, short connecting links), not only when they share a node | Streets at a roundabout or across a divided road meet in reality although OSM gives them different nodes |
| 2026-11-25 | OSM discrepancies (OSM disagrees with reality): OSM stays the ground truth and the affected street or junction is excluded from questions; OSM data is never corrected (design Q-A, option a) | Keeps "correct with respect to OSM" clean and reproducible |
| 2026-11-25 | Turn restrictions: OSM restriction relations are frozen with the snapshot; unconditional restrictions that apply to cars are enforced in routing; route questions whose answer passes a time-conditional restriction are excluded (design Q-B, option ii) | 391 restrictions exist in the area (107 unconditional, mostly for cars); ignoring them makes "legal route" answers illegal in reality; a time-free rule avoids adding a time of day to every question |
| 2026-11-25 | Graph v2 review covers every regular street and every junction where regular streets meet; alley-only junctions are not reviewed (design Q-C) | Phase 1 questions do not use alleys |
| 2026-11-25 | Owner delegated all graph v2 decisions overnight; every decision is logged in `PROGRESS.md` | Owner away |
| 2026-11-25 | The office server is the primary environment for all model work (index building, experiment runs, thesis results), served by the project's own vLLM (`deploy/vllm/`). The Mac is used for code and processing without a model and for trials with a local model. | A 10 percent LightRAG indexing trial on the server took about 15 s per pack (Qwen2.5-14B, bfloat16, vLLM) against about 109 s per pack on the Mac (Ollama, Q4_K_M); a full index is about 40 minutes instead of over 4 hours |
| 2026-11-25 | Each method (M0-M3) must be shown to be well implemented before methods are compared: design choices explored on the development set, sensitivity reported, retrieval errors separated from usage errors. M4 is not needed for now. | Owner requirement: the standard reviewer question is whether a weak result reflects the limit of a method or a poor implementation of it |
| 2026-11-25 | No further experiment is run until the research methodology of the thesis is defined and agreed. All runs so far (EXP-001, EXP-003) are exploratory. | Owner decision: without an agreed methodology the results cannot prove anything |
| 2026-12-05 | `docs/thesis_proposal_v3.md` is the current research design; `docs/thesis_proposal.md` (v1) and `docs/thesis_proposal_v2.md` are superseded. The proposal is written in Vietnamese because it is the document submitted to the university. | v3 adds the fairness rules (Section 6.5), the development/test split for the whole thesis and the RQ4 headroom check that the methodology discussion of 2026-11-25 asked for |
| 2026-12-05 | The plan is reorganised into the six phases of proposal Section 10. Work done in November 2026 is kept as tooling and as hypotheses; benchmark v0.3 and the runs EXP-001 and EXP-003 are not thesis results | One configuration per method, no development/test split, 7 templates, L5 not over named areas, 4-bit weights |
| 2026-12-06 | Phase 1 is one complete round on the existing graph `hcmc_district1_v3_p2` (extent unchanged, ward boundaries added), ending in a progress report for the university. The full-scale study of the proposal is Phase 2. | Owner decision: the graph and the question set belong together, so the first round is finished on the graph that exists before anything is scaled up |
| 2026-12-06 | Phase 1 question set: 500 questions, 100 per type, varied templates. Wording is written by Claude; answers and evidence are computed by code. The owner reviews 100 questions later; the review does not block other work. The proposal keeps its human-review and kappa procedure for the full study; the report states exactly how the Phase 1 data was produced. | Owner decision; what matters is that every question-answer pair is correct and that the procedure is described openly |
| 2026-12-06 | Phase 1 experiment scope: M0, M1, M2 (LightRAG), M3, M3N, M3T and A1, one configuration each, Qwen2.5-7B on the project's vLLM; no M4, no RQ4; results are exploratory. | Owner decision |
| 2026-12-06 | Phase 1 report: Vietnamese, markdown with mermaid diagrams, citations to master's-thesis standard; the owner produces the PDF. | Owner decision; the report is submitted to the university |
| 2026-12-06 | Phase 1 working arrangement: a second Claude session (Opus 5.5) does the implementation (coding, data, experiment runs); the Fable session sets direction and reviews. The owner does not take part while they work, and the reviewing session approves protocols and deliverables in the owner's place for Phase 1. The owner reviews the final report and 100 questions afterwards. | Owner decision |
