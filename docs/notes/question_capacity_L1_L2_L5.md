# Capacity of the L1, L2 and L5 candidate specifications

**Date:** 2026-12-06. **Status:** exploratory measurement (work package 1, step 5); no project code changed.
**Inputs:** graph `hcmc_district1_v3_p2` (`load_graph_view`, review exclusions applied) and ward layer `hcmc_district1_v3_p2_wards_v2` (`load_ward_view`); candidate specifications and rules from `docs/question_set_v0_4_design.md`, Sections 3 and 4.
**Script:** scratchpad `capacity/capacity_l1_l2_l5.py` and `capacity/extra.py` (not project code; the production candidate code comes later, specification by specification).

## 1. Readings used

Where the design leaves something open, these readings were used. Each is a decision for the reviewer.

- Askable street: `GraphView.is_askable` (253). Answer sets and counts contain any regular street (`is_regular_street`, 291), compared by display name. 20 regular streets share a name with another street, so set sizes are counted over distinct names.
- "Meet": `GraphView.regular_neighbours` (same junction, graph v2).
- Direction classes: one-way = status `one_way`; two-way = `two_way` or `two_way_divided` (as in v0.3); divided = `two_way_divided`. `mixed` streets are never named in L1 direction questions and are in no class in L5 counts.
- "Entirely in" and "passes through" come from ward layer v2. This is not the wording in Section 3 of the design ("every edge of the street belongs to P only"). Under v2, a street passes through P only if at least 20 m of its centre line lies in P. The definition in the design should be updated to match the layer.
- Distance-two pair: two askable streets that do not meet and share a regular neighbour.
- Set answers: non-empty and at most 12 distinct names.
- Comparisons: counts must differ by at least 2, lengths by at least 10%.

## 2. Short streets

Centre-line length of the 253 askable streets: min 25, p10 80, p25 156, median 309, p75 609, p90 1360, max 5546 m.
- under 30 m: 1
- under 50 m: 6
- under 100 m: 34

| Ward | regular entirely in | askable entirely in | askable entirely in, >= 50 m | regular passing through | askable passing through | askable passing through, >= 50 m |
|---|---|---|---|---|---|---|
| Bến Thành | 31 | 30 | 30 | 53 | 49 | 49 |
| Tân Định | 29 | 25 | 25 | 46 | 42 | 42 |
| Xuân Hòa | 13 | 11 | 11 | 34 | 31 | 31 |
| Sài Gòn | 28 | 27 | 27 | 52 | 50 | 50 |
| Cầu Ông Lãnh | 9 | 4 | 4 | 21 | 14 | 14 |
| Khánh Hội | 30 | 24 | 19 | 42 | 35 | 30 |

Askable streets under 50 m: Đường Số 7 25 m; Đường Số 33 32 m; Đường Số 3 36 m; Đường Số 5 36 m; Đường Số 20 38 m; Đường Số 44 41 m.

Only 6 askable streets are under 50 m. Only Khánh Hội is affected; the other five wards have no regular street under 50 m lying entirely in them. Khánh Hội has 30 regular streets entirely in it, and 8 of them are under 50 m:
- askable: Đường Số 7 (25 m), Đường Số 33 (32 m), Đường Số 3 (36 m), Đường Số 5 (36 m), Đường Số 44 (41 m);
- not askable: Đường số 19 (3 m), Đường 24 (7 m), Đường số 23 (25 m).
These are numbered streets of the Khánh Hội grid. The sixth short askable street, Đường Số 20 (38 m), does not lie entirely in one of the six wards.

With a minimum length of 50 m for streets counted in ward aggregates, Khánh Hội's "entirely in" count goes from 30 to 22 (askable 24 to 19). The other five wards are unchanged. Recommendation: count only streets of at least 50 m in L5 aggregates and say so in the text ("không tính đoạn đường ngắn dưới 50 m"). The alternative is to leave Khánh Hội out of count specifications.

## 3. Per-ward values (streets entirely in the ward, all regular streets)

