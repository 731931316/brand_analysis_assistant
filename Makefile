.PHONY: backend-test backend-lint backend-format-check

backend-test:
	cd backend && pytest

backend-lint:
	cd backend && ruff check .

backend-format-check:
	cd backend && ruff format --check .

