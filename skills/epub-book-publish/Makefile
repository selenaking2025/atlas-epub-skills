PYTHON ?= python3
PYTHONPATH ?= scripts

.PHONY: test smoke build-example validate-example clean

test:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests

smoke:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/cli.py build --input examples/manuscript/example-book.json --output /tmp/atlas-epub-book-publish-smoke.epub --output-dir /tmp/atlas-epub-book-publish-smoke
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/cli.py validate-epub --epub /tmp/atlas-epub-book-publish-smoke.epub
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/cli.py build-archive --archive-dir examples/archive --title "Archive Smoke Book" --author "Atlas Skills" --output /tmp/atlas-epub-book-publish-archive-smoke.epub --output-dir /tmp/atlas-epub-book-publish-archive-smoke --auto-preface
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/cli.py validate-epub --epub /tmp/atlas-epub-book-publish-archive-smoke.epub

build-example:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/cli.py build --input examples/manuscript/example-book.yaml --output outputs/example-book/example-book.epub --output-dir outputs/example-book

validate-example:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/cli.py validate-manuscript --input examples/manuscript/example-book.yaml

clean:
	rm -rf outputs .pytest_cache __pycache__ scripts/**/__pycache__ tests/**/__pycache__
