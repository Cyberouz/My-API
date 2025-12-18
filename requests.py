from sqlmodel import Session, select, and_, func
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, date
from models import *
import random


# ==================== ОСНОВНЫЕ ФУНКЦИИ ПО ПРЕДМЕТНОЙ ОБЛАСТИ ====================

def insert_car(session: Session, car_data: Dict[str, Any]) -> Car:
    """
    Вставить машину в базу данных
    Соответствует процессу: "Машина у нас впервые" → добавить машину
    """
    car = Car(
        vin=car_data["vin"],
        make=car_data["make"],
        model=car_data["model"],
        year=car_data["year"],
        color=car_data.get("color"),
        registrationnumber=car_data["registration_number"],
        ownerid=car_data.get("owner_id")
    )
    session.add(car)
    session.commit()
    session.refresh(car)
    return car


def insert_part(session: Session, part_data: Dict[str, Any]) -> Part:
    """
    Вставить запчасть на склад
    Соответствует процессу: заказ запчастей
    """
    part = Part(
        name=part_data["name"],
        serialnumber=part_data.get("serial_number"),
        type=part_data["type"],
        quantity=part_data.get("quantity", 0),
        price=part_data["price"]
    )
    session.add(part)
    session.commit()
    session.refresh(part)
    return part


def insert_mechanic(session: Session, mechanic_data: Dict[str, Any]) -> Mechanic:
    """
    Вставить механика
    Соответствует процессу: механик устроился на работу
    """
    mechanic = Mechanic(
        fullname=mechanic_data["full_name"],
        specialization=mechanic_data["specialization"],
        qualification=mechanic_data.get("qualification", 1),
        workschedule=mechanic_data["work_schedule"]
    )
    session.add(mechanic)
    session.commit()
    session.refresh(mechanic)
    return mechanic


def get_available_dates_for_box(session: Session, box_id: int, days_ahead: int = 14) -> Dict[str, Any]:
    """
    Возвращать свободные даты для конкретного бокса
    Соответствует процессу: проверяет свободные даты для бокса
    """
    today = datetime.now().date()
    end_date = today + timedelta(days=days_ahead)

    # Проверяем существование бокса
    box = session.get(RepairBox, box_id)
    if not box:
        return {
            "success": False,
            "error": f"Бокс с ID {box_id} не найден"
        }

    # Получаем все занятые даты для этого бокса
    busy_dates = session.exec(
        select(Maintenance.startdate)
            .where(
            and_(
                Maintenance.boxid == box_id,
                Maintenance.startdate >= today,
                Maintenance.startdate <= end_date,
                Maintenance.status.in_(["in_progress", "in_diagnosis", "registered", "waiting_for_parts"])
            )
        )
    ).all()

    # Преобразуем в даты
    busy_dates_set = {d.date() for d in busy_dates}

    # Генерируем все даты в диапазоне
    all_dates = [today + timedelta(days=i) for i in range(days_ahead)]

    # Возвращаем свободные даты с временными слотами
    available_slots = []
    for check_date in all_dates:
        # Проверяем, не выходной ли (суббота, воскресенье)
        if check_date.weekday() >= 5:  # 5=суббота, 6=воскресенье
            continue

        # Проверяем, занята ли дата
        if check_date in busy_dates_set:
            # Дата занята
            available_slots.append({
                "date": check_date,
                "status": "busy",
                "available_slots": 0,
                "busy_slots": len([d for d in busy_dates if d.date() == check_date])
            })
        else:
            # Дата свободна - предлагаем временные слоты
            available_slots.append({
                "date": check_date,
                "status": "free",
                "available_slots": 5,  # 5 слотов по 2 часа
                "time_slots": [
                    {"start": "09:00", "end": "11:00"},
                    {"start": "11:00", "end": "13:00"},
                    {"start": "13:00", "end": "15:00"},
                    {"start": "15:00", "end": "17:00"},
                    {"start": "17:00", "end": "19:00"}
                ],
                "busy_slots": 0
            })

    return {
        "success": True,
        "box_id": box_id,
        "box_info": {
            "boxid": box.boxid,
            "capacity": box.capacity,
            "equipment": box.equipment,
            "status": box.status
        },
        "available_dates": available_slots,
        "total_free_days": len([slot for slot in available_slots if slot["status"] == "free"]),
        "period": {
            "from": today,
            "to": end_date,
            "days": days_ahead
        }
    }


