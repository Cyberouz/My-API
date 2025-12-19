# test_requests_all.py
from sqlmodel import Session
from database import engine
import requests1
from datetime import datetime, timedelta, date
import sys


def print_header(title: str):
    """Вывод заголовка теста"""
    print("\n" + "=" * 60)
    print(f"🧪 ТЕСТ: {title}")
    print("=" * 60)


def test_insert_car():
    """Тестирование вставки машины"""
    print_header("ВСТАВКА МАШИНЫ")

    with Session(engine) as session:
        try:
            # Тест 1: Вставка новой машины
            car_data = {
                "vin": "TESTVIN0000012345",
                "make": "Toyota",
                "model": "Corolla",
                "year": 2022,
                "color": "Серебристый",
                "registration_number": "А001АА777",
                "owner_id": 1  # Предполагаем, что клиент с ID 1 существует
            }

            car = requests1.insert_car(session, car_data)
            print(f"✅ Машина создана:")
            print(f"   • VIN: {car.vin}")
            print(f"   • Марка/модель: {car.make} {car.model}")
            print(f"   • Год: {car.year}")
            print(f"   • Цвет: {car.color}")
            print(f"   • Рег. номер: {car.registrationnumber}")

            # Тест 2: Попытка вставить машину с тем же VIN (должна быть ошибка)
            try:
                duplicate_car = requests1.insert_car(session, car_data)
                print("❌ ОШИБКА: Дубликат VIN должен вызывать ошибку!")
            except Exception as e:
                print(f"✅ Корректная ошибка при дублировании VIN: {str(e)[:100]}...")

            return car

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def test_insert_part():
    """Тестирование вставки запчасти"""
    print_header("ВСТАВКА ЗАПЧАСТИ")

    with Session(engine) as session:
        try:
            # Тест 1: Вставка новой запчасти
            part_data = {
                "name": "Тормозные колодки Brembo",
                "serial_number": "BRK-BREM-001",
                "type": "Тормозная система",
                "quantity": 25,
                "price": 6500.00
            }

            part = requests1.insert_part(session, part_data)
            print(f"✅ Запчасть создана:")
            print(f"   • Название: {part.name}")
            print(f"   • Тип: {part.type}")
            print(f"   • Количество: {part.quantity} шт.")
            print(f"   • Цена: {part.price} руб.")
            print(f"   • Артикул: {part.serialnumber}")

            # Тест 2: Вставка запчасти без артикула
            part_data2 = {
                "name": "Масляный фильтр Mann",
                "type": "Фильтр",
                "quantity": 40,
                "price": 850.50
            }

            part2 = requests1.insert_part(session, part_data2)
            print(f"✅ Запчасть без артикула создана: {part2.name}")

            return [part, part2]

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def test_insert_mechanic():
    """Тестирование вставки механика"""
    print_header("ВСТАВКА МЕХАНИКА")

    with Session(engine) as session:
        try:
            # Тест 1: Вставка нового механика
            mechanic_data = {
                "full_name": "Петров Сергей Иванович",
                "specialization": "Ходовая часть",
                "qualification": 5,
                "work_schedule": "Пн-Сб, 8:00-17:00"
            }

            mechanic = requests1.insert_mechanic(session, mechanic_data)
            print(f"✅ Механик создан:")
            print(f"   • ФИО: {mechanic.fullname}")
            print(f"   • Специализация: {mechanic.specialization}")
            print(f"   • Квалификация: {mechanic.qualification} разряд")
            print(f"   • График: {mechanic.workschedule}")

            # Тест 2: Механик с минимальной квалификацией
            mechanic_data2 = {
                "full_name": "Сидорова Мария Петровна",
                "specialization": "Электрика",
                "qualification": 3,
                "work_schedule": "Пн-Пт, 10:00-19:00"
            }

            mechanic2 = requests1.insert_mechanic(session, mechanic_data2)
            print(f"✅ Второй механик создан: {mechanic2.fullname}")

            return [mechanic, mechanic2]

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def test_get_available_dates():
    """Тестирование получения свободных дат для бокса"""
    print_header("СВОБОДНЫЕ ДАТЫ ДЛЯ БОКСА")

    with Session(engine) as session:
        try:
            # Сначала создадим тестовый бокс
            from models import RepairBox
            test_box = RepairBox(
                capacity=2,
                equipment="Тестовый бокс для проверки дат",
                status="free"
            )
            session.add(test_box)
            session.commit()
            session.refresh(test_box)

            print(f"📦 Создан тестовый бокс ID: {test_box.boxid}")

            # Тест 1: Получение свободных дат для нового бокса
            availability = requests1.get_available_dates_for_box(
                session,
                box_id=test_box.boxid,
                days_ahead=10
            )

            if availability["success"]:
                print(f"✅ Данные получены:")
                print(f"   • Бокс: {availability['box_info']['equipment']}")
                print(f"   • Свободных дней: {availability['total_free_days']}")
                print(f"   • Период: {availability['period']['from']} - {availability['period']['to']}")

                # Покажем первые 3 свободные даты
                free_dates = [slot for slot in availability['available_dates'] if slot['status'] == 'free']
                if free_dates:
                    print(f"   📅 Примеры свободных дат:")
                    for i, slot in enumerate(free_dates[:3], 1):
                        print(f"      {i}. {slot['date'].strftime('%d.%m.%Y (%A)')} - {slot['available_slots']} слотов")
                else:
                    print("   ⚠️  Нет свободных дат")
            else:
                print(f"❌ Ошибка: {availability['error']}")

            # Тест 2: Проверка несуществующего бокса
            invalid_result = requests1.get_available_dates_for_box(session, box_id=9999)
            if not invalid_result["success"]:
                print(f"✅ Корректная ошибка для несуществующего бокса: {invalid_result['error']}")

            return test_box

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def test_check_parts_availability():
    """Тестирование проверки наличия запчастей"""
    print_header("ПРОВЕРКА НАЛИЧИЯ ЗАПЧАСТЕЙ")

    with Session(engine) as session:
        try:
            # Сначала создадим тестовые запчасти
            parts_to_create = [
                {"name": "Тестовый фильтр", "type": "Фильтр", "quantity": 5, "price": 1000},
                {"name": "Тестовые колодки", "type": "Тормоза", "quantity": 2, "price": 3000}
            ]

            created_parts = []
            for part_data in parts_to_create:
                part = requests1.insert_part(session, part_data)
                created_parts.append(part)
                print(f"   Создана запчасть: {part.name} - {part.quantity} шт.")

            # Тест 1: Проверка наличия доступных запчастей
            print("\n🔍 Тест 1: Проверка наличия (все доступно)")
            parts_list = [
                {"name": "Тестовый фильтр", "quantity": 3},
                {"name": "Тестовые колодки", "quantity": 1}
            ]

            result1 = requests1.check_parts_availability(session, parts_list)

            if result1["success"]:
                print(f"✅ Результат: {'Все доступно' if result1['all_available'] else 'Не все доступно'}")
                print(f"   • Доступно: {len(result1['available_parts'])} видов")
                print(f"   • Общая стоимость доступного: {result1['total_available_value']} руб.")

                for part in result1['available_parts']:
                    print(f"   ✓ {part['name']}: {part['requested_quantity']}/{part['available_quantity']} шт.")

            # Тест 2: Проверка при недостатке
            print("\n🔍 Тест 2: Проверка при недостатке")
            parts_list2 = [
                {"name": "Тестовый фильтр", "quantity": 10},  # Нужно 10, есть 5
                {"name": "Тестовые колодки", "quantity": 1}
            ]

            result2 = requests1.check_parts_availability(session, parts_list2)

            if not result2["all_available"]:
                print(f"✅ Корректно обнаружен недостаток")
                print(f"   • Недоступно: {len(result2['unavailable_parts'])} видов")
                print(f"   • Нужно заказать: {len(result2['need_to_order'])} видов")

                for item in result2['need_to_order']:
                    print(f"   ✗ {item['name']}: нужно {item['to_order']} шт.")

            # Тест 3: Проверка несуществующей запчасти
            print("\n🔍 Тест 3: Проверка несуществующей запчасти")
            parts_list3 = [
                {"name": "Несуществующая запчасть", "quantity": 5}
            ]

            result3 = requests1.check_parts_availability(session, parts_list3)

            if not result3["all_available"]:
                print(f"✅ Корректно обнаружена отсутствующая запчасть")
                print(f"   • Причина: {result3['unavailable_parts'][0]['reason']}")

            return created_parts

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def test_create_maintenance():
    """Тестирование создания записи обслуживания"""
    print_header("СОЗДАНИЕ ЗАПИСИ ОБСЛУЖИВАНИЯ")

    with Session(engine) as session:
        try:
            # Создаем тестовые данные
            car = test_insert_car()
            if not car:
                print("❌ Не удалось создать машину для теста")
                return None

            # Тест 1: Создание обслуживания для существующей машины
            print("\n🔧 Тест 1: Обслуживание существующей машины")
            maintenance_data1 = {
                "car_vin": car.vin,
                "problem_description": "Замена масла и диагностика",
                "start_date": datetime.now() + timedelta(days=1),
                "planned_end_date": datetime.now() + timedelta(days=2),
                "manager_notes": "Клиент просит сделать срочно"
            }

            result1 = requests1.create_maintenance_record(session, maintenance_data1)

            if result1["success"]:
                print(f"✅ Обслуживание создано:")
                print(f"   • ID: {result1['maintenance']['maintenance_id']}")
                print(f"   • Машина: {result1['car']['make']} {result1['car']['model']}")
                print(f"   • Проблема: {result1['maintenance']['problem_description'][:50]}...")
                print(f"   • Бокс: #{result1['assigned_box']['box_id']}")
                print(f"   • Сообщение: {result1['message']}")

                maintenance_id = result1["maintenance"]["maintenance_id"]
            else:
                print(f"❌ Ошибка: {result1['error']}")
                return None

            # Тест 2: Создание обслуживания для новой машины
            print("\n🔧 Тест 2: Обслуживание новой машины")
            maintenance_data2 = {
                "car_vin": "NEWCAR12345678901",
                "car_data": {
                    "make": "Honda",
                    "model": "Civic",
                    "year": 2021,
                    "color": "Красный",
                    "registration_number": "В777ВВ777"
                },
                "problem_description": "Первый техосмотр после покупки",
                "preferred_date": date.today() + timedelta(days=3)
            }

            result2 = requests1.create_maintenance_record(session, maintenance_data2)

            if result2["success"]:
                print(f"✅ Обслуживание для новой машины создано:")
                print(f"   • Новая машина: {result2['car']['make']} {result2['car']['model']}")
                print(f"   • VIN: {result2['car']['vin']}")
                print(f"   • Бокс: #{result2['assigned_box']['box_id']}")
            else:
                print(f"⚠️  Предупреждение: {result2.get('error', 'Неизвестная ошибка')}")

            return maintenance_id if 'maintenance_id' in locals() else None

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def test_add_part_to_maintenance():
    """Тестирование добавления запчасти к обслуживанию"""
    print_header("ДОБАВЛЕНИЕ ЗАПЧАСТИ К ОБСЛУЖИВАНИЮ")

    with Session(engine) as session:
        try:
            # Создаем тестовые данные
            maintenance_id = test_create_maintenance()
            if not maintenance_id:
                print("❌ Не удалось создать обслуживание для теста")
                return None

            part = test_insert_part()
            if not part:
                print("❌ Не удалось создать запчасть для теста")
                return None

            part = part[0]  # Берем первую запчасть

            print(f"\n🛠️  Тест с обслуживанием #{maintenance_id}, запчасть #{part.partid}")

            # Тест 1: Добавление доступной запчасти
            print("\n📦 Тест 1: Добавление доступной запчасти")
            result1 = requests1.add_part_to_maintenance(
                session,
                maintenance_id=maintenance_id,
                part_id=part.partid,
                quantity=2
            )

            if result1["success"]:
                print(f"✅ Запчасть добавлена успешно!")
                print(f"   📋 Запись в UsedParts: {result1['used_part_record']['used_part_id']}")
                print(f"   🔢 Количество: {result1['used_part_record']['quantity_used']} шт.")
                print(f"   💰 Стоимость: {result1['used_part_record']['total_cost']} руб.")
                print(f"   📦 На складе осталось: {result1['stock_update']['new_quantity']} шт.")
                print(f"   💵 Общая стоимость обслуживания: {result1['maintenance_update']['new_total_cost']} руб.")
            else:
                print(f"❌ Ошибка: {result1['error']}")

            # Тест 2: Добавление той же запчасти (увеличение количества)
            print("\n📦 Тест 2: Добавление той же запчасти (увеличение количества)")
            result2 = requests1.add_part_to_maintenance(
                session,
                maintenance_id=maintenance_id,
                part_id=part.partid,
                quantity=1
            )

            if result2["success"]:
                print(f"✅ Количество увеличено!")
                print(f"   🔢 Теперь всего: {result2['used_part_record']['quantity_used']} шт.")
                print(f"   📦 На складе осталось: {result2['stock_update']['new_quantity']} шт.")
            else:
                print(f"❌ Ошибка: {result2['error']}")

            # Тест 3: Попытка добавить больше, чем есть на складе
            print("\n📦 Тест 3: Попытка добавить больше, чем есть на складе")
            result3 = requests1.add_part_to_maintenance(
                session,
                maintenance_id=maintenance_id,
                part_id=part.partid,
                quantity=100  # Очевидно больше, чем есть
            )

            if not result3["success"]:
                print(f"✅ Корректная ошибка при недостатке: {result3['error']}")

            # Тест 4: Проверка отчета по использованным запчастям
            print("\n📊 Тест 4: Отчет по использованным запчастям")
            report = requests1.get_maintenance_parts_report(session, maintenance_id)

            if report["success"]:
                print(f"✅ Отчет получен:")
                print(f"   • Всего запчастей: {report['summary']['parts_count']}")
                print(f"   • Уникальных: {report['summary']['unique_parts']}")
                print(f"   • Общее количество: {report['summary']['total_quantity']} шт.")
                print(f"   • Общая стоимость: {report['summary']['total_parts_cost']} руб.")

                if report["parts_used"]:
                    print(f"   📋 Список запчастей:")
                    for i, part_item in enumerate(report["parts_used"], 1):
                        print(
                            f"      {i}. {part_item['part_name']}: {part_item['quantity_used']} шт. × {part_item['unit_price']} руб.")

            return result1["success"] if result1["success"] else False

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False


