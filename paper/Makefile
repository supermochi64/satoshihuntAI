# Paper build. `make` regenerates the figure data (needs ../docs/data/candidates.json) and compiles main.pdf.
.PHONY: all data clean
all: main.pdf
data:
	python3 tools/make_figdata.py
main.pdf: main.tex refs.bib $(wildcard figures/*.tex figures/data/* tables/*.tex)
	pdflatex -interaction=nonstopmode main.tex
	bibtex main
	pdflatex -interaction=nonstopmode main.tex
	pdflatex -interaction=nonstopmode main.tex
clean:
	rm -f main.aux main.bbl main.blg main.log main.out main.toc main.lof main.lot
