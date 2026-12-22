# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gerhard Schaden
r"""linguexx 1.5.1: \counterwithin{ExNo}{chapter} numbers "(1.1)", and the
number field's cached value is the number LaTeX prints.  (The dialogue,
\a.[A:] and \z. \a., is tests/cases/dialogue.tex.)"""
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from linguexx2odt import reverse
from linguexx2odt.cli import main
from linguexx2odt.extract import parse

pandoc = pytest.mark.skipif(shutil.which("pandoc") is None, reason="pandoc not installed")
soffice = pytest.mark.skipif(shutil.which("soffice") is None, reason="soffice not installed")

#: What linguexx 1.5.1 prints for it, read off pdflatex's PDF:
#: REFS (0.1) (1.1) (1.2) (1.3) (2.1) (A.1) END
CHAPTERS = r"""\documentclass{report}
\usepackage{linguexx}
\counterwithin{ExNo}{chapter}
\begin{document}
\ex. \label{z} ZERO before any chapter.

\chapter{One}
\ex. \label{a} AAA one.

\ex. \label{b} BBB two.

\chapter*{Starred}
\ex. \label{s} SSS after starred.

\chapter{Two}
\section{Sec}
\ex. \label{c} CCC first.

\appendix
\chapter{App}
\ex. \label{d} DDD appendix.

REFS \ref{z} \ref{a} \ref{b} \ref{s} \ref{c} \ref{d} END
\end{document}
"""

#: The same, with the two examples Writer cannot number as LaTeX does left out.
SETTLED = re.sub(r"\\ex\. \\label\{[zs]\}[^\n]*\n|\\chapter\*\{Starred\}\n|"
                 r"\\ref\{[zs]\} ", "", CHAPTERS)


def test_numbers_are_linguexx_s() -> None:
    r = parse(CHAPTERS)
    assert r.within == 1
    assert list(r.numbers.values()) == ["0.1", "1.1", "1.2", "1.3", "2.1", "A.1"]
    # before the first chapter, and after \chapter*: Writer restarts there
    lines = [w.split(":")[0] for w in r.warnings if "counterwithin" in w]
    assert lines == ["line 5", "line 13"]
    assert not [w for w in parse(SETTLED).warnings if "counterwithin" in w]


@pytest.mark.parametrize("depth", ["-1", "-\\maxdimen", "-2"])
def test_unnumbered_chapters_number_the_examples_through(depth: str) -> None:
    r"""With secnumdepth below the chapter, LaTeX prints (0.1), (0.2), ...;
    the headings are numbered here anyway, so (1.1), (2.1) would be
    invented.  Through, and said."""
    src = SETTLED.replace("\\begin{document}",
                          f"\\setcounter{{secnumdepth}}{{{depth}}}\n\\begin{{document}}")
    r = parse(src)
    assert r.within is None
    assert list(r.numbers.values()) == ["1", "2", "3", "4"]
    assert any("secnumdepth" in w for w in r.warnings)
    # a depth that still numbers chapters changes nothing
    kept = parse(SETTLED.replace("\\begin{document}",
                                 "\\setcounter{secnumdepth}{0}\n\\begin{document}"))
    assert kept.within == 1 and not any("secnumdepth" in w for w in kept.warnings)


def test_a_custom_label_steps_no_number() -> None:
    r = parse("\\begin{document}\n\\ex.[(7)] A.\n\n\\ex. B.\n\n\\end{document}")
    assert r.within is None and r.numbers == {1: "1"}


def _xml(tmp_path: Path, source: str, target: str) -> str:
    tex = tmp_path / "in.tex"
    tex.write_text(source)
    out = tmp_path / f"out.{target}"
    assert main([str(tex), "--to", target, "-o", str(out), "-q"]) in (0, 1)
    with zipfile.ZipFile(out) as z:
        return z.read("content.xml" if target == "odt" else "word/document.xml").decode()


