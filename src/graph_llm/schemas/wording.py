"""Schemas of the surface forms (wordings) of benchmark v0.4 question specifications."""

from string import Formatter
from typing import Self

from pydantic import Field, model_validator

from graph_llm.schemas.base import StrictModel

FORMS_PER_SPECIFICATION = 5


def form_slot_names(form: str) -> list[str]:
    """Return the slot names of a form in order of appearance, for example ["street"].

    Raises:
        ValueError: If a slot is positional or uses a conversion or format spec.
    """
    names = []
    for _, field_name, format_spec, conversion in Formatter().parse(form):
        if field_name is None:
            continue
        if not field_name.isidentifier() or format_spec or conversion:
            raise ValueError(f"Slot {{{field_name}}} in {form!r} is not a plain named slot.")
        names.append(field_name)
    return names


class SpecificationWording(StrictModel):
    """The declared slots and the surface forms of one specification."""

    slots: list[str] = Field(min_length=1)
    forms: list[str]

    @model_validator(mode="after")
    def forms_match_the_slots(self) -> Self:
        """Check: five distinct forms, and every form uses exactly the declared slots."""
        if len(set(self.slots)) != len(self.slots):
            raise ValueError(f"Duplicate slot names: {self.slots}.")
        if len(self.forms) != FORMS_PER_SPECIFICATION:
            raise ValueError(f"Expected {FORMS_PER_SPECIFICATION} forms, found {len(self.forms)}.")
        if len(set(self.forms)) != len(self.forms):
            raise ValueError("Two forms are identical.")
        for form in self.forms:
            used = set(form_slot_names(form))
            if used != set(self.slots):
                raise ValueError(
                    f"Form {form!r} uses slots {sorted(used)}, declared {sorted(self.slots)}."
                )
        return self


class WordingFile(StrictModel):
    """One wording file: the surface forms of several specifications."""

    specifications: dict[str, SpecificationWording] = Field(min_length=1)
