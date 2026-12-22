# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gerhard Schaden
#
# This file is part of pandoc-linguexx.
r"""Runs that exited 0 on a wrong document and said nothing."""

import shutil
import xml.etree.ElementTree as ET
import zipfile

import pytest

from linguexx2odt import cli, equations, reverse
from linguexx2odt.extract import parse
from linguexx2odt.inline import InlineRenderer, _unwrap_paragraph

pandoc = pytest.mark.skipif(shutil.which("pandoc") is None,
                            reason="pandoc not installed")

HEAD = "\\documentclass{article}\\usepackage[lazy]{linguexx}\n"


def convert(tmp_path, tex, *options):
    source = tmp_path / "a.tex"
    source.write_text(tex, encoding="utf-8")
    out = tmp_path / "a.odt"
    assert cli.main([str(source), "-o", str(out), *options]) == 0
    return zipfile.ZipFile(out).read("content.xml").decode("utf-8")


@pandoc
@pytest.mark.parametrize("latex, words", [
    (r"Intro \begin{itemize}\item aa \item bb\end{itemize}", ["Intro", "aa", "bb"]),
    (r"Intro \begin{itemize}\item aa\end{itemize} tail", ["Intro", "aa", "tail"]),
    (r"\begin{tabular}{ll} aa & bb\\ cc & dd\end{tabular}",
     ["aa", "bb", "cc", "dd"]),
])
def test_a_list_or_table_in_an_example_leaves_a_readable_odt(tmp_path, latex, words):
    """The tags were cut in the middle of the list: LibreOffice refused the
    file, and the run exited 0."""
    content = convert(tmp_path, HEAD + "\\begin{document}\n\\ex. " + latex
                      + "\n\n\\end{document}\n")
    text = " ".join("".join(ET.fromstring(content).itertext()).split())
    at = [text.index(w) for w in words]
    assert at == sorted(at)
    # nor may either stand inside the cell's paragraph
    assert "<text:list-item" not in content and "TableRowCell" not in content


def test_unwrapping_keeps_the_paragraphs_of_a_footnote():
    note = "<text:note><text:p>n1</text:p><text:p>n2</text:p></text:note>"
    assert (_unwrap_paragraph(f'<text:p a="b">w{note}</text:p>\n<text:p />'
                              "<text:list><text:p>x</text:p></text:list>")
            == f"w{note}<text:line-break/><text:line-break/>x")


@pandoc
def test_a_malformed_document_is_not_published(tmp_path, monkeypatch):
    monkeypatch.setattr(InlineRenderer, "render", lambda self, latex: "</text:p>")
    with pytest.raises(ValueError, match="content.xml"):
        convert(tmp_path, HEAD + "\\begin{document}\n\\ex. A.\n\n\\end{document}\n")
    assert not (tmp_path / "a.odt").exists()


@pandoc
def test_what_pandoc_warns_about_is_passed_on(tmp_path, capsys):
    (tmp_path / "r.bib").write_text("@book{k, title={T}, author={A}, year=2000}")
    tex = (HEAD + "\\usepackage{graphicx}\\begin{document}\nSee \\cite{nokey}.\n\n"
           "\\includegraphics{nofig.png}\n\n\\bibliography{r}\\end{document}\n")
    convert(tmp_path, tex)
    err = capsys.readouterr().err
    assert "linguexx2odt: warning: pandoc: " in err
    assert "nokey" in err and "nofig.png" in err
    convert(tmp_path, tex, "--quiet")
    assert capsys.readouterr().err == ""


def test_a_commented_numberwithin_numbers_nothing():
    line = "\\numberwithin{equation}{section}\n"
    assert equations.within(line) == 1
    assert equations.within("% " + line) is None


def test_a_commented_chapter_does_not_shift_the_heading_levels():
    r"""\section was taken for level 2, and the example came out "0.1"."""
    result = parse("\\counterwithin{ExNo}{section}\n% \\chapter{Old}\n"
                   "\\begin{document}\n\\section{One}\n\n\\ex. A.\n\n\\end{document}")
    assert result.numbers == {0: "1.1"}


@pandoc
def test_what_pandoc_warns_about_on_the_way_back_is_passed_on(tmp_path, capsys, monkeypatch):
    source, docx = tmp_path / "a.tex", tmp_path / "a.docx"
    source.write_text(HEAD + "\\begin{document}\n\\ex. A.\n\n\\end{document}\n")
    assert cli.main([str(source), "--to", "docx", "-o", str(docx)]) == 0
    run = reverse._pandoc

    def warning(*args, **kwargs):
        proc = run(*args, **kwargs)
        proc.stderr += "[WARNING] Something was\n  left out\n"
        return proc
    monkeypatch.setattr(reverse, "_pandoc", warning)
    capsys.readouterr()
    assert reverse.main_docx([str(docx), "-o", str(tmp_path / "b.tex")]) == 0
    assert "docx2linguexx: warning: pandoc: Something was left out\n" in capsys.readouterr().err
