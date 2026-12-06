# Question set v0.4: design

**Status:** 2026-12-06. Section 4 lists the candidates; capacity was measured in `docs/notes/question_capacity_L1_L2_L5.md` and `docs/notes/question_capacity_L3_L4.md`; Section 9 gives the chosen specifications: 50 in total.
**Scope:** the Phase 1 question set of 500 questions, 100 per type (L1 to L5), on reference graph `hcmc_district1_v3_p2` with its ward layer. It replaces benchmark v0.3 (250 questions, 7 templates) for all new work; v0.3 stays frozen.

## 1. Why a new design

Benchmark v0.3 has limits that proposal v3 (Section 6.3) rules out:

- 7 templates in total, so a result per question type is a result about one or two sentence patterns;
- every L1 question about length and direction is yes / no, so chance level is 50%;
- L5 aggregates over the neighbours of one street, not over a named area;
- the question text is the template filled in, then paraphrased by a 7B model with a weak check.

## 2. How a question is made

1. **Specification.** A specification defines one kind of question as data and code: its slots, the conditions under which slot values are valid, how the answer is computed from the graph, which nodes and edges are its evidence, and its features. It has no wording. Specifications are the unit that proposal v3 calls a template: the development / test split and the bootstrap are by specification.
2. **Candidates.** For each specification, code lists every valid combination of slot values on the frozen graph, with answer, evidence and features.
3. **Sampling.** A fixed seed draws the required number of candidates per specification, stratified by answer where answers would be skewed (yes / no, count values, route length).
4. **Wording.** Each specification has several Vietnamese surface forms (planned: five), written by Claude, each a sentence with named slots. A question's text is one surface form with its slots filled; the form is drawn by the same seed so that forms are used about equally. No LLM is called at generation time, so the set is reproducible from the seed.
5. **Automatic checks** on every question: every slot value appears in the text exactly as in the graph; the scorer accepts the gold answer; the evidence is non-empty and lies in the graph; no two questions have the same specification and slot values; no two questions have the same text.
6. **Independent second pass.** A separate model session reads every rendered question together with its specification definition and slot values, without the answer, and reports any question whose text does not ask what the specification computes, is ambiguous, or is unnatural Vietnamese. Reported questions are fixed at the level of the surface form or the validity condition, never by editing one question.
7. **Owner review.** A sheet of 100 questions (20 per type, across all specifications) with answer and evidence is prepared for the owner. It does not block the experiment.

Answers and evidence come only from code (steps 1 and 2). Claude writes surface forms, never answers.

## 3. Rules that every specification obeys

- **Askable entities.** Streets named in a question are askable streets (regular, unambiguous name, not excluded by the review; 253). Wards named in a question are the six with at least 90% of their road length inside the map (Bến Thành, Tân Định, Xuân Hòa, Sài Gòn, Cầu Ông Lãnh, Khánh Hội). Answers may contain any regular street.
- **Stated scope.** Sets and counts are over regular streets; the text says that alleys and internal roads do not count wherever that changes the answer.
- **Ward membership is stated precisely in the text**, with the definitions of ward layer `hcmc_district1_v3_p2_wards_v2`. "Đi qua phường P": the street has at least 20 m of centre line in P; a street on the boundary of P and Q passes through both. "Nằm trọn trong phường P": P is the only ward the street passes through.
- **The fact must be in every knowledge source.** A specification is valid only if the text corpus states its facts. This requires corpus changes (Section 6).
- **No degenerate answers.** Empty sets, sets larger than 12 streets, zero-length routes and ties in comparisons are excluded by the validity conditions.
- **Unambiguous locations.** A place on the map is named as "giao lộ X và Y" only when X and Y meet at exactly one junction.
- **One junction, one name.** "Giao lộ X và Y" is used only for a clean intersection (`GraphView.clean_intersection`: one junction, limited spread), in every type.
- **Entities are not reused.** Within a question type, a street is the main slot of at most one question where capacity allows, and never twice within one specification.
- **No minimum street length.** Counts and sets include every regular street, however short, because the reference graph is the ground truth; OSM has a few regular streets of 3 to 40 m (8 in Khánh Hội). "Shortest street" is not asked for this reason. This is reported as a limitation.
- **Nameable streets.** A street is named in a question only if it is askable and is not a bridge (name starting with "Cầu" or "Dẫn Cầu") and not "Công trường Lam Sơn": 236 streets, 19 of them one-way. Bridges are one or two edges and read wrongly as "đường Cầu ...". They remain in the graph and can appear in answers.
- **Lengths in gold answers** are rounded to whole metres.
- **Features** recorded per question: hop count, requires computation, depends on edge direction, uses turn restrictions, uses ward membership, number of named entities.

