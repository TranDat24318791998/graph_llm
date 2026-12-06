"""Find street names in text and resolve predicted names to streets.

Matching uses name keys (NFC, lower case, no leading "Đường"), so spelling
variants and aliases of the street layer are recognized. Resolving a single
predicted name also accepts a match without diacritics, because an LLM may drop
them; linking inside a question never does, to avoid false matches.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

from graph_llm.names.normalize import ascii_key, name_key
from graph_llm.questions.graph_view import GraphView
from graph_llm.schemas.street import StreetCategory


@dataclass(frozen=True)
class StreetLinker:
    """Lookups from surface forms to street ids."""

    ids_by_key: dict[str, set[str]]
    ids_by_ascii_key: dict[str, set[str]]
    patterns: list[tuple[re.Pattern[str], set[str]]]

    @classmethod
    def from_view(
        cls, view: GraphView, categories: frozenset[StreetCategory] | None = None
    ) -> StreetLinker:
        """Collect every display name, OSM spelling and alias of the streets.

        With ``categories`` only streets of those categories are linked; ``None``
        links every street.
        """
        ids_by_key: dict[str, set[str]] = defaultdict(set)
        ids_by_ascii_key: dict[str, set[str]] = defaultdict(set)
        for street in view.streets.values():
            if categories is not None and street.category not in categories:
                continue
            for form in [street.display_name, *street.osm_names, *street.aliases]:
                ids_by_key[name_key(form)].add(street.street_id)
                ids_by_ascii_key[ascii_key(form)].add(street.street_id)
        keys = sorted(ids_by_key, key=len, reverse=True)
        patterns = [
            (re.compile(rf"(?<!\w){re.escape(key)}(?!\w)"), ids_by_key[key]) for key in keys
        ]
        return cls(dict(ids_by_key), dict(ids_by_ascii_key), patterns)

    def link(self, text: str) -> set[str]:
        """Return the streets named in a text. Longer names win over names inside them."""
        return self.link_key(name_key(text))

    def link_key(self, remaining: str) -> set[str]:
        """Return the streets named in a text that is already a name key (see ``link``)."""
        found: set[str] = set()
        for pattern, street_ids in self.patterns:
            if pattern.search(remaining):
                found |= street_ids
                remaining = pattern.sub(" ", remaining)
        return found

    def resolve(self, name: str) -> set[str]:
        """Return the streets a single predicted name can stand for (empty if unknown)."""
        exact = self.ids_by_key.get(name_key(name))
        if exact:
            return set(exact)
        return set(self.ids_by_ascii_key.get(ascii_key(name), set()))


WARD_WORD = "phường"
WARD_LIST_SEPARATOR = r"\s*(?:,|và|hay|hoặc)\s*"


@dataclass(frozen=True)
class WardLinker:
    """Finds ward names in a question: after the word "phường", or in a list that follows it.

    "phường Bến Thành" links Bến Thành; "ba phường Bến Thành, Tân Định và Xuân Hòa" links
    all three. Matching uses name keys, like the street linker.
    """

    ward_by_key: dict[str, int]
    pattern: re.Pattern[str]
    name_pattern: re.Pattern[str]

    @classmethod
    def from_names(cls, names_by_ward: dict[int, str]) -> WardLinker:
        """Build the linker from ward names without the word "Phường"."""
        ward_by_key = {name_key(name): ward_id for ward_id, name in names_by_ward.items()}
        alternatives = "|".join(
            re.escape(key) for key in sorted(ward_by_key, key=len, reverse=True)
        )
        one = rf"(?:{alternatives})"
        pattern = re.compile(rf"(?<!\w){WARD_WORD}\s+{one}(?:{WARD_LIST_SEPARATOR}{one})*(?!\w)")
        return cls(ward_by_key, pattern, re.compile(rf"(?<!\w){one}(?!\w)"))

    def link_key(self, text_key: str) -> tuple[set[int], str]:
        """Return the wards named in a name-key text, and the text with those mentions blanked.

        Blanking keeps a ward name from also linking a street of the same name (for
        example the street Khánh Hội inside "phường Khánh Hội").
        """
        found: set[int] = set()

        def blank(match: re.Match[str]) -> str:
            for name in self.name_pattern.findall(match.group(0)):
                found.add(self.ward_by_key[name])
            return " "

        return found, self.pattern.sub(blank, text_key)


@dataclass(frozen=True)
class QuestionLinks:
    """What a question names: streets and wards."""

    street_ids: set[str]
    ward_ids: set[int]


@dataclass(frozen=True)
class QuestionLinker:
    """Links the streets and wards of a question (benchmark v0.4, EXP-004)."""

    streets: StreetLinker
    wards: WardLinker

    def link(self, text: str) -> QuestionLinks:
        """Return the wards named in a text, then the streets in the rest of it."""
        ward_ids, remaining = self.wards.link_key(name_key(text))
        return QuestionLinks(self.streets.link_key(remaining), ward_ids)
