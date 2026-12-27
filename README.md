# Планер групповой поездки

## Подключение к базе
PostgreSQL 14 или новее.
База planner, кодировка UTF-8, локаль ru_RU.UTF-8.
Хост localhost, порт 5432.
DATABASE_URL=postgres://postgres:пароль@localhost:5432/planner

## Как создать таблицы
Файл логическое-моделирование.sql создаёт базу, девять таблиц и заполняет учебные строки.
Его выполняют, подключившись к базе postgres:

    psql -h localhost -U postgres -d postgres -f логическое-моделирование.sql

Повторный запуск стирает базу planner и собирает её заново.

## Как запустить приложение

    python -m venv .venv
    source .venv/bin/activate        (Windows: .venv\Scripts\activate)
    pip install -r requirements.txt
    export DATABASE_URL=postgres://postgres:пароль@localhost:5432/planner
    flask --app app run

В Windows вместо export: $env:DATABASE_URL="postgres://..."
Приложение открывается по адресу http://127.0.0.1:5000
