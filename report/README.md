# "Thực tập 2" report (LaTeX)

LaTeX sources of the "Thực tập 2" report (the initial research and experiment stage of the
thesis, called Phase 1 elsewhere in this repository), organised after the faculty template:
`main.tex` at the top, front matter and chapters under `sections/`, figures under `images/`.
The report is written in Vietnamese because it is submitted to the university. Its numbers come
from experiment EXP-004 and are exploratory.

## Build

The server has no TeX Live; the report is compiled with Tectonic (`~/bin/tectonic`, version 0.15.0),
which downloads the LaTeX packages it needs on first use into `~/.cache/Tectonic`.

```bash
cd report
mkdir -p build
~/bin/tectonic --outdir build main.tex     # writes build/main.pdf
```

`build/` is git-ignored.

## Figures

The four data figures in `images/` (`study_area.pdf`, `junction_example.pdf`,
`accuracy_by_type.pdf`, `error_stages.pdf`) are generated from the frozen graph, the ward layer
and the EXP-004 run directories. Run from the repository root; matplotlib is not a project
dependency, so it is added for this command only:

```bash
uv run --with matplotlib python report/tools/make_figures.py
```

The flow diagrams are TikZ and live in the section files.

## Notes

- The engine is XeTeX, so fonts are loaded with `fontspec` by file name. The main font is
  TeX Gyre Termes (a Times New Roman equivalent with Vietnamese glyphs). To use Times New Roman
  itself, put its `.ttf` files in `report/fonts/` and change `\setmainfont` in `main.tex`.
- The bibliography uses BibTeX (`sections/ref.bib`, style `ieeetr`); `biber` is not available.
  With citations present, Tectonic 0.15 prints "internal consistency problem when checking if
  main.bbl changed" and runs six passes; the PDF is still correct.
- Page layout (A4, margins 3.5/2/3/3 cm, 13pt, 1.5 line spacing) is an assumption until the
  university's formatting rules are checked.
- The cover page shows `images/logo.png` when that file exists.
- Still to be supplied by the owner: the supervisor's academic title (`\thesissupervisor` in `main.tex`),
  and the acknowledgement text. `sections/ack.tex` and
  `sections/ins-signature.tex` are commented out in `main.tex` until then. The faculty name on
  the cover page is an assumption.
- Chapter 2 is written in `sections/related_work.tex`; the other chapters have one file per section.
