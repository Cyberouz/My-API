import os
from pathlib import Path

# Проверяем, существует ли файл .env
env_path = Path('.env')
if env_path.exists():
    print("✅ Файл .env существует")

    # Читаем содержимое
    with open('.env', 'r') as f:
        content = f.read()
        print("Содержимое файла:")
        print("-" * 40)
        print(content)
        print("-" * 40)

        # Проверяем наличие DATABASE_URL
        if 'DATABASE_URL' in content:
            print("✅ DATABASE_URL найден в файле")
        else:
            print("❌ DATABASE_URL не найден в файле")
else:
    print("❌ Файл .env не найден!")
    print("Создайте файл .env со следующим содержимым:")
    print("DATABASE_URL=postgresql://postgres:admin123@localhost/autoservice_db")