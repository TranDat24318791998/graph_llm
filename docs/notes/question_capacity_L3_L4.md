# Capacity of the L3 and L4 candidate specifications

**Date:** 2026-12-06. **Status:** exploratory measurement (work package 1, step 6); no project code changed.
**Inputs:** graph `hcmc_district1_v3_p2` (`load_graph_view`, review exclusions applied); the candidate specifications of `docs/question_set_v0_4_design.md`, Section 4.
**Scripts:** scratchpad `capacity/capacity_l3.py`, `capacity/l3_mixed_check.py`, `capacity/capacity_l4.py` (3,000-pair sample), `capacity/summarize_l4.py`. These are not project code.

## 1. L3: readings used

- **Order along a street is at junction level.** A walk leaves the junction of Y with the named street X and follows Y's edges.
  - At each node, the next edge is the unique edge of Y that does not go straight back. The walk stops at a branch, at the end of Y, or on a loop.
  - A *stop* is a junction where at least one other regular street meets Y (`GraphView.regular_street_ids_at`). Consecutive nodes of one junction are one stop, so both carriageways of a divided crossing street are one stop.
  - This generalises `walk_to_next_street` of v0.3. That function returns None when two streets are met at the same node; the walk here records a set instead.
- **Several streets at one stop.** In one-way walks, 343 first stops have one street name, 13 have two, and 9 have three or more. A street_name specification uses only stops with exactly one name. Stops with several names are excluded, about 6% of candidates. They could feed a street_set variant, but I did not count them as capacity.
- **Named junctions.** A and B must be clean intersections with Y (`GraphView.clean_intersection`: one junction, at most 80 m wide), and both must be askable streets.
- **One-way readings.**
  - (a) Y has status `one_way`: 24 askable streets.
  - (b) Y has status `one_way` or `mixed`, and the walk follows only edges labelled `one_way` in their direction, so every edge between the named junctions is one-way in the same direction. This gives 70 streets.
  - Extra validity condition for (b): of the 167 extra next-street candidates on mixed streets, 18 have a two-way or divided edge of Y at the start junction. There a car could also drive the other way, so these must be excluded.
  - Wording for (b): a mixed street is not "đường một chiều". The text must restrict the claim to the stretch, for example "đoạn đường Y từ giao lộ với đường A là đường một chiều; đi theo chiều được phép trên đoạn này, ...". Without this, the question states something false about Y as a whole, and a reader who knows Y is two-way elsewhere may answer for the other direction.
- **L3_next_on_twoway.** Y has status two-way or two-way divided. A and B are consecutive junctions along Y, with B a single askable street at a clean intersection, and the answer is the next stop after B. The walk follows the carriageway in the direction from A to B.
- **Lengths along Y.** I measured the length of the directed walk: on a one-way stretch that is the centre-line length; on a divided stretch it is the carriageway driven. For the production specification I propose the centre-line length of `centre_line_length_m`, the mean of the two carriageways, so that L3 lengths agree with street lengths in L1. The difference is the carriageway offset, at most a few percent on the divided stretches. That is within the 10% tolerance, but it should be one definition.
- **L3_which_first.** "Driving legally along Y from its start" is read as: A and B lie on the same one-way walk, and the answer is the one reached first. For a street with one source this is the same as starting from its first junction. For a mixed street (reading b) "start" must be the start of the one-way stretch, so the reading-(b) wording problem applies here too.

## 2. L3: capacity

