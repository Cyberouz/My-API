# test_api_scenarios.py
import requests
import json
import time
from datetime import datetime, timedelta
import sys

BASE_URL = "http://localhost:8000"


class APITester:
    def __init__(self):
        self.session = requests.Session()
        self.test_data = {}

    def print_header(self, title):
        """Вывод заголовка теста"""
        print("\n" + "=" * 70)
        print(f"📋 {title}")
        print("=" * 70)

    def print_step(self, step_num, description):
        """Вывод шага теста"""
        print(f"\n{step_num}. {description}")

    def request(self, method, endpoint, data=None, expected_status=200):
        """Универсальный метод для выполнения запросов"""
        url = f"{BASE_URL}{endpoint}"

        print(f"   📤 {method} {endpoint}")
        if data:
            print(f"   📦 Body: {json.dumps(data, ensure_ascii=False)[:100]}...")

        try:
            if method == "GET":
                response = self.session.get(url)
            elif method == "POST":
                response = self.session.post(url, json=data)
            elif method == "PUT":
                response = self.session.put(url, json=data)

            print(f"   📥 Status: {response.status_code}")

            if response.status_code != expected_status:
                print(f"   ❌ Ожидался статус {expected_status}, получен {response.status_code}")
                if response.text:
                    print(f"   Ошибка: {response.text[:200]}")
                return None

            if response.text:
                result = response.json()
                print(f"   ✅ Успешно")
                return result
            else:
                print(f"   ✅ Успешно (пустой ответ)")
                return {}

        except Exception as e:
            print(f"   ❌ Ошибка запроса: {e}")
            return None


# ==================== ТЕСТОВЫЕ СЦЕНАРИИ ====================

def test_scenario_1_initial_inspection():
    """Тестирование сценария 1: Первичный осмотр"""
    print("\n" + "=" * 70)
    print("🚗 СЦЕНАРИЙ 1: Первичный осмотр")
    print("=" * 70)

    tester = APITester()

    # Шаг 1: Проверка свободных дат (Менеджер проверяет свободные даты)
    tester.print_step(1, "Менеджер проверяет свободные даты для бокса")
    dates = tester.request("GET", "/boxes/1/availability?days_ahead=7")
    if not dates or not dates.get("success"):
        print("❌ Не удалось получить свободные даты")
        return False

    free_dates = [slot for slot in dates["available_dates"] if slot["status"] == "free"]
    print(f"   📅 Найдено свободных дат: {len(free_dates)}")

    if not free_dates:
        print("❌ Нет свободных дат для тестирования")
        return False

    # Шаг 2: Создание нового клиента
    tester.print_step(2, "Создание нового клиента (Клиент приходит впервые)")
    client_data = {
        "lastname": "Новиков",
        "firstname": "Алексей",
        "phonenumber": f"+7900{int(time.time())}",
        "email": f"client{int(time.time())}@example.com"
    }
    client = tester.request("POST", "/clients", client_data, 201)
    if not client:
        return False

    tester.test_data["client_id"] = client["clientid"]
    print(f"   👤 Создан клиент ID: {client['clientid']}")

    # Шаг 3: Добавление машины (если машина у нас впервые)
    tester.print_step(3, "Добавление новой машины")
    car_vin = f"TESTVIN{int(time.time())}"[:17]
    car_data = {
        "vin": car_vin,
        "make": "Toyota",
        "model": "Corolla",
        "year": 2020,
        "color": "Серебристый",
        "registration_number": f"А{int(time.time() % 10000):04d}АА777",
        "owner_id": client["clientid"]
    }
    car = tester.request("POST", "/cars", car_data, 201)
    if not car:
        return False

    tester.test_data["car_vin"] = car_vin
    print(f"   🚗 Создан автомобиль VIN: {car_vin}")

    # Шаг 4: Создание записи обслуживания
    tester.print_step(4, "Создание записи обслуживания")
    maintenance_data = {
        "car_vin": car_vin,
        "problem_description": "Стук в двигателе при холодном запуске, повышенный расход масла",
        "manager_notes": "Клиент просит срочно, автомобиль основной"
    }
    maintenance = tester.request("POST", "/maintenance", maintenance_data, 201)
    if not maintenance or not maintenance.get("success"):
        return False

    tester.test_data["maintenance_id"] = maintenance["maintenance"]["maintenance_id"]
    print(f"   🔧 Создано обслуживание ID: {maintenance['maintenance']['maintenance_id']}")
    print(f"   📦 Назначен бокс: #{maintenance['assigned_box']['box_id']}")

    # Шаг 5: Проверка, что обслуживание создано
    tester.print_step(5, "Проверка созданного обслуживания")
    maint_check = tester.request("GET", f"/maintenance/{tester.test_data['maintenance_id']}")
    if not maint_check:
        return False

    print(f"   ✅ Обслуживание успешно создано со статусом: {maint_check['status']}")
    print(f"   📋 Проблема: {maint_check['problem_description'][:50]}...")

    return True


