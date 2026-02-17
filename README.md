# Currency Monitor - Система моніторингу курсів валют

## Опис проекту

Web-додаток для моніторингу курсів валют відносно гривні з використанням API Monobank. Система автоматично оновлює курси валют, зберігає історію та надає REST API для управління моніторингом.

## Технології

- **Django 4.2**
- **Django Rest Framework**
- **PostgreSQL**
- **Celery + Redis**
- **Docker & Docker Compose**
- **Swagger/OpenAPI**

## Основні функції

✅ Періодичне оновлення курсів валют (кожні 5 хвилин)
✅ REST API для управління валютами
✅ Історія курсів валют
✅ Увімкнення/вимкнення моніторингу валют
✅ Management команда для експорту CSV
✅ JWT авторизація
✅ Swagger документація
✅ Логування
✅ Тести

## Швидкий старт

### Вимоги

- Docker >= 20.10
- Docker Compose >= 2.0

### Встановлення та запуск

1. **Клонуйте репозиторій та перейдіть у директорію:**
```bash
cd currency_monitor
```

2. **Створіть файл `.env` на основі `.env.example`:**
```bash
cp .env.example .env
```

3. **Запустіть проект:**
```bash
docker-compose up -d --build
```

4. **Виконайте міграції:**
```bash
docker-compose exec web python manage.py migrate
```

5. **Створіть суперкористувача:**
```bash
docker-compose exec web python manage.py createsuperuser
```

6. **Перевірте статус:**
```bash
docker-compose ps
```

Додаток буде доступний за адресою: **http://localhost:8000**

### 📚 API Documentation
- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/

## API Endpoints

### Swagger документація
- **Swagger UI:** http://localhost:8000/api/docs/
- **ReDoc:** http://localhost:8000/api/redoc/
- **OpenAPI Schema:** http://localhost:8000/api/schema/

### Авторизація

#### Отримання токену
```bash
POST /api/auth/token/
Content-Type: application/json

{
  "username": "your_username",
  "password": "your_password"
}
```

#### Оновлення токену
```bash
POST /api/auth/token/refresh/
Content-Type: application/json

{
  "refresh": "your_refresh_token"
}
```

### Валюти

Всі запити потребують авторизації: `Authorization: Bearer <access_token>`

#### 1. Список валют з поточним курсом
```bash
GET /api/currencies/
```

#### 2. Список доступних валют для відслідковування
```bash
GET /api/currencies/available/
```

#### 3. Додати валюту для відслідковування
```bash
POST /api/currencies/
Content-Type: application/json

{
  "currency_code": "USD"
}
```

#### 4. Історія курсу валюти
```bash
GET /api/currencies/{currency_code}/history/?date_from=2024-01-01&date_to=2024-12-31
```

#### 5. Увімкнути/вимкнути моніторинг валюти
```bash
PATCH /api/currencies/{currency_code}/
Content-Type: application/json

{
  "is_active": false
}
```

## Management команди

### Експорт курсів у CSV
```bash
docker-compose exec web python manage.py export_currencies
```

Файл буде створено у директорії `exports/currencies_YYYY-MM-DD_HH-MM-SS.csv`

### Ручне оновлення курсів
```bash
docker-compose exec web python manage.py update_rates
```

## Celery Tasks

Система автоматично оновлює курси валют кожні 5 хвилин через Celery Beat.

### Перевірка статусу Celery
```bash
docker-compose exec celery celery -A config inspect active
```

### Моніторинг черги
```bash
docker-compose exec celery celery -A config inspect stats
```

## Логування

Логи зберігаються у директорії `logs/`:
- `django.log` - основні логи Django
- `celery.log` - логи Celery задач

### Переглянути логи
```bash
docker-compose logs -f web
docker-compose logs -f celery
docker-compose logs -f celery-beat
```

## Тести

### Запуск всіх тестів
```bash
docker-compose exec web python manage.py test
```

### Запуск з coverage
```bash
docker-compose exec web coverage run --source='.' manage.py test
docker-compose exec web coverage report
docker-compose exec web coverage html
```

## Структура проекту

```
currency_monitor/
├── config/                      # Налаштування Django
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py
├── currencies/                  # Основний додаток
│   ├── migrations/
│   ├── management/
│   │   └── commands/
│   │       ├── export_currencies.py
│   │       └── update_rates.py
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   ├── tasks.py
│   ├── services.py
│   └── tests.py
├── exports/                     # CSV експорти
├── logs/                        # Файли логів
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── manage.py
├── requirements.txt
└── README.md
```

## Змінні оточення

Основні змінні у файлі `.env`:

```env
# Django
DEBUG=1
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=currency_db
DB_USER=currency_user
DB_PASSWORD=currency_password
DB_HOST=db
DB_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

## Розробка

### Додати нову залежність
1. Додайте пакет у `requirements.txt`
2. Перебудуйте контейнер:
```bash
docker-compose up -d --build web
```

### Створити нові міграції
```bash
docker-compose exec web python manage.py makemigrations
docker-compose exec web python manage.py migrate
```

## Troubleshooting

### Помилка підключення до бази даних
```bash
docker-compose restart db
docker-compose exec web python manage.py migrate
```

### Celery не запускається
```bash
docker-compose restart redis
docker-compose restart celery celery-beat
```

### Очистити всі дані
```bash
docker-compose down -v
docker-compose up -d --build
docker-compose exec web python manage.py migrate
```

## API Приклади

### Приклад роботи з API (cURL)

```bash
# 1. Отримати токен
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'

# 2. Отримати список валют
curl -X GET http://localhost:8000/api/currencies/ \
  -H "Authorization: Bearer <your_token>"

# 3. Додати валюту для моніторингу
curl -X POST http://localhost:8000/api/currencies/ \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{"currency_code": "USD"}'

# 4. Історія курсу
curl -X GET "http://localhost:8000/api/currencies/USD/history/?date_from=2024-01-01&date_to=2024-12-31" \
  -H "Authorization: Bearer <your_token>"
```

