.PHONY: notebooks refresh test

notebooks:
	cd notebooks && jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=900 *.ipynb

refresh:
	MCPLAB_REFRESH=1 $(MAKE) notebooks

test:
	ruff check .
	pytest -q