def test_scenario_2_repair_process():
    """Тестирование сценария 2: Процесс ремонта"""
    print("\n" + "=" * 70)
    print("🔧 СЦЕНАРИЙ 2: Процесс ремонта")
    print("=" * 70)

    tester = APITester()

    # Предполагаем, что у нас уже есть созданное обслуживание
    # Создаем новое обслуживание для теста
    tester.print_step(1, "Подготовка: создание тестового обслуживания")

    # Сначала создаем клиента
    client_data = {
        "lastname": "Ремонтов",
        "firstname": "Сергей",
        "phonenumber": f"+7901{int(time.time())}",
    }
    client = tester.request("POST", "/clients", client_data, 201)
    if not client:
        print("❌ Не удалось создать клиента для теста")
        return False

    # Создаем автомобиль
    car_vin = f"REPAIRVIN{int(time.time())}"[:17]
    car_data = {
        "vin": car_vin,
        "make": "BMW",
        "model": "X5",
        "year": 2021,
        "color": "Черный",
        "registration_number": f"В{int(time.time() % 10000):04d}ВВ777",
        "owner_id": client["clientid"]
    }
    car = tester.request("POST", "/cars", car_data, 201)
    if not car:
        return False

    # Создаем обслуживание
    maintenance_data = {
        "car_vin": car_vin,
        "problem_description": "Не работает кондиционер, странные шумы в салоне",
        "manager_notes": "Новый клиент, требует повышенного внимания"
    }
    maintenance = tester.request("POST", "/maintenance", maintenance_data, 201)
    if not maintenance or not maintenance.get("success"):
        return False

    maintenance_id = maintenance["maintenance"]["maintenance_id"]
    box_id = maintenance["assigned_box"]["box_id"]

    print(f"   🚗 Автомобиль: {car['make']} {car['model']} (VIN: {car_vin})")
    print(f"   🔧 Обслуживание ID: {maintenance_id}")
    print(f"   📦 Бокс: #{box_id}")

    # Шаг 2: Запрос на наличие запчастей
    tester.print_step(2, "Запрос наличия запчастей (Ремонтники проверяют склад)")
    parts_check = {
        "parts": [
            {"name": "Масляный фильтр", "quantity": 2},
            {"name": "Тормозные колодки", "quantity": 1},
            {"name": "Воздушный фильтр", "quantity": 1}
        ]
    }
    availability = tester.request("POST", "/parts/availability", parts_check)
    if not availability:
        return False

    print(f"   📊 Результат проверки:")
    print(f"   • Все доступно: {'Да' if availability['all_available'] else 'Нет'}")
    print(f"   • Доступно: {len(availability['available_parts'])} видов")
    print(f"   • Недоступно: {len(availability['unavailable_parts'])} видов")

    # Шаг 3: Добавление запчастей к обслуживанию
    tester.print_step(3, "Добавление запчастей к обслуживанию (выдача запчастей)")

    # Сначала получим ID запчастей
    parts_list = tester.request("GET", "/parts?limit=5")
    if not parts_list or len(parts_list) == 0:
        print("❌ Нет запчастей для тестирования")
        return False

    # Добавляем первую доступную запчасть
    part_id = parts_list[0]["partid"]
    add_part_data = {
        "part_id": part_id,
        "quantity": 2
    }

    add_result = tester.request("POST", f"/maintenance/{maintenance_id}/parts", add_part_data)
    if not add_result or not add_result.get("success"):
        print("❌ Не удалось добавить запчасть")
        return False

    print(f"   ✅ Запчасть добавлена:")
    print(f"   • ID запчасти: {part_id}")
    print(f"   • Количество: {add_result['used_part_record']['quantity_used']} шт.")
    print(f"   • Стоимость: {add_result['used_part_record']['total_cost']} руб.")
    print(f"   • Остаток на складе: {add_result['stock_update']['new_quantity']} шт.")

    # Шаг 4: Обновление статуса обслуживания
    tester.print_step(4, "Обновление статуса обслуживания (завершение работ)")
    update_data = {
        "status": "completed",
        "notes": "Ремонт выполнен успешно. Кондиционер отремонтирован, шумы устранены."
    }

    update_result = tester.request("PUT", f"/maintenance/{maintenance_id}", update_data)
    if not update_result:
        return False

    print(f"   ✅ Статус обновлен: {update_result['status']}")
    print(f"   📝 Заметки: {update_data['notes'][:50]}...")

    # Шаг 5: Проверка итоговой стоимости
    tester.print_step(5, "Проверка итоговой стоимости обслуживания")
    final_check = tester.request("GET", f"/maintenance/{maintenance_id}")
    if final_check:
        print(f"   💰 Итоговая стоимость: {final_check.get('total_cost', 0)} руб.")

    return True


