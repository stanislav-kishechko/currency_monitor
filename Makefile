.PHONY: help build up down restart logs shell migrate makemigrations test coverage createsuperuser export update-rates clean

help:
	@echo "Currency Monitor - Makefile команди"
	@echo ""
	@echo "Доступні команди:"
	@echo "  make build           - Побудувати Docker контейнери"
	@echo "  make up              - Запустити всі сервіси"
	@echo "  make down            - Зупинити всі сервіси"
	@echo "  make restart         - Перезапустити всі сервіси"
	@echo "  make logs            - Показати логи всіх сервісів"
	@echo "  make shell           - Відкрити Django shell"
	@echo "  make migrate         - Виконати міграції"
	@echo "  make makemigrations  - Створити нові міграції"
	@echo "  make test            - Запустити тести"
	@echo "  make coverage        - Запустити тести з coverage"
	@echo "  make createsuperuser - Створити суперкористувача"
	@echo "  make export          - Експортувати валюти в CSV"
	@echo "  make update-rates    - Оновити курси валют"
	@echo "  make clean           - Видалити всі контейнери та volumes"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

shell:
	docker-compose exec web python manage.py shell

migrate:
	docker-compose exec web python manage.py migrate

makemigrations:
	docker-compose exec web python manage.py makemigrations

test:
	docker-compose exec web python manage.py test

coverage:
	docker-compose exec web coverage run --source='.' manage.py test
	docker-compose exec web coverage report
	docker-compose exec web coverage html
	@echo "HTML звіт доступний у htmlcov/index.html"

createsuperuser:
	docker-compose exec web python manage.py createsuperuser

export:
	docker-compose exec web python manage.py export_currencies
	@echo "CSV файл створено у директорії exports/"

update-rates:
	docker-compose exec web python manage.py update_rates

clean:
	docker-compose down -v
	@echo "Всі контейнери та volumes видалено"

# Додаткові корисні команди
logs-web:
	docker-compose logs -f web

logs-celery:
	docker-compose logs -f celery

logs-celery-beat:
	docker-compose logs -f celery-beat

logs-db:
	docker-compose logs -f db

ps:
	docker-compose ps

exec-web:
	docker-compose exec web bash

exec-db:
	docker-compose exec db psql -U currency_user -d currency_db

backup-db:
	docker-compose exec db pg_dump -U currency_user currency_db > backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "Backup створено"

restore-db:
	@echo "Використовуйте: cat backup_file.sql | docker-compose exec -T db psql -U currency_user -d currency_db"
