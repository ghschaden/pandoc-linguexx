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

"""Stage 1 — find linguexx examples in a .tex file and lift them out.

Returns the *residue* (the same document with each example replaced by a
placeholder paragraph) plus the parsed :class:`~.ir.Example` list.

The hard rule from the plan: an unknown construct inside an example never
crashes the run.  Everything unrecognised is kept as LaTeX source in the
IR, to be rendered later by the emitter's pandoc-fragment fallback, and a
warning names it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from .inline import KNOWN_COMMANDS
from .equations import heading_levels, within as counter_within
from .gloss import COMMANDS as GLOSS_COMMANDS, Settings, morphemes
from .ir import Body, Example, Item, Tier
from .macros import Macro
from .macros import collect as collect_macros
from .latexutil import (
    Brackets,
    cmd_at,
    find_group,
    find_optional,
    live_mask,
    scan_brackets,
    split_cells,
    strip_comments,
    split_top,
)

#: Preamble settings that change how linguexx renders something this
#: converter already emits, mapped to what the reader should be told.
#:
#: These are the blind spot the unknown-command fallback cannot cover:
#: nothing unknown appears in the document body, so a run stays silent
#: while the output quietly stops matching the PDF.  \\GlossTransSide is
#: the case that proved it -- linguexx sets the free translation beside
#: the gloss, this converter sets it below, and until now neither the run
#: nor the README said so.
#:
#: Warning, and deliberately nothing more.  A side translation is a
#: placement of the same material, so normalising it to the ordinary
#: layout loses no content; reproducing it would mean deciding what the
#: column does when an example splits into bands -- repeat beside each,
#: sit beside the first, or suppress the split -- a question linguexx
#: never faces because it reflows and an ODT table does not.  Decided
#: 2026-09-25: not worth that, for a placement.
_UNSUPPORTED_SETTINGS = {
    "GlossRTL": "right-to-left gloss layout is not supported by this converter",
    "glscript": "native-script gloss lines are not supported by this converter",
    "GlossTransSide":
        "sets the free translation in a column beside the gloss; converted "
        "as an ordinary example, with the translation below it",
    "GlossPhantomAlign":
        "hangs judgment marks into a gutter so the tiers stay aligned; "
        "this converter sets the mark in its own column instead",
    "GlossTierFont":
        "changes the font of a gloss tier; this converter uses the "
        "reference document's styles",
    "DeclareJudgment":
        "declares a judgment command; this converter knows the literal "
        "marks (*, ??, #, %) and \\jdg{...}, so the new name is not "
        "recognised as a judgment",
    "SetLeipzig":
        "declares a gloss abbreviation; \\lpzg renders it as small "
        "capitals here either way, but a redefined expansion is not applied",
    "rangedash":
        "sets the dash in \\refrange and \\prefrange; this converter "
        "prints linguexx's default, an en dash",
}

#: Package options with the same problem.
_UNSUPPORTED_OPTIONS = {
    "phantomalign":
        "hangs judgment marks into a gutter; not reproduced here",
    "langsci":
        "selects the \\ea ... \\z front-end, which this converter does "
        "not parse; \\ea and \\z are deleted, and those examples' text "
        "is kept as ordinary unnumbered text",
    "legacy":
        "selects linguex's geometry; this converter targets the default",
}

_SETTING_USE = re.compile(r"\\([a-zA-Z@]+)")
_LINGUEXX_OPTS = re.compile(r"\\usepackage\s*\[([^\]]*)\]\s*\{\s*linguexx\s*\}")


def _scan_unsupported(src: str, warn) -> None:
    """Warn about preamble settings whose effect this converter cannot follow."""
    live = live_mask(src)
    body_at = src.find(r"\begin{document}")
    head = src[:body_at] if body_at >= 0 else src

    seen: set[str] = set()
    for m in _SETTING_USE.finditer(src):
        name = m.group(1)
        if name in _UNSUPPORTED_SETTINGS and name not in seen and live[m.start()]:
            seen.add(name)
            warn(f"\\{name} {_UNSUPPORTED_SETTINGS[name]}")

    m = _LINGUEXX_OPTS.search(head)
    if m:
        for opt in (o.strip() for o in m.group(1).split(",")):
            if opt in _UNSUPPORTED_OPTIONS:
                warn(f"[{opt}] {_UNSUPPORTED_OPTIONS[opt]}")


PLACEHOLDER = "\u27e8\u27e8LINGUEXX-{n:04d}\u27e9\u27e9"
PLACEHOLDER_RE = re.compile("\u27e8\u27e8LINGUEXX-(\\d{4})\u27e9\u27e9")
#: Where \appendix was: pandoc deletes it without a trace, and the sections
#: after it are lettered (sections.py).  A paragraph of its own, which the
#: inject pass reads and removes.
APPENDIX_MARK = "\u27e8\u27e8LINGUEXX-APPENDIX\u27e9\u27e9"

EX_CMDS = ("ex", "exg")
SUB_RE = re.compile(r"\\([a-y])(g?)\.")
DBLBACK = re.compile(r"\\\\")
GLT = re.compile(r"\\glt(?![a-zA-Z])")

#: Environments in which an example is not a top-level block.  The plan's
#: policy for these is warn-and-leave-alone, never rewrite.
SKIP_ENVS = frozenset(
    {
        "itemize", "enumerate", "description", "list",
        "exe", "xlist",                       # gb4e interface, out of scope v1
        "tabular", "tabularx", "array", "longtable",
        "table", "figure", "wrapfigure",
    }
)

#: Constructs we parse but cannot render faithfully in v1.
DEGRADE = {
    # \refrange and \prefrange were listed here, and deleted everywhere
    # they appeared.  They are resolved now -- see RANGES.
    # \Next, \Last and their kin used to be listed here.  They are resolved
    # now -- see RELATIVE and _resolve_relatives -- so an entry for them
    # would be a warning that never fires.
    "altn": "\\altn alternatives",
    "altg": "\\altg alternatives",
    "exsource": "\\exsource",
}

#: Constructs no example table can hold, in either target: a stack of
#: alternatives is drawn with a TikZ brace, and a list or table inside an
#: example is a second layout inside the first.  Decided 2026-09-27: not
#: approximated -- an approximation is an invented answer -- but named, with
#: the advice not to use them in a document meant for conversion.
UNREPRESENTABLE = frozenset({"altn", "altg"})
AVOID = ("neither .odt nor .docx can represent it, so do not use it in a "
         "document you mean to convert")

#: Relative reference -> (how many examples away, bare number?).  Negative
#: counts backwards.  These are resolved by POSITION, which the converter can
#: do and linguexx deliberately does not: linguexx only links to an anchor a
#: previous run wrote into the .aux, because at the moment it typesets
#: ``\Next`` the next example does not exist yet.  Here the whole document is
#: in hand before anything is emitted, so "the next example" is simply the
#: next one in the source.
RELATIVE = {
    "Next": (1, False), "pNext": (1, True),
    "NNext": (2, False), "pNNext": (2, True),
    "TextNext": (1, False), "pTextNext": (1, True),
    "Last": (-1, False), "pLast": (-1, True),
    "LLast": (-2, False), "pLLast": (-2, True),
}

#: Ranged references -> bare?  ``\refrange{a}{b}`` is linguexx's
#: ``(\pref{a}\rangedash X)`` and ``\prefrange`` the same unbracketed, where
#: X is b's bare sub-label when b was set with ``\sublabel`` at a sub-example
#: level, and ``\pref{b}`` otherwise -- read off linguexx.sty, and checked
#: against what pdflatex prints: "(3a--c)", but "(1--3a)" when the end is a
#: plain ``\label``.  The brackets are literal parentheses there, not
#: ``\ExLBr``, and the dash is an en dash (``\rangedash``).
RANGES = {"refrange": False, "prefrange": True, "Refrange": False}
RANGE_DASH = "\u2013"

#: linguexx's own commands, which a document's \newcommand cannot replace
#: either -- \newcommand\gl stops LaTeX with "already defined" (measured).
LINGUEXX_COMMANDS = frozenset(
    {*EX_CMDS, *GLOSS_COMMANDS, "CommonGloss", "gll", "glll", "glt", "gl", "label",
     "sublabel", "exannot",
     "exsource", "jdg", "lpzg", *RELATIVE, *RANGES, "altn", "altg"})

#: Prefix for the labels those get rewritten to.  They go through the same
#: path as a \ref the author wrote, which is the point: no second reference
#: mechanism to keep in step, and both targets get it for free.
REL_LABEL = "lx-relative-"

JUDG_RUN = re.compile(r"\A\s*((?:\*|\?|\\\#|\\%)+)")


@dataclass
class ParseResult:
    residue: str
    examples: list[Example] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    reference_report: list[str] = field(default_factory=list)
    labels: dict[str, tuple[int, str]] = field(default_factory=dict)
    """label -> (example index, sub-example marker or '')."""
    sublabels: frozenset[str] = frozenset()
    r"""The labels set with \sublabel, which a range may end on bare."""
    numbers: dict[int, str] = field(default_factory=dict)
    r"""example index -> its number as printed, without brackets: "3", or
    "2.1" under \counterwithin{ExNo}{chapter}.  A custom label has none."""
    within: int | None = None
    r"""The heading level \counterwithin{ExNo}{...} numbers examples within."""
    macros: dict[str, Macro] = field(default_factory=dict)
    """The document's own macros, for the renderer to expand in examples."""
    brackets: Brackets = field(default_factory=Brackets)
    """What the preamble asked an example number to be wrapped in."""
    custom_labels: dict[str, tuple[str, str]] = field(default_factory=dict)
    r"""label -> (custom label, sub-example letter or '') for the labels of
    examples written \ex.[(7)]: a reference to one prints the label, not a
    number (linguexx 1.4), and is text, since nothing renumbers it."""