| Specification | Valid candidates | Answer distribution |
|---|---|---|
| L3_next_on_oneway (a) | 88 (Y, X) with one street at the next junction; 6 more where the next junction has several streets; 24 streets Y | 54 distinct; most frequent 'Điện Biên Phủ' 4/88 (5%); direction dependent: 87/88 |
| L3_second_next_on_oneway (a) | 69 | 43 distinct; most frequent 'Điện Biên Phủ' 4/69 (6%) |
| L3_previous_on_oneway (a) | 94 | 52 distinct; most frequent 'Hai Bà Trưng' 4/94 (4%) |
| L3_can_drive_along (a) | 497 ordered (Y, A, B) yes; the same swapped give no | yes 497, no 497 |
| L3_which_first (a) | 497 (Y, A, B) | answer A or B balanced by order in the text |
| L3_streets_between (a) | 402 with 1-12 streets between | set size: 1: 68, 2: 57, 3: 50, 4: 44, 5: 39, 6: 35, 7: 30, 8: 25, 9: 20, 10: 15, 11: 11, 12: 8 |
| L3_count_between (a) | 497 | junctions between: 0: 84, 1: 68, 2: 56, 3: 49, 4: 43, 5: 39, 6: 35, 7: 30, 8: 26, 9: 21, 10: 16, 11: 11, 12: 8, 13: 6, 14: 4, 15: 1 |
| L3_length_between (a) | 497 | min 37, p25 245, median 520, p75 924, max 2059 |
| L3_next_on_oneway (b) | 255 (Y, X) with one street at the next junction; 16 more where the next junction has several streets; 70 streets Y | 111 distinct; most frequent 'Điện Biên Phủ' 9/255 (4%); direction dependent: 252/255 |
| L3_second_next_on_oneway (b) | 186 | 89 distinct; most frequent 'Hai Bà Trưng' 8/186 (4%) |
| L3_previous_on_oneway (b) | 246 | 103 distinct; most frequent 'Pasteur' 10/246 (4%) |
| L3_can_drive_along (b) | 1142 ordered (Y, A, B) yes; the same swapped give no | yes 1142, no 1142 |
| L3_which_first (b) | 1142 (Y, A, B) | answer A or B balanced by order in the text |
| L3_streets_between (b) | 869 with 1-12 streets between | set size: 1: 168, 2: 131, 3: 112, 4: 94, 5: 80, 6: 68, 7: 57, 8: 49, 9: 40, 10: 31, 11: 22, 12: 17 |
| L3_count_between (b) | 1142 | junctions between: 0: 234, 1: 170, 2: 132, 3: 110, 4: 92, 5: 79, 6: 68, 7: 57, 8: 50, 9: 41, 10: 31, 11: 23, 12: 17, 13: 13, 14: 10, 15: 6, 16: 3, 17: 3, 18: 2, 19: 1 |
| L3_length_between (b) | 1142 | min 16, p25 238, median 506, p75 959, max 3107 |
| L3_next_on_twoway | 118 (Y, A, B consecutive) over 183 two-way streets | 75 distinct; most frequent 'Đường Số 4' 6/118 (5%) |
| L3_length_between (two-way Y) | 353 (Y, A, B) along two-way streets | min 15, p25 105, median 205, p75 346, max 1231 |
| L3_oneway_exit (a) | 23 | set size: 1: 16, 2: 4, 3: 2, 5: 1 |
| L3_oneway_entry (a) | 24 | set size: 1: 19, 2: 2, 5: 2, 7: 1 |
| L3_turn_allowed (availability only) | 64 unconditional car forbidden sequences; 15 go from one askable street into another at a clean intersection | allowed (in-edge, out-edge) turns between askable streets at clean intersections: 1904 |


(a) and (b) are the two one-way readings of Section 1. Under (b), the extra candidates on mixed streets still include the 18 next-street cases with a two-way edge at the start junction, which are to be excluded.

| Specification | Can it supply 10 with a spread answer? |
|---|---|
| L3_next_on_oneway | yes under (a): 88 candidates on 24 streets; the most frequent answer is 5%. (b) adds 167 candidates (minus the 18 above). |
| L3_second_next_on_oneway | yes: 69 (a), 186 (b) |
| L3_previous_on_oneway | yes: 94 (a), 246 (b) |
| L3_can_drive_along | yes: 497 (a) ordered pairs; yes and no balanced by swapping A and B |
| L3_which_first | yes: 497 (a); balance the answer position by order in the text. Same candidates and fact as L3_can_drive_along, so the two are near-duplicates |
| L3_streets_between | yes: 402 (a), set sizes spread from 1 to 12 |
| L3_count_between | yes: 497 (a); 0 is the most frequent value at 17%. Same candidates as L3_streets_between |
| L3_next_on_twoway | yes: 118 candidates on 183 two-way streets; the most frequent answer is 5% |
| L3_oneway_exit / L3_oneway_entry | barely: 23 and 24 candidates (one per one-way street); set size 1 for 70% and 79% |
| L3_turn_allowed | see Section 3; not enumerated |
| L3_length_between | yes: 497 one-way (a), 353 two-way; medians 520 m and 205 m |

Direction dependence: for 87 of 88 next-street candidates (a), and 252 of 255 under (b), the street met next in the opposite direction differs. The one-way specifications therefore really test direction. L3_next_on_twoway is the control by design.

## 3. L3_turn_allowed: availability only

- The graph has 64 unconditional car forbidden sequences (mapped restrictions).
- 15 of them go from one askable street into a different askable street at a clean intersection, so they can be named unambiguously as "at the junction of X and Y, coming along X, turn into Y towards ...".
- At the same kind of junction there are 1,904 allowed turns between two askable streets. A turn here is an (in-edge of X, out-edge of Y) pair connected by a legal path inside the junction.
- So "no" answers are limited to 15, and a balanced specification of 10 questions would use 5 of them. A one-way direction also makes some turns impossible (turning into Y against its direction). Counting those as "no" would add more negatives, but the specification would then mix two facts; this is the reviewer's call.

