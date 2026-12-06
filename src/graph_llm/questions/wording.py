"""Load the surface forms of benchmark v0.4 and render questions from them.

A surface form is a Vietnamese sentence with named slots. Rendering fills the
slots from structured values; no LLM is involved. How a value is written depends
on the kind of slot, fixed for every slot name in ``SLOT_KINDS``:

- street slots (``street``, ``street_a``, ``start_a``, ``oneway_street``, ...): a
  street's display name. Where the form puts the word "đường" right before the
  slot, a leading "Đường" of the name is dropped (``street_slot_text``, as in
  v0.3), so the text never reads "đường Đường Số 7". Elsewhere, for example in
  "giao lộ {start_a} – {start_b}" or "ba đường {street_a}, {street_b} và
  {street_c}", the full display name is written ("giao lộ Đường Số 7 – Pasteur");
- ``options``: a list of street display names, written "đường A, đường B, đường C";
- route slots (``route``, ``route_a``, ``route_b``): a street sequence, written
  "đường A, rồi đường B, rồi đường C";
- ward slots (``ward``, ``ward_a``, ...): a ward name without the word "Phường";
  every form names wards after "phường" or in a list that follows it;
- text slots (``threshold_m``, ``place``, ``measure``, ...): the text as given.

A slot name that is not in ``SLOT_KINDS`` is an error, so that a new wording file
cannot introduce a slot whose rendering nobody decided.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from string import Formatter

import yaml

from graph_llm.questions.generate import street_slot_text
from graph_llm.schemas.wording import SpecificationWording, WordingFile

WARD_WORD_PREFIX = "Phường "
LIST_STREET_WORD = "đường"
OPTION_SEPARATOR = ", "
ROUTE_SEPARATOR = ", rồi "

SlotValue = str | Sequence[str]


class SlotKind(StrEnum):
    """How a slot value is written into a form."""

    STREET = "street"
    STREET_LIST = "street_list"
    ROUTE = "route"
    WARD = "ward"
    TEXT = "text"


SLOT_KINDS: dict[str, SlotKind] = {
    **{
        name: SlotKind.STREET
        for name in (
            "street",
            "street_a",
            "street_b",
            "street_c",
            "oneway_street",
            "from_street",
            "approach_street",
            "to_street",
            "start_a",
            "start_b",
            "end_a",
            "end_b",
        )
    },
    "options": SlotKind.STREET_LIST,
    **{name: SlotKind.ROUTE for name in ("route", "route_a", "route_b")},
    **{name: SlotKind.WARD for name in ("ward", "ward_a", "ward_b", "ward_c")},
    **{
        name: SlotKind.TEXT
        for name in (
            "threshold_m",
            "distance_m",
            "place",
            "direction_class",
            "measure",
            "measure_most",
            "longest_class",
            "turn",
        )
    },
}


def slot_kind(slot: str) -> SlotKind:
    """Return the kind of a slot.

    Raises:
        ValueError: If the slot name has no declared kind.
    """
    if slot not in SLOT_KINDS:
        raise ValueError(f"Slot {{{slot}}} has no declared kind in SLOT_KINDS.")
    return SLOT_KINDS[slot]


def ward_slot_text(ward_name: str) -> str:
    """Return a ward name for a slot that is already preceded by "phường"."""
    if ward_name.startswith(WARD_WORD_PREFIX):
        return ward_name[len(WARD_WORD_PREFIX) :]
    return ward_name


def street_list_text(display_names: Sequence[str], separator: str) -> str:
    """Write street names joined by a separator, each after the word "đường"."""
    return separator.join(f"{LIST_STREET_WORD} {street_slot_text(name)}" for name in display_names)


def slot_text(slot: str, value: SlotValue, after_street_word: bool = True) -> str:
    """Return the text that fills one slot.

    Args:
        slot: The slot name.
        value: A display name, a list of display names, or text.
        after_street_word: Whether the form has the word "đường" right before the slot;
            only street slots use it.

    Raises:
        ValueError: If a list is given for a single-value slot, or the reverse.
    """
    kind = slot_kind(slot)
    if kind in (SlotKind.STREET_LIST, SlotKind.ROUTE):
        if isinstance(value, str):
            raise ValueError(f"Slot {slot} needs a list of street names.")
        separator = OPTION_SEPARATOR if kind is SlotKind.STREET_LIST else ROUTE_SEPARATOR
        return street_list_text(value, separator)
    if not isinstance(value, str):
        raise ValueError(f"Slot {slot} needs a single value.")
    if kind is SlotKind.STREET:
        return street_slot_text(value) if after_street_word else value
    if kind is SlotKind.WARD:
        return ward_slot_text(value)
    return value


def load_wording_file(path: Path) -> WordingFile:
    """Read and validate one wording file."""
    return WordingFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def load_wordings(paths: Iterable[Path]) -> dict[str, SpecificationWording]:
    """Read several wording files into one mapping from specification id to wording.

    Raises:
        ValueError: If a specification id appears in more than one file.
    """
    wordings: dict[str, SpecificationWording] = {}
    for path in paths:
        for specification_id, wording in load_wording_file(path).specifications.items():
            for slot in wording.slots:
                slot_kind(slot)
            if specification_id in wordings:
                raise ValueError(f"Specification {specification_id} is worded twice ({path}).")
            wordings[specification_id] = wording
    return wordings


@dataclass(frozen=True)
class RenderedQuestion:
    """A question text with the form it came from."""

    surface_form_index: int
    form: str
    text: str


def ends_with_street_word(text: str) -> bool:
    """Return True if a text ends with the word "đường" (any case), ignoring spaces."""
    words = text.rstrip().split()
    return bool(words) and words[-1].lower() == LIST_STREET_WORD


def render_form(form: str, values: Mapping[str, SlotValue]) -> str:
    """Fill a form's slots from structured values (see ``slot_text``).

    Raises:
        KeyError: If a slot of the form has no value.
    """
    parts: list[str] = []
    for literal, slot, _, _ in Formatter().parse(form):
        parts.append(literal)
        if slot is None:
            continue
        before = "".join(parts)
        parts.append(slot_text(slot, values[slot], ends_with_street_word(before)))
    return "".join(parts)


def render_question(
    wording: SpecificationWording, surface_form_index: int, values: Mapping[str, SlotValue]
) -> RenderedQuestion:
    """Render one surface form of a specification.

    Raises:
        ValueError: If the values do not match the declared slots exactly.
        IndexError: If the form index is out of range.
    """
    if set(values) != set(wording.slots):
        raise ValueError(
            f"Slot values {sorted(values)} do not match slots {sorted(wording.slots)}."
        )
    form = wording.forms[surface_form_index]
    return RenderedQuestion(
        surface_form_index=surface_form_index, form=form, text=render_form(form, values)
    )