def get_repair_box_for_maintenance(session: Session, maintenance_data: Dict[str, Any]) -> Optional[RepairBox]:
    """
    Запрос нужного бокса по обслуживанию
    Соответствует процессу: запрос нужного бокса
    """
    # Определяем требования к боксу на основе типа обслуживания
    problem_description = maintenance_data.get("problem_description", "").lower()
    car_type = maintenance_data.get("car_type", "").lower()
    preferred_date = maintenance_data.get("preferred_date")

    query = select(RepairBox)

    # Базовые условия: бокс должен быть свободен
    conditions = [RepairBox.status == "free"]

    # Дополнительные условия в зависимости от типа работ
    if any(word in problem_description for word in ["покраск", "краск", "лак"]):
        # Нужен покрасочный бокс
        conditions.append(RepairBox.equipment.ilike("%покраск%"))
    elif any(word in problem_description for word in ["развал", "схожден", "колес", "шины"]):
        # Нужен бокс со стендом развала-схождения
        conditions.append(RepairBox.equipment.ilike("%развал%"))
    elif "груз" in car_type or "внедорож" in car_type or "джип" in car_type:
        # Для грузовиков/внедорожников нужен бокс с большой вместимостью
        conditions.append(RepairBox.capacity >= 2)

    # Если указана предпочтительная дата, проверяем доступность бокса на эту дату
    if preferred_date:
        # Ищем боксы, которые не заняты на указанную дату
        busy_boxes_on_date = session.exec(
            select(Maintenance.boxid)
                .where(
                and_(
                    func.date(Maintenance.startdate) == preferred_date,
                    Maintenance.status.in_(["in_progress", "in_diagnosis", "registered"])
                )
            )
        ).all()

        if busy_boxes_on_date:
            conditions.append(RepairBox.boxid.notin_(busy_boxes_on_date))

    # Применяем все условия
    query = query.where(and_(*conditions))

    # Сначала пробуем найти идеально подходящий бокс
    box = session.exec(query.limit(1)).first()

    # Если не нашли, ищем любой свободный бокс
    if not box:
        box = session.exec(
            select(RepairBox)
                .where(RepairBox.status == "free")
                .limit(1)
        ).first()

    return box


