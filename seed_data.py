# seed_data.py - АДАПТИРОВАННАЯ ВЕРСИЯ
from sqlmodel import Session
from database import engine
from models import *
from datetime import datetime, timedelta
import sys


def create_sample_data():
    print("=" * 60)
    print("НАПОЛНЕНИЕ БАЗЫ ДАННЫХ ТЕСТОВЫМИ ДАННЫМИ")
    print("=" * 60)

    with Session(engine) as session:
        try:
            # ========== 1. СОЗДАЕМ КЛИЕНТОВ ==========
            print("1. Создаю клиентов...")
            clients = [
                Client(
                    lastname="Иванов",
                    firstname="Иван",
                    middlename="Иванович",
                    phonenumber="+79001234567",
                    email="ivanov@example.com"
                ),
                Client(
                    lastname="Петров",
                    firstname="Петр",
                    middlename="Сергеевич",
                    phonenumber="+79007654321",
                    email="petrov@example.com"
                ),
                Client(
                    lastname="Сидорова",
                    firstname="Анна",
                    middlename="Владимировна",
                    phonenumber="+79005554433",
                    email="sidorova@example.com"
                )
            ]
            session.add_all(clients)
            session.commit()
            for client in clients:
                session.refresh(client)
            print(f"   ✅ Создано {len(clients)} клиентов")

            # ========== 2. СОЗДАЕМ АВТОМОБИЛИ ==========
            print("2. Создаю автомобили...")
            cars = [
                Car(
                    vin="1HGCM82633A123456",
                    make="Toyota",
                    model="Camry",
                    year=2020,
                    color="Черный",
                    registrationnumber="А123БВ777",
                    ownerid=clients[0].clientid
                ),
                Car(
                    vin="5YJSA1CN5DFP12345",
                    make="Tesla",
                    model="Model 3",
                    year=2022,
                    color="Красный",
                    registrationnumber="О777ОО777",
                    ownerid=clients[1].clientid
                ),
                Car(
                    vin="WBA5E5C50FD567890",
                    make="BMW",
                    model="X5",
                    year=2021,
                    color="Белый",
                    registrationnumber="У888УУ178",
                    ownerid=clients[2].clientid
                )
            ]
            session.add_all(cars)
            session.commit()
            print(f"   ✅ Создано {len(cars)} автомобилей")

            # ========== 3. СОЗДАЕМ МЕХАНИКОВ ==========
            print("3. Создаю механиков...")
            mechanics = [
                Mechanic(
                    fullname="Сидоров Алексей Владимирович",
                    specialization="Двигатель",
                    qualification=5,
                    workschedule="Пн-Пт, 9:00-18:00"
                ),
                Mechanic(
                    fullname="Козлов Дмитрий Сергеевич",
                    specialization="Электрика",
                    qualification=4,
                    workschedule="Вт-Сб, 10:00-19:00"
                ),
                Mechanic(
                    fullname="Васильев Игорь Петрович",
                    specialization="Ходовая часть",
                    qualification=5,
                    workschedule="Пн-Сб, 8:00-17:00"
                ),
                Mechanic(
                    fullname="Николаева Ольга Александровна",
                    specialization="Коробка передач",
                    qualification=4,
                    workschedule="Пн-Пт, 10:00-19:00"
                )
            ]
            session.add_all(mechanics)
            session.commit()
            for mechanic in mechanics:
                session.refresh(mechanic)
            print(f"   ✅ Создано {len(mechanics)} механиков")

            # Остальной код остается таким же, но с именами полей в нижнем регистре
            # ========== 4. СОЗДАЕМ ЗАПЧАСТИ ==========
            print("4. Создаю запчасти...")
            parts = [
                Part(name="Масляный фильтр", serialnumber="FIL-001",
                     type="Фильтр", quantity=50, price=1200.50),
                Part(name="Тормозные колодки", serialnumber="BRK-002",
                     type="Тормозная система", quantity=25, price=4500.00),
                Part(name="Воздушный фильтр", serialnumber="FIL-003",
                     type="Фильтр", quantity=30, price=800.00),
                Part(name="Аккумулятор 60Ah", serialnumber="BAT-004",
                     type="Электрика", quantity=10, price=7500.00),
                Part(name="Свечи зажигания (4 шт)", serialnumber="IGN-005",
                     type="Двигатель", quantity=40, price=2800.00),
                Part(name="Тормозная жидкость", serialnumber="FLU-006",
                     type="Жидкости", quantity=35, price=1200.00),
                Part(name="Моторное масло 5W-30", serialnumber="OIL-007",
                     type="Смазочные материалы", quantity=60, price=3500.00),
                Part(name="Ремень ГРМ", serialnumber="BEL-008",
                     type="Двигатель", quantity=15, price=5200.00)
            ]
            session.add_all(parts)
            session.commit()
            for part in parts:
                session.refresh(part)
            print(f"   ✅ Создано {len(parts)} видов запчастей")

            # ========== 5. СОЗДАЕМ РЕМОНТНЫЕ БОКСЫ ==========
            print("5. Создаю ремонтные боксы...")
            boxes = [
                RepairBox(
                    capacity=2,
                    equipment="Подъемник 2-стоечный, диагностический сканер",
                    status="free"
                ),
                RepairBox(
                    capacity=1,
                    equipment="Подъемник 4-стоечный, стенд для развала-схождения",
                    status="busy"
                ),
                RepairBox(
                    capacity=1,
                    equipment="Специальный бокс для покраски, вентиляция",
                    status="maintenance"
                )
            ]
            session.add_all(boxes)
            session.commit()
            for box in boxes:
                session.refresh(box)
            print(f"   ✅ Создано {len(boxes)} ремонтных боксов")

            # ========== 6. СОЗДАЕМ УСЛУГИ ==========
            print("6. Создаю услуги...")
            services = [
                Service(
                    name="Замена масла двигателя",
                    description="Замена моторного масла и масляного фильтра",
                    standardcost=3000.00,
                    estimatedduration=60,
                    recommendedmaterials="Моторное масло, масляный фильтр"
                ),
                Service(
                    name="Диагностика двигателя",
                    description="Компьютерная диагностика двигателя",
                    standardcost=2500.00,
                    estimatedduration=90,
                    recommendedmaterials="Диагностический сканер"
                ),
                Service(
                    name="Замена тормозных колодок",
                    description="Замена тормозных колодок на всех колесах",
                    standardcost=4000.00,
                    estimatedduration=120,
                    recommendedmaterials="Тормозные колодки, тормозная жидкость"
                ),
                Service(
                    name="Диагностика электрики",
                    description="Проверка электросистемы автомобиля",
                    standardcost=2000.00,
                    estimatedduration=60,
                    recommendedmaterials="Мультиметр, диагностический сканер"
                ),
                Service(
                    name="Замена свечей зажигания",
                    description="Замена комплекта свечей зажигания",
                    standardcost=2500.00,
                    estimatedduration=45,
                    recommendedmaterials="Свечи зажигания"
                ),
                Service(
                    name="Развал-схождение",
                    description="Регулировка углов установки колес",
                    standardcost=3500.00,
                    estimatedduration=90,
                    recommendedmaterials="Стенд развала-схождения"
                ),
                Service(
                    name="Замена ремня ГРМ",
                    description="Замена ремня ГРМ и натяжных роликов",
                    standardcost=8000.00,
                    estimatedduration=180,
                    recommendedmaterials="Ремень ГРМ, ролики натяжители"
                )
            ]
            session.add_all(services)
            session.commit()
            for service in services:
                session.refresh(service)
            print(f"   ✅ Создано {len(services)} услуг")

            # ========== 7. СОЗДАЕМ ЗАКАЗЫ НА ОБСЛУЖИВАНИЕ ==========
            print("7. Создаю заказы на обслуживание...")

            maintenance1 = Maintenance(
                carvin=cars[0].vin,
                startdate=datetime.now() - timedelta(days=2),
                plannedenddate=datetime.now() + timedelta(days=1),
                problemdescription="Стук в двигателе при холодном запуске, повышенный расход масла",
                status="in_progress",
                boxid=boxes[0].boxid,
                managernotes="Клиент просит срочно, автомобиль основной"
            )

            maintenance2 = Maintenance(
                carvin=cars[1].vin,
                startdate=datetime.now() - timedelta(days=1),
                plannedenddate=datetime.now() + timedelta(days=2),
                problemdescription="Не работает кондиционер, странные шумы в салоне",
                status="in_diagnosis",
                boxid=boxes[1].boxid,
                managernotes="Новый клиент, требует повышенного внимания"
            )

            maintenance3 = Maintenance(
                carvin=cars[2].vin,
                startdate=datetime.now() - timedelta(hours=3),
                actualenddate=datetime.now(),
                problemdescription="Плановое ТО, замена масла",
                status="completed",
                totalcost=6500.00,
                boxid=boxes[0].boxid,
                managernotes="Клиент доволен, рекомендует нас друзьям"
            )

            session.add_all([maintenance1, maintenance2, maintenance3])
            session.commit()
            for maint in [maintenance1, maintenance2, maintenance3]:
                session.refresh(maint)
            print(f"   ✅ Создано 3 заказа на обслуживание")

            print("\n" + "=" * 60)
            print("✅ ТЕСТОВЫЕ ДАННЫЕ УСПЕШНО СОЗДАНЫ!")
            print("=" * 60)

        except Exception as e:
            print(f"\n❌ ОШИБКА ПРИ СОЗДАНИИ ДАННЫХ: {e}")
            import traceback
            traceback.print_exc()
            session.rollback()
            raise


def main():
    print("🚀 Начинаю заполнение базы данных тестовыми данными...")

    try:
        # Не создаем таблицы - они уже существуют!
        create_sample_data()

        print("\n🎉 ДАННЫЕ УСПЕШНО СОЗДАНЫ!")

    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())