.PHONY: test demo benchmark generate-data frontend-build

test:
	python -m pytest

demo:
	python scripts/run_demo.py

benchmark:
	python scripts/run_benchmark.py

generate-data:
	python datasets/generator/generate.py --transactions 100000 --seed 42

frontend-build:
	cd frontend && npm run build
