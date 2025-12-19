from fastapi import FastAPI, HTTPException, Depends, Query, Path, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import Session, select
from typing import List, Optional
from datetime import datetime, date
import sys
import os

from database import engine, get_session
from models import *
from requests1 import (
    insert_car, insert_part, insert_mechanic,
    get_available_dates_for_box, get_repair_box_for_maintenance,
    add_part_to_maintenance, check_parts_availability,
    create_maintenance_record, get_maintenance_parts_report
)

# Создаем приложение FastAPI
app = FastAPI(
    title="AutoService Management API",
    description="🚗 REST API для управления автомастерской",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== СИСТЕМНЫЕ ЭНДПОИНТЫ ====================

@app.get("/", tags=["Система"])
async def root():
    """Корневой эндпоинт"""
    return {
        "message": "Добро пожаловать в AutoService API!",
        "version": "1.0.0",
        "documentation": "/docs",
        "endpoints": {
            "clients": "/clients",
            "cars": "/cars",
            "mechanics": "/mechanics",
            "maintenance": "/maintenance",
            "parts": "/parts",
            "services": "/services",
            "boxes": "/boxes"
        }
    }


@app.get("/health", tags=["Система"])
async def health_check(session: Session = Depends(get_session)):
    """Проверка здоровья системы"""
    try:
        # Проверяем подключение к базе
        session.execute("SELECT 1")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "database": db_status
    }


# ==================== КЛИЕНТЫ ====================

@app.get("/clients", response_model=List[ClientRead], tags=["Клиенты"])
async def get_clients(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        session: Session = Depends(get_session)
):
    """Получить список клиентов"""
    statement = select(Client).offset(skip).limit(limit)
    clients = session.exec(statement).all()
    return clients


@app.post("/clients", response_model=ClientRead, status_code=status.HTTP_201_CREATED, tags=["Клиенты"])
async def create_client(client: ClientCreate, session: Session = Depends(get_session)):
    """Создать нового клиента"""
    db_client = Client(**client.dict())
    session.add(db_client)
    session.commit()
    session.refresh(db_client)
    return db_client


@app.get("/clients/{client_id}", response_model=ClientRead, tags=["Клиенты"])
async def get_client(
        client_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить клиента по ID"""
    client = session.get(Client, client_id)
    if not client:
        raise HTTPException(
            status_code=404,
            detail=f"Клиент с ID {client_id} не найден"
        )
    return client


@app.get("/clients/{client_id}/cars", response_model=List[CarRead], tags=["Клиенты"])
async def get_client_cars(
        client_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить автомобили клиента"""
    # Проверяем существование клиента
    client = session.get(Client, client_id)
    if not client:
        raise HTTPException(
            status_code=404,
            detail=f"Клиент с ID {client_id} не найден"
        )

    # Получаем автомобили клиента
    statement = select(Car).where(Car.ownerid == client_id)
    cars = session.exec(statement).all()
    return cars


# ==================== АВТОМОБИЛИ ====================

@app.get("/cars", response_model=List[CarRead], tags=["Автомобили"])
async def get_cars(
        owner_id: Optional[int] = Query(None, ge=1),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        session: Session = Depends(get_session)
):
    """Получить список автомобилей"""
    statement = select(Car)

    if owner_id:
        statement = statement.where(Car.ownerid == owner_id)

    statement = statement.offset(skip).limit(limit)
    cars = session.exec(statement).all()
    return cars


@app.post("/cars", response_model=CarRead, status_code=status.HTTP_201_CREATED, tags=["Автомобили"])
async def create_car(
        car_data: dict,
        session: Session = Depends(get_session)
):
    """Добавить автомобиль"""
    try:
        # Используем вашу функцию insert_car
        car = insert_car(session, car_data)
        return car
    except Exception as e:
        if "duplicate" in str(e).lower() or "уже существует" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail=f"Автомобиль с VIN {car_data.get('vin')} уже зарегистрирован"
            )
        raise HTTPException(
            status_code=400,
            detail=f"Ошибка при создании автомобиля: {str(e)}"
        )


@app.get("/cars/{vin}", response_model=CarRead, tags=["Автомобили"])
async def get_car_by_vin(
        vin: str = Path(..., min_length=17, max_length=17),
        session: Session = Depends(get_session)
):
    """Получить автомобиль по VIN"""
    car = session.get(Car, vin)
    if not car:
        raise HTTPException(
            status_code=404,
            detail=f"Автомобиль с VIN {vin} не найден"
        )
    return car


