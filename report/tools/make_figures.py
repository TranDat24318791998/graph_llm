"""Generate the figures of the internship report from frozen project data.

Run from the repository root:

    uv run --offline --with matplotlib python report/tools/make_figures.py

The script reads the frozen reference graph, the ward snapshot and the run
directories of EXP-004, and writes PDF figures into ``report/images/``. It never
writes to the data directories.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import osmnx
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

GRAPH_DIRECTORY = Path("data/processed/hcmc_district1_v3_p2")
WARD_FILE = Path("data/raw/hcmc_district1_v3_wards/wards.json")
RUNS_DIRECTORY = Path("runs")
OUTPUT_DIRECTORY = Path("report/images")

BOUNDING_BOX = (106.680, 106.713, 10.755, 10.797)  # west, east, south, north
ASKABLE_WARDS = ("Bến Thành", "Tân Định", "Xuân Hòa", "Sài Gòn", "Cầu Ông Lãnh", "Khánh Hội")
LEVELS = ("M0", "M1", "M2", "M3", "M3N", "M3T", "A1T", "A1G")
QUESTION_TYPES = ("L1", "L2", "L3", "L4", "L5")
ERROR_STAGES = (
    ("no_context", "Không có ngữ cảnh", "#bdbdbd"),
    ("retrieval", "Tìm thông tin", "#4c78a8"),
    ("usage", "Dùng thông tin", "#e45756"),
    ("output_format", "Định dạng", "#54a24b"),
)
LEVEL_COLOURS = {
    "M0": "#bdbdbd",
    "M1": "#4c78a8",
    "M2": "#72b7b2",
    "M3": "#f58518",
    "M3N": "#ffbf79",
    "M3T": "#54a24b",
    "A1T": "#b279a2",
    "A1G": "#e45756",
}

Segment = list[tuple[float, float]]


def edge_segment(
    graph: osmnx.graph.nx.MultiDiGraph, source: int, target: int, data: dict
) -> Segment:
    """Return the polyline of an edge as (longitude, latitude) points."""
    geometry = data.get("geometry")
    if geometry is not None:
        return [(float(x), float(y)) for x, y in geometry.coords]
    return [
        (float(graph.nodes[source]["x"]), float(graph.nodes[source]["y"])),
        (float(graph.nodes[target]["x"]), float(graph.nodes[target]["y"])),
    ]


def load_street_edges() -> dict[tuple[int, int, int], str]:
    """Map every named edge to the category of its street."""
    catalog = json.loads((GRAPH_DIRECTORY / "streets.json").read_text(encoding="utf-8"))
    category_by_edge: dict[tuple[int, int, int], str] = {}
    for street in catalog["streets"]:
        for edge in street["edges"]:
            key = (edge["source_node_id"], edge["target_node_id"], edge["key"])
            category_by_edge[key] = street["category"]
    return category_by_edge


def draw_study_area(graph: osmnx.graph.nx.MultiDiGraph) -> None:
    """Draw the road network, one-way edges and ward boundaries."""
    category_by_edge = load_street_edges()
    minor: list[Segment] = []
    two_way: list[Segment] = []
    one_way: list[Segment] = []
    for source, target, key, data in graph.edges(keys=True, data=True):
        segment = edge_segment(graph, source, target, data)
        if category_by_edge.get((source, target, key)) != "regular":
            minor.append(segment)
        elif graph.has_edge(target, source):
            two_way.append(segment)
        else:
            one_way.append(segment)

    figure, axes = plt.subplots(figsize=(6.3, 8.0))
    axes.add_collection(LineCollection(minor, colors="#c8c8c8", linewidths=0.4))
    axes.add_collection(LineCollection(two_way, colors="#3b3b3b", linewidths=0.6))
    axes.add_collection(LineCollection(one_way, colors="#d62728", linewidths=1.6))

    wards = json.loads(WARD_FILE.read_text(encoding="utf-8"))
    west, east, south, north = BOUNDING_BOX
    for ward in wards:
        for ring in ward["outer_rings"]:
            longitudes = [point[0] for point in ring]
            latitudes = [point[1] for point in ring]
            axes.plot(longitudes, latitudes, color="#1f77b4", linewidth=1.3, linestyle="--")
        name = ward["name"].removeprefix("Phường ")
        if name in ASKABLE_WARDS:
            inside = [
                point
                for ring in ward["outer_rings"]
                for point in ring
                if west <= point[0] <= east and south <= point[1] <= north
            ]
            centre_x = sum(point[0] for point in inside) / len(inside)
            centre_y = sum(point[1] for point in inside) / len(inside)
            axes.text(
                centre_x,
                centre_y,
                name,
                fontsize=10,
                fontweight="bold",
                color="#0b3d6e",
                ha="center",
                va="center",
                bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "none", "pad": 1.5},
            )

    axes.set_xlim(west, east)
    axes.set_ylim(south, north)
    axes.set_aspect(1.0 / 0.9824)  # cos(10.78 degrees): equal metres on both axes
    axes.set_xlabel("Kinh độ")
    axes.set_ylabel("Vĩ độ")
    axes.legend(
        handles=[
            Line2D([], [], color="#3b3b3b", linewidth=0.6, label="Đường thường, đoạn hai chiều"),
            Line2D([], [], color="#d62728", linewidth=1.6, label="Đường thường, đoạn một chiều"),
            Line2D(
                [], [], color="#c8c8c8", linewidth=1.0, label="Hẻm, đường nội bộ, đoạn không tên"
            ),
            Line2D(
                [], [], color="#1f77b4", linewidth=1.3, linestyle="--", label="Ranh giới phường"
            ),
        ],
        loc="lower left",
        fontsize=7.5,
        framealpha=0.95,
    )
    figure.savefig(OUTPUT_DIRECTORY / "study_area.pdf", bbox_inches="tight")
    plt.close(figure)


def draw_junction_example(graph: osmnx.graph.nx.MultiDiGraph) -> str:
    """Draw one multi-node junction and its surroundings; return its description."""
    junctions = json.loads((GRAPH_DIRECTORY / "junctions.json").read_text(encoding="utf-8"))
    named = [junction for junction in junctions if junction["place_names"]]
    junction = max(named, key=lambda item: len(item["node_ids"]))
    member_nodes = set(junction["node_ids"])
    centre_x, centre_y = junction["longitude"], junction["latitude"]
    half_width = 0.0016

    inside: list[Segment] = []
    outside: list[Segment] = []
    for source, target, _key, data in graph.edges(keys=True, data=True):
        segment = edge_segment(graph, source, target, data)
        if not any(
            abs(x - centre_x) < half_width * 1.3 and abs(y - centre_y) < half_width * 1.3
            for x, y in segment
        ):
            continue
        if source in member_nodes and target in member_nodes:
            inside.append(segment)
        else:
            outside.append(segment)

    figure, axes = plt.subplots(figsize=(4.6, 4.6))
    axes.add_collection(LineCollection(outside, colors="#3b3b3b", linewidths=1.2))
    axes.add_collection(LineCollection(inside, colors="#d62728", linewidths=2.2))
    other_x: list[float] = []
    other_y: list[float] = []
    for node, data in graph.nodes(data=True):
        x, y = float(data["x"]), float(data["y"])
        if abs(x - centre_x) > half_width or abs(y - centre_y) > half_width:
            continue
        if node not in member_nodes:
            other_x.append(x)
            other_y.append(y)
    axes.scatter(other_x, other_y, s=14, color="#3b3b3b", zorder=3)
    axes.scatter(
        [float(graph.nodes[node]["x"]) for node in member_nodes],
        [float(graph.nodes[node]["y"]) for node in member_nodes],
        s=30,
        color="#d62728",
        zorder=4,
    )
    axes.set_xlim(centre_x - half_width, centre_x + half_width)
    axes.set_ylim(centre_y - half_width, centre_y + half_width)
    axes.set_aspect(1.0 / 0.9824)
    axes.set_xticks([])
    axes.set_yticks([])
    axes.legend(
        handles=[
            Line2D(
                [],
                [],
                color="#d62728",
                marker="o",
                linewidth=2.0,
                label="Nút và cạnh trong giao lộ",
            ),
            Line2D([], [], color="#3b3b3b", marker="o", linewidth=1.2, label="Nút và cạnh khác"),
        ],
        loc="lower left",
        fontsize=7.5,
        framealpha=0.95,
    )
    figure.savefig(OUTPUT_DIRECTORY / "junction_example.pdf", bbox_inches="tight")
    plt.close(figure)
    return (
        f"{junction['place_names']} kind={junction['kind']} nodes={len(member_nodes)} "
        f"streets={junction['street_ids']} spread_m={junction['spread_m']:.0f}"
    )


def load_scores() -> dict[str, list[dict]]:
    """Read the score records of the eight runs of EXP-004."""
    scores: dict[str, list[dict]] = {}
    for level in LEVELS:
        (run_directory,) = sorted(RUNS_DIRECTORY.glob(f"EXP-004_{level}_theracore-llm_*"))
        lines = (run_directory / "scores.jsonl").read_text(encoding="utf-8").splitlines()
        scores[level] = [json.loads(line) for line in lines]
    return scores


def draw_accuracy(scores: dict[str, list[dict]]) -> dict[str, list[int]]:
    """Draw accuracy by level and question type; return the plotted counts."""
    counts: dict[str, list[int]] = {}
    for level, records in scores.items():
        counts[level] = [
            sum(
                1
                for record in records
                if record["question_id"].startswith(kind) and record["is_correct"]
            )
            for kind in QUESTION_TYPES
        ]
    figure, axes = plt.subplots(figsize=(7.2, 3.4))
    width = 0.1
    for index, level in enumerate(LEVELS):
        positions = [group + (index - 3.5) * width for group in range(len(QUESTION_TYPES))]
        axes.bar(positions, counts[level], width=width, label=level, color=LEVEL_COLOURS[level])
    axes.set_xticks(range(len(QUESTION_TYPES)))
    axes.set_xticklabels(QUESTION_TYPES)
    axes.set_ylabel("Tỉ lệ câu đúng (%)")
    axes.set_ylim(0, 100)
    axes.grid(axis="y", linewidth=0.3)
    axes.set_axisbelow(True)
    axes.legend(ncol=8, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, 1.16), frameon=False)
    figure.savefig(OUTPUT_DIRECTORY / "accuracy_by_type.pdf", bbox_inches="tight")
    plt.close(figure)
    return counts


def draw_error_stages(scores: dict[str, list[dict]]) -> dict[str, dict[str, int]]:
    """Draw wrong answers by first failing stage; return the plotted counts."""
    counts: dict[str, dict[str, int]] = {}
    for level, records in scores.items():
        counts[level] = {
            stage: sum(1 for record in records if record["error_stage"] == stage)
            for stage, _label, _colour in ERROR_STAGES
        }
    figure, axes = plt.subplots(figsize=(7.2, 3.0))
    bottoms = [0] * len(LEVELS)
    for stage, label, colour in ERROR_STAGES:
        values = [counts[level][stage] for level in LEVELS]
        axes.bar(LEVELS, values, bottom=bottoms, label=label, color=colour, width=0.6)
        bottoms = [bottom + value for bottom, value in zip(bottoms, values, strict=True)]
    axes.set_ylabel("Số câu sai (trên 500)")
    axes.set_ylim(0, 420)
    axes.grid(axis="y", linewidth=0.3)
    axes.set_axisbelow(True)
    axes.legend(fontsize=7.5, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.16), frameon=False)
    figure.savefig(OUTPUT_DIRECTORY / "error_stages.pdf", bbox_inches="tight")
    plt.close(figure)
    return counts


def draw_evidence_use(scores: dict[str, list[dict]]) -> dict[str, tuple[int, int]]:
    """Draw questions with full evidence and those answered correctly among them.

    Returns, per level, the number of questions whose context holds all evidence
    edges and the number of those that were answered correctly.
    """
    counts: dict[str, tuple[int, int]] = {}
    for level, records in scores.items():
        if level == "M0":
            continue
        sufficient = [record for record in records if record["evidence_recall"] == 1.0]
        correct = sum(1 for record in sufficient if record["is_correct"])
        counts[level] = (len(sufficient), correct)
    levels = list(counts)
    figure, axes = plt.subplots(figsize=(7.2, 3.0))
    axes.bar(
        levels,
        [counts[level][0] for level in levels],
        width=0.62,
        color="#c6d4e6",
        label="Ngữ cảnh đủ bằng chứng",
    )
    axes.bar(
        levels,
        [counts[level][1] for level in levels],
        width=0.36,
        color="#1f5fa8",
        label="Trong đó trả lời đúng",
    )
    for position, level in enumerate(levels):
        sufficient_count, correct_count = counts[level]
        axes.text(
            position,
            sufficient_count + 8,
            f"{correct_count}/{sufficient_count}\n{100 * correct_count / sufficient_count:.0f}%",
            ha="center",
            fontsize=7.5,
        )
    axes.set_ylabel("Số câu (trên 500)")
    axes.set_ylim(0, 580)
    axes.grid(axis="y", linewidth=0.3)
    axes.set_axisbelow(True)
    axes.legend(fontsize=7.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.16), frameon=False)
    figure.savefig(OUTPUT_DIRECTORY / "evidence_use.pdf", bbox_inches="tight")
    plt.close(figure)
    return counts


def main() -> None:
    """Write every figure and print the numbers that were plotted."""
    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    graph = osmnx.load_graphml(GRAPH_DIRECTORY / "graph.graphml")
    draw_study_area(graph)
    print("junction example:", draw_junction_example(graph))
    scores = load_scores()
    print("accuracy:", draw_accuracy(scores))
    print("error stages:", draw_error_stages(scores))
    print("evidence use:", draw_evidence_use(scores))


if __name__ == "__main__":
    main()