def test_scenario_3_mechanic_onboarding():
    """Тестирование сценария 3: Устройство механика на работу"""
    print("\n" + "=" * 70)
    print("👨‍🔧 СЦЕНАРИЙ 3: Устройство механика на работу")
    print("=" * 70)

    tester = APITester()

    # Шаг 1: Получение текущего списка механиков
    tester.print_step(1, "Получение текущего списка механиков")
    mechanics_before = tester.request("GET", "/mechanics")
    if mechanics_before is None:
        return False

    print(f"   📊 Текущее количество механиков: {len(mechanics_before)}")

    # Шаг 2: Добавление нового механика
    tester.print_step(2, "Добавление нового механика (устройство на работу)")
    timestamp = int(time.time())
    mechanic_data = {
        "fullname": f"Новый Механик {timestamp}",
        "specialization": "Электрика",
        "qualification": 4,
        "workschedule": "Пн-Пт, 8:00-17:00"
    }

    new_mechanic = tester.request("POST", "/mechanics", mechanic_data, 201)
    if not new_mechanic:
        return False

    mechanic_id = new_mechanic["id"]
    print(f"   👨‍🔧 Новый механик добавлен:")
    print(f"   • ID: {mechanic_id}")
    print(f"   • ФИО: {new_mechanic['fullname']}")
    print(f"   • Специализация: {new_mechanic['specialization']}")
    print(f"   • Квалификация: {new_mechanic['qualification']} разряд")

    # Шаг 3: Проверка, что механик добавлен
    tester.print_step(3, "Проверка добавленного механика")
    mechanic_check = tester.request("GET", f"/mechanics/{mechanic_id}")
    if not mechanic_check:
        return False

    print(f"   ✅ Механик найден в системе")
    print(f"   📅 График работы: {mechanic_check['workschedule']}")

    # Шаг 4: Проверка общего количества механиков
    tester.print_step(4, "Проверка общего количества механиков после добавления")
    mechanics_after = tester.request("GET", "/mechanics")
    if mechanics_after is None:
        return False

    print(f"   📊 Количество механиков после добавления: {len(mechanics_after)}")
    print(f"   📈 Добавлен 1 механик (было {len(mechanics_before)}, стало {len(mechanics_after)})")

    # Шаг 5: Проверка механиков по специализации
    tester.print_step(5, "Проверка механиков по специализации 'Электрика'")
    electric_mechanics = tester.request("GET", "/mechanics/specialization/Электрика")
    if electric_mechanics:
        print(f"   🔌 Механиков по специализации 'Электрика': {len(electric_mechanics)}")
        # Проверяем, что наш новый механик есть в списке
        new_mechanic_in_list = any(m["id"] == mechanic_id for m in electric_mechanics)
        if new_mechanic_in_list:
            print(f"   ✅ Новый механик есть в списке специалистов по электрике")
        else:
            print(f"   ❌ Новый механик не найден в списке")

    return True


