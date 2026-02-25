.PHONY: test run docker-build docker-up docker-down

DOCKER ?= /Applications/Docker.app/Contents/Resources/bin/docker

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

run:
	PYTHONPATH=src python3 -m rts_pmf.api

docker-build:
	$(DOCKER) build -t rts-pmf-core:local .

docker-up:
	$(DOCKER) compose up --build -d

docker-down:
	$(DOCKER) compose down