@pandoc
def test_odt_declares_the_sequence_by_chapter(tmp_path: Path) -> None:
    xml = _xml(tmp_path, CHAPTERS, "odt")
    assert ('<text:sequence-decl text:display-outline-level="1"'
            ' text:separation-character="." text:name="NumEx"/>') in xml
    assert re.findall(r'<text:sequence [^>]*>([^<]*)<', xml) == [
        "0.1", "1.1", "1.2", "1.3", "2.1", "A.1"]


@pandoc
def test_docx_numbers_are_word_chapter_fields_cached_right(tmp_path: Path) -> None:
    xml = _xml(tmp_path, CHAPTERS, "docx")
    fields = re.findall(r'<w:instrText[^>]*> ([^<]*?) </w:instrText>.*?'
                        r'<w:t xml:space="preserve">([^<]*)</w:t>', xml)
    numbers = [(f, c) for f, c in fields if not f.startswith("REF")]
    assert numbers[:4] == [("STYLEREF 1 \\n", "0"), ("SEQ NumEx \\* ARABIC \\s 1", "1"),
                           ("STYLEREF 1 \\n", "1"), ("SEQ NumEx \\* ARABIC \\s 1", "1")]
    assert [c for f, c in fields if f.startswith("REF")] == [
        "0.1", "1.1", "1.2", "1.3", "2.1", "A.1"]


@pandoc
def test_docx_cache_after_a_custom_label(tmp_path: Path) -> None:
    r"""The cache was the example's position: \ex.[(7)] then \ex. cached "2",
    which is what OnlyOffice, recalculating nothing, showed."""
    xml = _xml(tmp_path, "\\documentclass{article}\\usepackage{linguexx}"
               "\\begin{document}\n\\ex.[(7)] A.\n\n\\ex.\\label{b} B.\n\n"
               "See \\ref{b}.\n\\end{document}\n", "docx")
    cached = re.findall(r'<w:instrText[^>]*> (?:SEQ|REF) [^<]*</w:instrText>.*?'
                        r'<w:t xml:space="preserve">([^<]*)</w:t>', xml)
    assert cached == ["1", "1"]


@pandoc
@soffice
def test_writer_prints_linguexx_s_numbers(tmp_path: Path) -> None:
    """Measured off LibreOffice's PDF, against linguexx's."""
    tex = tmp_path / "ch.tex"
    tex.write_text(SETTLED)
    out = tmp_path / "ch.odt"
    assert main([str(tex), "-o", str(out), "-q"]) == 0
    subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{tmp_path}/lo",
                    "--convert-to", "pdf", "--outdir", str(tmp_path), str(out)],
                   check=True, capture_output=True, timeout=120)
    text = subprocess.run(["pdftotext", str(tmp_path / "ch.pdf"), "-"],
                          check=True, capture_output=True, text=True).stdout
    assert "REFS (1.1) (1.2) (2.1) (A.1) END" in text
    assert [n for n in re.findall(r"\(([\dA-Z.]+)\)", text.split("REFS")[0])] == [
        "1.1", "1.2", "2.1", "A.1"]


@pandoc
def test_the_way_back_reads_the_chapter_as_no_bracket(tmp_path: Path) -> None:
    tex = tmp_path / "ch.tex"
    tex.write_text(SETTLED)
    out = tmp_path / "ch.docx"
    assert main([str(tex), "--to", "docx", "-o", str(out), "-q"]) == 0
    back, warnings = tmp_path / "back.tex", []
    reverse.convert(out, back, warnings.append)
    assert "ExLBr" not in back.read_text()
    assert any("counterwithin" in w for w in warnings)


def test_a_long_dialogue_is_scanned_once_per_turn(monkeypatch):
    r"""Each \z. read on to the end of the example, and asked again at every
    \z. on the way: the time doubled with each turn, 6 s for twenty."""
    from linguexx2odt import extract

    calls = []
    scan = extract._find_end

    def counted(*args, **kwargs):
        calls.append(1)
        return scan(*args, **kwargs)
    monkeypatch.setattr(extract, "_find_end", counted)
    turns = 10
    [ex] = extract.parse("\\ex. " + "\\a. Q\n\\b. A\n\\z.\n" * turns).examples
    assert len(ex.items) == 2 * turns
    assert len(calls) <= turns + 1
