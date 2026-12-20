.PHONY: dev-backend dev-frontend test
dev-backend:
	python -m uvicorn app.main:app --app-dir backend --reload --port 8000
dev-frontend:
	cd frontend && npm run dev
test:
	python -m pytest -q
	cd frontend && npm run build