def test_get_repair_box():
    """Тестирование подбора бокса"""
    print_header("ПОДБОР БОКСА ДЛЯ ОБСЛУЖИВАНИЯ")

    with Session(engine) as session:
        try:
            # Создаем тестовые боксы с разным оборудованием
            from models import RepairBox

            boxes_data = [
                {"capacity": 1, "equipment": "Обычный бокс с подъемником", "status": "free"},
                {"capacity": 2, "equipment": "Бокс для покраски с вентиляцией", "status": "free"},
                {"capacity": 1, "equipment": "Бокс со стендом развала-схождения", "status": "free"},
                {"capacity": 3, "equipment": "Бокс для грузовиков", "status": "free"}
            ]

            test_boxes = []
            for box_data in boxes_data:
                box = RepairBox(**box_data)
                session.add(box)
                test_boxes.append(box)

            session.commit()
            for box in test_boxes:
                session.refresh(box)

            print(f"✅ Создано {len(test_boxes)} тестовых боксов")

            # Тест 1: Подбор бокса для покраски
            print("\n🎨 Тест 1: Бокс для покраски")
            maintenance_data1 = {
                "problem_description": "Покраска бампера после ДТП",
                "car_type": "легковой"
            }

            box1 = requests1.get_repair_box_for_maintenance(session, maintenance_data1)
            if box1:
                print(f"✅ Подобран бокс #{box1.boxid}: {box1.equipment[:40]}...")
            else:
                print("❌ Не найден подходящий бокс")

            # Тест 2: Подбор бокса для развала-схождения
            print("\n🔧 Тест 2: Бокс для развала-схождения")
            maintenance_data2 = {
                "problem_description": "Регулировка развала-схождения колес",
                "car_type": "внедорожник"
            }

            box2 = requests1.get_repair_box_for_maintenance(session, maintenance_data2)
            if box2:
                print(f"✅ Подобран бокс #{box2.boxid}: {box2.equipment[:40]}...")
            else:
                print("❌ Не найден подходящий бокс")

            # Тест 3: Подбор бокса для грузовика
            print("\n🚛 Тест 3: Бокс для грузовика")
            maintenance_data3 = {
                "problem_description": "Ремонт двигателя",
                "car_type": "грузовой"
            }

            box3 = requests1.get_repair_box_for_maintenance(session, maintenance_data3)
            if box3:
                print(f"✅ Подобран бокс #{box3.boxid} (вместимость: {box3.capacity}): {box3.equipment[:40]}...")
            else:
                print("❌ Не найден подходящий бокс")

            # Тест 4: Подбор с указанием даты
            print("\n📅 Тест 4: Подбор с учетом даты")
            test_date = date.today() + timedelta(days=1)

            # Создаем обслуживание на эту дату в первом боксе
            from models import Maintenance, Car
            test_car = Car(
                vin="TESTFORBOX12345",
                make="Test",
                model="Car",
                year=2020,
                registrationnumber="TEST123"
            )
            session.add(test_car)
            session.commit()

            test_maint = Maintenance(
                carvin=test_car.vin,
                startdate=datetime.combine(test_date, datetime.min.time()),
                problemdescription="Тестовое обслуживание",
                status="registered",
                boxid=test_boxes[0].boxid
            )
            session.add(test_maint)
            session.commit()

            maintenance_data4 = {
                "problem_description": "Обычный ремонт",
                "preferred_date": test_date
            }

            box4 = requests1.get_repair_box_for_maintenance(session, maintenance_data4)
            if box4 and box4.boxid != test_boxes[0].boxid:
                print(f"✅ Корректно избегнут занятый бокс #{test_boxes[0].boxid}")
                print(f"   Подобран альтернативный бокс #{box4.boxid}")
            else:
                print("⚠️  Возможно занятый бокс был подобран")

            return test_boxes

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None


