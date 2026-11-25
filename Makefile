.PHONY: up down migrate test eval run run-worker run-ui lint deploy

up:
	docker-compose -f infra/docker-compose.yml up -d

down:
	docker-compose -f infra/docker-compose.yml down

migrate:
	alembic upgrade head

test:
	pytest tests/unit/ -v --tb=short

test-all:
	pytest tests/ -v --tb=short

eval:
	python evals/run_eval.py

run:
	uvicorn onboardiq.main:app --reload --host 0.0.0.0 --port 8001

run-ui:
	streamlit run onboardiq/ui/review_app.py

lint:
	ruff check .

deploy:
	bash infra/deploy.sh