| Ward | entirely in | one-way | two-way (incl. divided) | divided | mixed | total length km | one-way length km | longest | shortest |
|---|---|---|---|---|---|---|---|---|---|
| Bến Thành | 31 | 6 | 18 | 2 | 7 | 11.8 | 2.0 | Phạm Ngũ Lão 1061 m (2nd 1059) | Đặng Trần Côn 133 m (2nd 137) |
| Tân Định | 29 | 3 | 23 | 0 | 3 | 9.1 | 0.9 | Nguyễn Văn Thủ 1083 m (2nd 936) | Trần Doãn Khanh 78 m (2nd 92) |
| Xuân Hòa | 13 | 1 | 11 | 0 | 1 | 6.2 | 0.2 | Tú Xương 1104 m (2nd 1030) | Phạm Đình Toái 126 m (2nd 175) |
| Sài Gòn | 28 | 4 | 18 | 1 | 6 | 12.2 | 1.8 | Tôn Đức Thắng 1860 m (2nd 1353) | Nguyễn Thiệp 97 m (2nd 120) |
| Cầu Ông Lãnh | 9 | 0 | 7 | 0 | 2 | 4.3 | 0.0 | Trần Đình Xu 825 m (2nd 695) | Bến Chương Dương 173 m (2nd 224) |
| Khánh Hội | 30 | 0 | 29 | 1 | 1 | 4.9 | 0.0 | Vĩnh Khánh 1199 m (2nd 590) | Đường số 19 3 m (2nd 7) |


Two wards (Cầu Ông Lãnh, Khánh Hội) have no one-way street entirely inside. Bến Thành's longest street is a near tie: Phạm Ngũ Lão 1,061 m against 1,059 m.

## 4. Capacity table

"Verdict" says whether the specification can supply 10 questions with distinct slot values and an acceptable answer distribution (Section 5 of the design: both boolean values; for a count, no single value above half of the candidates).