@app.get("/cars/owner/{owner_id}", response_model=List[CarRead], tags=["Автомобили"])
async def get_cars_by_owner(
        owner_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить автомобили владельца"""
    # Проверяем существование клиента
    client = session.get(Client, owner_id)
    if not client:
        raise HTTPException(
            status_code=404,
            detail=f"Владелец с ID {owner_id} не найден"
        )

    statement = select(Car).where(Car.ownerid == owner_id)
    cars = session.exec(statement).all()
    return cars


# ==================== ЗАПЧАСТИ ====================

@app.get("/parts", response_model=List[PartRead], tags=["Запчасти"])
async def get_parts(
        type_filter: Optional[str] = Query(None, alias="type"),
        min_price: float = Query(0.0, ge=0),
        max_price: float = Query(100000.0, ge=0),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        session: Session = Depends(get_session)
):
    """Получить список запчастей"""
    statement = select(Part).where(
        Part.price >= min_price,
        Part.price <= max_price
    )

    if type_filter:
        statement = statement.where(Part.type.ilike(f"%{type_filter}%"))

    statement = statement.offset(skip).limit(limit)
    parts = session.exec(statement).all()
    return parts


@app.post("/parts", response_model=PartRead, status_code=status.HTTP_201_CREATED, tags=["Запчасти"])
async def create_part(part: PartCreate, session: Session = Depends(get_session)):
    """Добавить запчасть на склад"""
    # Используем вашу функцию insert_part
    part_data = {
        "name": part.name,
        "serial_number": part.serialnumber,
        "type": part.type,
        "quantity": part.quantity,
        "price": part.price
    }

    db_part = insert_part(session, part_data)
    return db_part


@app.get("/parts/low-stock", tags=["Запчасти"])
async def get_low_stock_parts(
        threshold: int = Query(10, ge=1),
        session: Session = Depends(get_session)
):
    """Получить запчасти с низким запасом"""
    statement = select(Part).where(Part.quantity < threshold)
    parts = session.exec(statement).all()
    return parts


@app.post("/parts/availability", tags=["Запчасти"])
async def check_parts_availability_endpoint(
        request: dict,
        session: Session = Depends(get_session)
):
    """Проверить наличие запчастей"""
    parts_list = request.get("parts", [])
    if not parts_list:
        raise HTTPException(
            status_code=400,
            detail="Необходим список запчастей"
        )

    result = check_parts_availability(session, parts_list)
    return result


# ==================== МЕХАНИКИ ====================

@app.get("/mechanics", response_model=List[MechanicRead], tags=["Механики"])
async def get_mechanics(
        specialization: Optional[str] = Query(None),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        session: Session = Depends(get_session)
):
    """Получить список механиков"""
    statement = select(Mechanic)

    if specialization:
        statement = statement.where(Mechanic.specialization.ilike(f"%{specialization}%"))

    statement = statement.offset(skip).limit(limit)
    mechanics = session.exec(statement).all()
    return mechanics


@app.post("/mechanics", response_model=MechanicRead, status_code=status.HTTP_201_CREATED, tags=["Механики"])
async def create_mechanic(mechanic: MechanicCreate, session: Session = Depends(get_session)):
    """Добавить механика"""
    # Используем вашу функцию insert_mechanic
    mechanic_data = {
        "full_name": mechanic.fullname,
        "specialization": mechanic.specialization,
        "qualification": mechanic.qualification,
        "work_schedule": mechanic.workschedule
    }

    db_mechanic = insert_mechanic(session, mechanic_data)
    return db_mechanic


@app.get("/mechanics/{mechanic_id}", response_model=MechanicRead, tags=["Механики"])
async def get_mechanic(
        mechanic_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить механика по ID"""
    mechanic = session.get(Mechanic, mechanic_id)
    if not mechanic:
        raise HTTPException(
            status_code=404,
            detail=f"Механик с ID {mechanic_id} не найден"
        )
    return mechanic


@app.get("/mechanics/specialization/{specialization}", response_model=List[MechanicRead], tags=["Механики"])
async def get_mechanics_by_specialization(
        specialization: str,
        session: Session = Depends(get_session)
):
    """Получить механиков по специализации"""
    statement = select(Mechanic).where(Mechanic.specialization.ilike(f"%{specialization}%"))
    mechanics = session.exec(statement).all()

    if not mechanics:
        raise HTTPException(
            status_code=404,
            detail=f"Механики со специализацией '{specialization}' не найдены"
        )

    return mechanics


# ==================== УСЛУГИ ====================

@app.get("/services", response_model=List[ServiceRead], tags=["Услуги"])
async def get_services(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        session: Session = Depends(get_session)
):
    """Получить список услуг"""
    statement = select(Service).offset(skip).limit(limit)
    services = session.exec(statement).all()
    return services


@app.get("/services/{service_id}", response_model=ServiceRead, tags=["Услуги"])
async def get_service(
        service_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить услугу по ID"""
    service = session.get(Service, service_id)
    if not service:
        raise HTTPException(
            status_code=404,
            detail=f"Услуга с ID {service_id} не найдена"
        )
    return service


# ==================== ОБСЛУЖИВАНИЕ ====================

@app.get("/maintenance", tags=["Обслуживание"])
async def get_maintenance_list(
        status_filter: Optional[str] = Query(None),
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        session: Session = Depends(get_session)
):
    """Получить список обслуживаний"""
    statement = select(Maintenance)

    if status_filter:
        statement = statement.where(Maintenance.status == status_filter)

    statement = statement.offset(skip).limit(limit)
    maintenance_list = session.exec(statement).all()

    # Преобразуем в формат ответа
    result = []
    for maint in maintenance_list:
        # Получаем информацию об автомобиле
        car = session.get(Car, maint.carvin) if maint.carvin else None
        result.append({
            "maintenance_id": maint.maintenanceid,
            "car_vin": maint.carvin,
            "start_date": maint.startdate,
            "status": maint.status,
            "problem_description": maint.problemdescription,
            "assigned_box": {
                "box_id": maint.boxid,
            } if maint.boxid else None,
            "total_cost": maint.totalcost
        })

    return result


@app.post("/maintenance", status_code=status.HTTP_201_CREATED, tags=["Обслуживание"])
async def create_maintenance(
        request: dict,
        session: Session = Depends(get_session)
):
    """Создать запись обслуживания"""
    result = create_maintenance_record(session, request)

    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "Ошибка при создании обслуживания")
        )

    return result


@app.get("/maintenance/{maintenance_id}", tags=["Обслуживание"])
async def get_maintenance(
        maintenance_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить обслуживание по ID"""
    maintenance = session.get(Maintenance, maintenance_id)
    if not maintenance:
        raise HTTPException(
            status_code=404,
            detail=f"Обслуживание с ID {maintenance_id} не найдено"
        )

    # Получаем полную информацию
    car = session.get(Car, maintenance.carvin) if maintenance.carvin else None
    client = None
    if car and car.ownerid:
        client = session.get(Client, car.ownerid)

    box = session.get(RepairBox, maintenance.boxid) if maintenance.boxid else None

    # Получаем услуги
    services = []
    service_statement = select(MaintenanceService).where(
        MaintenanceService.maintenanceid == maintenance_id
    )
    maint_services = session.exec(service_statement).all()

    for ms in maint_services:
        service = session.get(Service, ms.serviceid)
        mechanic = session.get(Mechanic, ms.mechanicid)
        services.append({
            "service": {
                "serviceid": service.serviceid,
                "name": service.name,
                "description": service.description,
                "standardcost": service.standardcost
            } if service else None,
            "mechanic": {
                "id": mechanic.id,
                "fullname": mechanic.fullname,
                "specialization": mechanic.specialization
            } if mechanic else None,
            "status": "completed" if maintenance.status == "completed" else "in_progress"
        })

    # Получаем использованные запчасти
    parts_report = get_maintenance_parts_report(session, maintenance_id)

    return {
        "maintenance_id": maintenance.maintenanceid,
        "car_vin": maintenance.carvin,
        "start_date": maintenance.startdate,
        "status": maintenance.status,
        "problem_description": maintenance.problemdescription,
        "total_cost": maintenance.totalcost,
        "car": {
            "vin": car.vin,
            "make": car.make,
            "model": car.model,
            "year": car.year,
            "color": car.color,
            "registrationnumber": car.registrationnumber
        } if car else None,
        "client": {
            "clientid": client.clientid,
            "lastname": client.lastname,
            "firstname": client.firstname,
            "phonenumber": client.phonenumber
        } if client else None,
        "assigned_box": {
            "box_id": box.boxid,
            "capacity": box.capacity,
            "equipment": box.equipment,
            "status": box.status
        } if box else None,
        "services": services,
        "used_parts": parts_report.get("parts_used", []) if parts_report.get("success") else []
    }


@app.put("/maintenance/{maintenance_id}", tags=["Обслуживание"])
async def update_maintenance(
        maintenance_id: int = Path(..., ge=1),
        update_data: dict = None,
        session: Session = Depends(get_session)
):
    """Обновить обслуживание"""
    maintenance = session.get(Maintenance, maintenance_id)
    if not maintenance:
        raise HTTPException(
            status_code=404,
            detail=f"Обслуживание с ID {maintenance_id} не найдено"
        )

    if update_data:
        # Обновляем статус если указан
        if "status" in update_data:
            valid_statuses = ["in_progress", "completed", "cancelled"]
            if update_data["status"] not in valid_statuses:
                raise HTTPException(
                    status_code=400,
                    detail=f"Недопустимый статус. Допустимые: {', '.join(valid_statuses)}"
                )
            maintenance.status = update_data["status"]

            # Если статус "completed", устанавливаем дату завершения
            if update_data["status"] == "completed":
                maintenance.actualenddate = datetime.now()

        # Обновляем заметки если указаны
        if "notes" in update_data:
            maintenance.managernotes = update_data["notes"]

    session.add(maintenance)
    session.commit()
    session.refresh(maintenance)

    return {
        "message": "Обслуживание обновлено",
        "maintenance_id": maintenance.maintenanceid,
        "status": maintenance.status
    }


@app.post("/maintenance/{maintenance_id}/parts", tags=["Обслуживание"])
async def add_part_to_maintenance_endpoint(
        maintenance_id: int = Path(..., ge=1),
        part_data: dict = None,
        session: Session = Depends(get_session)
):
    """Добавить запчасть к обслуживанию"""
    if not part_data:
        raise HTTPException(
            status_code=400,
            detail="Необходимы данные о запчасти"
        )

    part_id = part_data.get("part_id")
    quantity = part_data.get("quantity", 1)

    if not part_id:
        raise HTTPException(
            status_code=400,
            detail="Необходим ID запчасти"
        )

    result = add_part_to_maintenance(session, maintenance_id, part_id, quantity)

    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "Ошибка при добавлении запчасти")
        )

    return result


