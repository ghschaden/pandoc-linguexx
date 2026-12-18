# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gerhard Schaden
#
# This file is part of pandoc-linguexx.
#
# pandoc-linguexx is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by the
# Free Software Foundation, either version 3 of the License, or (at your
# option) any later version.
#
# pandoc-linguexx is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Intermediate representation for linguexx examples.

Deliberately dumb and JSON-serialisable: the parser's whole output is a
list of :class:`Example`, and the golden tests snapshot exactly that.
Cell/text fields hold *LaTeX source*; turning that into ODT inline markup
is the emitter's job, not the parser's.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Tier:
    """One line of a gloss (object language, gloss, further tiers)."""

    cells: tuple[str, ...] = ()
    language: str = ""
    segments: tuple[tuple[str, ...], ...] = ()
    """Morphemes before brace removal; populated only under GlossMorphAlign."""


@dataclass(frozen=True)
class Body:
    """The content of an example or of one sub-example."""

    morph_align: bool = False
    translation_language: str = ""

    judgment: str = ""
    """LaTeX source of the judgment mark ('*', '??', '\\jdg{\\dag}'), or ''."""

    text: str = ""
    """Body text, for an unglossed example.  Empty when ``tiers`` is set."""

    tiers: tuple[Tier, ...] = ()
    """Gloss tiers, top to bottom.  Empty for an unglossed example."""

    translation: str = ""
    """``\\glt`` content, LaTeX source, without the marker."""

    source: str = ""
    """``\\exsource`` content, LaTeX source."""
    annot: str = ""
    """``\\exannot`` content, LaTeX source — a structural label ([CP], [TP])
    set in a column at a fixed distance from the text block's left edge."""

    label: str = ""
    """``\\label``/``\\sublabel`` target defined here, or ''."""

    more_labels: tuple[str, ...] = ()
    """Further targets defined here: ``\\a.\\label{x}\\sublabel{y}`` names
    one sub-example twice, and both names must resolve."""

    @property
    def glossed(self) -> bool:
        return bool(self.tiers)

    @property
    def width(self) -> int:
        """Number of gloss columns (the widest tier)."""
        return max((len(t.cells) for t in self.tiers), default=0)


@dataclass(frozen=True)
class Item:
    """A sub-example.  ``level`` 1 prints a./b./c., level 2 prints i./ii."""

    level: int
    ordinal: int
    marker: str
    body: Body
    custom: bool = False
    r"""``\a.[A:]``: *marker* is the label, and *ordinal* the letter count
    it did not step."""


@dataclass(frozen=True)
class Example:
    index: int
    """0-based order of appearance in the document."""

    placeholder: str

    label: str = ""
    custom_label: str = ""
    """``\\ex.[(4')]`` — printed literally, counter not stepped."""

    body: Body | None = None
    """Set when the example has no sub-examples."""

    items: tuple[Item, ...] = ()
    """Set when it does."""

    shared: Body | None = None
    """CommonGloss tiers, following the variant rows in items."""

    head: str = ""
    """With sub-examples: the text between ``\\ex.`` and the first ``\\a.``,
    LaTeX source.  linguexx sets it on the number's line, from where the
    sub-example letters stand, and the first sub-example on the next."""

    warnings: tuple[str, ...] = ()
    src: str = ""
    line: int = 0

    @property
    def bodies(self) -> tuple[Body, ...]:
        return ((self.body,) if self.body is not None else
                tuple(i.body for i in self.items) + ((self.shared,) if self.shared else ()))

    @property
    def glossed(self) -> bool:
        """True if *any* body carries gloss tiers — then the whole example
        is rendered as one table, so the number cell stays aligned."""
        return any(b.glossed for b in self.bodies)


def to_json(examples: list[Example]) -> str:
    def compact(value):
        if isinstance(value, dict):
            return {k: compact(v) for k, v in value.items()
                    if k not in {"language", "segments", "morph_align",
                                 "translation_language", "shared", "custom"} or v}
        if isinstance(value, (list, tuple)):
            return [compact(v) for v in value]
        return value
    return json.dumps(compact([asdict(e) for e in examples]), indent=2, ensure_ascii=False)