def _ordinal_text(level: int, ordinal: int, brackets: Brackets | None = None) -> str:
    """``a`` / ``i`` -- the letter itself, with nothing around it, counted as
    the document's \\Exalph and \\Exroman count."""
    return (brackets or Brackets()).ordinal(level, ordinal)


def _marker(level: int, ordinal: int, brackets: Brackets | None = None) -> str:
    br = brackets or Brackets()
    return br.wrap_sub(level, _ordinal_text(level, ordinal, br))


# --------------------------------------------------------------------------
# locating an example's extent
# --------------------------------------------------------------------------

def _find_end(src: str, live: list[bool], i: int,
              until_a: bool = False) -> tuple[int, str, int]:
    """Walk forward from *i* to the end of an example body.

    Mirrors linguexx.sty: collection stops, at brace depth 0, at the first
    of a blank line, a level-exhausting ``\\z.``, an unmatched ``\\end{…}``
    or ``}``, or the next ``\\ex.``.  ``\\a.`` deepens and ``\\z.`` pops the
    sub-example level, so ``\\z.`` only ends the example from the letter
    level or from no level at all.

    With *until_a*, an ``\\a.`` or ``\\ag.`` met on the way stops it too, as
    kind "a" (_reopens).

    Returns (end of body, terminator kind, index to resume scanning at).
    """
    depth = env = subdepth = 0
    n = len(src)
    while i < n:
        if not live[i]:
            i += 1
            continue
        c = src[i]
        if c == "\\":
            hit = cmd_at(src, i)
            if hit is None:
                i += 1
                continue
            name, end = hit
            dotted = src[end : end + 1] == "."
            if until_a and dotted and name in ("a", "ag"):
                return i, "a", i
            if name == "begin":
                env += 1
            elif name == "end":
                if depth == 0 and env == 0:
                    return i, "end", i
                env -= 1
            elif name == "endgroup" and depth == 0:
                return i, "endgroup", i
            elif depth == 0 and env == 0:
                if name == "z" and dotted:
                    if subdepth >= 2:
                        subdepth -= 1
                    elif subdepth == 1 and _reopens(src, live, end + 1):
                        subdepth = 0
                    else:
                        j = end + 1
                        while True:  # swallow a run of \z. we are ending on
                            m = re.match(r"\s*\\z\.", src[j:])
                            if not m:
                                break
                            j += m.end()
                        return i, "z", j
                if name == "a" and dotted:
                    subdepth = min(2, subdepth + 1)
                elif name in EX_CMDS and dotted:
                    return i, "ex", i
            i = end
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            if depth == 0:
                return i, "brace", i
            depth -= 1
        elif c == "\n" and depth == 0:
            m = re.match(r"\n[ \t]*\r?\n", src[i:])
            if m:
                return i, "par", i
        i += 1
    return n, "eof", n