@app.get("/maintenance/active", tags=["Обслуживание"])
async def get_active_maintenance(session: Session = Depends(get_session)):
    """Получить активные обслуживания"""
    statement = select(Maintenance).where(
        Maintenance.status.in_(["in_progress", "in_diagnosis", "waiting_for_parts"])
    )
    active_maintenance = session.exec(statement).all()

    result = []
    for maint in active_maintenance:
        car = session.get(Car, maint.carvin) if maint.carvin else None
        result.append({
            "maintenance_id": maint.maintenanceid,
            "car_vin": maint.carvin,
            "car_info": f"{car.make} {car.model}" if car else "Неизвестный автомобиль",
            "start_date": maint.startdate,
            "status": maint.status,
            "problem_description": maint.problemdescription[:100] + "..." if len(
                maint.problemdescription) > 100 else maint.problemdescription
        })

    return result


@app.get("/maintenance/car/{vin}", tags=["Обслуживание"])
async def get_car_maintenance_history(
        vin: str = Path(..., min_length=17, max_length=17),
        session: Session = Depends(get_session)
):
    """Получить историю обслуживания автомобиля"""
    # Проверяем существование автомобиля
    car = session.get(Car, vin)
    if not car:
        raise HTTPException(
            status_code=404,
            detail=f"Автомобиль с VIN {vin} не найден"
        )

    statement = select(Maintenance).where(Maintenance.carvin == vin).order_by(Maintenance.startdate.desc())
    maintenance_history = session.exec(statement).all()

    result = []
    for maint in maintenance_history:
        result.append({
            "maintenance_id": maint.maintenanceid,
            "start_date": maint.startdate,
            "actual_end_date": maint.actualenddate,
            "status": maint.status,
            "problem_description": maint.problemdescription,
            "total_cost": maint.totalcost
        })

    return result


