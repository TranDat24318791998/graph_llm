# Work package 1, step 1: ward boundaries over graph hcmc_district1_v3_p2

Exploratory, read-only on the project. Nothing frozen, no project file changed. Scripts and raw
Overpass responses are in the same scratchpad folder (`analyze.py`, `boundary_edges.py`,
`wards_geom.json`, `wards_geom_attic.json`, `roads_wide.json`, `street_wards.json`).

## 1. Data dates

| Item | Date |
|---|---|
| Snapshot `hcmc_district1_v3` (graph) | downloaded 2026-11-24T17:42:35Z. Its metadata has no OSM data timestamp; the restrictions download 11 minutes later reports Overpass data `2026-11-24T17:53:50Z`, so the snapshot reflects OSM of about that time |
| Ward boundaries, current query | Overpass data `2026-12-05T17:13:15Z` |
| Ward boundaries, attic query `[date:"2026-11-24T17:42:35Z"]` (as of the snapshot download time) | identical to the current query: same 18 relations, same tags, same member ways and coordinates |

So the boundaries did not change between the snapshot and now. Recommendation for freezing: use the
attic query with the snapshot download time, so that boundary date = snapshot date by construction,
and record both the `date:` parameter and the server's base timestamp.

## 2. What OSM has

- `admin_level=6`: 18 wards (phường) intersect the rectangle, all with post-2025-merger names
  (tags carry `population:date=2025-07-01`, `postal_code`, `wikidata`). No `admin_level=8`.
- The 18 polygons tile the rectangle exactly: pairwise overlap 0 m2, rectangle area not covered 0 m2
  (rectangle 16.77 km2).
- `admin_level=9`: about 200 "Khu phố N" relations (names repeat across wards). Not investigated further.

## 3. Per-ward numbers

Definitions used here (exploratory, edge midpoint rule of Section 4):
- Regular street = `is_regular_street` (291 streets; places excluded); askable = `is_askable` (253).
- An edge is in the ward that contains the midpoint of its geometry.
- "with >= 1 edge": the street has at least one edge in the ward. "entirely": all its edges are in the
  ward. "crossing": the street has edges in this ward and in at least one other ward.
- Road-length share: length of all named drivable OSM ways (current OSM, wider box) inside the ward
  and inside the rectangle, divided by their length inside the whole ward. This is a better measure of
  clipping than area, because wards include river and parkland.

| Ward | OSM relation | Area km2 | Area share in rectangle | Road-length share in rectangle | Regular streets with >= 1 edge | of which askable | Regular streets entirely in ward | of which askable | Regular streets crossing a ward boundary |
|---|---|---|---|---|---|---|---|---|---|
| Phường Bến Thành | 19260503 | 1.86 | 1.00 | 1.00 | 53 | 49 | 29 | 27 | 24 |
| Phường Tân Định | 19260505 | 1.24 | 1.00 | 1.00 | 44 | 40 | 31 | 27 | 13 |
| Phường Xuân Hòa | 19260546 | 2.22 | 1.00 | 1.00 | 30 | 27 | 13 | 11 | 17 |
| Phường Cầu Ông Lãnh | 19260502 | 1.59 | 0.99 | 0.97 | 20 | 14 | 9 | 4 | 11 |
| Phường Sài Gòn | 19260504 | 3.02 | 0.98 | 1.00 | 50 | 48 | 29 | 28 | 21 |
| Phường Khánh Hội | 19260589 | 1.05 | 0.92 | 0.94 | 40 | 33 | 30 | 24 | 10 |
| Phường Bàn Cờ | 19260547 | 1.00 | 0.72 | 0.76 | 21 | 20 | 13 | 13 | 8 |
| Phường Xóm Chiếu | 19260588 | 1.93 | 0.50 | 0.61 | 15 | 14 | 9 | 8 | 6 |
| Phường Vĩnh Hội | 19260590 | 1.18 | 0.50 | 0.54 | 23 | 21 | 16 | 15 | 7 |
| Phường Chợ Quán | 19260683 | 1.28 | 0.37 | 0.33 | 7 | 5 | 4 | 3 | 3 |
| Phường Gia Định | 19260955 | 2.76 | 0.28 | 0.30 | 21 | 18 | 11 | 8 | 10 |
| Phường Nhiêu Lộc | 19260545 | 1.71 | 0.25 | 0.32 | 13 | 13 | 6 | 6 | 7 |
| Phường Cầu Kiệu | 19261675 | 1.24 | 0.22 | 0.25 | 15 | 13 | 10 | 8 | 5 |
| Phường Thạnh Mỹ Tây | 19260956 | 4.44 | 0.12 | 0.14 | 16 | 13 | 10 | 7 | 6 |
| Phường Phú Nhuận | 19261674 | 1.46 | 0.12 | 0.14 | 9 | 6 | 5 | 2 | 4 |
| Phường Vườn Lài | 19260770 | 1.28 | 0.07 | 0.05 | 3 | 3 | 0 | 0 | 3 |
| Phường An Khánh | 7351897 | 15.27 | 0.06 | 0.05 | 0 | 0 | 0 | 0 | 0 |
| Phường Hòa Hưng | 19260769 | 2.59 | 0.01 | 0.01 | 1 | 0 | 0 | 0 | 1 |

Totals: 66 of 291 regular streets (62 of 253 askable) have edges in more than one ward.

## 4. Edge cases seen

Regular-street edges (directed): 2,663 lie inside one ward; 117 (17.7 km directed) cross a boundary.
Ward boundaries in this area very often follow a street:

