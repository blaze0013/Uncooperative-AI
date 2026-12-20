.PHONY: dev-backend dev-frontend test
ifeq ($(OS),Windows_NT)
PYTHON := .venv/Scripts/python.exe
else
PYTHON := .venv/bin/python
endif
dev-backend:
	$(PYTHON) -m uvicorn app.main:app --app-dir backend --reload --port 8000
dev-frontend:
	cd frontend && npm run dev
test:
	$(PYTHON) -m pytest -q -p no:cacheprovider
	cd frontend && npm run build