# ==================== БОКСЫ ====================

@app.get("/boxes", response_model=List[RepairBoxRead], tags=["Боксы"])
async def get_boxes(
        status_filter: Optional[str] = Query(None),
        min_capacity: Optional[int] = Query(None, ge=1),
        session: Session = Depends(get_session)
):
    """Получить список боксов"""
    statement = select(RepairBox)

    if status_filter:
        statement = statement.where(RepairBox.status == status_filter)

    if min_capacity:
        statement = statement.where(RepairBox.capacity >= min_capacity)

    boxes = session.exec(statement).all()
    return boxes


@app.get("/boxes/{box_id}", response_model=RepairBoxRead, tags=["Боксы"])
async def get_box(
        box_id: int = Path(..., ge=1),
        session: Session = Depends(get_session)
):
    """Получить информацию о боксе"""
    box = session.get(RepairBox, box_id)
    if not box:
        raise HTTPException(
            status_code=404,
            detail=f"Бокс с ID {box_id} не найден"
        )
    return box


@app.get("/boxes/{box_id}/availability", tags=["Боксы"])
async def get_box_availability(
        box_id: int = Path(..., ge=1),
        days_ahead: int = Query(14, ge=1, le=30),
        session: Session = Depends(get_session)
):
    """Получить доступные даты для бокса"""
    result = get_available_dates_for_box(session, box_id, days_ahead)

    if not result.get("success"):
        raise HTTPException(
            status_code=404,
            detail=result.get("error", "Бокс не найден")
        )

    return result


if __name__ == "__main__":
    import uvicorn

    # Создаем таблицы если их нет
    from database import create_db_and_tables

    create_db_and_tables()

    # Запускаем сервер
    print("🚀 Запуск AutoService API...")
    print("📄 Документация: http://localhost:8000/docs")
    print("📄 Redoc: http://localhost:8000/redoc")

    uvicorn.run(app, host="0.0.0.0", port=8000)