def add_part_to_maintenance(session: Session, maintenance_id: int, part_id: int, quantity: int = 1) -> Dict[str, Any]:
    """
    Добавить запчасть к обслуживанию:
    1. Уменьшить количество в таблице Parts
    2. Добавить запись в таблицу UsedParts (использованные запчасти)
    3. Обновить общую стоимость обслуживания
    Соответствует процессу: выдаёт запчасти
    """
    try:
        # 1. Проверяем существование обслуживания
        maintenance = session.get(Maintenance, maintenance_id)
        if not maintenance:
            return {
                "success": False,
                "error": f"Обслуживание с ID {maintenance_id} не найдено",
                "maintenance_id": maintenance_id
            }

        # 2. Проверяем существование запчасти
        part = session.get(Part, part_id)
        if not part:
            return {
                "success": False,
                "error": f"Запчасть с ID {part_id} не найдена",
                "part_id": part_id
            }

        # 3. Проверяем доступное количество
        if part.quantity < quantity:
            return {
                "success": False,
                "error": f"Недостаточно запчастей на складе. Доступно: {part.quantity}, требуется: {quantity}",
                "available": part.quantity,
                "requested": quantity,
                "part_name": part.name
            }

        # 4. Проверяем, не добавлена ли уже эта запчасть к обслуживанию
        existing_used_part = session.exec(
            select(UsedPart)
                .where(
                and_(
                    UsedPart.maintenanceid == maintenance_id,
                    UsedPart.partid == part_id
                )
            )
        ).first()

        transaction_details = {}

        if existing_used_part:
            # Если запчасть уже добавлена, увеличиваем количество
            old_quantity = existing_used_part.quantityused
            existing_used_part.quantityused += quantity
            used_part = existing_used_part
            transaction_details["action"] = "quantity_increased"
            transaction_details["old_quantity"] = old_quantity
            transaction_details["new_quantity"] = existing_used_part.quantityused
        else:
            # Создаем новую запись в таблице UsedParts
            used_part = UsedPart(
                maintenanceid=maintenance_id,
                partid=part_id,
                quantityused=quantity,
                unitpriceattime=part.price
            )
            session.add(used_part)
            transaction_details["action"] = "new_record_created"

        # 5. Уменьшаем количество на складе
        old_stock = part.quantity
        part.quantity -= quantity
        transaction_details["stock_before"] = old_stock
        transaction_details["stock_after"] = part.quantity

        # 6. Рассчитываем стоимость добавленных запчастей
        part_cost = quantity * part.price
        old_total_cost = maintenance.totalcost or 0.0
        maintenance.totalcost = old_total_cost + part_cost
        transaction_details["part_cost"] = part_cost
        transaction_details["old_total_cost"] = old_total_cost
        transaction_details["new_total_cost"] = maintenance.totalcost

        # 7. Сохраняем все изменения
        session.add(part)
        session.add(maintenance)
        session.commit()

        # 8. Обновляем объекты после коммита
        session.refresh(used_part)
        session.refresh(part)
        session.refresh(maintenance)

        # 9. Получаем детали использованной запчасти для отчета
        used_part_details = {
            "used_part_id": f"{used_part.maintenanceid}-{used_part.partid}",
            "maintenance_id": used_part.maintenanceid,
            "part_id": used_part.partid,
            "quantity_used": used_part.quantityused,
            "unit_price": used_part.unitpriceattime,
            "total_cost": used_part.quantityused * used_part.unitpriceattime,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        return {
            "success": True,
            "message": f"Запчасть '{part.name}' добавлена к обслуживанию #{maintenance_id}",
            "used_part_record": used_part_details,
            "stock_update": {
                "part_id": part.partid,
                "part_name": part.name,
                "old_quantity": old_stock,
                "new_quantity": part.quantity,
                "quantity_used": quantity
            },
            "maintenance_update": {
                "maintenance_id": maintenance.maintenanceid,
                "old_total_cost": old_total_cost,
                "new_total_cost": maintenance.totalcost,
                "cost_added": part_cost
            },
            "transaction": transaction_details
        }

    except Exception as e:
        session.rollback()
        return {
            "success": False,
            "error": f"Ошибка при добавлении запчасти: {str(e)}",
            "maintenance_id": maintenance_id,
            "part_id": part_id
        }


def check_parts_availability(session: Session, parts_list: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Запрос наличия запчастей
    Соответствует процессу: запрос наличия запчастей
    """
    result = {
        "success": True,
        "all_available": True,
        "available_parts": [],
        "unavailable_parts": [],
        "need_to_order": [],
        "total_available_value": 0.0,
        "total_needed_value": 0.0
    }

    for part_info in parts_list:
        part_name = part_info.get("name")
        part_type = part_info.get("type")
        required_quantity = part_info.get("quantity", 1)

        # Ищем запчасть
        query = select(Part)
        if part_name:
            query = query.where(Part.name.ilike(f"%{part_name}%"))
        elif part_type:
            query = query.where(Part.type.ilike(f"%{part_type}%"))

        parts = session.exec(query).all()

        if parts:
            # Берем первую подходящую запчасть
            part = parts[0]

            if part.quantity >= required_quantity:
                result["available_parts"].append({
                    "part_id": part.partid,
                    "name": part.name,
                    "type": part.type,
                    "requested_quantity": required_quantity,
                    "available_quantity": part.quantity,
                    "price": part.price,
                    "total_value": required_quantity * part.price
                })
                result["total_available_value"] += required_quantity * part.price
            else:
                result["all_available"] = False
                result["unavailable_parts"].append({
                    "part_id": part.partid,
                    "name": part.name,
                    "type": part.type,
                    "requested_quantity": required_quantity,
                    "available_quantity": part.quantity,
                    "missing_quantity": required_quantity - part.quantity,
                    "price": part.price
                })
                result["need_to_order"].append({
                    "part_id": part.partid,
                    "name": part.name,
                    "available": part.quantity,
                    "needed": required_quantity,
                    "to_order": required_quantity - part.quantity,
                    "cost_per_unit": part.price,
                    "total_cost": (required_quantity - part.quantity) * part.price
                })
                result["total_needed_value"] += (required_quantity - part.quantity) * part.price
        else:
            result["all_available"] = False
            result["success"] = False
            result["unavailable_parts"].append({
                "requested": part_info,
                "reason": "Запчасть не найдена в каталоге"
            })
            result["need_to_order"].append({
                "name": part_name or f"Тип: {part_type}",
                "needed": required_quantity,
                "note": "Требуется заказать у поставщика"
            })

    return result


def create_maintenance_record(session: Session, maintenance_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Создать запись обслуживания
    Соответствует процессу: создает запись обслуживания
    """
    try:
        # Проверяем, есть ли уже такая машина в базе
        car = session.get(Car, maintenance_data.get("car_vin"))
        if not car:
            # Если машины нет, создаем новую запись
            car_data = maintenance_data.get("car_data", {})
            if not car_data:
                return {
                    "success": False,
                    "error": "Необходимы данные об автомобиле"
                }

            car = insert_car(session, {
                "vin": maintenance_data["car_vin"],
                "make": car_data.get("make", "Unknown"),
                "model": car_data.get("model", "Unknown"),
                "year": car_data.get("year", datetime.now().year),
                "color": car_data.get("color"),
                "registration_number": car_data.get("registration_number", ""),
                "owner_id": car_data.get("owner_id")
            })

        # Получаем подходящий бокс
        box = get_repair_box_for_maintenance(session, maintenance_data)
        if not box:
            return {
                "success": False,
                "error": "Нет свободных подходящих боксов на выбранную дату",
                "suggestion": "Попробуйте выбрать другую дату или свяжитесь с менеджером"
            }

        # Создаем запись обслуживания
        maintenance = Maintenance(
            carvin=maintenance_data["car_vin"],
            startdate=maintenance_data.get("start_date", datetime.now()),
            plannedenddate=maintenance_data.get("planned_end_date"),
            problemdescription=maintenance_data["problem_description"],
            status="registered",
            boxid=box.boxid,
            managernotes=maintenance_data.get("manager_notes")
        )

        # Бронируем бокс
        box.status = "busy"

        session.add(maintenance)
        session.add(box)
        session.commit()
        session.refresh(maintenance)
        session.refresh(box)

        return {
            "success": True,
            "maintenance": {
                "maintenance_id": maintenance.maintenanceid,
                "car_vin": maintenance.carvin,
                "start_date": maintenance.startdate.strftime("%Y-%m-%d %H:%M"),
                "status": maintenance.status,
                "problem_description": maintenance.problemdescription
            },
            "assigned_box": {
                "box_id": box.boxid,
                "equipment": box.equipment,
                "capacity": box.capacity,
                "status": box.status
            },
            "car": {
                "vin": car.vin,
                "make": car.make,
                "model": car.model,
                "year": car.year
            },
            "message": f"Запись обслуживания создана успешно. Бокс #{box.boxid} забронирован на {maintenance.startdate.strftime('%d.%m.%Y %H:%M')}"
        }

    except Exception as e:
        session.rollback()
        return {
            "success": False,
            "error": f"Ошибка при создании записи: {str(e)}"
        }


# ==================== ДОПОЛНИТЕЛЬНЫЕ ФУНКЦИИ ====================

def get_all_free_dates(session: Session, days_ahead: int = 14) -> Dict[str, Any]:
    """
    Получить свободные даты для всех боксов
    """
    today = datetime.now().date()
    end_date = today + timedelta(days=days_ahead)

    # Получаем все боксы
    all_boxes = session.exec(select(RepairBox)).all()

    result = {
        "success": True,
        "period": {"from": today, "to": end_date, "days": days_ahead},
        "total_boxes": len(all_boxes),
        "boxes_availability": []
    }

    for box in all_boxes:
        # Получаем занятые даты для этого бокса
        busy_dates = session.exec(
            select(Maintenance.startdate)
                .where(
                and_(
                    Maintenance.boxid == box.boxid,
                    Maintenance.startdate >= today,
                    Maintenance.startdate <= end_date,
                    Maintenance.status.in_(["in_progress", "in_diagnosis", "registered"])
                )
            )
        ).all()

        busy_dates_set = {d.date() for d in busy_dates}

        # Считаем свободные даты
        free_dates = []
        for i in range(days_ahead):
            check_date = today + timedelta(days=i)
            if check_date.weekday() < 5 and check_date not in busy_dates_set:
                free_dates.append(check_date)

        result["boxes_availability"].append({
            "box_id": box.boxid,
            "box_info": {
                "capacity": box.capacity,
                "equipment": box.equipment,
                "status": box.status
            },
            "free_dates": [d.strftime("%Y-%m-%d") for d in free_dates],
            "free_dates_count": len(free_dates),
            "busy_dates_count": len(busy_dates_set)
        })

    return result


def update_part_stock(session: Session, part_id: int, change_amount: int, action: str = "add") -> Dict[str, Any]:
    """
    Обновить количество запчастей на складе
    action: "add" - добавить, "remove" - убрать, "set" - установить конкретное значение
    """
    part = session.get(Part, part_id)
    if not part:
        return {
            "success": False,
            "error": f"Запчасть с ID {part_id} не найдена"
        }

    try:
        old_quantity = part.quantity

        if action == "add":
            part.quantity += change_amount
            operation = "Добавлено на склад"
        elif action == "remove":
            if part.quantity < change_amount:
                return {
                    "success": False,
                    "error": f"Недостаточно запчастей. Доступно: {part.quantity}, требуется убрать: {change_amount}"
                }
            part.quantity -= change_amount
            operation = "Убрано со склада"
        elif action == "set":
            if change_amount < 0:
                return {
                    "success": False,
                    "error": "Количество не может быть отрицательным"
                }
            part.quantity = change_amount
            operation = "Установлено новое количество"
        else:
            return {
                "success": False,
                "error": f"Неизвестное действие: {action}. Доступные: add, remove, set"
            }

        session.add(part)
        session.commit()
        session.refresh(part)

        return {
            "success": True,
            "message": f"{operation} {abs(change_amount)} единиц запчасти '{part.name}'",
            "part": {
                "part_id": part.partid,
                "name": part.name,
                "type": part.type
            },
            "stock_change": {
                "action": action,
                "change_amount": change_amount,
                "old_quantity": old_quantity,
                "new_quantity": part.quantity,
                "difference": part.quantity - old_quantity
            }
        }

    except Exception as e:
        session.rollback()
        return {
            "success": False,
            "error": f"Ошибка при обновлении склада: {str(e)}"
        }


def get_maintenance_parts_report(session: Session, maintenance_id: int) -> Dict[str, Any]:
    """
    Получить отчет по запчастям для обслуживания
    Возвращает все запчасти из таблицы UsedParts для указанного обслуживания
    """
    maintenance = session.get(Maintenance, maintenance_id)
    if not maintenance:
        return {
            "success": False,
            "error": f"Обслуживание с ID {maintenance_id} не найдено"
        }

    # Получаем все использованные запчасти из таблицы UsedParts
    used_parts = session.exec(
        select(UsedPart, Part)
            .join(Part, UsedPart.partid == Part.partid)
            .where(UsedPart.maintenanceid == maintenance_id)
    ).all()

    total_parts_cost = 0
    parts_details = []

    for used_part, part in used_parts:
        part_cost = used_part.quantityused * used_part.unitpriceattime
        total_parts_cost += part_cost

        parts_details.append({
            "used_part_id": f"{used_part.maintenanceid}-{used_part.partid}",
            "part_id": part.partid,
            "part_name": part.name,
            "part_type": part.type,
            "serial_number": part.serialnumber,
            "quantity_used": used_part.quantityused,
            "unit_price": used_part.unitpriceattime,
            "total_cost": part_cost,
            "current_stock": part.quantity  # Текущее количество на складе
        })

    return {
        "success": True,
        "maintenance_id": maintenance_id,
        "car_vin": maintenance.carvin,
        "status": maintenance.status,
        "parts_used": parts_details,
        "summary": {
            "total_parts_cost": total_parts_cost,
            "parts_count": len(parts_details),
            "unique_parts": len(set([p["part_id"] for p in parts_details])),
            "total_quantity": sum([p["quantity_used"] for p in parts_details])
        },
        "maintenance_total_cost": maintenance.totalcost
    }


def check_box_availability(session: Session, box_id: int, check_date: date) -> Dict[str, Any]:
    """
    Проверить доступность конкретного бокса на конкретную дату
    """
    box = session.get(RepairBox, box_id)
    if not box:
        return {
            "success": False,
            "available": False,
            "error": f"Бокс с ID {box_id} не найден"
        }

    # Проверяем, занят ли бокс на эту дату
    existing_maintenance = session.exec(
        select(Maintenance)
            .where(
            and_(
                Maintenance.boxid == box_id,
                func.date(Maintenance.startdate) == check_date,
                Maintenance.status.in_(["in_progress", "in_diagnosis", "registered"])
            )
        )
    ).first()

    if existing_maintenance:
        return {
            "success": True,
            "available": False,
            "box_id": box_id,
            "check_date": check_date.strftime("%Y-%m-%d"),
            "reason": "Бокс уже занят на эту дату",
            "existing_maintenance": {
                "id": existing_maintenance.maintenanceid,
                "car_vin": existing_maintenance.carvin,
                "status": existing_maintenance.status,
                "problem": existing_maintenance.problemdescription[
                           :50] + "..." if existing_maintenance.problemdescription else ""
            }
        }

    return {
        "success": True,
        "available": True,
        "box_id": box_id,
        "check_date": check_date.strftime("%Y-%m-%d"),
        "box_info": {
            "capacity": box.capacity,
            "equipment": box.equipment,
            "status": box.status
        }
    }


def get_used_parts_for_maintenance(session: Session, maintenance_id: int) -> List[Dict[str, Any]]:
    """
    Получить все записи из таблицы UsedParts для конкретного обслуживания
    """
    used_parts = session.exec(
        select(UsedPart)
            .where(UsedPart.maintenanceid == maintenance_id)
    ).all()

    result = []
    for used_part in used_parts:
        # Получаем информацию о запчасти
        part = session.get(Part, used_part.partid)
        result.append({
            "maintenance_id": used_part.maintenanceid,
            "part_id": used_part.partid,
            "part_name": part.name if part else "Неизвестная запчасть",
            "quantity_used": used_part.quantityused,
            "unit_price": used_part.unitpriceattime,
            "total_cost": used_part.quantityused * used_part.unitpriceattime,
            "is_record_in_usedparts": True  # Подтверждение, что запись есть в таблице UsedParts
        })

    return result


def add_service_to_maintenance(session: Session, maintenance_id: int, service_id: int, mechanic_id: int) -> Dict[
    str, Any]:
    """
    Добавить услугу к обслуживанию
    """
    try:
        # Проверяем существование обслуживания
        maintenance = session.get(Maintenance, maintenance_id)
        if not maintenance:
            return {
                "success": False,
                "error": f"Обслуживание с ID {maintenance_id} не найдено"
            }

        # Проверяем существование услуги
        service = session.get(Service, service_id)
        if not service:
            return {
                "success": False,
                "error": f"Услуга с ID {service_id} не найдена"
            }

        # Проверяем существование механика
        mechanic = session.get(Mechanic, mechanic_id)
        if not mechanic:
            return {
                "success": False,
                "error": f"Механик с ID {mechanic_id} не найден"
            }

        # Проверяем, не добавлена ли уже эта услуга
        existing_service = session.exec(
            select(MaintenanceService)
                .where(
                and_(
                    MaintenanceService.maintenanceid == maintenance_id,
                    MaintenanceService.serviceid == service_id
                )
            )
        ).first()

        if existing_service:
            return {
                "success": False,
                "error": f"Услуга '{service.name}' уже добавлена к этому обслуживанию"
            }

        # Создаем запись в таблице Maintenance_Services
        maint_service = MaintenanceService(
            maintenanceid=maintenance_id,
            serviceid=service_id,
            mechanicid=mechanic_id
        )

        # Обновляем общую стоимость обслуживания
        old_total_cost = maintenance.totalcost or 0.0
        maintenance.totalcost = old_total_cost + service.standardcost

        session.add(maint_service)
        session.add(maintenance)
        session.commit()
        session.refresh(maint_service)

        return {
            "success": True,
            "message": f"Услуга '{service.name}' добавлена к обслуживанию #{maintenance_id}",
            "service_assignment": {
                "maintenance_id": maint_service.maintenanceid,
                "service_id": maint_service.serviceid,
                "mechanic_id": maint_service.mechanicid,
                "service_name": service.name,
                "service_cost": service.standardcost,
                "mechanic_name": mechanic.fullname
            },
            "cost_update": {
                "old_total_cost": old_total_cost,
                "new_total_cost": maintenance.totalcost,
                "cost_added": service.standardcost
            }
        }

    except Exception as e:
        session.rollback()
        return {
            "success": False,
            "error": f"Ошибка при добавлении услуги: {str(e)}"
        }
