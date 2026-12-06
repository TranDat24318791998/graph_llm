"""A2: alignment of a LightRAG graph built from corpus text v3 with the reference graph.

Every measure is a count over a set defined from the reference graph or from the
LightRAG graph, with its definition stored next to it (``Measure.definition``), so that
the report can be read without this code. Names are compared with ``name_key``, which
ignores case, diacritic encoding and the "Đường " prefix; nothing is matched by ASCII
key, so two names that differ only in diacritics are different names here.

The LightRAG graph is read from its GraphML file only (``graph_chunk_entity_relation.graphml``,
opened read-only); LightRAG itself is not started, so nothing is written to the index.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import networkx as nx

from graph_llm.graph.ward_layer import WardView
from graph_llm.names.normalize import name_key
from graph_llm.questions.graph_view import GraphView
from graph_llm.representations.text_corpus_v3 import restriction_texts, segment_statements
from graph_llm.schemas.base import StrictModel

GRAPH_FILE_NAME = "graph_chunk_entity_relation.graphml"
DESCRIPTION_SEPARATOR = "<SEP>"
WARD_PREFIX = "phường "
ONE_WAY_PHRASE = re.compile(r"\(xe chỉ được đi từ (?P<start>.+?) về (?P<end>.+?)\)\.$")
STREET_CATEGORIES = ("regular", "alley", "internal")


@dataclass(frozen=True)
class LightRAGGraph:
    """The entities and relations of a LightRAG index (undirected)."""

    entity_types: dict[str, str]
    entity_descriptions: dict[str, str]
    relations: list[tuple[str, str, str]]
    is_directed: bool


def load_lightrag_graph(index_directory: Path) -> LightRAGGraph:
    """Read the entity-relation graph of a LightRAG index from its GraphML file."""
    graph = nx.read_graphml(index_directory / GRAPH_FILE_NAME)
    return graph_from_networkx(graph)


def graph_from_networkx(graph: nx.Graph[str]) -> LightRAGGraph:
    """Convert a LightRAG GraphML graph (node id = entity name) to ``LightRAGGraph``."""
    entity_types = {
        str(node): str(data.get("entity_type", "")) for node, data in graph.nodes(data=True)
    }
    descriptions = {
        str(node): str(data.get("description", "")) for node, data in graph.nodes(data=True)
    }
    relations = [
        (str(first), str(second), str(data.get("description", "")))
        for first, second, data in graph.edges(data=True)
    ]
    return LightRAGGraph(entity_types, descriptions, relations, graph.is_directed())


class Measure(StrictModel):
    """One count of the alignment, with its definition."""

    measure_id: str
    section: str
    numerator: int
    denominator: int | None
    definition: str

    @property
    def share(self) -> float | None:
        """Return numerator / denominator, or None when there is no denominator."""
        if not self.denominator:
            return None
        return self.numerator / self.denominator


class RankedEntity(StrictModel):
    """An unmatched entity with its kind, type and number of relations."""

    name: str
    kind: str
    entity_type: str
    relation_count: int


class AlignmentV3Report(StrictModel):
    """All A2 measures of one index."""

    index_id: str
    entity_count: int
    relation_count: int
    graph_is_directed: bool
    measures: list[Measure]
    unmatched_kinds: dict[str, int]
    unmatched_entity_types: dict[str, int]
    most_connected_unmatched: list[RankedEntity]


def normalized(text: str) -> str:
    """Return text in lower case with runs of white space collapsed, for substring checks."""
    return " ".join(text.lower().split())


def ward_keys(wards: WardView) -> dict[str, int]:
    """Return name keys of every ward, with and without the 'Phường' prefix."""
    keys: dict[str, int] = {}
    for ward_id in wards.wards:
        full = wards.ward_name(ward_id)
        keys[name_key(full)] = ward_id
        bare = full[len(WARD_PREFIX) :] if full.lower().startswith(WARD_PREFIX) else full
        keys[name_key(bare)] = ward_id
    return keys


def place_keys(view: GraphView) -> set[str]:
    """Return the name keys of every named place (square or roundabout) of the graph."""
    return {name_key(name) for junction in view.junctions.values() for name in junction.place_names}


def entity_kind(name: str, key: str, wards: dict[str, int], places: set[str]) -> str:
    """Classify an entity that matches no street, by its name."""
    lowered = name.lower()
    if key in wards:
        return "ward"
    if key in places:
        return "place"
    if lowered.startswith("đoạn "):
        return "segment"
    if "giao lộ" in lowered or "ngã " in lowered:
        return "junction"
    if "cấm" in lowered or "không được" in lowered:
        return "restriction"
    if lowered.startswith("hẻm ") or lowered.startswith("đường "):
        return "street name not in the corpus"
    return "other"


def streets_by_key(view: GraphView, street_ids: Iterable[str]) -> dict[str, set[str]]:
    """Return street ids by name key."""
    keys: dict[str, set[str]] = {}
    for street_id in street_ids:
        keys.setdefault(view.streets[street_id].name_key, set()).add(street_id)
    return keys


def entity_measures(
    view: GraphView,
    corpus_street_ids: Sequence[str],
    graph: LightRAGGraph,
    street_of_entity: dict[str, set[str]],
    places: set[str],
) -> list[Measure]:
    """Return the entity measures: corpus streets and places that have an entity."""
    matched_streets = set().union(*street_of_entity.values()) if street_of_entity else set()
    entity_keys = {name_key(name) for name in graph.entity_types}
    measures = []
    for category in STREET_CATEGORIES:
        ids = [s for s in corpus_street_ids if view.streets[s].category.value == category]
        measures.append(
            Measure(
                measure_id=f"entities_{category}_streets_matched",
                section="entities",
                numerator=sum(s in matched_streets for s in ids),
                denominator=len(ids),
                definition=f"Corpus documents of {category} streets whose street name key equals "
                "the name key of at least one LightRAG entity.",
            )
        )
    measures.append(
        Measure(
            measure_id="entities_places_matched",
            section="entities",
            numerator=sum(key in entity_keys for key in places),
            denominator=len(places),
            definition="Named places of the reference graph (squares, roundabouts; junction "
            "names, not corpus documents) whose name key equals the name key of an entity.",
        )
    )
    several = Counter(s for streets in street_of_entity.values() for s in streets)
    measures.append(
        Measure(
            measure_id="entities_streets_with_several_entities",
            section="entities",
            numerator=sum(count > 1 for count in several.values()),
            denominator=len(several),
            definition="Matched corpus streets with more than one entity of the same name key "
            "(LightRAG kept separate nodes, for example with and without 'Đường').",
        )
    )
    measures.append(
        Measure(
            measure_id="entities_matching_no_street",
            section="entities",
            numerator=sum(1 for name in graph.entity_types if name not in street_of_entity),
            denominator=len(graph.entity_types),
            definition="LightRAG entities whose name key equals the name key of no corpus street.",
        )
    )
    return measures


def meets_measures(
    view: GraphView, graph: LightRAGGraph, street_of_entity: dict[str, set[str]]
) -> list[Measure]:
    """Return the recall and precision of LightRAG relations against streets that meet."""
    regular = {s for s in view.streets if view.is_regular_street(s)}
    true_pairs = {
        tuple(sorted((first, second)))
        for first in regular
        for second in view.regular_neighbours(first)
    }
    found: set[tuple[str, ...]] = set()
    between_streets = correct = between_regular = correct_regular = 0
    for first, second, _ in graph.relations:
        first_ids = street_of_entity.get(first, set())
        second_ids = street_of_entity.get(second, set())
        pairs = {tuple(sorted((a, b))) for a in first_ids for b in second_ids if a != b}
        if not pairs:
            continue
        between_streets += 1
        meets = any(view.meeting_junctions(a, b) for a, b in pairs)
        correct += meets
        regular_pairs = {pair for pair in pairs if set(pair) <= regular}
        if regular_pairs:
            between_regular += 1
            correct_regular += any(view.meeting_junctions(a, b) for a, b in regular_pairs)
        found |= regular_pairs & true_pairs
    return [
        Measure(
            measure_id="meets_recall_regular_pairs",
            section="meets",
            numerator=len(found),
            denominator=len(true_pairs),
            definition="Unordered pairs of regular streets that meet at a junction of the "
            "reference graph and are joined by at least one LightRAG relation whose two "
            "entities match the two streets (any relation description).",
        ),
        Measure(
            measure_id="meets_precision_street_relations",
            section="meets",
            numerator=correct,
            denominator=between_streets,
            definition="LightRAG relations whose two entities match two different corpus "
            "streets (any category) and at least one such pair of streets meets at a junction "
            "of the reference graph.",
        ),
        Measure(
            measure_id="meets_precision_regular_relations",
            section="meets",
            numerator=correct_regular,
            denominator=between_regular,
            definition="The same, restricted to relations between two regular streets.",
        ),
    ]


@dataclass(frozen=True)
class OneWaySegment:
    """A one-way segment sentence of the corpus and its direction phrase."""

    street_id: str
    sentence: str
    start_label: str
    end_label: str


def one_way_segments(view: GraphView, street_ids: Iterable[str]) -> list[OneWaySegment]:
    """Return every one-way segment sentence of the given streets (corpus text v3)."""
    segments = []
    for street_id in street_ids:
        for text, _ in segment_statements(view, street_id):
            match = ONE_WAY_PHRASE.search(text)
            if match:
                segments.append(
                    OneWaySegment(street_id, text, match.group("start"), match.group("end"))
                )
    return segments


def direction_measures(graph: LightRAGGraph, segments: Sequence[OneWaySegment]) -> list[Measure]:
    """Return how many one-way segment directions survive in the LightRAG graph."""
    texts = [normalized(d) for d in graph.entity_descriptions.values()]
    texts += [normalized(description) for _, _, description in graph.relations]
    one_way_description = {
        normalized(name): "một chiều" in normalized(description)
        for name, description in graph.entity_descriptions.items()
    }
    corpus_directions = {(segment.start_label, segment.end_label) for segment in segments}
    stated = named = recoverable = reversed_only = 0
    for segment in segments:
        forward = normalized(f"từ {segment.start_label} về {segment.end_label}")
        backward = normalized(f"từ {segment.end_label} về {segment.start_label}")
        has_forward = any(forward in text for text in texts)
        subject = normalized(segment.sentence.split(":", 1)[0])
        has_named = one_way_description.get(subject, False)
        stated += has_forward
        named += has_named
        recoverable += has_forward or has_named
        reverse_is_true = (segment.end_label, segment.start_label) in corpus_directions
        reversed_only += (
            not (has_forward or has_named)
            and not reverse_is_true
            and any(backward in text for text in texts)
        )
    total = len(segments)
    return [
        Measure(
            measure_id="direction_one_way_segments",
            section="direction",
            numerator=total,
            denominator=None,
            definition="One-way segment sentences of the corpus (all 528 streets): 'Đoạn X từ A "
            "đến B: ... một chiều (xe chỉ được đi từ A về B).' Full count, no sample.",
        ),
        Measure(
            measure_id="direction_phrase_stated",
            section="direction",
            numerator=stated,
            denominator=total,
            definition="Segments whose direction phrase 'từ A về B' occurs in some entity or "
            "relation description (case-insensitive, white space collapsed).",
        ),
        Measure(
            measure_id="direction_named_segment_one_way",
            section="direction",
            numerator=named,
            denominator=total,
            definition="Segments with an entity named exactly 'Đoạn X từ A đến B' whose "
            "description contains 'một chiều': the name gives the order of the ends, the "
            "description says it is one-way.",
        ),
        Measure(
            measure_id="direction_recoverable",
            section="direction",
            numerator=recoverable,
            denominator=total,
            definition="Segments recoverable by either of the two measures above.",
        ),
        Measure(
            measure_id="direction_not_recoverable",
            section="direction",
            numerator=total - recoverable,
            denominator=total,
            definition="Segments recoverable by neither: the direction is not stated in the "
            "graph in either form (the segment may be absent or described without direction).",
        ),
        Measure(
            measure_id="direction_reversed_only",
            section="direction",
            numerator=reversed_only,
            denominator=total,
            definition="Of the segments not recoverable, those for which the reversed phrase "
            "'từ B về A' occurs although no corpus segment runs from B to A (direction stated "
            "backwards; on divided roads the reverse is another true segment and is excluded).",
        ),
        Measure(
            measure_id="direction_relations_directed",
            section="direction",
            numerator=int(graph.is_directed),
            denominator=None,
            definition="1 if the LightRAG graph is directed, 0 if undirected: relations carry "
            "direction only in their description text.",
        ),
    ]


def ward_measures(
    wards: WardView,
    corpus_street_ids: Sequence[str],
    graph: LightRAGGraph,
    street_of_entity: dict[str, set[str]],
) -> list[Measure]:
    """Return how many street-ward facts are represented by a relation or a description."""
    keys = ward_keys(wards)
    ward_of_entity = {
        name: keys[name_key(name)] for name in graph.entity_types if name_key(name) in keys
    }
    related: set[tuple[str, int]] = set()
    for first, second, _ in graph.relations:
        for street_end, ward_end in ((first, second), (second, first)):
            ward_id = ward_of_entity.get(ward_end)
            if ward_id is None:
                continue
            for street_id in street_of_entity.get(street_end, set()):
                related.add((street_id, ward_id))
    described: set[tuple[str, int]] = set()
    entities_of_street: dict[str, list[str]] = {}
    for entity, streets in street_of_entity.items():
        for street_id in streets:
            entities_of_street.setdefault(street_id, []).append(entity)
    facts = [
        (street_id, ward_id)
        for street_id in corpus_street_ids
        for ward_id in sorted(wards.street_ward_ids(street_id))
    ]
    for street_id, ward_id in facts:
        bare = normalized(wards.ward_name(ward_id))
        bare = bare[len(WARD_PREFIX) :] if bare.startswith(WARD_PREFIX) else bare
        if any(
            bare in normalized(graph.entity_descriptions[entity])
            for entity in entities_of_street.get(street_id, [])
        ):
            described.add((street_id, ward_id))
    fact_set = set(facts)
    return [
        Measure(
            measure_id="wards_facts_by_relation",
            section="wards",
            numerator=len(related & fact_set),
            denominator=len(facts),
            definition="(street, ward) facts of the ward layer for corpus streets (the street "
            "passes through the ward) with a LightRAG relation between an entity matching the "
            "street and an entity matching the ward ('Phường W' or 'W').",
        ),
        Measure(
            measure_id="wards_facts_by_description",
            section="wards",
            numerator=len(described),
            denominator=len(facts),
            definition="The same facts where the ward's name (without 'Phường') occurs in the "
            "description of an entity matching the street.",
        ),
        Measure(
            measure_id="wards_facts_by_either",
            section="wards",
            numerator=len((related & fact_set) | described),
            denominator=len(facts),
            definition="The same facts represented by a relation or a description.",
        ),
        Measure(
            measure_id="wards_relations_not_in_layer",
            section="wards",
            numerator=len(related - fact_set),
            denominator=len(related) if related else None,
            definition="Street-ward pairs joined by a relation that are not facts of the ward "
            "layer (the street does not pass through that ward).",
        ),
    ]


def restriction_measures(view: GraphView, graph: LightRAGGraph) -> list[Measure]:
    """Return how many written turn-restriction sentences survive in the LightRAG graph."""
    texts = [normalized(d) for d in graph.entity_descriptions.values()]
    texts += [normalized(description) for _, _, description in graph.relations]
    written = [text for text in restriction_texts(view) if text.sentence is not None]
    exact = core = 0
    for restriction in written:
        sentence = restriction.sentence
        assert sentence is not None
        whole = normalized(sentence.rstrip("."))
        clause = normalized(sentence.split("ô tô ", 1)[1].rstrip("."))
        from_name = (
            normalized(view.streets[restriction.from_street_id].display_name)
            if (restriction.from_street_id)
            else ""
        )
        exact += any(whole in text for text in texts)
        core += any(clause in text and from_name in text for text in texts)
    return [
        Measure(
            measure_id="restrictions_sentence_verbatim",
            section="restrictions",
            numerator=exact,
            denominator=len(written),
            definition="Written turn-restriction sentences of the corpus that occur verbatim "
            "(case-insensitive, without the final full stop) in an entity or relation "
            "description.",
        ),
        Measure(
            measure_id="restrictions_clause_with_street",
            section="restrictions",
            numerator=core,
            denominator=len(written),
            definition="Written restriction sentences whose clause after 'ô tô' (for example "
            "'không được rẽ trái vào đường Y') occurs in one description together with the "
            "from-street's name.",
        ),
    ]


def align_v3(
    index_id: str,
    view: GraphView,
    wards: WardView,
    corpus_street_ids: Sequence[str],
    graph: LightRAGGraph,
    ranked_count: int = 20,
) -> AlignmentV3Report:
    """Return every A2 measure of a LightRAG graph against the reference graph."""
    by_key = streets_by_key(view, corpus_street_ids)
    street_of_entity = {
        name: by_key[name_key(name)] for name in graph.entity_types if name_key(name) in by_key
    }
    places = place_keys(view)
    keys_of_wards = ward_keys(wards)
    degree: Counter[str] = Counter()
    for first, second, _ in graph.relations:
        degree[first] += 1
        degree[second] += 1
    unmatched = [name for name in graph.entity_types if name not in street_of_entity]
    kinds = {name: entity_kind(name, name_key(name), keys_of_wards, places) for name in unmatched}
    ranked = sorted(unmatched, key=lambda name: (-degree[name], name))[:ranked_count]
    measures = (
        entity_measures(view, corpus_street_ids, graph, street_of_entity, places)
        + meets_measures(view, graph, street_of_entity)
        + direction_measures(graph, one_way_segments(view, corpus_street_ids))
        + ward_measures(wards, corpus_street_ids, graph, street_of_entity)
        + restriction_measures(view, graph)
    )
    return AlignmentV3Report(
        index_id=index_id,
        entity_count=len(graph.entity_types),
        relation_count=len(graph.relations),
        graph_is_directed=graph.is_directed,
        measures=measures,
        unmatched_kinds=dict(Counter(kinds.values()).most_common()),
        unmatched_entity_types=dict(
            Counter(graph.entity_types[name] for name in unmatched).most_common(ranked_count)
        ),
        most_connected_unmatched=[
            RankedEntity(
                name=name,
                kind=kinds[name],
                entity_type=graph.entity_types[name],
                relation_count=degree[name],
            )
            for name in ranked
        ],
    )


def percent(value: float | None) -> str:
    """Format a share as a percentage with one decimal, or '-'."""
    return "-" if value is None else f"{100 * value:.1f}"


def render_markdown(report: AlignmentV3Report, notes: Sequence[str] = ()) -> str:
    """Return the A2 report as Markdown."""
    lines = [
        f"# A2: LightRAG graph against the reference graph ({report.index_id})",
        "",
        "Generated by `scripts/align_lightrag_v3.py`. Do not edit by hand. Data: "
        "`a2_alignment.csv`.",
        "",
        f"LightRAG graph: {report.entity_count} entities, {report.relation_count} relations, "
        f"{'directed' if report.graph_is_directed else 'undirected'}. Names are compared by "
        "`name_key` (case, Unicode form and the 'Đường ' prefix ignored; no ASCII matching).",
        "",
        *notes,
    ]
    for section in ("entities", "meets", "direction", "wards", "restrictions"):
        lines += [f"## {section.capitalize()}", "", "| Measure | Count | Of | % | Definition |"]
        lines.append("|---|---|---|---|---|")
        for measure in (m for m in report.measures if m.section == section):
            lines.append(
                f"| {measure.measure_id} | {measure.numerator} | "
                f"{measure.denominator if measure.denominator is not None else '-'} | "
                f"{percent(measure.share)} | {measure.definition} |"
            )
        lines.append("")
        if section == "entities":
            lines += [
                "Entities that match no corpus street, by kind (classified by name: ward or "
                "place name; 'Đoạn ...' segment; 'giao lộ'/'ngã' junction; 'cấm'/'không được' "
                "restriction; 'Hẻm'/'Đường' name not in the corpus; other):",
                "",
                "| Kind | Entities |",
                "|---|---|",
                *[f"| {kind} | {count} |" for kind, count in report.unmatched_kinds.items()],
                "",
                "Most frequent LightRAG entity types among them:",
                "",
                "| Entity type | Entities |",
                "|---|---|",
                *[
                    f"| {kind or '(empty)'} | {count} |"
                    for kind, count in report.unmatched_entity_types.items()
                ],
                "",
                "The unmatched entities with the most relations:",
                "",
                "| Entity | Kind | Type | Relations |",
                "|---|---|---|---|",
                *[
                    f"| {entity.name} | {entity.kind} | {entity.entity_type} | "
                    f"{entity.relation_count} |"
                    for entity in report.most_connected_unmatched
                ],
                "",
            ]
    return "\n".join(lines)


def write_csv(report: AlignmentV3Report, path: Path) -> None:
    """Write one row per measure."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["measure_id", "section", "numerator", "denominator", "share", "definition"]
        )
        for measure in report.measures:
            share = measure.share
            writer.writerow(
                [
                    measure.measure_id,
                    measure.section,
                    measure.numerator,
                    "" if measure.denominator is None else measure.denominator,
                    "" if share is None else f"{share:.4f}",
                    measure.definition,
                ]
            )
