.PHONY: dev up up-backend down build logs ps migrate migrate-data seed seed-templates seed-admin seed-consultant test test-backend test-frontend

SOURCE_DATABASE_URL ?= sqlite:////app/scholario.db

dev:
	docker compose up --build

up:
	docker compose up -d --build

# Backend only. Use this when the frontend runs on the host with `npm run dev`:
# publishing the frontend container on port 3000 would otherwise conflict.
up-backend:
	docker compose up -d backend

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

ps:
	docker compose ps

# Migrations and template seeding run automatically when the backend starts,
# so `migrate` is only needed for manual re-runs.
migrate:
	docker compose exec -T backend python -m alembic upgrade head

# One-time copy of the legacy SQLite database into PostgreSQL. Defaults to the
# bundled /app/scholario.db; override with SOURCE_DATABASE_URL=sqlite:////path/to/file.db
migrate-data:
	docker compose exec -T -e SOURCE_DATABASE_URL=$(SOURCE_DATABASE_URL) backend python -m scripts.migrate_sqlite_to_postgres

seed: migrate
	docker compose exec -T backend python -m scripts.import_csv --file /data/fully_formated_scholarships.csv --country-map /data/university_country_map.csv

seed-templates:
	docker compose exec -T backend python -m scripts.seed_templates

# Usage: make seed-admin EMAIL=admin@scholario.ai PASSWORD=your-password
seed-admin:
	docker compose exec -T backend python -m scripts.create_admin --email $(EMAIL) --password $(PASSWORD)

# Usage: make seed-consultant EMAIL=partner@example.com PASSWORD=your-password NAME="Partner Name"
seed-consultant:
	docker compose exec -T backend python -m scripts.create_consultant --email $(EMAIL) --password $(PASSWORD) --name "$(NAME)"

reset-admin-password:
	docker compose exec backend python -m scripts.reset_user_password

test: test-backend test-frontend

test-backend:
	docker compose exec -T backend python -m ruff check app scripts alembic
	docker compose exec -T backend python -m pytest --cov=app.services --cov-fail-under=80

test-frontend:
	docker compose run --rm --no-deps frontend npm run lint
	docker compose run --rm --no-deps frontend npm run build