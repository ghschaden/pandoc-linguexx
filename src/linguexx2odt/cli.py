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

"""``linguexx2odt`` — LaTeX with linguexx examples -> LibreOffice Writer."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from . import headings, pages, postprocess, postprocess_docx, styles_docx
from .emit_base import emitter_for
from .extract import parse
from .includes import expand_includes, read_source
from .inject import inject, report_dropped_latex
from .latexutil import live_mask, scan_bibliography
from .equations import display_math
from .equations import within as equations_within
from .names import detect as detect_names
from .styles import Layout, named_styles
from .output import atomic_output, pass_on_warnings, same_file

MIN_PANDOC = (3, 6, 1)


def _pandoc(args: list[str], **kw) -> subprocess.CompletedProcess:
    """Run pandoc.  Callers pass absolute paths, so `cwd` is free to be the
    source document's directory — which is what makes a relative
    \\includegraphics resolve the way latex would.  Not \\input and
    \\include: under +raw_tex pandoc does not open them, and includes.py
    has spliced them in before pandoc runs."""
    try:
        return subprocess.run(["pandoc", *args], check=True, capture_output=True,
                              text=True, **kw)
    except FileNotFoundError:
        sys.exit("linguexx2odt: pandoc is not on PATH (see README for the minimum version)")
    except subprocess.CalledProcessError as exc:
        sys.exit(f"linguexx2odt: pandoc failed\n{exc.stderr.strip()}")


def _check_xml(document: Path) -> None:
    """Refuse a document no word processor would open."""
    with zipfile.ZipFile(document) as archive:
        if archive.testzip() is not None:
            raise ValueError("converted document has a corrupt archive member")
        for name in archive.namelist():
            if name.endswith((".xml", ".rels")):
                try:
                    ET.fromstring(archive.read(name))
                except ET.ParseError as exc:
                    raise ValueError(
                        f"converted document has malformed XML in {name}: {exc}") from exc


#: linguexx's \lpzg and \jdg outside the examples, which are not pandoc's to
#: read.  It does not know them and kept them raw, and both writers delete raw
#: LaTeX: "The marker \lpzg{acc} appears" became "The marker appears".
#: \jdg's option is what a screen reader says.
COMMANDS_FOR_PANDOC = (r"\newcommand{\lpzg}[1]{\textsc{#1}}"
                       r"\newcommand{\jdg}[2][]{#2}")


def _check_pandoc_version() -> str:
    line = _pandoc(["--version"]).stdout.splitlines()[0]
    try:
        version = tuple(int(p) for p in line.split()[1].split("."))
    except (IndexError, ValueError):
        return line
    if version < MIN_PANDOC:
        sys.exit(f"linguexx2odt: needs pandoc >= {'.'.join(map(str, MIN_PANDOC))}, found {line}")
    return line


def _bibliographies(args, source: str, workdir: Path, warn) -> list[Path]:
    r"""The .bib files to resolve citations against.

    ``--bibliography`` wins outright: a user naming one has answered the
    question.  Otherwise the document is asked, since it already says where
    its bibliography is, in ``\addbibresource`` or ``\bibliography``, and
    making them type a path they have already written is a worse default
    than reading it.

    A name that does not resolve is reported rather than passed on -- pandoc
    would stop with its own error, and "no such file" from a tool the user
    did not invoke is a poor way to learn about a typo in a .tex file.
    """
    if args.bibliography:
        named = [(p if p.is_absolute() else Path.cwd() / p) for p in args.bibliography]
    else:
        named = [workdir / name for name in scan_bibliography(source)]

    found = []
    for path in named:
        if path.is_file():
            found.append(path.resolve())
        else:
            warn(f"bibliography {path.name} not found next to the document; "
                 f"citations to it are rendered as their keys")
    return found


#: natbib forms pandoc's reader flattens, and what the flattening costs.
#: Everything not listed here -- \cite, \citet, \citep, and their optional
#: prefix and suffix -- comes through with the right mode and needs nothing.
_CITE_FLATTENED = {
    "citeauthor": "prints the year as well, which \\citeauthor suppresses",
    "Citeauthor": "prints the year as well, which \\Citeauthor suppresses",
    "citealt": "prints the year in parentheses, which \\citealt omits",
    "citealp": "prints the year in parentheses, which \\citealp omits",
    "citeyear": "prints the year in parentheses, which \\citeyear omits",
}


def _warn_citation_forms(source: str, warn) -> None:
    r"""Name the natbib forms that survive but do not read the same.

    Pandoc's reader has one author-in-text mode, so every natbib spelling
    that differs only in its punctuation arrives as the same node and comes
    out as ``Author (Year)``.  For \citet that is right; for \citeauthor it
    is a year the author asked not to print.  Small, but silent otherwise --
    and the run is supposed to say what it could not carry.
    """
    live = live_mask(source)
    for name, effect in _CITE_FLATTENED.items():
        n = sum(1 for m in re.finditer(rf"\\{name}(?![a-zA-Z])", source)
                if live[m.start()])
        if n:
            warn(f"{n} \\{name} citation(s): resolved, but the style {effect}")


def _degrade_citations(ast: dict, warn) -> int:
    r"""Make every unresolved citation print its keys, and say how many.

    A ``Cite`` carries the citation and a fallback rendering; pandoc's LaTeX
    reader fills the fallback with the ``RawInline "latex"`` it came from,
    and the ODT and docx writers both drop a raw LaTeX inline.  So an
    unresolved citation is not degraded, it is deleted, and a sentence
    closes over the gap: "According to authors like , the Latin
    construction..." -- 41 times in one paper, silently.

    Replacing the fallback with the keys keeps the citation visible and
    keeps it obviously unresolved, which is the honest state of it.
    """
    count = 0

    def walk(node):
        nonlocal count
        if isinstance(node, list):
            return [walk(x) for x in node]
        if not isinstance(node, dict):
            return node
        if node.get("t") == "Cite":
            citations, _fallback = node["c"]
            keys = ", ".join(c["citationId"] for c in citations)
            count += 1
            return {"t": "Cite", "c": [citations,
                                       [{"t": "Str", "c": f"[{keys}]"}]]}
        if node.get("c") is not None:
            node = dict(node)
            node["c"] = walk(node["c"])
        return node

    ast["blocks"] = walk(ast.get("blocks", []))
    if count:
        warn(f"{count} citation(s) not resolved; rendered as their keys. "
             f"Give a .bib with --bibliography, or name one in the document")
    return count


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="linguexx2odt",
        description="Convert a LaTeX document with linguexx examples to .odt, "
                    "rendering every example with live number-range fields.",
    )
    p.add_argument("input", type=Path, nargs="?", help="the .tex file")
    p.add_argument("--print-macro", action="store_true",
                   help="print the LibreOffice Writer macro (LinguExx.bas) to "
                        "stdout and exit; see docs/macro.md for how to install it")
    p.add_argument("-o", "--output", type=Path, help="output .odt (default: input with .odt)")
    # One choice, on purpose.  The seam exists so that adding "docx" is a
    # new backend rather than a refactor; see plan-docx.md, Phase 1.
    p.add_argument("--to", choices=("odt", "docx"), default="odt",
                   metavar="FORMAT",
                   help="output format: odt, or docx (numbers, references, "
                        "the gloss grid and the named styles; the .odt "
                        "target is still the reference one)")
    p.add_argument("--text-width", type=float, default=17.0, metavar="CM",
                   help="width of the text block in cm (default: 17, i.e. A4 with 2cm margins)")
    p.add_argument("--no-split", action="store_true",
                   help="do not break an overlong glossed example into stacked "
                        "bands; squeeze it into one instead")
    p.add_argument("--example-spacing", type=float, default=0.18, metavar="CM",
                   help="space above and below each example in cm (default: 0.18); "
                        "afterwards editable in Writer as the LxExampleSpace "
                        "paragraph style")
    p.add_argument("--space-above", type=float, metavar="CM",
                   help="space above each example, overriding --example-spacing "
                        "(style LxExampleSpaceAbove)")
    p.add_argument("--space-below", type=float, metavar="CM",
                   help="space below each example, overriding --example-spacing "
                        "(style LxExampleSpaceBelow)")
    p.add_argument("--font", default="Times New Roman", metavar="NAME",
                   help="the face the document is set in, and the one the "
                        "column widths are measured for (default: Times New "
                        "Roman). Anything not Times-metric is measured off "
                        "its own font file")
    p.add_argument("--font-pt", type=float, default=12.0, metavar="PT",
                   help="body font size assumed when estimating column widths "
                        "(default: 12)")
    p.add_argument("--page", choices=("a4", "a4-wide", "letter", "keep"),
                   help="page geometry to write into the ODT (default: a4, or "
                        "'keep' with --reference-doc; 'keep' leaves the "
                        "reference document's own, which without one is "
                        "pandoc's US Letter)")
    p.add_argument("--bibliography", type=Path, action="append", metavar="BIB",
                   help="a .bib file for resolving citations; repeatable. "
                        "By default the ones the document names with "
                        "\\addbibresource or \\bibliography are used")
    p.add_argument("--csl", type=Path, metavar="STYLE",
                   help="CSL style for the citations and the reference list "
                        "(default: pandoc's Chicago author-date, which is what "
                        "natbib's author-year mode looks like)")
    p.add_argument("--no-citeproc", action="store_true",
                   help="do not resolve citations; they are then rendered as "
                        "their keys, since a Cite pandoc cannot resolve "
                        "otherwise reaches the page as nothing at all")
    p.add_argument("--reference-doc", type=Path,
                   help="pandoc reference.odt supplying the base styles and the "
                        "page; give its text block's width with --text-width")
    p.add_argument("--keep-intermediates", type=Path, metavar="DIR",
                   help="write residue.tex, ast.json and the unpatched odt here")
    p.add_argument("-q", "--quiet", action="store_true",
                   help="suppress warnings and reference reports")
    p.add_argument("-v", "--verbose", action="store_true", help="report what was converted")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.print_macro:
        from . import writermacro
        print(writermacro.source(), end="")
        return 0
    if args.input is None:
        parser.error("the .tex file is required (or use --print-macro)")

    version = _check_pandoc_version()

    src_path: Path = args.input
    if not src_path.is_file():
        sys.exit(f"linguexx2odt: no such file: {src_path}")
    out_path: Path = args.output or src_path.with_suffix("." + args.to)

    src_path = src_path.resolve()
    out_path = out_path.resolve()
    if same_file(src_path, out_path):
        sys.exit("linguexx2odt: the output would overwrite the input")
    destination = out_path
    workdir = src_path.parent

    for name in ("example_spacing", "space_above", "space_below"):
        value = getattr(args, name)
        if value is not None and value < 0:
            sys.exit(f"linguexx2odt: --{name.replace('_', '-')} cannot be negative")
    # Zero is no better than negative here: every column is a share of the
    # text width, and a zero width was a ZeroDivisionError traceback.
    for name in ("text_width", "font_pt"):
        if getattr(args, name) <= 0:
            sys.exit(f"linguexx2odt: --{name.replace('_', '-')} must be positive")

    source_warnings: list[str] = []
    expanded = expand_includes(read_source(src_path), workdir,
                               source_warnings.append, main=src_path)
    source = expanded.text
    parsed = parse(source)

    layout = Layout(
        font_name=args.font,
        text_width_cm=args.text_width,
        font_pt=args.font_pt,
        space_cm=args.example_spacing,
        space_above_cm=args.space_above,
        space_below_cm=args.space_below,
    )
    emitter = emitter_for(args.to, layout=layout, split=not args.no_split,
                          brackets=parsed.brackets, labels=parsed.labels,
                          custom_labels=parsed.custom_labels,
                          macros=parsed.macros, numbers=parsed.numbers,
                          within=parsed.within)
    emitter.prepare(parsed.examples)
    blocks = {ex.index: emitter.example(ex) for ex in parsed.examples}

    warnings = source_warnings + list(parsed.warnings) + list(emitter.warnings)

    with atomic_output(destination) as out_path, \
            tempfile.TemporaryDirectory(prefix="linguexx2odt-") as tmpdir:
        tmp = Path(tmpdir)
        residue = tmp / "residue.tex"
        # On the document's first line, so pandoc's line numbers stay right.
        residue.write_text(COMMANDS_FOR_PANDOC + parsed.residue, encoding="utf-8")

        # +raw_tex so that a command pandoc does not know survives as a
        # RawInline instead of being dropped on the floor.  \pref and the
        # relative references are linguexx's, so plain `latex` emitted
        # NOTHING for them -- the inject pass has always had a branch for
        # the RawInline they never arrived as, and a document's \pref came
        # out as an empty gap between two commas.  Checked before changing:
        # Emph, Strong, Note, Cite, Math and Header parse identically with
        # and without it, so this costs the prose nothing.
        read = _pandoc(
            ["-f", "latex+raw_tex", "-t", "json",
             "--resource-path", str(workdir), str(residue)],
            cwd=workdir,
        )
        pass_on_warnings(read, warnings.append)
        ast = json.loads(read.stdout)
        # Citations: pandoc's LaTeX reader already understands natbib and
        # biblatex -- \citet, \citep, \citealt, \citeauthor, the optional
        # prefix and suffix, several keys at once -- and gives back a Cite
        # node with the right mode.  What it cannot do without a
        # bibliography is SAY anything, and a Cite whose content nothing
        # resolved is written out as nothing: 41 citations in the paper this
        # was found in reached the page as 41 empty gaps, with no warning.
        # So citeproc runs when there is a .bib to run it against, and when
        # there is not the keys are printed rather than the citation losing
        # its text entirely.
        bibs = _bibliographies(args, source, workdir, warnings.append)
        citeproc = bool(bibs) and not args.no_citeproc
        if citeproc:
            _warn_citation_forms(source, warnings.append)
        if not citeproc:
            _degrade_citations(ast, warnings.append)

        doc, inj = inject(ast, blocks, parsed.labels, warnings.append,
                          emitter=emitter, custom_labels=parsed.custom_labels,
                          names=detect_names(source, warnings.append),
                          equations_within=equations_within(source),
                          display_sources=display_math(parsed.residue))
        report_dropped_latex(doc, warnings.append)

        ast_path = tmp / "ast.json"
        ast_path.write_text(json.dumps(doc), encoding="utf-8")

        raw_odt = tmp / f"raw.{args.to}"
        pandoc_args = ["-f", "json", str(ast_path), "-o", str(raw_odt)]
        if citeproc:
            # On the way OUT, not on the way in: the AST pandoc reads back
            # is the one the injector has already rewritten, so citeproc
            # must see that rather than the residue.
            pandoc_args.append("--citeproc")
            for bib in bibs:
                pandoc_args += ["--bibliography", str(bib)]
            if args.csl:
                pandoc_args += ["--csl", str(args.csl)]
        if args.reference_doc:
            pandoc_args += ["--reference-doc", str(args.reference_doc)]
        pass_on_warnings(_pandoc(pandoc_args, cwd=workdir), warnings.append)

        if args.to == "docx":
            # Only the named styles to add, so that a Word user can restyle
            # from the sidebar as a Writer user can.  ODT also needs its
            # sequence declared and automatic column styles that a raw
            # block cannot carry; OOXML needs neither -- a SEQ field
            # declares itself by being used, and a column's width lives in
            # the cell.
            postprocess_docx.apply_styles(
                raw_odt, out_path,
                styles_docx.styles_fragment(layout)
                + styles_docx.prose_styles_fragment(layout),
                # Not when the user supplied a reference document: their
                # typeface is a choice, and overriding it to keep the
                # columns exact would be answering a question they already
                # answered.  The columns may then be a little off.
                "" if args.reference_doc
                else styles_docx.default_font(layout.font_pt,
                                              layout.font_name),
                footnotes=emitter.footnotes)
        else:
            content = postprocess.read(raw_odt, "content.xml")
            content = postprocess.inject_sequence_decls(content, parsed.within)
            content = postprocess.inject_automatic_styles(
                content, emitter.styles_fragment())
            content = headings.unnumber_odt_headings(content)
            content = headings.letter_odt_appendix(content)
            content = headings.declare_caption_sequences(content)
            content = headings.unique_odt_note_ids(content)
            content = headings.name_odt_note_refs(content)
            content = headings.start_odt_lists(content)

            styles = postprocess.read(raw_odt, "styles.xml")
            styles = postprocess.inject_named_styles(styles, named_styles(layout))
            styles = postprocess.set_page_geometry(
                styles, args.page or ("keep" if args.reference_doc else "a4"))
            styles = headings.number_outline(styles)
            if not args.reference_doc:
                # Same rule as the .docx target: the document must be
                # set in the face its columns were measured for, unless
                # the user supplied a reference document and thereby
                # chose one.
                styles = postprocess.set_default_font(
                    styles, layout.font_name)

            postprocess.rewrite(raw_odt, out_path,
                                {"content.xml": content, "styles.xml": styles})

        # A page is known only once the file is laid out (pages.py).
        pages.fill(out_path, warnings.append)

        _check_xml(out_path)

        if args.keep_intermediates:
            keep = args.keep_intermediates
            keep.mkdir(parents=True, exist_ok=True)
            for f in (residue, ast_path, raw_odt):
                shutil.copy2(f, keep / f.name)

    out_path = destination

    if parsed.reference_report and not args.quiet:
        for entry in parsed.reference_report:
            print(f"linguexx2odt: exrefcheck: {entry}", file=sys.stderr)

    if warnings and not args.quiet:
        for w in warnings:
            print(f"linguexx2odt: warning: {expanded.locate(w)}",
                  file=sys.stderr)

    if args.verbose:
        glossed = sum(1 for e in parsed.examples if e.glossed)
        print(
            f"{version}\n"
            f"{len(parsed.examples)} examples "
            f"({glossed} with gloss tiers), "
            f"{inj.placeholders_replaced} placed, {inj.refs_rewritten} cross-references, "
            f"{len(warnings)} warnings\n"
            f"-> {out_path}",
            file=sys.stderr,
        )

    if inj.placeholders_replaced != len(parsed.examples):
        lost = len(parsed.examples) - inj.placeholders_replaced
        print(
            f"linguexx2odt: warning: {lost} example(s) did not survive the pandoc "
            f"round-trip and are missing from the output",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