## 4. Candidate specifications

Answer kinds: `boolean`, `street_name`, `street_set`, `number`, `route` exist. Two are new: `ward_name` (one ward, compared after name normalisation) and `choice` (the letter of one of the lettered options in the question text; used only by L1_direction_status and L4_which_is_shorter). Where the options are street names without letters, the answer kind is `street_name`. Numbers are scored within a tolerance stated per specification.

### L1: one attribute of one street

| Id | Asks | Answer kind |
|---|---|---|
| L1_is_oneway | Is street X one-way? (X one-way, two-way or two-way divided; never mixed) | boolean, balanced |
| L1_direction_choice | Is street X one-way or two-way? | choice |
| L1_has_divided_section | Does two-way street X have a divided section (median)? | boolean, balanced |
| L1_length_value | How long is street X within the map, in metres? | number, tolerance 10% |
| L1_length_over | Is street X longer than T metres? (T away from the true length by at least 20%) | boolean, balanced |
| L1_longer_of_two | Which is longer, street X or street Y? (lengths differ by at least 20%) | street_name |
| L1_ward_of_street | In which ward does street X lie? (X entirely in one ward) | ward_name |
| L1_passes_ward | Does street X pass through ward P? | boolean, balanced |
| L1_ward_count | Through how many wards does street X pass? | number |
| L1_is_ward_boundary | Does street X run along the boundary between two wards? | boolean, balanced |
| L1_lane_count | How many lanes does street X have? (only if OSM has one value for the whole street) | number; likely dropped, values are skewed |

### L2: adjacency, one step from the named entities

| Id | Asks | Answer kind |
|---|---|---|
| L2_neighbours | Which streets meet street X? | street_set |
| L2_do_meet | Do streets X and Y meet? (negatives are pairs two steps apart, not random pairs) | boolean, balanced |
| L2_which_meets | Which one of streets A, B, C, D meets street X? (exactly one does) | street_name |
| L2_streets_at_junction | Which other streets come to the junction of X and Y? (junction with at least three streets) | street_set |
| L2_streets_at_place | Which streets meet at place P (square or roundabout)? | street_set; 8 places only |
| L2_common_neighbours | Which streets meet both X and Y? | street_set |
| L2_oneway_neighbours | Which one-way streets meet street X? | street_set |
| L2_neighbours_in_ward | Which streets that pass through ward P meet street X? | street_set |
| L2_junction_count_pair | At how many junctions do X and Y meet? | number; likely dropped, almost always 1 |
| L2_meets_all | Does street X meet all of streets A, B and C? | boolean, balanced |
| L2_end_streets | Which streets does one-way or two-way street X end at? (X is a simple path) | street_set; needs a definition of street ends |

### L3: several steps, order along a street, direction of travel