def test_scenario_4_complete_flow():
    """Тестирование сценария 4: Полный цикл от приема до выдачи"""
    print("\n" + "=" * 70)
    print("🔄 СЦЕНАРИЙ 4: Полный цикл от приема до выдачи автомобиля")
    print("=" * 70)

    tester = APITester()
    test_results = {}

    # Часть 1: Прием автомобиля (Первичный осмотр)
    tester.print_step("1.1", "Прием автомобиля клиентом")

    # Создаем клиента
    client_data = {
        "lastname": "Полныйциклов",
        "firstname": "Иван",
        "phonenumber": f"+7902{int(time.time())}",
        "email": f"fullcycle{int(time.time())}@example.com"
    }
    client = tester.request("POST", "/clients", client_data, 201)
    if not client:
        return False

    client_id = client["clientid"]
    test_results["client"] = client
    print(f"   👤 Клиент создан: {client['lastname']} {client['firstname']} (ID: {client_id})")

    # Добавляем автомобиль
    car_vin = f"FULLCYCLE{int(time.time())}"[:17]
    car_data = {
        "vin": car_vin,
        "make": "Honda",
        "model": "Accord",
        "year": 2019,
        "color": "Синий",
        "registration_number": f"С{int(time.time() % 10000):04d}СС777",
        "owner_id": client_id
    }
    car = tester.request("POST", "/cars", car_data, 201)
    if not car:
        return False

    test_results["car"] = car
    print(f"   🚗 Автомобиль добавлен: {car['make']} {car['model']} (VIN: {car_vin})")

    # Создаем обслуживание
    maintenance_data = {
        "car_vin": car_vin,
        "problem_description": "Полный техосмотр и замена расходников",
        "manager_notes": "Комплексное обслуживание, клиент хочет полную диагностику"
    }
    maintenance = tester.request("POST", "/maintenance", maintenance_data, 201)
    if not maintenance or not maintenance.get("success"):
        return False

    maintenance_id = maintenance["maintenance"]["maintenance_id"]
    test_results["maintenance"] = maintenance
    print(f"   🔧 Обслуживание создано: ID {maintenance_id}")
    print(f"   📦 Назначен бокс: #{maintenance['assigned_box']['box_id']}")

    # Часть 2: Диагностика и ремонт
    tester.print_step("2.1", "Диагностика и запрос запчастей")

    # Проверяем наличие запчастей
    parts_needed = {
        "parts": [
            {"name": "Масляный фильтр", "quantity": 1},
            {"name": "Тормозные колодки", "quantity": 4},
            {"name": "Свечи зажигания", "quantity": 4}
        ]
    }
    parts_availability = tester.request("POST", "/parts/availability", parts_needed)
    if parts_availability:
        print(f"   📊 Наличие запчастей:")
        print(f"   • Все доступно: {parts_availability['all_available']}")

        if not parts_availability['all_available']:
            print(f"   ⚠️  Недостающие запчасти:")
            for part in parts_availability['unavailable_parts']:
                print(f"     - {part.get('name', 'Неизвестно')}: не хватает {part.get('missing_quantity', 0)} шт.")

    # Часть 3: Добавление услуг к обслуживанию
    tester.print_step("3.1", "Добавление услуг к обслуживанию")

    # Получаем список доступных услуг
    services = tester.request("GET", "/services?limit=3")
    if services and len(services) > 0:
        print(f"   🛠️  Доступные услуги: {len(services)}")
        for i, service in enumerate(services[:2], 1):
            print(f"   {i}. {service['name']} - {service['standardcost']} руб.")

    # Часть 4: Добавление запчастей к обслуживанию
    tester.print_step("4.1", "Добавление использованных запчастей")

    # Получаем список запчастей
    parts = tester.request("GET", "/parts?limit=3")
    if parts and len(parts) > 0:
        for part in parts[:2]:
            part_data = {
                "part_id": part["partid"],
                "quantity": 1
            }
            add_result = tester.request("POST", f"/maintenance/{maintenance_id}/parts", part_data)
            if add_result and add_result.get("success"):
                print(
                    f"   ✅ Добавлена запчасть: {part['name']} - {add_result['used_part_record']['quantity_used']} шт.")

    # Часть 5: Завершение работ
    tester.print_step("5.1", "Завершение работ и расчет стоимости")

    # Обновляем статус обслуживания
    update_data = {
        "status": "completed",
        "notes": "Работы завершены успешно. Все системы проверены, расходники заменены."
    }

    update_result = tester.request("PUT", f"/maintenance/{maintenance_id}", update_data)
    if update_result:
        print(f"   ✅ Обслуживание завершено со статусом: {update_result['status']}")

    # Проверяем итоговую информацию
    final_info = tester.request("GET", f"/maintenance/{maintenance_id}")
    if final_info:
        print(f"   📊 Итоговая информация:")
        print(f"   • Статус: {final_info.get('status', 'неизвестно')}")
        print(f"   • Общая стоимость: {final_info.get('total_cost', 0)} руб.")
        print(
            f"   • Автомобиль: {final_info.get('car', {}).get('make', '')} {final_info.get('car', {}).get('model', '')}")

        if final_info.get('used_parts'):
            print(f"   • Использовано запчастей: {len(final_info['used_parts'])} видов")

    # Часть 6: История обслуживания автомобиля
    tester.print_step("6.1", "Проверка истории обслуживания автомобиля")
    history = tester.request("GET", f"/maintenance/car/{car_vin}")
    if history:
        print(f"   📜 История обслуживания автомобиля: {len(history)} записей")
        for record in history[:3]:  # Показываем первые 3 записи
            print(f"   • {record.get('start_date', '')[:10]}: {record.get('problem_description', '')[:30]}...")

    return True


