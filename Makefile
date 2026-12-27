BLOOD ?= blood
COMPILER := $(abspath $(shell command -v $(BLOOD)))
export BLOOD_JOBS ?= 2

.PHONY: check lint test example reference outside installed

check: lint test example

lint:
	$(BLOOD) check .
	$(BLOOD) lint .
	cd example && $(COMPILER) check .

test:
	$(BLOOD) test . --timeout 120

example:
	mkdir -p .build
	cd example && $(COMPILER) build example.main --dev -o ../.build/example
	.build/example > .build/picture.txt
	diff -u example/expected.txt .build/picture.txt
	cat .build/picture.txt

reference:
	python3 -B scripts/reference.py

outside installed:
	./scripts/consumer.sh "$@" "$(BLOOD)"