| Id | Asks | Answer kind |
|---|---|---|
| L3_next_on_oneway | From the junction of X and one-way Y, driving along Y in the legal direction, which street comes next? | street_name |
| L3_second_next_on_oneway | Same, the second street met | street_name |
| L3_previous_on_oneway | Driving legally along one-way Y, which junction is passed just before the junction with X? | street_name |
| L3_can_drive_along | On one-way Y, can a car drive from the junction with A to the junction with B without leaving Y? | boolean, balanced by swapping A and B |
| L3_which_first | Driving legally along one-way Y from its start, which is reached first, A or B? | street_name |
| L3_streets_between | Driving legally along one-way Y from the junction with A to the junction with B, which streets are crossed in between? | street_set |
| L3_count_between | Same, how many junctions with other regular streets lie in between | number |
| L3_next_on_twoway | On two-way Y, driving from the junction with A towards the junction with B, which street comes after B? | street_name; not direction dependent, a control for the one-way specifications |
| L3_oneway_exit | One-way street Y ends at which street(s)? (the last junction in the legal direction) | street_set |
| L3_oneway_entry | One-way street Y starts at which street(s)? | street_set |
| L3_turn_allowed | A car drives along X from the junction with A and reaches the junction with Y. May it turn into Y towards the junction with B? (one-way direction and turn restrictions) | boolean, balanced |
| L3_length_between | Distance along Y between the junctions with A and B | number, tolerance 10% |

### L4: shortest legal route for a car

Endpoints are junctions named by two streets. Routes obey one-way directions and unconditional turn restrictions; routes through a time-conditional restriction are excluded, as in v0.3.

| Id | Asks | Answer kind |
|---|---|---|
| L4_route_and_length | Streets of the shortest legal route, in order, and its length | route |
| L4_route_streets | Streets of the shortest legal route, in order | route (length not asked, not scored) |
| L4_route_length | Length of the shortest legal route | number, tolerance as in v0.3 |
| L4_first_street | First street the shortest legal route turns into after the start | street_name |
| L4_street_count | Number of streets on the shortest legal route | number |
| L4_is_legal | Is the given street sequence from A to B legal for a car? (negatives go against a one-way street or through a forbidden turn) | boolean, balanced |
| L4_which_is_shorter | Which of two given legal street sequences from A to B is shorter? | choice |
| L4_return_longer | Is the shortest legal route from B back to A longer than from A to B? (difference at least 20%) | boolean, balanced |
| L4_return_difference | How many metres longer is the return route? | number |
| L4_route_via | Shortest legal route from A to B that passes junction C | route |
| L4_within_distance | Is there a legal route from A to B of at most D metres? | boolean, balanced |
| L4_route_uses_street | Does the shortest legal route from A to B use street S? | boolean, balanced |

### L5: aggregation over an area

Ward specifications are the majority (planned: at least 70 of 100 questions).

| Id | Asks | Answer kind |
|---|---|---|
| L5_count_by_direction | How many streets lying entirely in ward P are one-way (or two-way, or divided)? | number |
| L5_list_oneway | Which streets lying entirely in ward P are one-way? | street_set |
| L5_longest_in_ward | Longest (or shortest) street lying entirely in ward P | street_name |
| L5_count_longer_than | How many streets lying entirely in ward P are longer than T metres? | number |
| L5_count_in_ward_meeting | How many streets passing through ward P meet street S? | number |
| L5_total_length | Total length of the one-way (or all) streets lying entirely in ward P | number, tolerance 10% |
| L5_shared_by_wards | Which streets pass through both ward P and ward Q? | street_set |
| L5_boundary_streets | Which streets run along the boundary between wards P and Q? | street_set |
| L5_compare_wards | Which ward has more one-way streets (or more streets, or longer total length), P or Q? | ward_name |
| L5_ward_with_most | Among wards P, Q and R, which has the most one-way streets? | ward_name |
| L5_count_passing | How many streets pass through ward P? | number; 6 questions at most |
| L5_two_way_neighbours | How many of the streets meeting X are two-way? (from v0.3) | number |
| L5_neighbour_count | How many streets meet street X? | number |
| L5_common_neighbour_count | How many streets meet both X and Y? (from v0.3) | number |

## 5. Capacity (to be measured)

