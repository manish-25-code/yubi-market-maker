.PHONY: install test run docker-build docker-run clean
install:
	python -m pip install -r requirements-dev.txt -e .
test:
	python -m pytest -q
run:
	./run_all.sh
docker-build:
	docker build -t yubi-market-maker .
docker-run:
	docker run --rm -v "$(PWD)/reports:/app/reports" yubi-market-maker
clean:
	rm -rf .pytest_cache build *.egg-info src/*.egg-info && find . -name __pycache__ -type d -prune -exec rm -rf {} +