def test_api_health():
    """Проверка здоровья API"""
    print("\n" + "=" * 70)
    print("🏥 ПРОВЕРКА ЗДОРОВЬЯ API")
    print("=" * 70)

    tester = APITester()

    # Проверка корневого эндпоинта
    print("1. Проверка доступности API...")
    root = tester.request("GET", "/")
    if not root:
        print("❌ API недоступно!")
        return False

    print(f"   ✅ API доступно. Версия: {root.get('version', 'неизвестно')}")
    print(f"   📋 Сообщение: {root.get('message', '')}")

    # Проверка здоровья системы
    print("\n2. Проверка здоровья системы...")
    health = tester.request("GET", "/health")
    if not health:
        print("❌ Не удалось проверить здоровье системы")
        return False

    print(f"   ✅ Статус системы: {health.get('status', 'неизвестно')}")
    print(f"   ✅ База данных: {health.get('database', 'неизвестно')}")

    return True


def run_all_tests():
    """Запуск всех тестов"""
    print("🚀 ЗАПУСК ТЕСТИРОВАНИЯ API ПО СЦЕНАРИЯМ ИЗ ДИАГРАММ")
    print("=" * 70)

    # Проверяем, что API доступно
    if not test_api_health():
        print("\n❌ API недоступно! Убедитесь, что сервер запущен:")
        print("   python main.py")
        return False

    test_results = {}

    # Запускаем тесты по сценариям
    scenarios = [
        ("Сценарий 1: Первичный осмотр", test_scenario_1_initial_inspection),
        ("Сценарий 2: Процесс ремонта", test_scenario_2_repair_process),
        ("Сценарий 3: Устройство механика", test_scenario_3_mechanic_onboarding),
        ("Сценарий 4: Полный цикл", test_scenario_4_complete_flow),
    ]

    successful_tests = 0

    for scenario_name, test_func in scenarios:
        try:
            print(f"\n▶️  Запуск: {scenario_name}")
            success = test_func()
            test_results[scenario_name] = success

            if success:
                print(f"✅ {scenario_name} - УСПЕШНО")
                successful_tests += 1
            else:
                print(f"❌ {scenario_name} - ПРОВАЛ")
        except Exception as e:
            print(f"⚠️  {scenario_name} - ОШИБКА: {e}")
            test_results[scenario_name] = False

    # Итоговый отчет
    print("\n" + "=" * 70)
    print("📊 ИТОГОВЫЙ ОТЧЕТ")
    print("=" * 70)

    total_tests = len(scenarios)
    print(f"\nВсего тестов: {total_tests}")
    print(f"Успешно: {successful_tests}")
    print(f"Провалено: {total_tests - successful_tests}")

    print("\nДетали по тестам:")
    for scenario_name, success in test_results.items():
        status = "✅ Успешно" if success else "❌ Провал"
        print(f"  {status} - {scenario_name}")

    success_rate = (successful_tests / total_tests * 100) if total_tests > 0 else 0
    print(f"\n📈 Общая успешность: {success_rate:.1f}%")

    if successful_tests == total_tests:
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
    else:
        print(f"\n⚠️  ПРОБЛЕМЫ В {total_tests - successful_tests} ТЕСТАХ")

    return successful_tests == total_tests