def _reopens(src: str, live: list[bool], i: int) -> bool:
    r"""linguexx 1.5.1: a ``\z.`` closing the letters closes only them when
    the rest of the example holds an ``\a.`` or ``\ag.`` -- a dialogue,
    question and answers lettered from a in one example.

    The scan stops at the first of either, so it never gets to a ``\z.``
    that would ask again: reading on to the end took twice as long for each
    turn of the dialogue."""
    return _find_end(src, live, i, until_a=True)[1] == "a"


# --------------------------------------------------------------------------
# body parsing
# --------------------------------------------------------------------------

def _footnote_spans(chunk: str) -> list[tuple[int, int]]:
    """Where the arguments of the ``\\footnote`` commands in *chunk* are."""
    spans = []
    for m in re.finditer(r"\\footnote(?![a-zA-Z])\s*(?:\[[^\]]*\])?", chunk):
        grp = find_group(chunk, m.end())
        if grp is not None:
            spans.append((m.end(), grp[1]))
    return spans


def _pull_command(chunk: str, name: str) -> tuple[str, str]:
    """Remove the first ``\\name{…}`` from *chunk*; return (arg, rest).

    Not one inside a footnote: a ``\\label`` there is the note's, as in
    LaTeX, and taking it for the example's made ``\\ref`` to the note
    print the example's number."""
    pat = re.compile(r"\\" + name + r"(?![a-zA-Z])")
    notes = _footnote_spans(chunk)
    m = next((m for m in pat.finditer(chunk)
              if not any(a <= m.start() < b for a, b in notes)), None)
    if not m:
        return "", chunk
    grp = find_group(chunk, m.end())
    if grp is None:
        return "", chunk[: m.start()] + chunk[m.end() :]
    arg, end = grp
    return arg, chunk[: m.start()] + chunk[end:]


def _pull_annot(chunk: str) -> tuple[str, str]:
    r"""Remove ``\exannot[⟨spoken⟩]{⟨text⟩}``; return (text, rest).

    Unlike _pull_command this has to step over an optional argument.  The
    spoken form is dropped: it is what a PDF screen reader says, and an ODT
    has nowhere to put it.

    Taken from the body as a whole rather than from the object tier
    specifically.  linguexx allows it in exactly two places -- the end of an
    unglossed example, and the end of a gloss's OBJECT line -- and makes any
    other position an error, so a document that compiled has it in one of
    them and there is nothing here to disambiguate.
    """
    m = re.compile(r"\\exannot(?![a-zA-Z])").search(chunk)
    if not m:
        return "", chunk
    i = m.end()
    opt = find_optional(chunk, i)
    if opt is not None:
        i = opt[1]
    grp = find_group(chunk, i)
    if grp is None:
        return "", chunk[: m.start()] + chunk[m.end():]
    arg, end = grp
    return arg, chunk[: m.start()] + chunk[end:]


def _pull_judgment(text: str, warn) -> tuple[str, str]:
    m = JUDG_RUN.match(text)
    if m:
        return m.group(1), text[m.end() :]
    m = re.match(r"\A\s*\\jdg(?![a-zA-Z])", text)
    if m:
        grp = find_group(text, m.end())
        if grp is not None:
            arg, end = grp
            return "\\jdg{" + arg + "}", text[end:]
    return "", text


def _parse_gloss(head: str, shorthand: bool, warn, settings: Settings
                 ) -> tuple[tuple[Tier, ...], str, str]:
    """Split the pre-``\\glt`` part into tiers.

    Returns ``(tiers, before, trailing)``.  ``before`` is what stood in
    front of the ``\\gll``; ``trailing`` is the ``\\\\``-separated lines
    beyond the tier count, which are a different thing in a different place
    and used to be concatenated onto ``before`` as though they were not.
    """
    m = re.search(r"\\(glll|gll|gl)(?![a-zA-Z])", head)
    if m:
        kind = m.group(1)
        before = head[: m.start()]
        rest = head[m.end() :]
        limit = {"gll": 2, "glll": 3}.get(kind)
        if kind == "gl":
            stop = re.search(r"\\endgl(?![a-zA-Z])", rest)
            if stop:
                rest = rest[: stop.start()]
            else:
                warn("\\gl without \\endgl; taking every \\\\-separated tier")
    elif shorthand:
        kind, before, rest, limit = "gll", "", head, 2
    else:
        return (), head, ""

    trailing = ""
    pieces = [c for _, c in split_top(rest, DBLBACK)]
    while pieces and not pieces[-1].strip():
        pieces.pop()
    if limit is not None and len(pieces) > limit:
        extra = pieces[limit:]
        pieces = pieces[:limit]
        if any(p.strip() for p in extra):
            trailing = " ".join(" ".join(p.split()) for p in extra).strip()
    tiers = tuple(Tier(cells=split_cells(p), language=settings.languages.get(k + 1, ""),
                       segments=tuple(morphemes(c) for c in split_cells(p, keep_braces=True))
                       if settings.morph else ()) for k, p in enumerate(pieces))
    return tiers, before, trailing