def run_all_tests():
    """Запуск всех тестов"""
    print("🚀 ЗАПУСК ПОЛНОГО ТЕСТИРОВАНИЯ ЗАПРОСОВ")
    print("=" * 60)

    results = {
        "insert_car": False,
        "insert_part": False,
        "insert_mechanic": False,
        "get_available_dates": False,
        "check_parts_availability": False,
        "create_maintenance": False,
        "add_part_to_maintenance": False,
        "get_repair_box": False
    }

    try:
        # Тестируем по порядку
        car = test_insert_car()
        results["insert_car"] = car is not None

        part = test_insert_part()
        results["insert_part"] = part is not None

        mechanic = test_insert_mechanic()
        results["insert_mechanic"] = mechanic is not None

        dates_test = test_get_available_dates()
        results["get_available_dates"] = dates_test is not None

        availability_test = test_check_parts_availability()
        results["check_parts_availability"] = availability_test is not None

        maintenance_test = test_create_maintenance()
        results["create_maintenance"] = maintenance_test is not None

        add_part_test = test_add_part_to_maintenance()
        results["add_part_to_maintenance"] = add_part_test

        box_test = test_get_repair_box()
        results["get_repair_box"] = box_test is not None

        # Итоговый отчет
        print("\n" + "=" * 60)
        print("📊 ИТОГОВЫЙ ОТЧЕТ ПО ТЕСТИРОВАНИЮ")
        print("=" * 60)

        passed = sum(1 for result in results.values() if result)
        total = len(results)

        print(f"\n✅ ПРОЙДЕНО: {passed}/{total}")
        print(f"📈 УСПЕШНОСТЬ: {(passed / total * 100):.1f}%")

        print("\n📋 ДЕТАЛИ:")
        for test_name, result in results.items():
            status = "✅" if result else "❌"
            print(f"   {status} {test_name}")

        if passed == total:
            print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        else:
            print(f"\n⚠️  ПРОБЛЕМЫ В {total - passed} ТЕСТАХ")

        return passed == total

    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return False


