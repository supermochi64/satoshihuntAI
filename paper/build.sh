#!/bin/sh
# Build the paper: regenerate figure and table data, then pdflatex -> bibtex -> pdflatex -> pdflatex.
set -e
cd "$(dirname "$0")"
if [ -f ../docs/data/candidates.json ]; then python3 tools/make_figdata.py; fi
pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null || { tail -40 main.log; exit 1; }
bibtex main >/dev/null || { cat main.blg; exit 1; }
pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
grep -E "Warning|Overfull|undefined" main.log | grep -v "Font shape" || true
echo "built main.pdf"