For every candidate specification: number of valid candidates on the frozen graph, the distribution of answers, and, for set answers, the distribution of set sizes. A specification is usable if it can supply at least 10 questions without repeating a slot combination and with an acceptable answer distribution (for a boolean, both values; for a count, no single value above half of the candidates). The final list of about 10 specifications per type is chosen from this table, keeping a spread of answer kinds within each type.

## 6. What the knowledge sources must state

The current corpus `hcmc_district1_v3_p2_text_v2` does not state several facts that the specifications ask about. Since only the representation may vary, a new corpus version is needed before any run:

| Fact | Current corpus | Change |
|---|---|---|
| Total length of a street | only per-segment lengths | add one sentence with the centre-line total |
| Wards of a street | absent | add: lies entirely in P, or passes through P, Q, ...; and, where it applies, runs along the boundary of P and Q |
| Turn restrictions | absent | add one sentence per unconditional car restriction at the junction where it applies |
| Order of segments along a street | segments in arbitrary order | list segments in order along the street |
| Street name prefix | "Đường Đường ..." (147 times), "Đường Hẻm ..." | fix |

No ward-level summary document is added: the corpus describes streets, and a question about a ward must be answered from the street descriptions. Whether to add ward documents is a corpus design choice inside the text RAG design space of the proposal (Section 6.5), not part of Phase 1.

## 7. Schema impact

- `Question`: a specification id and a surface-form id replace the template id and paraphrase fields for the new version; slot values stay.
- Answer union: new kinds `ward_name` and `choice`; `number` gains an explicit tolerance.
- `QuestionFeatures`: new flags for turn restrictions and ward membership, and the number of named entities.
- Existing benchmark files (v0.2, v0.3) must stay loadable: the new fields are added in a way that leaves old records valid, or the new version gets its own record type.

## 8. Split

All 500 questions are labelled development in Phase 1, because Phase 1 is exploratory. The specification id is recorded so that the development / test split by specification of proposal v3 can be made when the full-size set is built.

## 9. Chosen specifications

Chosen from the capacity notes. Counts per specification need not be equal; each type has 100 questions.

### L1 (10 specifications, 10 questions each)

