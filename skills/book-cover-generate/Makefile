PYTHON ?= python3
PYTHON_FLAGS ?= -X faulthandler

.PHONY: test smoke clean

test:
	PYTHONPATH=scripts $(PYTHON) $(PYTHON_FLAGS) scripts/run_tests.py

smoke:
	@echo "Run: PYTHONPATH=scripts $(PYTHON) $(PYTHON_FLAGS) scripts/smoke.py"

clean:
	rm -rf outputs .pytest_cache