def quick_test():
    """Быстрый тест основных функций"""
    print_header("БЫСТРЫЙ ТЕСТ ОСНОВНЫХ ФУНКЦИЙ")

    with Session(engine) as session:
        try:
            print("1. 📝 Создание тестовых данных...")

            # Создаем минимальный набор данных
            from models import Car, Part, RepairBox

            # Машина
            car = Car(
                vin="QUICKTESTVIN123",
                make="QuickTest",
                model="Car",
                year=2023,
                registrationnumber="QT001"
            )
            session.add(car)

            # Запчасть
            part = Part(
                name="Быстрая тестовая запчасть",
                type="Тест",
                quantity=10,
                price=1000
            )
            session.add(part)

            # Бокс
            box = RepairBox(
                capacity=1,
                equipment="Быстрый тестовый бокс",
                status="free"
            )
            session.add(box)

            session.commit()
            session.refresh(car)
            session.refresh(part)
            session.refresh(box)

            print(f"   ✅ Создана машина: {car.vin}")
            print(f"   ✅ Создана запчасть: {part.name}")
            print(f"   ✅ Создан бокс: #{box.boxid}")

            print("\n2. 🔍 Тест доступности дат...")
            dates = requests1.get_available_dates_for_box(session, box.boxid, 5)
            if dates["success"]:
                print(f"   ✅ Свободных дней: {dates['total_free_days']}")

            print("\n3. 📦 Тест наличия запчастей...")
            availability = requests1.check_parts_availability(session, [
                {"name": part.name, "quantity": 3}
            ])
            print(f"   ✅ Все доступно: {availability['all_available']}")

            print("\n4. 🔧 Тест создания обслуживания...")
            maintenance = requests1.create_maintenance_record(session, {
                "car_vin": car.vin,
                "problem_description": "Быстрый тест"
            })
            if maintenance["success"]:
                print(f"   ✅ Обслуживание создано: ID {maintenance['maintenance']['maintenance_id']}")

                # Тест добавления запчасти
                print("\n5. 📤 Тест добавления запчасти...")
                add_result = requests1.add_part_to_maintenance(
                    session,
                    maintenance["maintenance"]["maintenance_id"],
                    part.partid,
                    2
                )
                if add_result["success"]:
                    print(f"   ✅ Запчасть добавлена")
                    print(f"   📋 Запись в UsedParts создана")
                    print(f"   📦 На складе осталось: {add_result['stock_update']['new_quantity']} шт.")
                else:
                    print(f"   ❌ Ошибка: {add_result.get('error')}")

            print("\n" + "=" * 60)
            print("✅ БЫСТРЫЙ ТЕСТ ЗАВЕРШЕН")

            return True

        except Exception as e:
            print(f"❌ Ошибка в быстром тесте: {e}")
            return False


