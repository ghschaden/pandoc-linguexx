# pandoc-linguexx

`linguexx2odt` converts a LaTeX document containing
[linguexx](../linguexx) examples into a LibreOffice Writer file in which
**every example number is a live field**. Insert an example in Writer and
everything after it renumbers; cross-references follow.

The rest of the document — sections, prose, emphasis, footnotes,
citations — is converted by pandoc as usual.

```
linguexx2odt paper.tex -o paper.odt
```

**The manual:** [`docs/manual/pandoc-linguexx.pdf`](docs/manual/pandoc-linguexx.pdf)
covers everything below at more length, with figures of the output; its
source is `docs/manual/pandoc-linguexx.tex` (`make manual`).

**Documentation en français :** [`docs/guide-fr.md`](docs/guide-fr.md)
couvre les deux outils ; [`docs/manuel-extension-fr.md`](docs/manuel-extension-fr.md)
est un manuel autonome pour la seule extension LibreOffice, avec les
instructions d'installation sous Windows, macOS et Linux.

## Start here

| Task | English | Français |
|---|---|---|
| Install and use the converters | This guide; [PDF manual](docs/manual/pandoc-linguexx.pdf) | [Guide d'utilisation](docs/guide-fr.md) |
| Write examples directly in Writer | [Writer manual](docs/macro.md) | [Manuel de l'extension](docs/manuel-extension-fr.md) |
| Use Word or OnlyOffice | [Add-ins](#writing-examples-in-word-and-onlyoffice) | [Compléments](docs/guide-fr.md#partie-f--les-compléments-word-et-onlyoffice) |
| Prepare a release | [Release checklist](docs/releasing.md) | [Préparer une version](docs/publication-fr.md) |

## Requirements

- **Python ≥ 3.10** and **fonttools ≥ 4.0**; installing the package installs fonttools.
- **pandoc ≥ 3.6.1**, installed separately and available on `PATH`.
  CI runs the full Python suite and a clean-wheel installation check for
  Python/Pandoc pairs **3.10/3.6.1**, **3.12/3.6.1** and **3.14/3.11**.
  This covers the declared minimum, the baseline and a newer combination;
  it does not cover every possible pairing or operating system.
- **LibreOffice** is needed for `odt2linguexx` and the Writer extension.
  Forward conversion and `docx2linguexx` do not require it. LibreOffice
  together with Poppler's `pdfinfo` can prefill page-reference numbers;
  without them unresolved page fields remain `?` until updated in an editor.
- For a non-Times font, install the requested font and Fontconfig (`fc-match`).
  Optional `kpsewhich` enables TeX's search paths for included files.

The Writer extension alone needs neither Python, pandoc nor LaTeX.

## Install and first conversion

Run these commands from a downloaded or cloned copy of this repository.
With pipx already installed:

```sh
pipx install .
linguexx2odt paper.tex -o paper.odt
linguexx2odt paper.tex --to docx -o paper.docx
```

Alternatively, use a virtual environment. On Linux or macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/linguexx2odt paper.tex -o paper.odt
```

On Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\linguexx2odt.exe paper.tex -o paper.odt
```

Use `pip install -e .` instead when developing: changes in the checkout
then take effect without reinstalling. If running from source on Linux or
macOS, with dependencies already installed, use
`PYTHONPATH=src python3 -m linguexx2odt paper.tex`.

The output format is selected by `--to`, **not by the output filename**.
Use `.odt` with the default target and `.docx` with `--to docx`.
All three converters reject an output that is the input itself, including
symlinks and hard links. They stage document output before replacing an
existing destination, so a failed write does not truncate that document.
Successful conversion can replace an existing output without prompting.
Reverse conversion's extracted media and `--keep-intermediates` files are
separate from this atomic document replacement. Keep backups of edited work.
Read warnings before using the result; `-q` hides them.

## Support and validation status

| Component | Status and limits of the evidence |
|---|---|
| Converter | Targets linguexx 1.5.1; ODT and DOCX regression tests include rendered output. See the feature and limitation tables below. |
| Writer extension | Uses real Writer operations in its separate macro suite; the declared minimum version is not a promise that every historical version is tested. |
| OnlyOffice add-in | Published; repository records desktop checks with 9.4 and a separate Document Builder suite. Headless checks do not replace desktop acceptance tests. |
| Word converter output | The original sample passed Word 365 checks on 2026-09-25; that result does not validate subsequent add-in changes. |
| Word add-in | Unreleased. Earlier checks used Word on the web. Shared-gloss authoring added on 2026-11-14 has **not been tested in live Word**, web or desktop; rendering, insertion, repeated Typeset/Untypeset and desktop Undo remain pending. |

Release checks and their outstanding items are recorded in
[the release checklist](docs/releasing.md) and [the Word procedure](WORD-TESTS-TODO.md).

## What the output looks like

Each example becomes one borderless table, so the columns line up:

| | | |
|---|---|---|
| (3) | a. | \*First subexample |
| | b. | Second subexample |

- the number is a Number Range field named `NumEx`, wrapped in literal
  parentheses — the construction described in
  [Gerhard Schaden's note on Writer for linguists](http://gerhard.schaden.free.fr/blog/libreoffice-writer-for-linguists-and-linguistics/index.html);
- object-language words sit in individual cells with their glosses in the
  cells directly beneath;
- an example too wide for the text block is **split into stacked bands**,
  each band a group of tier rows starting back at the left edge — the
  pattern item 4 of the reference document specifies. The number appears
  on the first band only, and the translation once, at the end.
  `--no-split` squeezes it into a single band instead, wrapping words
  inside their cells;
- a sub-example paradigm shares one table but **not one set of widths**:
  each item is measured and banded on its own words, and the table's
  column grid is the union of every boundary the items and their bands
  produce, each word spanning the columns it covers;
- the free translation occupies a final row of merged cells;
- `\label`/`\ref` become cross-reference fields that track renumbering,
  including forward references and references to sub-examples — `(9a)`;
- judgment marks (`*`, `??`, `\#`, `\jdg{…}`) **hang to the left of the
  text**, in a column carved out of the one before them rather than
  inserted, so they consume no horizontal space in the text block. A
  judged and an unjudged example begin at exactly the same x, and a
  sub-example letter sits where a main example's text begins — linguexx's
  own geometry, measured from a pdflatex build.

Nothing uses direct formatting: everything is a **named style**
(`LxLeipzig`, `LxItalic`, `LxJudgment`, `LxExampleCell`, …), so you can
restyle every example in the document from the Writer sidebar.

### The space above and below an example

That includes the vertical spacing, which is set at conversion time with
`--example-spacing` / `--space-above` / `--space-below` and is afterwards
adjustable from the sidebar through three paragraph styles:

| style | what it does |
|---|---|
| `LxExampleSpace` | the height of both gaps — **edit this to move both at once** |
| `LxExampleSpaceAbove` | inherits it; give it a line spacing of its own to change only the gap above |
| `LxExampleSpaceBelow` | likewise, for the gap below |

Change the height under *Indents & Spacing ▸ Line spacing ▸ Fixed*: the
gap is the height of an empty spacer row at the top and bottom of each
example table, and a fixed line spacing sets it exactly (0 cm really is
0). Every example in the document follows immediately.

It is done this way rather than with a table margin because a table
margin cannot be a named style at all — LibreOffice ignores
`style:parent-style-name` on table styles, so table spacing can only ever
be per-table direct formatting. See `notes/findings.md`.

## Options

```
linguexx2odt input.tex [-o out.odt] [--to odt|docx]
             [--font NAME]        font used for the document and measurement
                                   (default Times New Roman)
             [--text-width CM]     column widths are computed for this
                                   text block (default 17, = A4/2cm margins)
             [--font-pt PT]        body font size assumed when estimating
                                   column widths (default 12)
             [--example-spacing CM]  space above and below each example
                                   (default 0.18); later editable as the
                                   LxExampleSpace paragraph style
             [--space-above CM]    override it above only
             [--space-below CM]    override it below only
             [--no-split]          do not break overlong examples into bands
             [--page a4|a4-wide|letter|keep]
                                   page geometry written into the ODT
                                   (default a4, or keep with --reference-doc;
                                   pandoc's own default is Letter)
             [--bibliography BIB]  a .bib for the citations; repeatable.
                                   Default: the ones the document names
             [--csl STYLE]         CSL style for citations and the
                                   reference list (default: Chicago
                                   author-date, which reads like natbib's
                                   author-year mode)
             [--no-citeproc]       do not resolve citations; print the keys
             [--reference-doc REF.odt]   base styles for pandoc
             [--keep-intermediates DIR]  residue.tex, ast.json, unpatched odt
             [--print-macro]       print the Writer macro and exit
             [-q] [-v]
```

## What it converts

The **lazy** syntax:

`\ex.` · `\a. \b. \c.` sub-examples (two levels: letters, then romans) ·
`\z.` early termination and level popping · `\gll` / `\glll` /
`\gl … \endgl` glosses · `\glt` translations · `\exg.` / `\ag.` / `\bg.`
shorthands · `{braced groups}` as single columns · unequal tiers ·
judgments · `\label` / `\sublabel` / `\ref` / `\pref` · `\lpzg{…}` ·
`\ExLBr` / `\ExRBr` and the sub-example pairs, so a document that asks for
`[1]` gets `[1]` · `\Exalph` / `\Exroman` set to `\roman`, `\alph` & co., so
sub-examples counted i., ii. are counted i., ii. · `\exannot{…}` structural labels, in a column at
`.75` of the text block — where `\ExAnnotColumn` puts them.

New in the converter's **1.5 support**:

- `\CommonGloss`: `\ag.` / `\bg.` variant rows share one or more gloss
  lines. Empty `{}` cells, judgments, annotations and references are kept.
  Columns are measured across every variant and shared tier. Wide examples
  split into bands containing all variant rows followed by their shared
  glosses; letters and annotations repeat, the translation appears once.
  Beamer pauses are flattened to the final slide's rows.
- `\GlossMorphAlign` / `\GlossMorphAlignOff`: align morphemes at `-` and
  `=` using measured tab stops inside the word cells. Braces protect a unit;
  leading hyphens and TeX dashes are not boundaries. Conflicting segment
  counts warn and use word alignment. A column containing alternatives or
  movement markers also stays aligned by word. Ordinary unsegmented tiers
  remain whole. A squeezed table falls back to word alignment with a warning
  so morpheme tab stops cannot overflow. Settings follow enclosing groups and environments and stay
  local when placed inside an example or sub-example.
- `\GlossTierLang{n}{tag}` and `\GlossTransLang{tag}`: write language
  metadata to the tier cells and translation. An empty tag clears the
  declaration. Without an explicit translation language, only the last gloss
  tier's declared language is inherited; the object tier is never borrowed.
- `\exrefcheck[words=n]`: print a report of relative references and both
  ends of ranges to stderr, with their target number, source line and first
  words (six by default). This uses source locations rather than PDF page
  numbers. `--quiet` suppresses it; nothing is added to the document.
  `\TextNext`, `\pTextNext` and `\Refrange` are also recognized.
- `\let\Exalph\ExLatinAlph`: use Latin sub-example letters explicitly.

`docx2linguexx` and `odt2linguexx` recover shared glosses and remove morpheme
padding without inserting spaces into words. They recover the text and
shared-row structure; language declarations and the morpheme-alignment
setting are not reconstructed.

The Writer macro and Word/OnlyOffice add-ins also **Untypeset** these layouts:
shared tiers come back as explicit `\CommonGloss …` lines, variant letters,
empty `{}` columns and annotations are preserved, and continuation bands are
joined. Morpheme-padding tabs are removed without adding spaces inside words;
the example's number is retained. Ordinary morpheme glosses can then be
re-typeset with word alignment. Writer, Word and OnlyOffice also author shared
glosses: select distinct marked variants with one object line each, followed by consecutive `\CommonGloss` tiers and an optional
final translation, then run **Typeset example**. For example:

```text
Optional heading
a. *Alpha {} Cappa\exannot{ANNA}
b. Beta Longer Delta\exannot{ANNB}
\CommonGloss FIRST SECOND THIRD
\CommonGloss ONE TWO THREE
Translation.
```

`{two words}` is one slot; `{}` preserves a gap. Short rows are padded on the
right. All variants and tiers wrap together into bands. A translation after
the shared tiers need not be quoted. One shared group per selection is
supported; RTL, morpheme alignment, language declarations and mixtures with
ordinary groups or trees are outside this authoring syntax.
For complete LaTeX output, use the command-line reverse converters.

The Writer macro knows the construct too: it builds the same column from
`\exannot{…}` typed in Writer, and *Untypeset* gives the wrapper back
rather than leaving the label as a stray word — so a converted example
survives the trip out and back.

`\exannot` differs from linguexx in one case, deliberately. linguexx keeps
an example that reaches the column full width and drops its annotation to
the next line; this converter bands the example instead, which is what it
already does to anything too wide for the block, so the column stays a
column at every length rather than the rule changing at one. The optional
spoken argument is dropped — it is what a PDF screen reader says, and an
ODT has nowhere to put it.

## The second target: `--to docx`

```
linguexx2odt paper.tex --to docx -o paper.docx
```

A Word file whose example numbers are live `SEQ` fields and whose
cross-references are `REF` fields, so inserting an example renumbers the
rest there too. It lays out the gloss grid, judgments, sub-examples, bands
and `\exannot`, with the columns held to the same rendered-geometry
assertions as the `.odt` target, and it carries the same named styles, so a
Word user can restyle every example from the Styles pane.

Two things are worth knowing.

**Every field is written with its correct value already in it**, so the
document reads right whether or not your reader recalculates fields on
open. They differ about that: LibreOffice recalculates, OnlyOffice 9.4 does
not. The field stays live either way, which is what makes editing renumber.

**It reads correctly in Word 365, LibreOffice and OnlyOffice 9.4.** Word
does not offer to repair it, and inserting an example there renumbers the
rest, references included (`WORD-TESTS-TODO.md` has the tests and how to
repeat them). It is also validated against the ECMA-376 transitional
schemas (`make schemas`, then `tools/validate_docx.py`). OnlyOffice lays a
table out from its cells' widths where Word and LibreOffice use the column
grid, and until 2026-09-26 a banded or paradigm example's cell widths
disagreed with its grid — invisible in the other two, letters in slivers in
OnlyOffice. They agree now, and a test holds them to it.

New in the converter's **1.5.1 support**:

- Dialogues: `\a.[A:]` sets "A:" in place of the letter and steps none,
  and a `\ref` to such an item prints its example's number. A `\z.`
  followed by `\a.` in the same example closes only the letters and starts
  a new list lettered from a, as linguex allows. Both used to lose text.
- `\counterwithin{ExNo}{chapter}` (or `{section}`): examples are numbered
  "(1.1)", "(2.1)", "(A.1)" in an appendix, by fields that restart at each
  chapter -- see the table below for what Writer and Word cannot follow.

The `.odt` target remains the reference one: it is what the Writer macro,
the reference document and the French manual are about.

**Targets linguexx 1.5.1.** Right-to-left glosses are excluded.
See [the 1.5 compatibility review](plan-linguexx-1.5.md) for changes and validation.
The limitations below apply to both output formats unless stated otherwise.

Example bodies end where linguexx ends them: at a blank line, at `\z.`,
at an environment boundary, or at a closing brace.

### What it does not, and says so

The converter warns about known limitations and detected unconverted
constructs. These diagnostics do not replace reviewing the output. Most
unsupported constructs degrade to readable output; some are deleted, as
described below:

Unless a row says otherwise, this is true of both targets.

| construct | what happens |
|---|---|
| `\ex.` inside `itemize`, `enumerate` or a footnote | not converted: `\ex` is deleted, and the example's text stays where it was as ordinary unnumbered text, after a stray full stop |
| `\ex.[(4′)]` custom labels | printed literally; the counter is not stepped. A reference to one prints the label, as linguexx 1.4 does: "(4′)", a sub-example's "(4′a)", and without the brackets for `\pref`. It is text, not a field: a custom label is not a counter, and nothing renumbers it |
| `\counterwithin{ExNo}{chapter}` | numbered "(1.1)" as linguexx 1.5.1 numbers it, by live fields that restart at each chapter: in the `.odt` the sequence shows the chapter's number, in the `.docx` a `STYLEREF n \n` and a `SEQ … \s n`, cached at LaTeX's number. An example before the first numbered chapter, or after a `\chapter*` and before the next numbered one, warns: LaTeX goes on with the last number, "(0.1)" or "(1.3)", and Writer restarts. LibreOffice opening the `.docx` ignores `SEQ \s` and counts through; read it as the `.odt`. `\counterwithin*{ExNo}` warns and numbers through, as does a `secnumdepth` that leaves the chapter unnumbered, where LaTeX prints "(0.1)", "(0.2)" throughout. `docx2linguexx` writes such examples back numbered through, and says so |
| `\mvto`, `\mvfrom` movement arrows | the arrows are not drawn; the words they mark are kept, and the run says so once |
| `\verb`, `\Verb`, `\lstinline` inside an example | printed as linguexx prints them, a starred one's spaces as visible spaces (␣). Their options (`\Verb*[formatcom=…]`, `\lstinline[basicstyle=…]`) are dropped. The `.odt` sets them in the code face, the `.docx` as ordinary text |
| `\exsource{…}` | rendered inline at the end, not flush right |
| `forest` / `\Tree` trees | kept as bracket notation, ready for the Writer macro or the Word and OnlyOffice add-ins to draw |
| `\refrange`, `\prefrange`, `\Refrange` | resolved as linguexx prints them, in prose and inside examples, with live references: "(3a–c)" when the range ends on a `\sublabel`, "(1–3a)" when it ends on a `\label`; `\Refrange` prints both full references, "(1)–(3a)". A redefined `\rangedash` warns; the dash is an en dash |
| a reference to a sub-sub-example (the roman level), ranges over them included | not supported: printed without its sub-example's letter, "(1i)" where linguexx prints "(1b-i)". The run warns at each one |
| `\Next`, `\Last`, `\NNext`, `\LLast` and their `p` forms | resolved by position and rewritten as live cross-references, in prose and inside examples -- where, as in linguexx, `\Last` is the example itself. So are `\ref` and `\pref` inside an example; a label no example carries prints as `??` and warns |
| `\ref`, `\cref`, `\Cref`, `\autoref`, `\nameref`, `\pageref`, `\cpageref` to a section | live fields, printing what LaTeX prints: "1.1", "section 1.1", "Section 2", "subsection 1.1", the heading's title, the page. The headings are numbered for it, levels 1 to 3 as `article` numbers them, by an outline numbering that renumbers with them; a `\section*` stays unnumbered and steps nothing. This numbering replaces a `--reference-doc`'s own. A page is known only once laid out, so the file is laid out once by LibreOffice and its pages written into the fields: a reader that does not update fields (OnlyOffice) shows them; without LibreOffice they show "?", and the run says so. `\pageref` and `\cpageref` to an example work the same way. After `\appendix` the sections are lettered, "A", "A.1", in the headings and the references, `\autoref`'s "Appendix A" included |
| `\cref` and `\Cref` with several labels, `\crefrange`, and `\cref` to an example | as cleveref prints them: grouped by kind, sorted, a run of three or more as a range -- "sections 1 to 3 and 5", "section 1, table 1, and eq. (1)", "(1) and (2)"; each number its own field. `\cref` to an example was deleted |
| the names a reference and a caption print | in the document's language, as LaTeX prints them: cleveref's in the language given to cleveref or to the class (not babel's alone, which leaves them English, as in LaTeX), hyperref's and the captions' in babel's or polyglossia's. Measured for English, French, German, Spanish, Italian, Portuguese and Dutch (`tools/measure_names.py`); another language prints English, and the run says so |
| the same commands to a table, a figure or a footnote | live fields, printing what LaTeX prints: "2", "table 1", "Table 2", "fig. 1", "Figure 1", "footnote 1", the caption without its full stop for `\nameref`, the page. Captions are numbered for it as LaTeX numbers them, "Table 1: A table.", by a live sequence for tables and one for figures; a caption had no number before. A reference to a footnote points at the note's mark and shows its number. A footnote inside an example is a footnote, in both formats, counted with the rest; it was rendered apart in the `.odt`, under an id another note had, and printed as source in the `.docx` |
| `enumerate`, and the same commands to one of its items | numbered as `article` numbers it, 1. / (a) / i. / A., from its start number; pandoc numbered every level of an `.odt` "1." and lost a list's start there, and the `.docx` had "a." for "(a)". A list that names its own style keeps it. A reference is live: "3", "item 3", "Item 2b", "2(b)i", the page, and for `\nameref` the title of the section the item is in, as LaTeX prints. One difference: a reference to an item whose label has parentheses keeps them, "2(b)" where LaTeX prints "2b", "(ii)" for the enumerate package's `[(i)]` where LaTeX prints "ii" -- it is a field per level, and no field drops them. `enumitem`'s `label=` is not read: such a list is numbered as article's default |
| a numbered display equation, and the same commands (and `\eqref`) to it | numbered as amsmath numbers it, its number flush right beside it (`LxEquation`, a centre and a right tab stop): `equation` and `multline` once, `align`, `gather`, `alignat`, `flalign`, `eqnarray` once per row without `\nonumber`/`\notag`, `\tag{x}` as "(x)", under `\numberwithin{equation}{section}` "(1.2)" and "(A.1)"; pandoc wrote no number at all. An `align` with several numbers is set a row per line, so that each number stands beside its row; its `&` alignment is lost there. A reference is **text**, printing what LaTeX prints -- "1", "(2)", "eq. (3)", "Equation (4)", "Equation 1" -- and does not follow a renumbering; `\nameref` is the live title of the section the equation is in, `\pageref` a live page |
| `\altn`, `\altg` | not supported: neither format can represent a stack of alternatives, and the run warns not to use them in a document you mean to convert. Where they are used anyway, they are deleted with their arguments; inside an example the `.odt` deletes them and the `.docx` prints the LaTeX source |
| `\GlossRTL`, `\glscript`, automatic RTL gloss layout | outside this update; explicit commands warn, and RTL grid layout is not reproduced |
| `\GlossTransSide` | warns; converted as an ordinary example, with the translation below. Deliberate — see below |
| `[phantomalign]`, `\GlossPhantomAlign` | intentionally unsupported, with no support planned; warns; judgment marks get their own column instead of a gutter |
| `\GlossTierFont`, `\SetLeipzig`, `\DeclareJudgment` | warn; the reference document's styles and the literal marks are used |
| `\jdg{…}` outside an example | the mark is printed where it is written; linguexx hangs it to the left. The spoken text of `\jdg[…]{…}` is dropped, there and in examples |
| `\lpzglist`, `\lpzgadd` | not supported: the list of abbreviations is deleted, and the run names the command. The `\lpzg` labels themselves are converted, in prose, headings, captions and footnotes as in examples, and a heading you typed above the list stays, with nothing under it; type the list by hand in the converted document |
| `[langsci]`, the `\ea … \z` front-end | warns; `\ea` and `\z` are deleted, and the example's text stays as ordinary unnumbered text |
| `\SetAltSpoken`, `\SetAnnotSpoken`, `\SetJudgmentSpoken` | ignored — they describe what a PDF screen reader says, which has no ODT counterpart |
| gb4e `exe`/`xlist` syntax | intentionally out of scope, with no support planned; deleted: the environment goes with everything in it, the example's text included |
| `[legacy]` mode | out of scope |
| `\citet`, `\citep`, `\citealt`, `\citeauthor` | resolved with citeproc against the document's `.bib`, with a reference list; the keys are printed if no `.bib` is found |
| `\citeauthor`, `\citealt`, `\citeyear` | resolved, but printed as `Author (Year)` — pandoc has one author-in-text mode, so the parentheses and the year come back; the run says how many |
| an example inside an environment pandoc does not know (`multicols`, …) | the example is recovered; the surrounding markup is not |
| `\input`, `\include`, `\includeonly` | read and converted as part of the document, examples and references included. A file is looked for in the main document's directory, as LaTeX does, then through `kpsewhich`, so `TEXINPUTS` and `~/texmf` are searched too. A file the TeX distribution ships (`\input{glyphtounicode}`) is engine configuration: found, and not read. Without `kpsewhich` only the document's directory is searched, and a file not found there is reported missing and left out. Warnings name the file and line they are about |
| math inside examples | handed to pandoc; may not survive |
| the document's own macros inside an example (`\newcommand`, `\renewcommand`, `\providecommand`, `\def`, …) | expanded, arguments and an optional argument's default included, whether defined in the document or in a file it `\input`s. Not read: `\NewDocumentCommand`, `\def` with delimited parameters, and TeX's grouping (a definition holds for the whole document). A `\newcommand` over a command that already exists is refused, as LaTeX refuses it, and the run says so |
| a list or table inside an example (`itemize`, `tabular`, …) | not supported: an example table cannot hold a second layout, and the run warns not to use one in a document you mean to convert. Where it is used anyway, the `.odt` sets its items or cells one to a line and the `.docx` prints the LaTeX source |
| consecutive examples, `.docx` only | kept apart by a 1 pt paragraph in its own style, `LxExampleGap`: Word joins tables that touch, and without it a run of examples was one table in Word. Each step between consecutive examples is 1 pt taller than in the `.odt`, and nothing else moves (measured). A file converted before 2026-09-26 still has them touching; reconvert it. A document whose last word is an example also ends with one: LibreOffice's text export loops for ever on a `.docx` that ends in a table, and Word never writes one |
| anything else unknown | handed to pandoc. What pandoc cannot convert either is deleted from the output, and the run names each such command or environment, with a count. Spacing, page-break and font-size commands are deleted without a word: they set no text |

### Why `\GlossTransSide` is normalised rather than reproduced

A side translation is the same material in a different place, so setting it
below loses nothing a reader needs. Reproducing it would mean deciding what
that column does when an example is too wide and splits into bands — repeat
beside every band, sit beside the first only, or suppress the split. linguexx
never faces the question because it reflows; an ODT table does not, and
answering it in passing would turn an accident into a promise.

So the converter says what it did and moves on. If you want the side layout
in the `.odt`, it is a column drag in Writer, once, per example.

### Citations

natbib and biblatex citations are resolved, and a reference list is added at
the end. Nothing needs saying on the command line: the document already
declares its bibliography with `\addbibresource` or `\bibliography`, so that
is what gets used.

```
linguexx2odt paper.tex                       # uses \addbibresource{mabiblio.bib}
linguexx2odt paper.tex --bibliography ~/refs.bib    # or name one yourself
linguexx2odt paper.tex --csl unified-style-sheet.csl
```

`\citet` comes out author-in-text, `\citep` parenthetical, and an optional
locator (`\citep[786]{fruyt2011}` → "Fruyt 2011, 786") survives. `\citealt`,
`\citeauthor` and `\citeyear` resolve too, but pandoc's reader has a single
author-in-text mode, so they all print `Author (Year)`; the run says how many
of each, since `\citeauthor` in particular asked for the author *without* the
year.

**If no `.bib` is found the keys are printed** — `[vincent1982]` — and the run
says so twice, once for the missing file and once for the count. This is not
politeness: a `Cite` that citeproc has not resolved carries only the raw LaTeX
the reader kept, and both writers drop that, so before this an unresolved
citation was not degraded but *deleted*, closing the sentence over the hole
("According to authors like , the Latin construction…"). Printing the key is
what makes the gap visible.

### Choosing the face: `--font`

```
linguexx2odt paper.tex --font "EB Garamond"
```

The column widths are computed from real per-character metrics, so the face
the document is set in and the face it is measured for have to be the same
one. `--font` sets both, in either target.

Times New Roman is the default, and Times-metric faces — Liberation Serif,
Nimbus Roman, Tinos — use a table measured once and shipped, reading no
files. Any other face is measured off its own font file with `fonttools`,
which takes milliseconds and needs no LibreOffice. A name no installed font
answers to is an error rather than a silent substitution: fontconfig always
returns *something*, and measuring its guess would size the columns for a
font nobody chose.

`--reference-doc` wins over `--font`. Supplying a reference document is
choosing its styles and its page: give the width of its text block with
`--text-width`, or a page of your own with `--page`. Column widths are still calculated for `--font`,
so match that option to the reference document’s font to avoid drift.

## Things you will want to fix by hand

Two of these are inherent to the table method, not defects:

1. **Font metrics are not full text layout.** Times-compatible fonts use
   bundled character advances; other fonts use their installed font files.
   These measurements do not reproduce every editor's shaping, kerning or
   font substitution. Match `--font` and `--font-pt` to the document, and
   reconvert after changing either. The Writer macro measures text through
   Writer itself. `python3 tools/measure_advances.py` checks the bundled table.

   Text is estimated as it is *drawn*, not as it is spelled: `\lpzg{…}`
   and `\textsc{…}` set small capitals, which are the capitals at 80% of
   the size and so wider than the lowercase they replace for most letters.
   A gloss column measured from the lowercase would be too narrow for its
   own contents.

2. **Tables do not reflow.** Where a band breaks is computed from
   `--text-width` at conversion time and then frozen — the reference
   document fixes the band *pattern*, never the break points. If you
   change the page geometry later, reconvert from the `.tex` with the new
   `--text-width` rather than fighting the existing file. (Thanks to
   `table:align="margins"`, a squeezed table rescales and wraps internally
   instead of running off the page — ugly, never wrong.) The Writer macro
   below can re-band against the current page at any time.

## Writing examples in Writer

The Writer macro (`linguexx2odt --print-macro`) turns selected
lines into an aligned example without going through LaTeX at all. Select

```
Esto es un ejemplo glosado
this is a example glossed
'This is a glossed example.'
```

press your shortcut, and get the same object this converter emits — same
named styles, same `NumEx` field, same hanging judgment marks.

It exists because a macro can do two things the converter cannot: it
**measures text through Writer** instead of estimating layout from character metrics, and it reads the **actual page style**
instead of taking `--text-width` on trust. Since it shares the style
names, it also works as a post-processor on converted documents.

Sub-example paradigms (`a. … b. …`) work too, glossed or not, with the
letters in their own column and one number for the paradigm. One line
typed before `a.` is the text that leads the paradigm, set on the number's
line as linguexx sets the text between `\ex.` and `\a.`.

It also draws **syntax trees** from bracket notation: select
`[DP [D the] [NP [N tree]]]`, press the shortcut, and get a numbered
example whose content is the tree — built from Writer draw shapes, in the
same table as any other example, so trees and glossed examples line up and
renumber together. `{braced}` labels, `, roof` triangles, judgment marks and
movement arrows all work — movement is written by naming two nodes and
adding `move t -> wh` under the tree, and the arrow is routed in a gutter
below it. *Typeset numbered tree* takes a whole `a. … b. …` paradigm of them, and
*Typeset unnumbered tree* draws one with no number at all. Which command
you run is the whole of the decision: *Typeset example* never draws a tree,
so labelled bracketing like `[TP [DP John] [VP left]]` stays the text you
typed.

*Untypeset example* is the way back: put the cursor in a built example and
it becomes the lines it was built from again, with its number — the live
field every cross-reference points at — at the head of the first one. Edit
the text, select it, typeset it again, and it is the same example with the
same number, so **an example can be changed without breaking a single
`\ref` to it**. Any of the building commands will take the text back, so a
glossed example can come back as a tree or as a paradigm. Drawn trees come
back too: the group of shapes carries the bracket notation it was drawn
from in its alt text, since shapes have positions and not structure.
An example holding a footnote is refused, and so are typed lines holding
one: the lines have no place for a note, and the note would be deleted.
Put the footnote in the text before or after the example.

Formatting you applied by hand comes through — small caps on a Leipzig
gloss, italics, bold, superscripts — and each run is measured in the font
it will be drawn in, which matters more than it sounds: small caps are
capitals at 80% of the size, so 10–20% *wider* than the lowercase they
stand in for, and a column measured as lowercase is too narrow for them.

*Example layout…* sets the five lengths that are house style rather than
measurement: how far in the example number sits, how far from it the
sub-example letter sits, how far from that the sub-example's text sits, and
the space above and below. They belong to the document, like the styles.
The two spacings *are* the `LxExampleSpace*` styles, so changing them
restyles every example at once; the indents apply to examples built
afterwards.

Install it as a LibreOffice extension: download `linguexx-0.2.2.oxt`
from the
[latest release](https://github.com/ghschaden/pandoc-linguexx/releases/latest)
and add it in *Tools ▸ Extension Manager*, or build it from a checkout:

```
python3 tools/build_oxt.py && unopkg add dist/linguexx-0.2.2.oxt
```

or paste the source in by hand — it ships with the package, so
`linguexx2odt --print-macro` prints it.

See [`docs/macro.md`](docs/macro.md) for the details and the trade-offs.

## Writing examples in Word and OnlyOffice

Two add-ins do in Word and in OnlyOffice what the Writer macro does in
Writer. Select the lines of an example and they become a numbered example
with a live number — the same table the converter writes, the same named
styles, the same `NumEx` sequence — so a converted document, a macro
document and an add-in document hold the same kind of object. Both are one
JavaScript core under two thin layers: the core parses as the macro parses
and lays out as the converter lays out, and tests hold it to both exactly
(`plan-addins.md` says how).

- **Typeset selection.** Lines typed as for the macro: the object line,
  the gloss lines, a quoted translation last; `a.`, `b.` for sub-examples;
  a leading `*` or `?` for a judgment; `{braces}` to keep words in one
  column; `\exannot{…}` for a label in its column.
- **Typeset tree** draws syntax trees from bracket notation, as the
  macro does: `[DP [D the] [NP [N tree]]]`, `{braces}` round a label with
  spaces, `, roof` for a triangle, and `move t -> wh` under the tree for a
  movement arrow between nodes named `[DP,name=wh what]`. One tree or a
  paradigm of them (`a.`, `b.`) goes into the example table under one
  number; **Tree, no number** draws one where the brackets were. The
  command decides, never the brackets: *Typeset selection* draws nothing.
  The drawing keeps its bracket notation as alt text, so *Untypeset
  example* gives a tree back as the lines it was typed as.
- **Insert reference…** lists the document's examples; pick one and a live
  cross-reference goes in at the cursor, `(3)` — or `3` with *bare
  number*.
- **Untypeset example** turns the example the cursor is in back into its
  lines, with its number — the same field every reference points at — at
  the head of the first. Edit, select, typeset again: same example, same
  number, references intact.
- Formatting typed by hand comes through (small caps, italic, bold,
  underline, raised and lowered text, character styles) and is measured as
  drawn.
- **Example layout** sets the five lengths the Writer macro's dialog sets —
  the indent from the margin, the number and letter columns (as minimum
  widths), the space above and below — and keeps them where the macro
  does: the indents as user-defined document properties under the macro's
  names, the spacing as the `LxExampleSpace*` styles. So a document keeps
  its layout between Writer, Word and OnlyOffice. The indents apply to
  examples built afterwards; the spacing restyles every example at once.
- **The example is set in the document's face and measured for it.**
  Times-metric faces, Aptos (Word's default), Calibri, Arial, Cambria and
  Georgia have measured metrics; another face is estimated from Times's,
  and the pane says so.

### What they do not, and say so

| | Word | OnlyOffice |
|---|---|---|
| renumbering after an insertion | Word for the desktop: Ctrl+A, F9. **Word on the web never renumbers fields** and will not let an add-in do it: the new example is numbered right, and the pane says which numbers and references are stale | at once — and every other field in the document is refreshed with them, the numbers already in the file included: an example typeset into a converted document renumbered the converter's examples and references in OnlyOffice Desktop (checked 2026-10-04). Document Builder 9.4, which the test suite runs, renumbers only what was typeset since the file was opened; docx2linguexx reads the fields, so the LaTeX is right either way |
| trees | a label's width is estimated from the face's metrics, where the macro measures it by setting it: in a face nobody measured, a long label may crowd its neighbour (the pane says when the face is unmeasured) | the same; roofs and arrows are drawn as separate straight lines, since OnlyOffice's API makes preset shapes only |
| a footnote or endnote in an example, or in the lines to typeset | refused, as by the Writer macro: the typed lines have no place for a note, and going ahead would delete it. Move the footnote to the text before or after the example | the same |
| several examples in one table — a file converted before 2026-09-26 | *Untypeset* refuses it; reconvert the file (see the `.docx` row above) | does not arise: OnlyOffice keeps touching tables apart |
| a document an earlier add-in build wrote into | its `LxExampleCell` may carry Times New Roman: Styles ▸ LxExampleCell ▸ Modify ▸ the document's face | — |
| a spacing set, then set equal again | — | OnlyOffice cannot return a style to inheriting once it has its own value: both sides look right, and no longer follow a later edit of `LxExampleSpace` |
| where it has run | Word on the web. **Word for the desktop has not been tried** | OnlyOffice Desktop 9.4 |

Word on the web is slow — every question an add-in asks is a round trip —
and a click can take a few seconds; the pane disables its buttons while
Word works.

### Installing them

The OnlyOffice plugin is released; the Word add-in is not yet.

**Word release validation is pending:** the shared-gloss authoring changes
added on 2026-11-14 have **not been tested in live Word**, on the web or
desktop. Rendering, insertion, repeated Typeset/Untypeset and desktop Undo
remain unverified in Word. Automated tests use an Office.js mock and
OOXML checks; they do not establish live Word compatibility. See the
[Word acceptance checklist](WORD-TESTS-TODO.md#word-add-in-shared-gloss-authoring-2026-11-14).

**Word:** the add-in has to be served over HTTPS, and for now that is a
server on your own machine:

```
python3 tools/serve_addin.py      # https://localhost:3000, certificate made once
```

Open <https://localhost:3000/word/taskpane.html> once and accept the
certificate, then in Word: Home ▸ Add-ins ▸ More Add-ins ▸ My Add-ins ▸
*Upload My Add-in*, and choose `addin/word/manifest.xml`. A **LinguExx ▸
Examples** button appears on the Home tab. The server has to run while the
add-in is used; `--manifest-only --base URL` writes a manifest for serving
`addin/` from anywhere else.

**OnlyOffice:** download `linguexx-onlyoffice.plugin` from the
[latest release](https://github.com/ghschaden/pandoc-linguexx/releases/latest),
or build it from a checkout with `make onlyoffice` (it lands in `dist/`). In OnlyOffice Desktop, open *Plugins ▸
Plugin Manager* and install that file; **LinguExx** appears on the Plugins
tab. Installing a newer build the same way replaces the old one (tried
with OnlyOffice Desktop 9.4, the Flatpak).

The Plugin Manager needs network: it loads OnlyOffice's online store
before anything else, and without network it stays on its loading
spinner for good — measured, on a Flatpak whose network had been taken
away by an override (`flatpak override --user --share=network
org.onlyoffice.desktopeditors` gives it back). Offline, copy the folder
`dist/onlyoffice/{D71895BD-806D-4964-ACA4-0A531FE92454}/` into OnlyOffice
Desktop's user plugin folder instead and restart; for the Flatpak that is
`~/.var/app/org.onlyoffice.desktopeditors/data/onlyoffice/desktopeditors/sdkjs-plugins/`.

## The way back: `docx2linguexx` and `odt2linguexx`

A document that went to Word or Writer, and was edited there, can come
back to LaTeX:

```
docx2linguexx paper.docx -o paper.tex
odt2linguexx  paper.odt  -o paper.tex
PYTHONPATH=src python3 -m linguexx2odt.reverse paper.docx   # from a checkout
```

Every example table becomes a linguexx example again, with its tiers,
braced groups, judgments, sub-examples (both levels), translation and
`\exannot`. Every reference to an example becomes `\ref` or `\pref` with
a label. The rest of the document is pandoc's LaTeX writer, with
`\usepackage[lazy]{linguexx}` added to its template.

It is for documents whose examples this project made: the converter, the
Writer macro, or the Word and OnlyOffice add-ins. It reads the paragraph
styles they put on every cell (`LxExampleCell`, `LxTranslation`, …) and
the number and reference fields. An example someone typed with tabs,
spaces or a table of their own is not recognised and comes back as
pandoc's prose or table (plan-reverse.md, tier B, not built).

An `.odt` is first saved as `.docx` by LibreOffice, which therefore has to
be installed: pandoc's own ODT reader drops the text of every
cross-reference.

The test is the forward converter. Every test document and every document
in linguexx's own test suite is converted to `.docx` and back, and must
give the same examples, cell for cell, as the original. Six structural
cases are checked through `.odt` too.

### What it does not, and says so

| construct | what happens |
|---|---|
| labels | generated (`ex:1`, `ex:2a`); the document never had the author's. Only an example something refers to gets one |
| `\exsource` | comes back as part of the translation (`\glt`): the converter set it in the same row |
| text before a `\gll` | comes back as a braced first word with nothing beneath it, `\gll {As Cicero puts it,} magnam …`: the converter set it as that column. linguexx sets the gloss 1.65 pt further right than after free text (measured) |
| LaTeX the converter printed as source (a `tabular` inside an example, `\altg` in a `.docx`) | comes back as that text, escaped, which is what the document shows |
| a drawn tree (Writer macro, add-ins) | a `forest` tree, with `\usepackage{forest}` (and its linguistics library for a `roof`): every bare word becomes a leaf of its own, `name=` and `roof` stay, a `move a -> b` line becomes a `\draw` arrow, and `baseline` on the root puts the number level with it (measured). A notation that does not parse, or a move between nodes no one named, stays a LaTeX comment, with a warning. Converted to Writer again, the macro reads it, except a braced label with a roof (`{…},roof` for forest, `{…,roof}` for the macro) and the arrows, which it refuses and says why |
| sub-examples typed `i.`, `ii.` at the first level (the Writer macro and the add-ins accept them) | come back as typed, with `\let\Exalph\roman` in the preamble, when every paradigm in the document counts that way. linguexx's switch is document-wide, so a document mixing letters and numerals at the first level keeps the letters, with a warning |
| a sub-example marker "i." after "h." | read as the ninth letter, not as a deeper level: the table does not say which, and linguexx would print both the same |
| a glossed example with one sub-example, no translation and no judgment | read as no sub-example: nothing in the table tells the marker column from a first gloss word |
| tracked changes | read as accepted, as pandoc reads the prose |
| small capitals in an example | `\lpzg`: in an example they are gloss labels. That covers small capitals typed directly (a document made in Writer or Word, where the macro and the add-ins keep what was typed), a character style of the author's own that sets them, and the converter's `LxLeipzig`, `\textsc` in a `.docx` included. Punctuation at either end of typed small capitals stays outside: `-pst.` comes back as `-\lpzg{pst}.`. `LxLeipzig` comes back exactly as the author wrote it inside `\lpzg`. A `\textsc` converted to `.odt` keeps its own style and comes back as `\textsc`. Small capitals in the prose are pandoc's, `\textsc` |
| italic, bold typed directly in a cell | `\textit`, `\textbf` |
| the layout | not read back: linguexx sets its own widths and bands |
| the prose | pandoc's: its template loads microtype and parskip, so paragraphs are not indented and a line that opens with a quote hangs it slightly |

## Checking the renumbering

Open the output in Writer, put the cursor before an example, insert a new
one (Insert ▸ Field ▸ More Fields ▸ Variables ▸ Number range, `NumEx`),
then Tools ▸ Update ▸ Fields (F9). Every later number and every
cross-reference shifts.

## Development

```
make check                  # lint and the suite: what CI runs
make test                   # the suite alone
make lint                   # ruff over src/, tests/ and tools/
make js-test                # the add-ins' suite (Node >= 22, nothing to install)
make onlyoffice-test        # the OnlyOffice plugin's editor half, in Document Builder
LINGUEXX_UPDATE_GOLDEN=1 pytest tests/test_extract.py   # re-snapshot
python3 spikes/s1_passthrough.py   # re-run if the pandoc version changes
```

With the development dependencies installed, `python -m pytest` is enough — `pyproject.toml` sets `pythonpath = ["src"]`, so
no `PYTHONPATH` is required. Use the Python environment where you installed
`.[dev]`; install Ruff separately for linting. The corpus tests also require
a sibling `../linguexx` checkout at the target version (1.5.1). A regenerated
golden is **read before it is committed**; regenerating without reading
records whatever the code now does, bug included.

The end-to-end tests build a real `.odt`, render it headlessly, and
measure the PDF: that numbers evaluate (with every cached value corrupted
first, so echoing cannot pass), that cross-references resolve, that
glosses sit above their words, that judgment marks do not shift the text,
and that nothing overflows the margin.

They need `pandoc`, `soffice` and `pdftotext`, and their absence is a
**failure, not a skip** in a complete run. This prevents missing tools
from silently removing rendering coverage. `tests/test_tooling.py` names
what is missing, and checks that CI still installs it. To run a partial
suite deliberately:

```
LINGUEXX2ODT_ALLOW_MISSING=1 make test
```

If a rendering test seems to sit there for ever rather than fail,
suspect OpenCL: LibreOffice probes it at startup, and a broken entry in
`/etc/OpenCL/vendors` hangs the probe. `clinfo -l` hanging too confirms
it, and `SAL_DISABLE_OPENCL=1` gets the suite moving. Fixing the ICD is
the better cure — the workaround is per-run, and everything else that
uses OpenCL stays broken. It applies to `tools/run_macro_test.py` too.

`notes/findings.md` records what was measured and why each design
decision was taken — read it before revisiting one.

## Layout

```
src/linguexx2odt/
  extract.py      .tex  -> IR + residue with placeholders
  ir.py           the dataclasses the golden tests snapshot
  latexutil.py    brace/comment/verbatim-aware scanning
  emit_odt.py     IR   -> raw opendocument tables
  inline.py       LaTeX inline fragments -> ODT spans (pandoc fallback)
  styles.py       named styles, all layout constants, and the subset the
                  Writer macro must agree with
  inject.py       placeholder Paras -> raw blocks; \ref -> fields
  postprocess.py  zip surgery on the .odt pandoc produced
  cli.py
  writermacro/    the Writer macro, shipped as package data
    LinguExx.bas
tools/
  sync_macro.py      regenerate/check the constants shared with the macro
                     and the add-ins
  build_oxt.py       package the macro as a LibreOffice extension
  run_macro_test.py  drive the macro in a real LibreOffice and measure it
  addin_oracle.py    the converter's plans and .docx markup, which the
                     add-in core is held to
  serve_addin.py     serve the Word add-in on localhost over HTTPS
  build_onlyoffice.py         build the OnlyOffice plugin
  run_onlyoffice_test.mjs     run it headless in Document Builder
  measure_face.py    measure a face (Aptos) into measure.py
addin/
  core/           parse, plan, table, untypeset: shared by both add-ins
  word/           the Word add-in: OOXML, the task pane, the manifest
  onlyoffice/     the OnlyOffice plugin: builder-API commands, the panel
docs/
  macro.md        the Writer macro
  guide-fr.md     guide complet en français
```

The converter and the macro live in one repository on purpose: what they
share is a *specification* — six style names, seven layout lengths, the
`NumEx` sequence, and the geometry rules — not code. Splitting them would
make that contract implicit, and it had already started to drift.
`tools/sync_macro.py` and `tests/test_macro_sync.py` make it explicit
instead.

## License

Copyright © 2026 Gerhard Schaden.

This program is free software: you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the
Free Software Foundation, either version 3 of the License, or (at your
option) any later version. See [LICENSE](LICENSE).

Note that [linguexx](../linguexx) itself is under the LaTeX Project
Public License 1.3c — a different licence for a different kind of work.
This converter only reads linguexx documents; it includes none of the
package's code.
