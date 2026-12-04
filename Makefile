PYTHON ?= python

.PHONY: selftest test clean

selftest:
	$(PYTHON) -m unittest discover -s tests -v

test: selftest

clean:
	$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