- **Boundary on the centre line of a street.** With a 3 m tolerance, 210 directed edges (16.9 km
  directed) on 24 regular streets lie for at least 80% of their length on a boundary shared by two
  wards. Examples: Trần Hưng Đạo, Nguyễn Cư Trinh, Bùi Thị Xuân, Cống Quỳnh (Bến Thành / Cầu Ông Lãnh);
  Nguyễn Thị Minh Khai (four ward pairs); Hai Bà Trưng (Sài Gòn or Tân Định / Xuân Hòa); Nam Kỳ Khởi
  Nghĩa (Bến Thành / Sài Gòn); Hoàng Diệu, Khánh Hội, Vĩnh Hội (Khánh Hội / Vĩnh Hội). For these the
  midpoint rule puts the edge on an arbitrary side (the boundary and the street centre line are two
  separate OSM drawings a metre or two apart).
- **Divided roads with the boundary in the median.** 9 of the 24 are `two_way_divided` (Trần Hưng Đạo,
  Cao Thắng, Nguyễn Văn Cừ, Phan Đình Phùng, ...). Each carriageway lies on its own side, so an
  edge rule assigns the two directions of one street to two different wards.
- **Streets beside a boundary but on one side.** With a 10 m tolerance the count grows to 44 streets;
  the extra ones are mostly carriageways of divided roads and streets along canals (Hoàng Sa, Trường
  Sa along the Nhiêu Lộc canal), which are on one side and are handled correctly by the midpoint rule.
- **Streets in several wards.** Long streets pass through up to five wards (Nguyễn Thị Minh Khai:
  Bàn Cờ, Bến Thành, Cầu Ông Lãnh, Sài Gòn, Xuân Hòa; Cách Mạng Tháng Tám, Điện Biên Phủ: four).
- **Bridges** over canals and the river are the boundary crossing itself (Cầu Ông Lãnh, Cầu Calmette,
  Cầu Kiệu, Cầu Thị Nghè 1): their midpoint falls on the water between two wards.

## 5. Recommended assignment rule

Alternatives for edge -> ward:

| Option | Rule | Problem |
|---|---|---|
| A | Ward containing the edge's geometric midpoint | Arbitrary for streets whose centre line is the boundary; splits divided roads between wards |
| B | Every ward in which the edge has at least x m | Boundary streets fall in both wards only by numerical accident; result depends on x |
| C | Split edges at the boundary | Changes the road layer; ruled out (road layer is frozen) |
| D | Ward of the edge's end nodes | Nodes often lie on the boundary; same arbitrariness as A |

Recommended: **A, applied per street segment, plus an explicit boundary class.**

1. Work on street segments (graph v2: between consecutive junctions; for divided segments use the
   centre line between the two carriageways), not on single directed edges, so both directions and
   both carriageways of one stretch always get the same ward.
2. A segment is a **boundary segment of wards W1 and W2** if at least 80% of its centre line lies
   within a tolerance of the boundary line shared by W1 and W2 (3 m picks the 24 streets above; the
   tolerance is to be fixed against the review, and divided roads need the centre line, not the
   carriageways). A boundary segment belongs to both wards.
3. Every other segment belongs to the ward that contains the midpoint of its centre line.
4. Street -> wards: the set of wards of its segments. Derived facts, each defined once in GraphView:
   - street **passes through** W: some segment belongs to W (boundary segments count for both);
   - street **lies entirely in** W: every segment belongs to W;
   - street **forms the boundary** of W1 and W2: it has boundary segments of that pair;
   - street **length in** W: sum of centre-line lengths of its segments in W (boundary segments
     counted in both; or excluded from length aggregates, to be decided with the L5 specifications).
5. Unit tests on hand-built cases: a segment inside a ward, a segment crossing a boundary, a two-way
   street on the boundary, a divided road with the boundary in the median, a bridge across the
   boundary, a street through three wards.

Why: segment-level assignment matches how people talk about streets ("Trần Hưng Đạo is the border
between Bến Thành and Cầu Ông Lãnh"), keeps the two directions together, and makes the arbitrary
cases explicit and countable instead of hiding them in a midpoint.

## 6. Which wards are (almost) entirely inside the rectangle

By road-length share in the rectangle:

- >= 0.97: Bến Thành, Tân Định, Xuân Hòa, Sài Gòn (1.00), Cầu Ông Lãnh (0.97). Five wards.
- 0.94: Khánh Hội (6 percent of its road length lies south of the rectangle).
- All others <= 0.76.

Consequence for L5 if only these wards are askable: 5 (or 6) named areas. Questions per ward are
bounded by the number of distinct aggregations (count of one-way streets, count of regular streets,
longest street, total length, junctions with >= 3 streets, streets shared with a neighbouring ward,
...). With about 8-10 aggregations this gives roughly 40-60 distinct ward questions, not 100, unless
L5 also uses pairs of wards (15 pairs of 6), aggregations restricted by a second condition, or a
smaller area unit. Cầu Ông Lãnh is thin: only 14 askable streets, 4 of them entirely inside.
A possible smaller unit is the admin_level=9 "Khu phố" (about 200 relations), but their names repeat
across wards and they hold few streets each; not investigated. This is a Part B decision; flagged here
because it decides whether the 5-ward restriction is workable for 100 L5 questions.

## 7. Open decisions

1. Accept rule A-per-segment with boundary class (Section 5), and the 3 m tolerance as starting value.
2. Askable wards for L5: the five with road share >= 0.97, or also Khánh Hội (0.94)?
3. How L5 reaches 100 questions with 5-6 wards (Section 6), or whether L5 gets fewer than 100.
4. Freeze with the attic date equal to the snapshot download time (Section 1).