def _parse_body(chunk: str, shorthand: bool, warn, settings: Settings | None = None) -> Body:
    chunk, settings = (settings or Settings()).strip(chunk)
    # Both may be there, one name each.  Only the first was pulled, and
    # the \label stayed in the text: the .docx printed "\label{cv:a}" in
    # front of the sub-example (linguexx's cleveref.tex).
    sub, chunk = _pull_command(chunk, "sublabel")
    plain, chunk = _pull_command(chunk, "label")
    names = [n for n in (sub, plain) if n]
    label = names[0] if names else ""
    more_labels = tuple(names[1:])
    source, chunk = _pull_command(chunk, "exsource")
    if source:
        warn("\\exsource rendered inline at the end of the example, not flush right")
    annot, chunk = _pull_annot(chunk)

    parts = split_top(chunk, GLT)
    head = parts[0][1]
    translation = " ".join(c for sep, c in parts[1:]).strip() if len(parts) > 1 else ""

    tiers, leftover, trailing = _parse_gloss(head, shorthand, warn, settings)

    if trailing:
        # A line past the last tier IS the free translation.  linguexx
        # typesets it at the gloss indent on its own baseline, which is
        # pixel-for-pixel where \glt puts one -- measured both ways, same x
        # (88.6pt) and same y.  So this is not a degradation to warn about,
        # it is the other spelling of \glt, and the papers that use it write
        # every example that way.
        #
        # When there is a \glt as well, linguexx prints the trailing text
        # first and the \glt line after it.  The IR has one slot, so they
        # join in that order and the line break is lost -- the one case here
        # that really is a degradation.
        if translation:
            warn(
                "trailing line after the gloss and \\glt both present; "
                "joined into one translation line"
            )
            translation = trailing + " " + translation
        else:
            translation = trailing

    if tiers:
        # The mark is looked for in what precedes the first word and in the
        # first word, and nowhere else.  Rejoining the whole object line to
        # look for it and splitting it again undid its braces: "{ccc ddd}"
        # came back as two words in every judged gloss, where linguexx sets
        # one (measured).
        cells = tiers[0].cells
        segments = tiers[0].segments
        leftover = leftover.strip()
        judgment = ""
        if leftover:
            judgment, leftover = _pull_judgment(leftover, warn)
            leftover = leftover.strip()
        elif cells:
            judgment, first = _pull_judgment(cells[0], warn)
            if judgment:
                if segments:
                    raw = "".join(segments[0])
                    _, raw = _pull_judgment(raw, warn)
                    segments = ((morphemes(raw.strip()),) if raw.strip() else ()) + segments[1:]
                cells = ((first.strip(),) if first.strip() else ()) + cells[1:]
        rest = tiers[1:]
        if leftover:
            # Text before the \gll.  linguexx sets it on the object line and
            # starts the gloss after it, so it is a first column with nothing
            # beneath it -- 1.65pt nearer the first gloss word than a braced
            # first word would be (measured), within what the estimated
            # columns differ by anyway.  It used to be kept as Body.text,
            # which neither emitter writes when there are tiers: the run
            # said "kept" and the text was gone.
            cells = (" ".join(leftover.split()),) + cells
            if segments:
                segments = ((leftover,),) + segments
            rest = tuple(replace(t, cells=("",) + t.cells,
                                 segments=(("",),) + t.segments if t.segments else ())
                         for t in rest)
        return Body(
            judgment=judgment,
            tiers=(replace(tiers[0], cells=cells,
                           segments=segments),) + rest,
            morph_align=settings.morph,
            translation_language=settings.translation or
                (rest[-1].language if rest else ""),
            translation=translation,
            source=source,
            annot=annot,
            label=label,
            more_labels=more_labels,
        )

    judgment, text = _pull_judgment(head, warn)
    return Body(
        judgment=judgment,
        text=" ".join(text.split()),
        translation_language=settings.translation,
        translation=translation,
        source=source,
        annot=annot,
        label=label,
        more_labels=more_labels,
    )


def _parse_items(body_src: str, shorthand: bool, warn, settings: Settings | None = None
                 ) -> tuple[str, tuple[Item, ...]]:
    """Split an example body into sub-examples, honouring linguexx's
    counter semantics: ``\\a.`` opens a deeper level, any other letter is
    'next item here', ``\\z.`` pops one level.

    Returns the text before the first sub-example as well.  It was dropped
    here, with no warning: linguexx prints it on the number's line, and the
    .odt and the .docx did not print it at all."""
    settings = settings or Settings()
    pieces = split_top(body_src, SUB_RE)
    items: list[Item] = []
    head = ""
    level = 0
    counters = {1: 0, 2: 0}
    for sep, chunk in pieces:
        if not sep:
            if not items:
                chunk, settings = settings.strip(chunk)
                head = " ".join(chunk.split())
            continue
        m = SUB_RE.fullmatch(sep)
        letter, g = m.group(1), bool(m.group(2))
        # \a.[A:] (linguexx 1.5.1): printed for the letter, which it does
        # not step.  Glued only: "\a. [DP" is text, and \ag. takes none.
        opt = None if g or letter > "f" else find_optional(chunk, 0)
        custom = ""
        if opt is not None:
            custom, chunk = opt[0], chunk[opt[1]:]
        if letter == "a":
            level = min(2, level + 1)
            counters[level] = 0
            if level == 2:
                warn("second sub-example level rendered as roman numerals, indented")
        else:
            level = max(1, level)
        if not custom:
            counters[level] += 1
        # a \z. inside this chunk pops a level for whatever follows; at the
        # letters, only before a new \a. (_find_end), which reopens them
        chunk_body, pops = _strip_pops(chunk)
        items.append(
            Item(
                level=level,
                ordinal=counters[level],
                marker=custom or _marker(level, counters[level]),
                body=_parse_body(chunk_body, shorthand or g, warn, settings),
                custom=bool(custom),
            )
        )
        for _ in range(pops):
            level = max(0, level - 1)
    return head, tuple(items)


def _strip_pops(chunk: str) -> tuple[str, int]:
    pops = 0
    out = chunk
    while True:
        m = re.search(r"\\z\.\s*\Z", out)
        if not m:
            break
        out = out[: m.start()]
        pops += 1
    return out, pops


# --------------------------------------------------------------------------
# document scan
# --------------------------------------------------------------------------

