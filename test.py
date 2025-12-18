# test_connection_fixed.py
import os
from dotenv import load_dotenv
from sqlmodel import create_engine, text
import traceback

print("=" * 60)
print("ПРОВЕРКА ПОДКЛЮЧЕНИЯ К POSTGRESQL")
print("=" * 60)

# Загружаем .env
load_dotenv()

# Получаем URL
db_url = os.getenv("DATABASE_URL")
print(f"📡 URL подключения: {db_url}")
print("-" * 60)

if not db_url:
    print("❌ ОШИБКА: DATABASE_URL не найден в .env файле!")
    print("\nСоздайте файл .env в папке проекта с содержимым:")
    print("DATABASE_URL=postgresql://postgres:ВАШ_ПАРОЛЬ@localhost/autoservice_db")
    exit(1)

try:
    # Пробуем подключиться
    print("🔄 Пытаюсь подключиться к базе данных...")
    engine = create_engine(db_url, echo=False)

    # Используем text() для SQL выражений
    with engine.connect() as conn:
        # Тест 1: Проверка версии PostgreSQL
        print("✅ Соединение установлено")
        print("📊 Выполняю тестовый запрос...")

        result = conn.execute(text("SELECT version();"))
        version = result.scalar()
        print(f"✅ Версия PostgreSQL: {version}")

        # Тест 2: Проверка существования базы данных
        result = conn.execute(text("SELECT current_database();"))
        db_name = result.scalar()
        print(f"✅ Текущая база данных: {db_name}")

        # Тест 3: Проверка пользователя
        result = conn.execute(text("SELECT current_user;"))
        user = result.scalar()
        print(f"✅ Текущий пользователь: {user}")

        print("-" * 60)
        print("🎉 ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО!")
        print("✅ PostgreSQL работает корректно")
        print("✅ Подключение настроено правильно")

except Exception as e:
    print(f"❌ ОШИБКА ПОДКЛЮЧЕНИЯ: {type(e).__name__}")
    print(f"Сообщение: {e}")

    print("\n" + "=" * 60)
    print("🚨 ДИАГНОСТИКА И РЕШЕНИЯ:")
    print("=" * 60)

    # Анализ ошибки
    error_msg = str(e).lower()

    if "connection refused" in error_msg or "failed to connect" in error_msg:
        print("1. PostgreSQL не запущен или недоступен")
        print("   Решение: Запустите PostgreSQL:")
        print("   - Windows: net start postgresql")
        print("   - Linux: sudo systemctl start postgresql")

    elif "password authentication failed" in error_msg or "wrong password" in error_msg:
        print("1. Неправильный пароль для пользователя 'postgres'")
        print("   Решение:")
        print("   а) Проверьте пароль в pgAdmin")
        print("   б) Измените пароль в .env файле")
        print("   Пример: DATABASE_URL=postgresql://postgres:НОВЫЙ_ПАРОЛЬ@localhost/autoservice_db")

    elif "database" in error_msg and "does not exist" in error_msg:
        print("1. База данных 'autoservice_db' не существует")
        print("   Решение: Создайте базу данных:")
        print("   psql -U postgres -c 'CREATE DATABASE autoservice_db;'")

    elif "role" in error_msg and "does not exist" in error_msg:
        print("1. Пользователь 'postgres' не существует")
        print("   Решение:")
        print("   psql -U postgres -c 'CREATE USER postgres WITH PASSWORD 'пароль';'")

    else:
        print("1. Неизвестная ошибка")
        print("   Детали:")
        traceback.print_exc()

    print("\n" + "=" * 60)
    print("📋 БЫСТРАЯ ПРОВЕРКА:")
    print("=" * 60)
    print("Выполните эти команды в терминале:")
    print("\n1. Проверка запущенного PostgreSQL:")
    print("   psql --version")

    print("\n2. Проверка подключения (введите пароль когда спросит):")
    print("   psql -U postgres -h localhost -d postgres -c 'SELECT version();'")

    print("\n3. Создание базы данных (если не создана):")
    print("   psql -U postgres -h localhost -c 'CREATE DATABASE autoservice_db;'")