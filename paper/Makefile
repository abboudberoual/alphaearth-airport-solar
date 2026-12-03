# Build: make  (regenerates numbers.tex from results/ first)
all:
	cd .. && PYTHONPATH=src python -m aes.paper_numbers
	cd .. && PYTHONPATH=src python -c "from aes.figures import fig_prevalence, fig_m2_rules; fig_prevalence(); fig_m2_rules()"
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
clean:
	latexmk -C