def parse(src: str) -> ParseResult:
    live = live_mask(src)
    n = len(src)
    warnings: list[str] = []
    examples: list[Example] = []
    spans: list[tuple[int, int, str]] = []
    relatives: list[tuple[int, int, str]] = []   # (start, stop, command name)
    ranges: list[tuple[int, int, str, str, str]] = []   # ... first, second label

    env_stack: list[str] = []
    group_stack: list[str] = []
    pending_footnote = False
    settings = Settings()
    setting_stack = []
    declarations = []

    i = 0
    while i < n:
        if not live[i]:
            i += 1
            continue
        c = src[i]
        if c == "{":
            setting_stack.append(settings.copy())
            group_stack.append("footnote" if pending_footnote else "plain")
            pending_footnote = False
            i += 1
            continue
        if c == "}":
            if setting_stack:
                settings = setting_stack.pop()
            if group_stack:
                group_stack.pop()
            i += 1
            continue
        if c != "\\":
            i += 1
            continue

        hit = cmd_at(src, i)
        if hit is None:
            i += 1
            continue
        name, end = hit

        if name in GLOSS_COMMANDS:
            stop = settings.command(src, name, end)
            declarations.append((i, stop, ""))
            i = stop
            continue
        if name in {"begingroup", "begin"}:
            setting_stack.append(settings.copy())
        elif name in {"endgroup", "end"} and setting_stack:
            settings = setting_stack.pop()
        if name == "begin":
            grp = find_group(src, end)
            if grp:
                env_stack.append(grp[0])
                end = grp[1]
        elif name == "end":
            grp = find_group(src, end)
            if grp:
                if env_stack:
                    env_stack.pop()
                end = grp[1]
        elif name in ("footnote", "footnotetext", "thanks"):
            pending_footnote = True
        elif name in EX_CMDS and src[end : end + 1] == ".":
            i = _handle_example(
                src, live, i, name, end, env_stack, group_stack,
                examples, spans, warnings, settings,
            )
            continue
        elif name == "ex":
            warnings.append(
                "gb4e \\ex item form found (out of scope v1): \\ex is deleted "
                "and its text kept, and inside exe or xlist the whole "
                "environment is deleted with it")
        elif name in ("a", "b", "c", "z") and src[end : end + 1] == ".":
            line = src.count("\n", 0, i) + 1
            warnings.append(
                f"line {line}: stray \\{name}. outside any example (linguexx "
                f"itself raises a package error here): \\{name} is deleted, "
                f"its text kept"
            )
        elif name in RELATIVE:
            relatives.append((i, end, name))
        elif name in RANGES:
            first = find_group(src, end)
            second = find_group(src, first[1]) if first else None
            if second:
                ranges.append((i, second[1], name, first[0].strip(),
                               second[0].strip()))
                end = second[1]
        elif name in DEGRADE and name != "exsource":
            line = src.count("\n", 0, i) + 1
            warnings.append(
                f"line {line}: {DEGRADE[name]} deleted from the output with "
                f"its arguments; "
                + (AVOID if name in UNREPRESENTABLE
                   else "pandoc does not convert it"))
        i = end

    _scan_unsupported(src, warnings.append)
    brackets = scan_brackets(src, warnings.append)
    if brackets != Brackets():
        examples = [_redecorate(ex, brackets) for ex in examples]

    within = _numbered_within(strip_comments(src), warnings.append)
    numbers = _numbers(src, live, examples, [sp[0] for sp in spans], within,
                       warnings.append)
    labels = _collect_labels(examples, brackets)
    custom_labels = _collect_custom_labels(examples, brackets)
    sublabels = _sublabels(src, live)
    macros = collect_macros(src, live, KNOWN_COMMANDS | LINGUEXX_COMMANDS,
                            warnings.append)
    _warn_sub_sub_references(src, live, examples, warnings)
    rel_spans = _resolve_relatives(src, relatives, spans, labels, warnings)
    for start, stop, name, first, second in ranges:
        line = src.count("\n", 0, start) + 1
        rel_spans.append((start, stop, _range(
            name, first, second, labels, sublabels,
            lambda msg, line=line: warnings.append(f"line {line}: {msg}"), brackets)))
    examples = _references_in_examples(
        examples, _located(spans), labels, sublabels, warnings, brackets)

    marks = [(m.start(), m.end(), APPENDIX_MARK)
             for m in re.finditer(r"\\appendix(?![a-zA-Z@])", src) if live[m.start()]]
    return ParseResult(
        custom_labels=custom_labels,
        reference_report=_reference_report(src, live, examples, spans, labels),
        residue=_build_residue(src, sorted(spans + marks[:1] + declarations), rel_spans),
        examples=examples,
        warnings=warnings,
        labels=labels,
        sublabels=sublabels,
        macros=macros,
        brackets=brackets,
        numbers=numbers,
        within=within,
    )


_SECNUMDEPTH = re.compile(r"\\setcounter\s*\{secnumdepth\}\s*\{\s*(-?\d+)?[^}]*\}")


