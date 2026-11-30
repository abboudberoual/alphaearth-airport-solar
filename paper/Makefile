# Build: make  (regenerates numbers.tex from results/ first)
all:
	cd .. && PYTHONPATH=src python -m aes.paper_numbers
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
clean:
	latexmk -C