| Specification | Valid candidates | Answer distribution | Verdict |
|---|---|---|---|
| L1_is_oneway | 207 | yes 24, no 183 (no: two_way 148, divided 35); mixed excluded: 46 | yes; stratify yes/no |
| L1_direction_choice | 207 | one-way 24, two-way 183 | yes, but same streets and same fact as L1_is_oneway |
| L1_has_divided_section | 183 | yes 35, no 148 | yes; stratify yes/no |
| L1_length_value | 253 | min 25, p10 80, p25 156, median 309, p75 609, p90 1360, max 5546 m | yes; stratify by length band |
| L1_length_over | 1598 (street, T) on grid [100, 200, 300, 500, 800, 1200, 2000]; 253 streets | yes 595, no 1003; by T: 100: 210/26, 200: 148/68, 300: 108/105, 500: 60/157, 800: 38/198, 1200: 21/215, 2000: 10/234; streets with both a yes-T and a no-T: 191 | yes; one T per street, stratify yes/no |
| L1_longer_of_two | 28775 pairs (any two askable), 579 pairs that meet | meeting pairs: 126 distinct; most frequent 'Hai Bà Trưng' 26/579 (4%) | yes; answer position (first/second named) balanced by ordering |
| L1_ward_of_street | 121 (answer one of the six); 185 if any ward | 6 distinct; most frequent 'Bến Thành' 30/121 (25%) | yes; spread answers over the six wards |
| L1_passes_ward | 221 yes; 314 near no (P is a ward of a neighbouring street) | yes 221, no 314 | yes; stratify yes/no, negatives from nearby wards |
| L1_ward_count | 253 (all askable); 143 whose wards are all askable | all: 1: 185, 2: 49, 3: 13, 4: 4, 5: 2; wards all askable: 1: 121, 2: 18, 3: 4 | only with stratification; value 1 dominates |
| L1_is_ward_boundary | 253 | yes 20, no 233 | yes (20 yes); stratify |
| L1_lane_count | 65 | 1: 3, 2: 59, 3: 1, 4: 2 | skewed |
| L2_neighbours | 230 | set size: 1: 16, 2: 66, 3: 40, 4: 30, 5: 20, 6: 14, 7: 12, 8: 8, 9: 8, 10: 4, 11: 7, 12: 5; excluded (0 or > 12): 23 | yes; stratify by set size |
| L2_do_meet | 642 yes pairs, 3056 distance-two no pairs | yes 642, no 3056 | yes; stratify |
| L2_which_meets | 246 streets X; 1273 (X, correct) pairs | distractor pool per X: median 22; answer position balanced by shuffling | yes |
| L2_streets_at_junction | 176 | set size: 1: 82, 2: 19, 3: 22, 4: 25, 6: 28 | yes; set size 1 dominates |
| L2_streets_at_place | 8 | Công trường Công xã Paris: 4; Công trường Cộng Hòa: 4; Công trường Dân Chủ: 5; Công trường Mê Linh: 6; Công trường Quách Thị Trang: 8; Công trường Quốc Tế: 3; Ngã năm Thái Bình: 3; Ngã sáu Phù Đổng: 6 | at most 8, so it cannot be one of 10 equal specifications |
| L2_common_neighbours | 3051 pairs that do not meet; 334 pairs that meet | not meeting: 1: 1995, 2: 622, 3: 221, 4: 87, 5: 54, 6: 23, 7: 17, 8: 9, 9: 14, 10: 3, 11: 3, 12: 3; meeting: 1: 157, 2: 67, 3: 33, 4: 26, 5: 13, 6: 29, 7: 2, 8: 3, 9: 3, 10: 1 | yes; set size 1 dominates, stratify |
| L2_oneway_neighbours | 75; 6 if X has no mixed neighbour | set size: 1: 33, 2: 29, 3: 4, 4: 6, 5: 1, 6: 2 | yes |
| L2_neighbours_in_ward | 209 (X passes through P); 87 where the ward filter removes at least one neighbour | filter effective: 1: 15, 2: 3, 3: 8, 4: 6, 5: 8, 6: 6, 7: 9, 8: 8, 9: 7, 10: 9, 11: 7, 12: 1 | yes; keep only effective filters |
| L2_junction_count_pair | 642 | 1: 610, 2: 29, 3: 1, 4: 1, 8: 1 | skewed (value 1) |
| L2_meets_all | 154 X with >= 3 askable neighbours (yes); 224 X can make a no | many triples per X | yes |
| L2_end_streets | 175 askable streets are simple paths (node level) | - | not designed (as asked) |
| L5_count_by_direction | 18 (6 wards x 3 classes) | values: [0, 0, 0, 0, 0, 1, 1, 1, 2, 3, 4, 6, 7, 11, 18, 18, 23, 29] | yes, 18 distinct; small |
| L5_list_oneway | 6 | set sizes: [6, 3, 1, 4, 0, 0] | 6 only; sets over 12 excluded: 0 |
| L5_longest_in_ward | 12 (6 longest + 6 shortest) | see per-ward table; margins to second place | yes, 12; shortest is dominated by stubs |
| L5_count_longer_than | 30 (6 wards x T in [100, 200, 300, 500, 800]) | Bến Thành/100: 31 (0 within 10% of T); Bến Thành/200: 19 (2 within 10% of T); Bến Thành/300: 16 (0 within 10% of T); Bến Thành/500: 9 (4 within 10% of T); Bến Thành/800: 2 (0 within 10% of T); Tân Định/100: 27 (2 within 10% of T); Tân Định/200: 20 (4 within 10% of T); Tân Định/300: 13 (6 within 10% of T); Tân Định/500: 2 (2 within 10% of T); Tân Định/800: 2 (0 within 10% of T); Xuân Hòa/100: 13 (0 within 10% of T); Xuân Hòa/200: 8 (2 within 10% of T); Xuân Hòa/300: 7 (0 within 10% of T); Xuân Hòa/500: 4 (1 within 10% of T); Xuân Hòa/800: 4 (0 within 10% of T); Sài Gòn/100: 27 (1 within 10% of T); Sài Gòn/200: 19 (3 within 10% of T); Sài Gòn/300: 14 (6 within 10% of T); Sài Gòn/500: 6 (4 within 10% of T); Sài Gòn/800: 4 (0 within 10% of T); Cầu Ông Lãnh/100: 9 (0 within 10% of T); Cầu Ông Lãnh/200: 8 (0 within 10% of T); Cầu Ông Lãnh/300: 7 (1 within 10% of T); Cầu Ông Lãnh/500: 3 (3 within 10% of T); Cầu Ông Lãnh/800: 1 (1 within 10% of T); Khánh Hội/100: 13 (4 within 10% of T); Khánh Hội/200: 5 (1 within 10% of T); Khánh Hội/300: 4 (0 within 10% of T); Khánh Hội/500: 3 (1 within 10% of T); Khánh Hội/800: 1 (0 within 10% of T) | yes, 30; drop (P, T) with streets within 10% of T |
| L5_count_in_ward_meeting | 221 (P, S), S passes through P | values: 1: 23, 2: 37, 3: 30, 4: 23, 5: 19, 6: 13, 7: 17, 8: 11, 9: 14, 10: 11, 11: 9, 12: 2, 13: 2, 14: 6, 16: 1, 18: 1, 19: 2 | yes; stratify |
| L5_total_length | 12 (6 wards x one-way / all) | Bến Thành 11.8 / 2.0 km, Tân Định 9.1 / 0.9 km, Xuân Hòa 6.2 / 0.2 km, Sài Gòn 12.2 / 1.8 km, Cầu Ông Lãnh 4.3 / 0.0 km, Khánh Hội 4.9 / 0.0 km | 12 |
| L5_shared_by_wards | 10 of 15 pairs | Bến Thành/Xuân Hòa: 4; Bến Thành/Sài Gòn: 10; Bến Thành/Cầu Ông Lãnh: 10; Bến Thành/Khánh Hội: 2; Tân Định/Xuân Hòa: 6; Tân Định/Sài Gòn: 7; Xuân Hòa/Sài Gòn: 8; Xuân Hòa/Cầu Ông Lãnh: 1; Sài Gòn/Cầu Ông Lãnh: 2; Cầu Ông Lãnh/Khánh Hội: 1 | below 10 if limited to six-ward pairs |
| L5_boundary_streets | 6 pairs of two askable wards; 14 pairs with at least one askable ward | Bến Thành/Xuân Hòa: 1; Bến Thành/Sài Gòn: 1; Bến Thành/Cầu Ông Lãnh: 5; Tân Định/Xuân Hòa: 1; Tân Định/Sài Gòn: 1; Xuân Hòa/Sài Gòn: 2 | with one askable: Cầu Ông Lãnh/Bến Thành: 5; Cầu Ông Lãnh/Bàn Cờ: 1; Cầu Ông Lãnh/Chợ Quán: 1; Bến Thành/Sài Gòn: 1; Bến Thành/Xuân Hòa: 1; Bến Thành/Bàn Cờ: 1; Sài Gòn/Tân Định: 1; Sài Gòn/Xuân Hòa: 2; Tân Định/Xuân Hòa: 1; Nhiêu Lộc/Xuân Hòa: 3; Xuân Hòa/Bàn Cờ: 1; Xuân Hòa/Vườn Lài: 1; Xóm Chiếu/Khánh Hội: 3; Khánh Hội/Vĩnh Hội: 3 | below 10 |
| L5_compare_wards | 37 (pair, measure) of 45 | one-way count: 11; street count (entirely in): 12; total length: 14; 5 distinct; most frequent 'Bến Thành' 13/37 (35%) | yes |
| L5_ward_with_most | 43 (trio, measure) of 60 | one-way count: 16; street count (entirely in): 11; total length: 16; 5 distinct; most frequent 'Bến Thành' 22/43 (51%) | yes; one ward wins most trios |
| L5_count_passing | 6 | Bến Thành 53, Tân Định 46, Xuân Hòa 34, Sài Gòn 52, Cầu Ông Lãnh 21, Khánh Hội 42 | 6 only |
| L5_two_way_neighbours | 230 | values: 0: 29, 1: 57, 2: 51, 3: 36, 4: 27, 5: 9, 6: 12, 7: 4, 8: 2, 9: 2, 12: 1 | yes; stratify |
| L5_neighbour_count | 253 | values: 1: 16, 2: 66, 3: 40, 4: 30, 5: 20, 6: 14, 7: 12, 8: 8, 9: 8, 10: 4, 11: 7, 12: 5, 13: 2, 14: 1, 15: 1, 16: 3, 17: 4, 18: 2, 19: 3, 20: 1, 23: 2, 24: 1, 25: 1, 30: 2 | yes; stratify |
| L5_common_neighbour_count | 3056 | values: 1: 1995, 2: 622, 3: 221, 4: 87, 5: 54, 6: 23, 7: 17, 8: 9, 9: 14, 10: 3, 11: 3, 12: 3, 14: 2, 17: 2, 19: 1 | yes; value 1 dominates, stratify |