if __name__ == "__main__":
    print("🧪 ТЕСТИРОВАНИЕ ЗАПРОСОВ ДЛЯ АВТОМАСТЕРСКОЙ")
    print("Выберите режим тестирования:")
    print("1. Полное тестирование всех запросов")
    print("2. Быстрый тест основных функций")
    print("3. Тестирование конкретной функции")

    try:
        choice = input("\nВведите номер (1-3): ").strip()

        if choice == "1":
            success = run_all_tests()
            sys.exit(0 if success else 1)
        elif choice == "2":
            success = quick_test()
            sys.exit(0 if success else 1)
        elif choice == "3":
            print("\nВыберите функцию для тестирования:")
            print("1. test_insert_car()")
            print("2. test_insert_part()")
            print("3. test_insert_mechanic()")
            print("4. test_get_available_dates()")
            print("5. test_check_parts_availability()")
            print("6. test_create_maintenance()")
            print("7. test_add_part_to_maintenance()")
            print("8. test_get_repair_box()")

            func_choice = input("\nВведите номер функции: ").strip()

            func_map = {
                "1": test_insert_car,
                "2": test_insert_part,
                "3": test_insert_mechanic,
                "4": test_get_available_dates,
                "5": test_check_parts_availability,
                "6": test_create_maintenance,
                "7": test_add_part_to_maintenance,
                "8": test_get_repair_box
            }

            if func_choice in func_map:
                with Session(engine) as session:
                    func_map[func_choice]()
            else:
                print("❌ Неверный выбор")
        else:
            print("❌ Неверный выбор")

    except KeyboardInterrupt:
        print("\n\n⏹️  Тестирование прервано пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)