def _numbered_within(src: str, warn) -> int | None:
    r"""The heading level \counterwithin{ExNo}{...} names -- unless
    secnumdepth leaves that heading unnumbered, where LaTeX never steps its
    counter and prints "(0.1)", "(0.2)", ... throughout.  The headings are
    numbered here regardless, so the examples are numbered through instead,
    and the run says so.  (*src* without its comments.)"""
    within = counter_within(src, "ExNo")
    if within is None:
        return None
    name = heading_levels(src)[within - 1]
    depth = {"chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3}[name]
    # a value that is no number (-\maxdimen, as pandoc writes) turns all off
    set_to = [int(m.group(1)) if m.group(1) else -99 for m in _SECNUMDEPTH.finditer(src)]
    if any(d < depth for d in set_to):
        warn(f"\\counterwithin{{ExNo}}{{{name}}} with secnumdepth leaving \\{name} "
             f"unnumbered: LaTeX prints (0.1), (0.2), ... throughout; the examples "
             f"are numbered through the document instead")
        return None
    return within


_APPENDIX = re.compile(r"\\appendix(?![a-zA-Z@])")
_HEADING = re.compile(r"\\(chapter|section|subsection|subsubsection)(?![a-zA-Z])(\*?)")


def _numbers(src: str, live: list[bool], examples: list[Example], starts: list[int],
             within: int | None, warn) -> dict[int, str]:
    r"""What each example's number field shows, for its cached value: the
    count of numbered examples, prefixed under \counterwithin{ExNo}{chapter}
    with the heading's number, "2.1" (linguexx 1.5.1 brackets it, "(2.1)").

    Writer numbers such a field from the heading before it, as LaTeX does --
    except before the first numbered heading of that level, or after an
    unnumbered one (\chapter*) or a higher one alone: LaTeX goes on with
    the last number, "(0.1)" or "(1.3)", and Writer restarts.  Those warn.
    """
    star = re.search(r"\\counterwithin\*\s*\{ExNo\}", src)
    if star and live[star.start()]:
        warn(r"\counterwithin*{ExNo}{...} restarts the examples without a "
             "prefix, which a Writer or Word number field cannot do; they are "
             "numbered through the document")
    levels = heading_levels(src)
    begin = max(src.find(r"\begin{document}"), 0)
    marks = sorted(
        [(h.start(), levels.index(h.group(1)) + 1, bool(h.group(2)))
         for h in _HEADING.finditer(src, begin)
         if live[h.start()] and h.group(1) in levels]
        + [(a.start(), 0, False)
           for a in _APPENDIX.finditer(src, begin) if live[a.start()]])
    counts = [0] * (len(levels) + 1)
    appendix, settled, n, k = False, False, 0, 0
    out: dict[int, str] = {}
    for ex, start in zip(examples, starts):
        while k < len(marks) and marks[k][0] < start:
            _pos, level, starred = marks[k]
            k += 1
            if within is None or level > within:
                continue
            if level == 0:          # \appendix: chapters (or sections) lettered anew
                appendix, counts = True, [0] * len(counts)
            elif starred:
                settled = False
            else:
                counts[level] += 1
                counts[level + 1:] = [0] * (len(counts) - level - 1)
                settled = level == within
                if settled:
                    n = 0
        if ex.custom_label:
            continue
        n += 1
        if within is None:
            out[ex.index] = str(n)
            continue
        top = chr(ord("A") - 1 + counts[1]) if appendix and counts[1] else str(counts[1])
        out[ex.index] = ".".join([top] + [str(c) for c in counts[2:within + 1]] + [str(n)])
        if not settled:
            warn(f"line {ex.line}: example {out[ex.index]} under \\counterwithin is not "
                 f"after a numbered \\{levels[within - 1]}, so Writer and Word number it "
                 f"from the heading before it, not as LaTeX does; move it after one")
    return out


def _redecorate(ex: Example, brackets: Brackets) -> Example:
    """The same example with its sub-example markers rebuilt."""
    if not ex.items:
        return ex
    return replace(ex, items=tuple(
        it if it.custom else replace(it, marker=_marker(it.level, it.ordinal, brackets))
        for it in ex.items
    ))


def _handle_example(src, live, start, name, end, env_stack, group_stack,
                    examples, spans, warnings, settings) -> int:
    custom = ""
    after = end + 1  # past the '.'
    opt = find_optional(src, after)
    if opt is not None:
        custom, after = opt

    body_end, kind, resume = _find_end(src, live, after)
    body_src = src[after:body_end]

    bad_env = next((e for e in env_stack if e in SKIP_ENVS), None)
    in_footnote = "footnote" in group_stack
    line = src.count("\n", 0, start) + 1

    if bad_env or in_footnote:
        where = f"inside {bad_env}" if bad_env else "inside a footnote"
        warnings.append(
            f"line {line}: example {where} not converted (nested examples "
            f"are out of scope v1): \\ex is deleted, its text kept unnumbered"
        )
        return resume if resume > start else body_end

    index = len(examples)
    local: list[str] = []

    def warn(msg: str) -> None:
        local.append(f"line {line}: {msg}")

    if custom:
        warn(f"custom label {custom!r} printed literally; the NumEx counter is not stepped")

    shorthand = name == "exg"
    # The example's own \label is one written before its first sub-example.
    # Searched for anywhere, it took the first sub-example's: "\a. \label{s}"
    # made s name the whole example, and \ref{s} printed (3) for (3a).
    stripped = strip_comments(body_src)
    first_sub = SUB_RE.search(stripped)
    head_end = first_sub.start() if first_sub else len(stripped)
    label, head = _pull_command(stripped[:head_end], "label")
    rest = head + stripped[head_end:]
    shared = None
    common = split_top(rest, re.compile(r"\\CommonGloss(?![a-zA-Z])"))
    if len(common) > 1:
        if not SUB_RE.search(common[0][1]) or any(SUB_RE.search(c) for _, c in common[1:]):
            warn("invalid \\CommonGloss: variant rows must precede shared lines; "
                 "rendered as plain text")
            rest = SUB_RE.sub("", rest)
            rest = re.sub(r"\\CommonGloss(?![a-zA-Z])", "", rest).replace(r"\\", " ")
            common = [("", rest)]
        else:
            # A document has no overlay sequence: keep the final slide's rows.
            rest = "".join(c for _, c in split_top(
                rest, re.compile(r"\\pause(?![a-zA-Z])(?:\[[^]]*\])?")))
            common = split_top(rest, re.compile(r"\\CommonGloss(?![a-zA-Z])"))
    if len(common) > 1:
        rest = common[0][1]
        shared_src = r"\gl " + " ".join(c for _, c in common[1:])
        if r"\glt" in shared_src:
            shared_src = shared_src.replace(r"\glt", r"\endgl \glt", 1)
        else:
            shared_src += r"\endgl"
        local_settings = settings.strip(split_top(rest, SUB_RE)[0][1])[1]
        shared = _parse_body(shared_src, False, warn, local_settings)
    head_text, items = (_parse_items(rest, shorthand, warn, settings)
                        if SUB_RE.search(rest) else ("", ()))
    body = None if items else _parse_body(rest, shorthand, warn, settings)
    if shared:
        # CommonGloss makes each variant a single tier, not a two-tier gloss.
        if not items:
            warn("\\CommonGloss has no variant rows")
        shared = replace(shared, morph_align=local_settings.morph,
                         tiers=tuple(replace(t, language=local_settings.languages.get(k + 2, ""))
                                     for k, t in enumerate(shared.tiers)),
                         translation_language=local_settings.translation or
                             local_settings.languages.get(len(shared.tiers) + 1, ""))

    for cmd, desc in DEGRADE.items():
        if cmd != "exsource" and re.search(r"\\" + cmd + r"(?![a-zA-Z])", body_src):
            warn(f"{desc} inside an example is not converted: deleted in "
                 f"the .odt, printed as its LaTeX source in the .docx"
                 + (f"; {AVOID}" if cmd in UNREPRESENTABLE else ""))

    for nested in set(re.findall(r"\\begin\s*\{([^}]*)\}", body_src)) & SKIP_ENVS:
        warn(f"nested {nested} inside the example is not aligned: the .odt "
             f"sets its items or cells one to a line, the .docx prints its "
             f"LaTeX source; {AVOID}")

    examples.append(
        Example(
            index=index,
            placeholder=PLACEHOLDER.format(n=index),
            label=label,
            custom_label=custom,
            body=body,
            items=items,
            head=head_text if items else "",
            shared=shared,
            warnings=tuple(local),
            src=src[start:body_end],
            line=line,
        )
    )
    warnings.extend(local)
    spans.append((start, resume, PLACEHOLDER.format(n=index)))
    return resume


_EMPTY_GROUP = re.compile(r"[ \t]*\{\}")


def _located(spans: list[tuple[int, int, str]]) -> list[tuple[int, int]]:
    """(source position, example index) of every example, in source order.
    The index is read back off the placeholder rather than taken to be the
    position in the list: they agree today, and a positional assumption is
    the kind that stops being true quietly."""
    located = []
    for start, _stop, ph in spans:
        m = PLACEHOLDER_RE.fullmatch(ph)
        if m:
            located.append((start, int(m.group(1))))
    return sorted(located)


def _relative_target(nxt: int, offset: int) -> int:
    """Position of the example a relative reference names, given how many
    examples begin before it.  That count is also the position of the NEXT
    one, so \\Next is `nxt` and \\Last is nxt - 1 -- which, inside an
    example, is that example itself, as linguexx prints it."""
    return nxt + offset - 1 if offset > 0 else nxt + offset


_SUBLABEL = re.compile(r"\\sublabel\s*\{([^}]*)\}")


_ANY_REF = re.compile(
    r"\\(p?ref|p?refrange)\s*\{([^}]*)\}(?:\s*\{([^}]*)\})?")


def _warn_sub_sub_references(src, live, examples, warnings) -> None:
    r"""Name each reference to a sub-sub-example: not supported.

    linguexx prints one as "(1b-i)"; this converter's reference carries the
    example's number and the item's own numeral, "(1i)", without the letter
    above it.  Decided 2026-09-27 not to implement (plan.md) -- which is a
    reason to say so where it happens, not to print a wrong number quietly.
    """
    deep = {name for ex in examples for it in ex.items if it.level >= 2
            for name in (it.body.label, *it.body.more_labels) if name}
    if not deep:
        return
    for m in _ANY_REF.finditer(src):
        if not live[m.start()]:
            continue
        names = [m.group(2).strip()]
        if m.group(1).endswith("range") and m.group(3) is not None:
            names.append(m.group(3).strip())
        for name in (n for n in names if n in deep):
            line = src.count("\n", 0, m.start()) + 1
            warnings.append(
                f"line {line}: \\{m.group(1)} names the sub-sub-example "
                f"{name!r}, and prints it without its sub-example's letter "
                f"-- (1i) where linguexx prints (1b-i); references to "
                f"sub-sub-examples are not supported")


def _sublabels(src: str, live: list[bool]) -> frozenset[str]:
    return frozenset(m.group(1).strip() for m in _SUBLABEL.finditer(src)
                     if live[m.start()])


def _range(name: str, first: str, second: str,
           labels: dict[str, tuple[int, str]], sublabels: frozenset[str],
           warn, brackets: Brackets | None = None) -> str:
    """``\\refrange{a}{b}`` as LaTeX the reference path already handles:
    two ``\\pref``, or one and b's bare sub-label (see RANGES)."""
    for label in (first, second):
        if label not in labels:
            warn(f"\\{name}{{{first}}}{{{second}}}: no example is "
                 f"labelled {label!r}")
    if name == "Refrange":
        br = brackets or Brackets()
        return (f"{br.ex_l}\\pref{{{first}}}{br.ex_r}{RANGE_DASH}"
                f"{br.ex_l}\\pref{{{second}}}{br.ex_r}")
    letter = labels.get(second, (0, ""))[1]
    end = letter if second in sublabels and letter else f"\\pref{{{second}}}"
    inner = f"\\pref{{{first}}}{RANGE_DASH}{end}"
    return inner if RANGES[name] else f"({inner})"


_REL_IN_TEXT = re.compile(
    r"\\(" + "|".join(sorted(RELATIVE, key=len, reverse=True)) + r")"
    r"(?![a-zA-Z])(?:[ \t]*\{\})?")
_RANGE_IN_TEXT = re.compile(
    r"\\(p?refrange|Refrange)\s*\{([^}]*)\}\s*\{([^}]*)\}")


def _references_in_examples(examples, located, labels, sublabels, warnings, brackets):
    r"""Relative references and ranges inside an example's own text.

    The prose gets these through the residue; an example's text never goes
    there, so \Next in an example was left for the renderer, which knew no
    such command.  Every one in example p is resolved as from a point inside
    p -- p + 1 examples begin before it -- and rewritten to the \ref and
    \pref the renderer turns into fields.
    """
    position = {index: p for p, (_start, index) in enumerate(located)}
    out = []
    for ex in examples:
        nxt = position.get(ex.index, ex.index) + 1
        count = 0

        def warn(msg: str, ex=ex) -> None:
            warnings.append(f"line {ex.line}: {msg}")

        def relative(m: re.Match, ex=ex, nxt=nxt) -> str:
            nonlocal count
            name = m.group(1)
            offset, bare = RELATIVE[name]
            at = _relative_target(nxt, offset)
            if not 0 <= at < len(located):
                warn(f"\\{name} points past the document's {len(located)} "
                     f"examples; printed as ??, as LaTeX prints a reference "
                     f"it cannot resolve")
                return "??" if bare else "(??)"
            label = f"{REL_LABEL}e{ex.index}-{count}"
            count += 1
            labels[label] = (located[at][1], "")
            return f"\\{'pref' if bare else 'ref'}{{{label}}}"

        def rng(m: re.Match) -> str:
            return _range(m.group(1), m.group(2).strip(), m.group(3).strip(),
                          labels, sublabels, warn, brackets)

        def fix(latex: str) -> str:
            if "\\" not in latex:
                return latex
            return _RANGE_IN_TEXT.sub(rng, _REL_IN_TEXT.sub(relative, latex))

        out.append(_map_text(ex, fix))
    return out


def _reference_report(src, live, examples, spans, labels) -> list[str]:
    r"""The converter's exrefcheck: source locations in place of PDF pages.

    Reports the source's references (including those inside examples), not
    generated ref labels, and prints nothing into the document.
    """
    requests = [m for m in re.finditer(r"\\exrefcheck(?![a-zA-Z])", src)
                if live[m.start()]]
    if not requests:
        return []
    count = 6
    opt = find_optional(src, requests[-1].end())
    if opt:
        m = re.search(r"words\s*=\s*(\d+)", opt[0])
        if m:
            count = max(1, int(m.group(1)))
    located = _located(spans)
    from .inline import InlineRenderer
    renderer = InlineRenderer()
    report = []

    def record(pos, command, target):
        line = src.count("\n", 0, pos) + 1
        if target is None or not 0 <= target[0] < len(examples):
            report.append(f"line {line}: {command} -> unresolved")
            return
        index, letter = target
        ex = examples[index]
        bodies = [it.body for it in ex.items if it.marker.rstrip(".") == letter]
        body = bodies[0] if bodies else ex.bodies[0] if ex.bodies else Body()
        text = " ".join(body.tiers[0].cells) if body.tiers else body.text
        opening = " ".join(renderer.plain(text).split()[:count])
        number = ex.custom_label or str(1 + sum(not e.custom_label for e in examples[:index]))
        report.append(f"line {line}: {command} -> {number}{letter}; "
                      f"example source line {ex.line}: {opening}")

    refs = sorted([(m.start(), m, False) for m in _REL_IN_TEXT.finditer(src)] +
                  [(m.start(), m, True) for m in _RANGE_IN_TEXT.finditer(src)])
    for pos, match, ranged in refs:
        if not live[pos]:
            continue
        if ranged:
            for label in match.group(2, 3):
                record(pos, "\\" + match.group(1) + "{" + label + "}",
                       labels.get(label.strip()))
        else:
            nxt = sum(start < pos for start, _ in located)
            index = _relative_target(nxt, RELATIVE[match.group(1)][0])
            record(pos, "\\" + match.group(1), (index, ""))
    return report or ["no relative references or ranges to report"]


def _map_text(ex: Example, fix) -> Example:
    """The example with *fix* applied to every field that is set as text."""
    def body(b: Body) -> Body:
        return replace(
            b, text=fix(b.text), translation=fix(b.translation),
            source=fix(b.source), annot=fix(b.annot),
            tiers=tuple(replace(t, cells=tuple(fix(c) for c in t.cells),
                                segments=tuple(tuple(fix(c) for c in seg)
                                               for seg in t.segments))
                        for t in b.tiers))
    return replace(
        ex,
        body=body(ex.body) if ex.body is not None else None,
        shared=body(ex.shared) if ex.shared is not None else None,
        items=tuple(replace(it, body=body(it.body)) for it in ex.items))


def _resolve_relatives(
    src: str,
    relatives: list[tuple[int, int, str]],
    spans: list[tuple[int, int, str]],
    labels: dict[str, tuple[int, str]],
    warnings: list[str],
) -> list[tuple[int, int, str]]:
    r"""``\Next`` & co. -> a ``\ref`` to the example they point at.

    These used to be left alone with a warning saying pandoc would render
    them literally.  It does not: ``+raw_tex`` keeps ``\Next`` as a
    ``RawInline "latex"`` and both writers drop one, so a sentence reading
    "structures like \Next, involving..." came out as "structures like ,
    involving..." -- a hole in the prose with a comma dangling in it, 26
    times in the paper this was found in.  A warning the output contradicts
    is worse than no warning.

    Resolved by position: the examples are already parsed and their source
    spans known, so "the next example" is the first one that starts after
    this point.  Rewriting to ``\ref`` rather than to a number keeps it a
    live cross-reference in the output, and reuses the path an author's own
    ``\ref`` takes -- so ODT and docx both get it without either emitter
    learning anything new.
    """
    # (source position, example index), in source order.  The index is read
    # back off the placeholder rather than taken to be the position in the
    # list: they agree today, and a positional assumption is the kind that
    # stops being true quietly.
    located = _located(spans)

    out: list[tuple[int, int, str]] = []
    for n, (start, stop, name) in enumerate(relatives):
        offset, bare = RELATIVE[name]
        # How many examples begin before this point; that count is also the
        # position of the NEXT one, so \Next is `nxt` and \Last is nxt - 1.
        nxt = sum(1 for s, _ in located if s < start)
        at = _relative_target(nxt, offset)
        line = src.count("\n", 0, start) + 1
        if not 0 <= at < len(located):
            warnings.append(
                f"line {line}: \\{name} points past the document's "
                f"{len(located)} examples; deleted from the output"
            )
            continue
        label = f"{REL_LABEL}{n}"
        labels[label] = (located[at][1], "")
        # \Next{} -- the empty group is there to keep the space after a
        # control word.  \ref{...} ends in a brace and keeps it anyway, and
        # left behind as \ref{...}{} it is raw LaTeX to pandoc, which the
        # writer deletes: "see  ok." for "see (2) ok.".
        empty = _EMPTY_GROUP.match(src, stop)
        if empty:
            stop = empty.end()
        out.append((start, stop, f"\\{'pref' if bare else 'ref'}{{{label}}}"))
    return out


def _build_residue(
    src: str,
    spans: list[tuple[int, int, str]],
    inline: list[tuple[int, int, str]] | None = None,
) -> str:
    """Replace each example span with its placeholder, always as a
    paragraph of its own — S4 showed that is the whole requirement for
    pandoc to hand it back as a standalone Para.

    `inline` replacements are substituted where they stand, with no blank
    lines: they sit inside a sentence, and a paragraph break there would
    split it in two.
    """
    marked = [(a, b, text, True) for a, b, text in spans]
    marked += [(a, b, text, False) for a, b, text in (inline or [])]
    marked.sort(key=lambda t: t[0])

    out: list[str] = []
    prev = 0
    for start, stop, text, block in marked:
        out.append(src[prev:start])
        out.append("\n\n" + text + "\n\n" if block else text)
        prev = stop
    out.append(src[prev:])
    return "".join(out)


def _collect_custom_labels(examples: list[Example],
                           brackets: Brackets | None = None) -> dict[str, tuple[str, str]]:
    r"""The labels of custom-labelled examples (\ex.[(7)]) and of their
    sub-examples, with the label and the letter a reference prints."""
    custom: dict[str, tuple[str, str]] = {}
    for ex in examples:
        if not ex.custom_label:
            continue
        names = [ex.label]
        if ex.body is not None:
            names += [ex.body.label, *ex.body.more_labels]
        for name in names:
            if name:
                custom[name] = (ex.custom_label, "")
        for it in ex.items:
            for name in (it.body.label, *it.body.more_labels):
                if name:
                    custom[name] = (ex.custom_label, _item_letter(it, brackets))
    return custom


def _collect_labels(examples: list[Example],
                    brackets: Brackets | None = None) -> dict[str, tuple[int, str]]:
    labels: dict[str, tuple[int, str]] = {}
    for ex in examples:
        if ex.label:
            labels[ex.label] = (ex.index, "")
        if ex.body is not None:
            for name in (ex.body.label, *ex.body.more_labels):
                if name:
                    labels[name] = (ex.index, "")
        for it in ex.items:
            for name in (it.body.label, *it.body.more_labels):
                if name:
                    labels[name] = (ex.index, _item_letter(it, brackets))
    return labels


def _item_letter(it: Item, brackets: Brackets | None) -> str:
    r"""What a \ref to a sub-example adds to the number: its letter, or
    nothing for \a.[A:], which refers as its example (linguexx 1.5.1)."""
    return "" if it.custom else _ordinal_text(it.level, it.ordinal, brackets)