Thresholds chosen where the design leaves them open:

- **L1_length_over:** a fixed grid T in {100, 200, 300, 500, 800, 1200, 2000} m, with T at least 20% away from the true length. Gives 1,598 (street, T) pairs over all 253 streets; 191 streets have both a yes-T and a no-T. With a 30% margin: 1,503 pairs. Proposal: one T per street, chosen to balance yes and no overall.
- **L5_count_longer_than:** T in {100, 200, 300, 500, 800} m. Valid if the count is above 0 and no street lies within a margin of T, so that a 10% length error cannot change the count. Valid (ward, T) pairs: 16 of 30 with a 5% margin, 12 of 30 with 10%, 5 of 30 with 20%. Proposal: a 10% margin (the length tolerance of L1_length_value), giving 12.
- **L5_longest_in_ward:** the winner must lead the second by a margin. With a 10% margin: longest 4 of 6, shortest 5 of 6, so 9 in total. With 5%: 5 and 5. "Shortest" is answered by a 3 m stub in Khánh Hội unless a minimum length applies; with a 50 m minimum the counts stay the same.

## 5. Specifications that cannot supply 10 questions

- **L2_streets_at_place:** 8 places in total.
- **L5_list_oneway:** 6 wards, 2 with an empty set, so 4.
- **L5_count_passing:** 6.
- **L5_boundary_streets:** 6 pairs of two askable wards with a shared boundary street; 4 of them have exactly 1 street. With pairs that have one askable ward and one other ward there are 14 pairs. But naming a non-askable ward contradicts the rule in Section 3.
- **L5_total_length:** 12, of which 2 are zero (one-way length in Cầu Ông Lãnh and Khánh Hội), leaving 10. A 10% tolerance on km-scale sums is loose for the "all streets" variant and strict for the small one-way sums.
- **L5_longest_in_ward:** 9 with a 10% margin (Section 4).
- **L5_shared_by_wards:** exactly 10 non-empty pairs, three of them with 1 or 2 streets.
- **L5_count_by_direction:** 18 slots, but 5 of the 18 values are 0 and two wards have only two-way streets. In practice only about 12 are useful.

