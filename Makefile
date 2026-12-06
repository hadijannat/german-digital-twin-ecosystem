PYTHON ?= python3

.PHONY: all validate build check-urls self-test compile help

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

all: validate build ## Validate all data files and rebuild citations, CSV exports, and viz bundle

compile: ## Byte-compile all Python scripts to check for syntax errors
	$(PYTHON) -m py_compile scripts/*.py

validate: ## Validate data/*.json against schemas/*.schema.json and check referential integrity
	$(PYTHON) scripts/validate.py

build: ## Generate citations (BibTeX, CSL-JSON, REFERENCES.md), CSV exports, and viz/data-bundle.js
	$(PYTHON) scripts/generate_citations.py
	$(PYTHON) scripts/export_csv.py
	$(PYTHON) scripts/build_viz_data.py

check-urls: ## Validate datasets and audit HTTP reachability of all referenced URLs
	$(PYTHON) scripts/validate.py --check-urls

self-test: compile ## Run built-in fixture self-tests for validate.py and generators
	$(PYTHON) scripts/validate.py --self-test