def quick_test():
    """Быстрый тест основных функций"""
    print("⚡ БЫСТРЫЙ ТЕСТ ОСНОВНЫХ ФУНКЦИЙ")
    print("=" * 70)

    tester = APITester()

    tests = [
        ("Проверка здоровья", "GET", "/health"),
        ("Получение клиентов", "GET", "/clients?limit=3"),
        ("Получение автомобилей", "GET", "/cars?limit=3"),
        ("Получение запчастей", "GET", "/parts?limit=3"),
        ("Получение механиков", "GET", "/mechanics?limit=3"),
        ("Получение боксов", "GET", "/boxes"),
        ("Проверка доступности бокса", "GET", "/boxes/1/availability?days_ahead=3"),
    ]

    all_success = True
    for test_name, method, endpoint in tests:
        print(f"\n🔍 {test_name}...")
        result = tester.request(method, endpoint)
        if result is None:
            all_success = False

    return all_success


if __name__ == "__main__":
    print("🧪 ТЕСТИРОВАНИЕ API АВТОМАСТЕРСКОЙ")
    print("=" * 70)
    print("Выберите режим тестирования:")
    print("1. Полное тестирование всех сценариев")
    print("2. Быстрый тест основных функций")
    print("3. Запустить конкретный сценарий")

    try:
        choice = input("\nВведите номер (1-3): ").strip()

        if choice == "1":
            success = run_all_tests()
            sys.exit(0 if success else 1)
        elif choice == "2":
            success = quick_test()
            if success:
                print("\n✅ Быстрый тест пройден успешно!")
            else:
                print("\n❌ Быстрый тест не пройден")
            sys.exit(0 if success else 1)
        elif choice == "3":
            print("\nВыберите сценарий:")
            print("1. Первичный осмотр")
            print("2. Процесс ремонта")
            print("3. Устройство механика")
            print("4. Полный цикл")

            scenario_choice = input("\nВведите номер сценария: ").strip()

            scenario_map = {
                "1": ("Первичный осмотр", test_scenario_1_initial_inspection),
                "2": ("Процесс ремонта", test_scenario_2_repair_process),
                "3": ("Устройство механика", test_scenario_3_mechanic_onboarding),
                "4": ("Полный цикл", test_scenario_4_complete_flow),
            }

            if scenario_choice in scenario_map:
                scenario_name, test_func = scenario_map[scenario_choice]
                print(f"\n▶️  Запуск: {scenario_name}")
                success = test_func()
                if success:
                    print(f"\n✅ {scenario_name} - УСПЕШНО")
                else:
                    print(f"\n❌ {scenario_name} - ПРОВАЛ")
                sys.exit(0 if success else 1)
            else:
                print("❌ Неверный выбор сценария")
                sys.exit(1)
        else:
            print("❌ Неверный выбор")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⏹️  Тестирование прервано пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)