## 6. Specifications with a skew problem

- **L1_is_oneway / L1_direction_choice:** only 24 one-way askable streets against 183 two-way. Balanced sampling is possible, but 10 yes answers use 10 of the 24.
- **L1_has_divided_section:** 35 yes against 148 no; balance by stratifying.
- **L1_ward_count:** value 1 for 73% (all askable) or 85% (wards all askable). Fails the half rule unless stratified; 2+ gives 68 or 22 candidates.
- **L1_lane_count:** 59 of 65 are 2 lanes. Drop.
- **L2_junction_count_pair:** 610 of 642 are 1. Drop.
- **L2_streets_at_junction:** set size 1 for 47%. Size 6 comes from a few large junctions, which repeat across all their street pairs (28 pairs).
- **L2_common_neighbours / L5_common_neighbour_count:** value 1 for 65%. Stratify by set size or count.
- **L5_ward_with_most:** Bến Thành wins 51% of the valid (trio, measure) cases. Stratify by winner.
- **L5_compare_wards:** Bến Thành wins 35%. Acceptable with stratification.

## 7. Ambiguities found

1. **L1_is_oneway and L1_direction_choice** ask the same fact about the same streets. Both can be kept only as two answer formats of one fact. Otherwise they are near-duplicates and should not both count towards the 10 specifications.
2. **"Divided" for mixed streets.** A mixed street can have a divided section. L1_has_divided_section is defined only for two-way streets, and L5 counts only status `two_way_divided`. The text must say "đường hai chiều có dải phân cách" consistently.
3. **L2_oneway_neighbours.** 69 of the 75 candidate streets have at least one mixed neighbour. A mixed neighbour is not one-way, so the answer leaves it out, but a reader may count a street with a one-way section. Either the question says "một chiều trên toàn tuyến", or the candidates are limited to streets without mixed neighbours, which leaves only 6. I used the first reading.
4. **L2_streets_at_junction.** "X and Y meet at exactly one junction" was applied with `meeting_junctions == 1`, without the 80 m spread limit of `clean_intersection`. Section 3 says "exactly one junction". With the spread limit the count would be lower.
5. **L2_common_neighbours.** The design does not say whether X and Y may meet. v0.3 used pairs that do not meet. There are 3,051 such pairs and 334 meeting pairs.
6. **L1_ward_of_street.** I limited the answer to the six askable wards (121 streets). With any ward the count is 185, but a street entirely in a clipped ward inside the map may continue outside the map into another ward.
7. **L1_ward_count.** Only streets whose wards are all askable give a count that is true for the whole street (143 candidates). For the others, the part outside the map may add wards.
8. **L1_passes_ward negatives.** I took negatives from wards that a neighbouring street passes through (314). Random far wards would make the question trivial.
9. **L5_count_in_ward_meeting.** I required S to pass through P and excluded S from the count. The design does not say either.
10. **L5 counts include non-askable regular streets** (unnamed-ambiguity streets and stubs). This is consistent with "answers may contain any regular street", but see Section 2 on short streets.