## 4. L4: readings used

- **Endpoints:** clean intersections of two askable streets (`generate.clean_intersections`), as in v0.3. There are 540, and 290,724 ordered pairs with no shared node.
- **Sample:** 3,000 ordered pairs drawn with seed 20261206. Every rate below comes from the sample; scaled counts multiply by 290,724 / 3,000.
- **Legal route:** `routes.shortest_route` (one-way directions and unconditional car turn restrictions). Excluded:
  - routes through a time-conditional restriction (decision Q-B (ii));
  - routes whose street sequence is not well defined (`route_street_sequence` is None: they use an alley, an internal road or an edge of several streets).
- **Ties:** a pair is tied if another legal route within 1 m of the best length has a different street sequence. The search looks at every edge off the best route whose node-based slack (turn rules ignored) is at most 1 m. It builds the alternative through that edge, checks it against the unconditional rules and compares sequences. This is an approximation: it can miss a tie whose alternative needs a detour forced by a turn restriction.
- **Turn restrictions ignored:** the shortest directed route with no turn rules, compared by length (more than 1 m) or by street sequence.
- **Directions ignored:** the shortest undirected path shorter by more than 1 m.

## 5. L4: measured distributions

Clean intersections of two askable streets: 540; ordered endpoint pairs (no shared node): 290724.
Sample: 3000 ordered pairs, fixed seed. Status: ok 1767, timed_restriction 904, no_regular_sequence 329.
Ties (another legal route within 1 m with a different street sequence): 187 (11%) of routable pairs.
Usable pairs in the sample (ok, no tie): 1580; scaled to all pairs: about 153,115.

Streets on the route: 1: 66, 2: 145, 3: 218, 4: 237, 5: 193, 6: 188, 7: 180, 8: 121, 9: 91, 10: 52, 11: 36, 12: 21, 13: 18, 14: 5, 15: 4, 16: 1, 17: 3, 18: 1
Routes that name a street twice (leave and rejoin it): 129 (8%)
Route length (m): min 13, p10 759, p25 1286, median 2040, p75 2786, p90 3697, max 6704
Strata by street count, with length 400-3000 m and no repeated street: 2-3: 328; 4-5: 368; 6-8: 312; 9+: 71
v0.3 filter (400-2000 m, 2-5 streets): 527 in the sample

Answer changes when turn restrictions are ignored: 92 (6%)
Answer changes when one-way directions are ignored (undirected shortest path shorter by > 1 m): 1234 (78%)
Natural negatives for L4_is_legal: through a forbidden turn 2, against a one-way direction 935, pairs with at least one 935
L4_which_is_shorter (alternative = shortest legal route avoiding the first street of the best route): available 1048 (66%); ratio alternative/best: min 1.00, p10 1.01, p25 1.04, median 1.12, p75 1.28, p90 1.55, max 27.20; with ratio >= 1.1: 589; >= 1.2: 355
Return / outward ratio: min 0.19, p10 0.81, p25 0.93, median 1.00, p75 1.09, p90 1.26, max 19.29; >= 1.2: 210; <= 1.05: 1064; between: 306
L4_route_via: valid C per pair (approximate, turn rules ignored): min 0, p10 28, p25 82, median 201, p75 346, p90 444, max 522
L4_within_distance, D in [500, 1000, 1500, 2000, 3000, 4000], at least 20% from the length: yes 3566, no 4287 (pair, D) in the sample
L4_route_uses_street: route streets other than the four endpoint streets per pair: min 0, p10 0, p25 1, median 3, p75 5, p90 7, max 16; pairs with at least one: 1402; askable streets meeting the route but not on it per pair: min 2, p10 18, p25 30, median 42, p75 53, p90 63, max 98
First street of the route is one of the two start streets: 1458 (92%)
Second street of the route (first street turned into): 158 distinct over 1514; most frequent ('Hai Bà Trưng', 94)
Street count on the route (L4_street_count): 1: 66, 2: 145, 3: 218, 4: 237, 5: 193, 6: 188, 7: 180, 8: 121, 9: 91, 10: 52, 11: 36, 12: 21, 13: 18, 14: 5, 15: 4, 16: 1, 17: 3, 18: 1

## 6. L4: capacity per specification

