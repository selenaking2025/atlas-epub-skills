.PHONY: test smoke clean

test:
	PYTHONPATH=scripts python3 -m unittest discover -s tests

smoke:
	PYTHONPATH=scripts python3 scripts/cli.py archive --url file://$$(pwd)/examples/html/sample-article.html --output-dir /tmp/atlas-web-to-markdown-smoke --allow-file-urls --save-raw
	PYTHONPATH=scripts python3 scripts/cli.py validate --archive-dir /tmp/atlas-web-to-markdown-smoke

clean:
	rm -rf outputs .pytest_cache __pycache__ scripts/**/__pycache__ tests/**/__pycache__