## 8. Facts used and where they come from

| Fact | Source | New code needed |
|---|---|---|
| Direction status (one-way, two-way, divided, mixed) | `GraphView.direction` | no |
| Divided section | `GraphView.direction` is `two_way_divided`; per edge `GraphView.edge_labels` | no (only for mixed streets, if ever asked) |
| Centre-line length | `GraphView.street_length_m` | no |
| Lanes | `GraphView.lane_count` | no |
| Meeting streets | `GraphView.regular_neighbours`, `meeting_junctions` | small helper for distance-two pairs |
| Junction membership (streets at a junction) | `GraphView.junctions[...].street_ids`, `meeting_junctions` | small helper to keep only regular streets |
| Place at a junction | `Junction.place_names`, `GraphView.is_place` | no |
| Ward membership (passes through, entirely in, length in ward) | `WardView.street_ward_ids`, `lies_entirely_in`, `street_length_in_ward_m` | no |
| Boundary pair | `WardView.boundary_pairs` | no |
| Ward adjacency (for L1_passes_ward negatives) | not available | yes, if negatives should be wards adjacent to the street's wards rather than wards of neighbouring streets |
| Per-ward aggregates (counts, totals, longest) | composition of the above | yes, small, one function per aggregate |
| Street ends (L2_end_streets) | not available | yes: 175 askable streets are simple paths at node level (two end nodes, no branching). Divided roads are never simple paths at node level, so a junction-level definition would be needed |
