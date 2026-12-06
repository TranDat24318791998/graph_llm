# EXP-004: Phase 1 first complete round on benchmark v0.4

| | |
|---|---|
| **Status** | completed (runs finished 2026-12-06 04:29; results in `results/`) |
| **Research question** | RQ1 (accuracy and cost per representation and question type), first evidence for RQ2 (retrieval errors against usage errors, with the oracle-context ablation A1) and RQ3 (what the LLM-built graph loses). RQ4 is out of scope. |
| **Approved by owner on** | 2026-12-06, by delegation. The owner stated on 2026-12-06 that Phase 1 proceeds without waiting for owner approval and that the reviewing session approves protocols in the owner's place; a protocol is still written before any run. This protocol was written before the LightRAG index build and before any EXP-004 run. |

**Standing of the results.** Exploratory. Each method runs in one configuration, which the working rules call a pipeline trial, not a result: nothing from this experiment supports a claim that one method is better than another in general. All 500 questions are the development split; no test split exists yet. The methodology document required by the working rules is not written; this round serves Phase 1 of `plan/PLAN.md` (every stage running end to end, first numbers for the Phase 1 report).

## 1. Question

On the reviewed reference graph extended with wards, how do accuracy, error stages and cost differ between representations of the same knowledge, per question type, on the 500 questions of benchmark v0.4? And how much of each representation's error remains when the required evidence is put into the context directly (A1)?

## 2. Hypotheses

Carried over from EXP-003, stated before any run; with 100 questions per type only large differences (about 15 points or more) can be shown.

- **Hypothesis** H1: the graph-context methods (M3, M3N, M3T) are more accurate than M1 and M2 on L2 and L3.
- **Hypothesis** H2: M2 is not more accurate than M1 on L3 and L4 (LightRAG stores an undirected graph).
- **Hypothesis** H3: every representation without the oracle context is weak on L4 and L5 (below 50% correct).
- **Hypothesis** H4: M0 is near the constant-guess baseline on every type.
- **Hypothesis** H5: with the oracle context, accuracy on L1 and L2 is high (above 80%), and the remaining errors on L3 to L5 are usage errors that grow with the number of steps.

Reported with 95% Wilson intervals; paired comparisons with the exact McNemar test are descriptive only.

## 3. Design

- **Independent variable:** the representation, at eight levels.
  - M0: no context.
  - M1: text RAG, bge-m3 top-30 chunks of corpus text v3.
  - M2: LightRAG 1.5.8 context (mode mix) from an index built over the same corpus.
  - M3: 2-hop subgraph of the reference graph around the linked entities, local node ids, with the ward of each edge and the unconditional car turn restrictions inside the subgraph.
  - M3N: the same subgraph with junction names instead of node ids.
  - M3T: documents of corpus text v3 selected through the street graph (linked streets, then streets that meet them, 2 street hops).
  - A1T (oracle text): the sentences of corpus text v3 whose edges intersect the question's evidence.
  - A1G (oracle graph): the evidence edges serialized in the M3 format.
