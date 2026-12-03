.PHONY: test smoke validate clean

test:
	PYTHONPATH=scripts python3 -m unittest discover -s tests

smoke:
	PYTHONPATH=scripts python3 scripts/cli.py translate-archive --archive-dir examples/archive --output-dir /tmp/atlas-batch-translator-smoke --target-lang "简体中文" --provider mock --overwrite
	PYTHONPATH=scripts python3 scripts/cli.py validate --archive-dir /tmp/atlas-batch-translator-smoke

validate: test smoke

clean:
	rm -rf outputs .pytest_cache __pycache__ scripts/**/__pycache__ tests/__pycache__