| Specification | Valid candidates (sample of 3,000; scaled) | Answer distribution | Can it supply 10? |
|---|---|---|---|
| L4_route_and_length | 1,580 usable (about 153,000) | street count 1-18, length median 2,040 m | yes; stratify by street count |
| L4_route_streets | same | same | yes; same fact as L4_route_and_length without length |
| L4_route_length | same | length quantiles above | yes; stratify by length band |
| L4_first_street | same | the first street is a start street in 92% of routes, so it is nearly a two-way choice between the two named streets | only if read as "first street turned into", i.e. the second in the sequence: 158 distinct answers, most frequent 6% |
| L4_street_count | same | 2: 145, 3: 218, 4: 237, 5: 193, 6: 188, 7: 180, 8+: 353 | yes; stratify |
| L4_is_legal | 1,580 positives; natural negatives against one-way 935, through a forbidden turn 2 | - | yes for one-way negatives; turn-restriction negatives almost never occur naturally (Section 7) |
| L4_which_is_shorter | 1,048 with an alternative | ratio median 1.12; 589 at >= 1.1, 355 at >= 1.2 | yes with a minimum gap of 10% or 20% |
| L4_return_longer | 1,580 | return/outward: >= 1.2 in 210, <= 1.05 in 1,064, in between 306 | yes; "yes" at >= 1.2, "no" at <= 1.05, the middle band excluded |
| L4_return_difference | 1,580 | ratio quantiles above | yes, but most differences are small; better to use only pairs with ratio >= 1.2 |
| L4_route_via | median 201 valid C per pair (approximate) | - | yes, large |
| L4_within_distance | 3,566 yes and 4,287 no (pair, D), D in {500, 1000, 1500, 2000, 3000, 4000} at least 20% away | balanced by choice of D | yes |
| L4_route_uses_street | 1,402 pairs with at least one non-endpoint street on the route (median 3); median 42 askable streets meeting the route but not on it | balanced by choosing S | yes |

## 7. L4: findings and ambiguities

1. **Time-conditional restrictions remove 30% of pairs** (904 of 3,000). There are enough left, but the question set is biased towards routes that avoid the main roads where those restrictions sit. The report should say so.
2. **Route length range.** Without a filter the length runs from 13 m (two adjacent intersections) to 6.7 km. I propose 400-3,000 m and at least 2 streets. The strata by street count with that filter are: 2-3: 328, 4-5: 368, 6-8: 312, 9+: 71 in the sample. That is enough for 2-3 / 4-5 / 6+ strata. v0.3 used 400-2,000 m and 2-5 streets, which leaves 527 in the sample.
3. **Repeated streets.** 8% of routes leave a street and rejoin it, so the sequence names it twice, for example Nguyễn Thượng Hiền, Điện Biên Phủ, Nguyễn Thượng Hiền. The scorer and the wording must accept a repeated name, or such routes are excluded. I propose excluding them; the strata in item 2 already do.
4. **Turn restrictions rarely decide the answer.** They change the shortest route in 6% of pairs. Only 2 of 1,580 pairs have a natural negative "through a forbidden turn": in most cases where the unrestricted route breaks a restriction, the same street sequence can still be driven legally another way inside the junction. Turn-restriction negatives for L4_is_legal would have to be constructed as a sequence whose only realisation uses a forbidden turn. There are few of these, given that only 15 forbidden turns are nameable (Section 3). The "uses turn restrictions" feature will be true for about 6% of route questions.
5. **One-way directions decide the answer in 78% of pairs.** Most L4 questions are direction dependent.
6. **L4_first_street** is trivial if read literally (92%: one of the two named start streets). The reading "the first street the route turns into" (second in the sequence) gives a spread answer; the wording must say "rẽ vào".
7. **L4_which_is_shorter.** The alternative is the shortest legal route that avoids every edge of the best route's first street. It exists for 66% of pairs. Since the best route almost always starts on a start street, the alternative usually leaves by the other start street, which is a natural choice to offer. I propose a minimum gap of 10%, which gives 589 in the sample.
8. **L4_route_via:** the capacity is approximate (node distances, turn rules ignored). It is large in any case.
9. **Ties:** 11% of routable pairs (187), excluded.

## 8. Summary for selection

- **Cannot supply 10 with a spread answer:** L3_turn_allowed only with 5 "no" questions, out of 15 nameable restrictions. L3_oneway_exit / L3_oneway_entry are thin (23 and 24 candidates, mostly set size 1).
- **Near-duplicates:** L3_can_drive_along and L3_which_first (same pairs, same fact). L3_streets_between and L3_count_between (same pairs). L4_route_and_length, L4_route_streets and L4_route_length (one route, different parts asked).
- **Need a definition decision:**
  - reading (b) for mixed streets, with its wording and the 18 excluded starts;
  - L4_first_street as "first street turned into";
  - L4 length range and repeated streets;
  - turn-restriction negatives for L4_is_legal;
  - the L3 length definition (centre line).