- **Controlled:** answering LLM, temperature 0, seed 0, max 1,024 output tokens; prompt `configs/prompts/answer_v2.yaml`; JSON answer formats; context budget of 16,000 characters for every level (a context that does not fit is cut by the level's own ordering rule, and the share of questions cut is reported); the question linker (regular streets, and the 18 ward names of the ward layer when they follow the word "phường") for every level that links (M3, M3N, M3T). A question that names a ward seeds M3, M3N and M3T from that ward (its edges, or the streets passing through it).
- **Data:** graph `hcmc_district1_v3_p2`; ward layer `hcmc_district1_v3_p2_wards_v2`; benchmark `v0.4` (frozen, sha256 `b78040d9...c725`): 500 development questions, 100 per type, 50 specifications; corpus `hcmc_district1_v3_p2_text_v3` (frozen, 528 documents, 646 chunks).
- **Models.**
  - Planned: Qwen2.5-7B-Instruct on the project's vLLM (`qwen2.5-7b-vllm-ctx16k`) for answering, Qwen2.5-14B-Instruct for the LightRAG index, bge-m3 on vLLM.
  - Used in this round (see Deviations, first entry): the shared vLLM server, served model `theracore-llm` (Qwen3-32B, fp8, 32,768-token context, non-thinking mode: the server runs with `enable_thinking: false` as its default chat template argument and the client sends none), for both answering and LightRAG indexing and query keywords; embeddings `bge-m3-cpu` (bge-m3 on CPU, `deploy/embeddings_cpu/serve.py`) for the corpus, the questions and LightRAG.
  - Results of this round are never placed in one comparison with runs of another model or backend. The round is repeated with the planned models when the project's GPU containers can start again.
- **Knowledge available to each level.** Corpus text v3 states, per street: direction status, lanes, total length, wards, boundary pairs, meeting streets, ordered segments with length and direction, and 36 of the 64 unconditional car turn restrictions (28 cannot be worded). The subgraph levels carry all edges with direction, length, street name and ward, and every unconditional restriction whose edges lie inside the subgraph. Unnamed edges (link roads, connectors) appear in the graph levels but in no street document; 21 L4 questions have such edges in their evidence.

## 4. Implementation

- Config: `configs/experiments/exp004.yaml`.
- Order: (1) LightRAG index over corpus text v3; (2) M0, M1, M3, M3N, M3T, A1T, A1G while or after the index builds, never more than 4 concurrent requests to the shared server in total; (3) M2.
- Commands: `scripts/build_lightrag_index.py`, `scripts/run_experiment.py configs/experiments/exp004.yaml <levels>`, `scripts/analyze_experiment.py`; exact command lines are recorded in the results notes.
- The API key of the shared server is read from the environment (`VLLM_API_KEY`) and never written to a file.
- Code version: every run manifest records the commit (marked `-dirty`, since the work is uncommitted) and a SHA-256 of `src/`.
- Before the full runs, a smoke run of 10 questions per level checks the pipeline; its outputs are not results.

## 5. Evaluation

- **Accuracy** per level and question type: share correct with 95% Wilson interval. Correct means: exact match after normalisation for boolean, street name, ward name and choice; a number within its stored relative tolerance (0 for counts); set F1 equal to 1 for street sets (mean F1 reported as the partial score); for routes, a predicted street sequence that can be driven legally from start to end on the graph with a length at most 2% above the shortest legal route (sub-scores reported: all streets known, legal, breaks a direction or turn rule, optimal, stated length within 10%, sequence identical to the stored one).
- **Evidence recall** per level: share of the question's evidence edges present in the context (edge lists of chunks, sentences or subgraph lines). Known limit: a street named only in another street's sentence does not count.
- **Error stage** of each wrong answer, first failing stage: output format, no context (M0), entity linking, retrieval (evidence recall below 1), usage. A1T and A1G give the usage-error floor.
- **Cost** per level: prompt and completion tokens, LLM calls and latency per question; index build time, calls and tokens for M2; share of contexts cut by the budget.
- **Failures:** an unparseable answer is wrong with stage output format; a request that fails after the client's retries is rerun once, then counted as wrong and listed.
- No LLM judge anywhere.

## 6. Expected cost

- Index: 646 chunks in about 160 packs of 3,000 characters, one extraction call per pack plus merge calls; under one hour on the shared server if it is not busy.
- Answering: eight runs of 500 questions; contexts up to about 6,000 tokens; about 4,000 calls plus LightRAG keyword calls for M2.
- The shared server serves other users: at most 4 concurrent requests, and runs stop if the server shows errors or timeouts.

## 7. Deviations

- 2026-12-06, before any run: **models substituted.** The project's vLLM containers cannot start: the server's NVIDIA userspace libraries were upgraded to 580.196 on 2026-12-04 while the loaded kernel module is 580.178.04, so every new GPU container fails with "driver/library version mismatch". Repair needs an administrator. The round therefore uses the shared server's Qwen3-32B for answering and indexing and bge-m3 on CPU for embeddings (CPU embeddings agree with the stored ones: minimum cosine 0.999809, top-30 overlap 29.90 of 30). The owner was informed in the session log and has not yet confirmed the substitution; the planned-model round remains owed.
- 2026-12-06, at the start of the index build: the indexing calls use `configs/llm/vllm_server_qwen3_32b_index.yaml` (same server and model, max 4,096 output tokens, timeout 900 s) instead of the answering limit of 1,024 tokens, because extraction calls averaged 1,159 output tokens in the earlier index and would be cut. Answering keeps 1,024. Index id `hcmc_district1_v3_p2_text_v3_packed_theracore-llm`, 166 packs of at most 3,000 characters, gleaning 0, 4 concurrent requests; no answering run starts before the build has finished.
- 2026-12-06 02:55, during the index build: the build was stopped at pack 40 of 166 and restarted from an empty directory with max 8,192 output tokens for indexing calls. Reason: 2 of the first 45 extraction answers (the dense documents of Cách Mạng Tháng Tám and Đinh Tiên Hoàng) were cut at 4,096 tokens, and LightRAG drops everything after a cut; its cache is keyed by the prompt, so the cut answers could not be repaired in place. No answering run had started.
- 2026-12-06 03:00, before any run: the cap of 4 concurrent requests is relaxed to 5 while the index builds, so that the sequential runner (one request in flight) can run the smoke run and the levels that need no index (M0, M1, M3, M3N, M3T, A1T, A1G) during the build. Reason: the index build takes more than an hour and the eight sequential runs several hours. The runs stop if the shared server shows errors or timeouts. M2 still runs after the build.
- 2026-12-06 03:10, after the smoke run and before any full run: the full runs use their own response cache file (`.cache/llm_cache_exp004.sqlite`), so that every answer and every latency is produced within this round and none is reused from a smoke call. Smoke run 1 (7 levels, first 10 questions of each type, 350 calls, 1 unparseable answer: a route that repeats one street until the token limit) showed no pipeline fault; its outputs are in `runs_smoke/` and are not results. Order of the full runs: A1G, A1T, M0, M3, M3N, M3T, M1, then M2 when the index is complete.