| Id | Sampling and reading |
|---|---|
| L1_is_oneway | 5 yes, 5 no (no: 3 two-way, 2 divided) |
| L1_direction_status | replaces L1_direction_choice: choice of three, "một chiều", "hai chiều, không có đoạn nào có dải phân cách", "hai chiều, có đoạn có dải phân cách"; 3, 4, 3 |
| L1_has_divided_section | two-way streets only; 5 yes, 5 no |
| L1_length_value | stratified by length band (quartiles of askable streets); tolerance 10% |
| L1_length_over | T from {100, 200, 300, 500, 800, 1200, 2000}, at least 20% from the true length; 5 yes, 5 no; one T per street |
| L1_longer_of_two | pairs of streets that meet; lengths differ by at least 20%; the longer street is named first in half of the questions |
| L1_ward_of_street | streets lying entirely in one of the six askable wards; answers spread over the six wards |
| L1_passes_ward | 5 yes, 5 no; P askable; for a no, P is a ward that a neighbouring street passes through |
| L1_ward_count | streets whose wards are all askable; values 1, 2, 3 sampled 4, 4, 2 |
| L1_is_ward_boundary | 5 yes (any nameable street with a boundary pair in the ward layer), 5 no (no boundary pair, and all of the street's wards askable, because a street in a clipped ward may be a boundary outside the map) |

Dropped: L1_lane_count (59 of 65 values are 2), L1_direction_choice (same fact and format as L1_is_oneway).

### L2 (10 specifications)

| Id | Questions | Sampling and reading |
|---|---|---|
| L2_neighbours | 12 | stratified by set size (1-2, 3-5, 6-12) |
| L2_do_meet | 10 | 5 yes, 5 no; a no is a pair that shares a neighbour |
| L2_which_meets | 10 | four options, exactly one meets X; distractors meet a neighbour of X; position of the answer balanced |
| L2_which_not_meets | 10 | new, mirror of the previous: four options, exactly one does not meet X |
| L2_streets_at_junction | 10 | clean intersection of X and Y with at least one other regular street (clean intersections have 1 to 3 others; 32 distinct junctions); strata 1 and 2-3, five each; a junction is used once |
| L2_streets_at_place | 8 | all eight places |
| L2_common_neighbours | 10 | X and Y do not meet; stratified by set size (1, 2-3, 4 or more) |
| L2_oneway_neighbours | 10 | the text says "một chiều trên toàn tuyến"; mixed streets are not in the answer |
| L2_neighbours_in_ward | 10 | X passes through P; only cases where the ward filter removes at least one neighbour |
| L2_meets_all | 10 | 5 yes, 5 no; in a no, exactly one of the three does not meet X and it meets a neighbour of X |

Dropped: L2_junction_count_pair (610 of 642 values are 1), L2_end_streets (needs a definition of street ends that divided roads do not fit).

### L5 (11 specifications; 84 questions over wards)

| Id | Questions | Sampling and reading |
|---|---|---|
| L5_count_by_direction | 10 | (ward, class) with class one-way, two-way including divided, or divided; at most two answers of 0 |
| L5_count_longer_than | 10 | T from {100, 200, 300, 500, 800}; valid only if no street of the ward lies within 10% of T |
| L5_count_in_ward_meeting | 16 | S passes through P; S itself is not counted; stratified by value |
| L5_compare_wards | 10 | measures: number of one-way streets, number of streets, total length (streets lying entirely in the ward); counts differ by at least 2, lengths by at least 10%; stratified by winner |
| L5_ward_with_most | 10 | three wards, same measures and margins; stratified by winner |
| L5_shared_by_wards | 8 | pairs of askable wards with at least one street passing through both |
| L5_longest_in_ward | 8 | longest street lying entirely in P, and longest one-way street lying entirely in P; the winner leads by at least 5% |
| L5_total_length | 6 | all streets lying entirely in P; tolerance 10% |
| L5_boundary_streets | 6 | the six pairs of askable wards that have a boundary street |
| L5_two_way_neighbours | 8 | from v0.3; stratified by value |
| L5_common_neighbour_count | 8 | from v0.3; X and Y do not meet; stratified by value (1, 2, 3, 4 or more) |

Dropped: L5_list_oneway (4 usable), L5_count_passing (merged into L5_compare_wards as a measure is not needed; 6 only), L5_neighbour_count (the count form of L2_neighbours).

### L3 (10 specifications, 10 questions each)

One-way specifications use only streets with status one-way (24 askable streets); the stretch-of-a-mixed-street reading was measured (2.3 times the candidates) and not adopted, because the question would have to restrict its claim to a stretch. The 24 streets therefore repeat across specifications; within one specification a street is used once where capacity allows. Order along a street is at junction level. A stop where several regular streets meet Y at once is excluded from specifications whose answer is one street name. Lengths are centre-line lengths.

| Id | Sampling and reading |
|---|---|
| L3_next_on_oneway | from v0.3 |
| L3_second_next_on_oneway | the second stop after the named junction |
| L3_previous_on_oneway | the stop just before the named junction, in driving order |
| L3_can_drive_along | 5 yes, 5 no; a no is a yes with A and B swapped, on a different street |
| L3_which_first | answer is a street name (A or B); the first-reached street is named first in half of the questions |
| L3_streets_between | A before B in driving order, at least one stop in between; stratified by set size |
| L3_length_between | A before B in driving order; tolerance 10% |
| L3_next_on_twoway | Y two-way or divided, A and B consecutive stops, answer is the stop after B; the control for direction dependence |
| L3_oneway_exit | the street or streets at the last junction of Y in driving order |
| L3_oneway_entry | the street or streets at the first junction of Y in driving order; replaces L3_turn_allowed |

Dropped: L3_count_between (same fact as L3_streets_between). L3_turn_allowed is implemented and tested but not used: when the answer is computed by routing inside the junction, only 2 of the 64 unconditional forbidden sequences give a nameable "no" (26 forbid a turn onto the same street, mostly U-turns; 13 do not start or end on exactly one regular street; 12 involve a bridge; 6 do not enter or leave a clean junction; 4 can be driven around legally inside the junction; 1 has no single approach street). A larger map is needed for this specification.

L3_next_on_twoway keeps only candidates for which the computation with the street reversed gives the same answer, so its direction-dependence flag is false for every question.

### L4 (9 specifications)

Endpoint pairs: clean intersections of askable streets; shortest legal route of 400 to 3,000 m with at least two streets, no street named twice, no second shortest route within 1 m with a different street sequence, and not through a time-conditional restriction (this last condition removes about 30% of endpoint pairs). Stratified by number of streets on the route: 2-3, 4-5, 6-8. Two features are recorded per question: whether the answer changes when turn restrictions are ignored (about 6% of pairs) and when one-way directions are ignored (about 78%).

| Id | Questions | Sampling and reading |
|---|---|---|
| L4_route_and_length | 18 | from v0.3; 4 of the 18 are routes whose answer changes when turn restrictions are ignored |
| L4_route_length | 10 | number, tolerance 10% |
| L4_first_turn | 10 | the first street the route turns into, that is the second street of the sequence |
| L4_street_count | 12 | number of streets on the route |
| L4_is_legal | 10 | 5 yes (the street sequence of the shortest legal route), 5 no (a sequence that connects the endpoints only against a one-way direction) |
| L4_which_is_shorter | 10 | two legal street sequences; the alternative is the shortest legal route avoiding the first street of the best route; gap at least 20%; position balanced |
| L4_return_longer | 10 | 5 yes (return at least 1.2 times the outward length), 5 no (at most 1.05 times) |
| L4_within_distance | 10 | D from {500, 1000, 1500, 2000, 3000, 4000}, at least 20% from the true length; 5 yes, 5 no |
| L4_route_uses_street | 10 | 5 yes (a street on the route other than the endpoint streets), 5 no (a street that meets the route but is not on it) |

Dropped: L4_route_streets (same as L4_route_and_length without the length), L4_return_difference, and L4_route_via (scoring a predicted route would need a check that it passes the via junction, which the route scorer does not have; its 8 questions go to L4_route_and_length and L4_street_count).

## 10. Conventions fixed after the independent checks (2026-12-06)

- **Position of a junction along a street.** A junction can hold several nodes of the same street. Its position along the street is the mean along-street position of those nodes, and lengths between two junctions (L3_length_between) are measured between these positions. A candidate is excluded when the reading from the nearest or the farthest node pair differs from this value by more than 5%, so that the answer does not depend on the convention within the 10% scoring tolerance.
- **Passing through a ward.** Every form that uses "đi qua phường" states that a street along a ward's boundary passes through that ward. "No" answers of L1_passes_ward exclude streets with a presence in the ward below the 20 m threshold.
- **Meeting, not crossing.** Forms say "giao với" or "giao lộ với"; "cắt" is not used, because a street that ends at a T-junction meets but does not cross.
- **Counting along a street.** L3 forms count junctions (stops), not streets, and never count the starting junction.
- **Streets of a route.** L4 forms say "chạy trên"; streets that are only crossed are not part of a route. A given route (L4_is_legal, L4_which_is_shorter) starts on one of the two streets naming the start junction and ends on one of the two naming the end junction.
- **Scope stated once in the answering prompt (`answer_v2`).** Lengths, counts and junctions refer to the map area only; wards are those in force from 2025-07-01. L1_ward_count also says "trong khu vực bản đồ" in every form.
