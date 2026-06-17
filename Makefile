.PHONY: dev stop migrate test lint

dev:
	docker compose up -d
	@echo "Waiting for services..."
	@sleep 3
	@echo "Services ready. Run: uvicorn src.main:app --reload"

stop:
	docker compose down

migrate:
	alembic upgrade head

test:
	pytest tests/ -v --tb=short

lint:
	ruff check src/

clean:
	docker compose down -v