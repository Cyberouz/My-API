from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Car, Maintenance, MaintenanceService, UsedPart


# ==================== CLIENT ====================
class ClientBase(SQLModel):
    lastname: str = Field(max_length=50)
    firstname: str = Field(max_length=50)
    middlename: Optional[str] = Field(default=None, max_length=50)
    phonenumber: str = Field(max_length=20)
    email: Optional[str] = Field(default=None, max_length=100)


class Client(ClientBase, table=True):
    __tablename__ = "clients"

    clientid: Optional[int] = Field(default=None, primary_key=True)
    cars: List["Car"] = Relationship(back_populates="owner")


class ClientCreate(ClientBase):
    pass


class ClientRead(ClientBase):
    clientid: int


# ==================== CAR ====================
class CarBase(SQLModel):
    vin: str = Field(max_length=17)
    make: str = Field(max_length=50)
    model: str = Field(max_length=50)
    year: int
    color: Optional[str] = Field(default=None, max_length=30)
    registrationnumber: str = Field(max_length=15)
    ownerid: Optional[int] = Field(default=None, foreign_key="clients.clientid")


class Car(CarBase, table=True):
    __tablename__ = "cars"

    vin: str = Field(primary_key=True, max_length=17)
    owner: Optional[Client] = Relationship(back_populates="cars")
    maintenances: List["Maintenance"] = Relationship(back_populates="car")


class CarCreate(CarBase):
    pass


class CarRead(CarBase):
    vin: str


# ==================== MECHANIC ====================
class MechanicBase(SQLModel):
    fullname: str = Field(max_length=100)
    specialization: str = Field(max_length=100)
    qualification: int
    workschedule: str = Field(max_length=100)


class Mechanic(MechanicBase, table=True):
    __tablename__ = "mechanics"

    id: Optional[int] = Field(default=None, primary_key=True)
    maintenance_services: List["MaintenanceService"] = Relationship(back_populates="mechanic")


class MechanicCreate(MechanicBase):
    pass


class MechanicRead(MechanicBase):
    id: int


# ==================== PART ====================
class PartBase(SQLModel):
    name: str = Field(max_length=100)
    serialnumber: Optional[str] = Field(default=None, max_length=50)
    type: str = Field(max_length=50)
    quantity: int = Field(default=0)
    price: float = Field(default=0.0)


class Part(PartBase, table=True):
    __tablename__ = "parts"

    partid: Optional[int] = Field(default=None, primary_key=True)
    used_in_maintenances: List["UsedPart"] = Relationship(back_populates="part")


class PartCreate(PartBase):
    pass


class PartRead(PartBase):
    partid: int


# ==================== REPAIR BOX ====================
class RepairBoxBase(SQLModel):
    capacity: int = Field(default=1)
    equipment: str
    status: str = Field(default="free", max_length=20)


class RepairBox(RepairBoxBase, table=True):
    __tablename__ = "repairboxes"

    boxid: Optional[int] = Field(default=None, primary_key=True)
    maintenances: List["Maintenance"] = Relationship(back_populates="repair_box")


class RepairBoxCreate(RepairBoxBase):
    pass


class RepairBoxRead(RepairBoxBase):
    boxid: int


# ==================== SERVICE ====================
class ServiceBase(SQLModel):
    name: str = Field(max_length=100)
    description: str
    standardcost: float = Field(default=0.0)
    estimatedduration: int = Field(default=60)
    recommendedmaterials: Optional[str] = Field(default=None)


class Service(ServiceBase, table=True):
    __tablename__ = "services"

    serviceid: Optional[int] = Field(default=None, primary_key=True)
    maintenance_services: List["MaintenanceService"] = Relationship(back_populates="service")


class ServiceCreate(ServiceBase):
    pass


class ServiceRead(ServiceBase):
    serviceid: int


# ==================== MAINTENANCE ====================
class MaintenanceBase(SQLModel):
    carvin: Optional[str] = Field(default=None, foreign_key="cars.vin")
    startdate: datetime = Field(default_factory=datetime.now)
    plannedenddate: Optional[datetime] = None
    actualenddate: Optional[datetime] = None
    problemdescription: str
    status: str = Field(default="registered", max_length=50)
    totalcost: float = Field(default=0.0)
    boxid: Optional[int] = Field(default=None, foreign_key="repairboxes.boxid")
    managernotes: Optional[str] = Field(default=None)


class Maintenance(MaintenanceBase, table=True):
    __tablename__ = "maintenance"

    maintenanceid: Optional[int] = Field(default=None, primary_key=True)
    car: Optional[Car] = Relationship(back_populates="maintenances")
    repair_box: Optional[RepairBox] = Relationship(back_populates="maintenances")
    services: List["MaintenanceService"] = Relationship(back_populates="maintenance")
    used_parts: List["UsedPart"] = Relationship(back_populates="maintenance")


class MaintenanceCreate(MaintenanceBase):
    pass


class MaintenanceRead(MaintenanceBase):
    maintenanceid: int


# ==================== MAINTENANCE SERVICE (связующая) ====================
class MaintenanceServiceBase(SQLModel):
    mechanicid: int = Field(foreign_key="mechanics.id")
    actualduration: Optional[int] = Field(default=None)
    notes: Optional[str] = Field(default=None)


class MaintenanceService(MaintenanceServiceBase, table=True):
    __tablename__ = "maintenance_services"

    maintenanceid: int = Field(primary_key=True, foreign_key="maintenance.maintenanceid")
    serviceid: int = Field(primary_key=True, foreign_key="services.serviceid")
    maintenance: Maintenance = Relationship(back_populates="services")
    service: Service = Relationship(back_populates="maintenance_services")
    mechanic: Mechanic = Relationship(back_populates="maintenance_services")


class MaintenanceServiceCreate(MaintenanceServiceBase):
    maintenanceid: int
    serviceid: int


class MaintenanceServiceRead(MaintenanceServiceBase):
    maintenanceid: int
    serviceid: int


# ==================== USED PART (связующая) ====================
class UsedPartBase(SQLModel):
    quantityused: int = Field(default=1)
    unitpriceattime: float = Field(default=0.0)


class UsedPart(UsedPartBase, table=True):
    __tablename__ = "usedparts"

    maintenanceid: int = Field(primary_key=True, foreign_key="maintenance.maintenanceid")
    partid: int = Field(primary_key=True, foreign_key="parts.partid")
    maintenance: Maintenance = Relationship(back_populates="used_parts")
    part: Part = Relationship(back_populates="used_in_maintenances")


class UsedPartCreate(UsedPartBase):
    maintenanceid: int
    partid: int


class UsedPartRead(UsedPartBase):
    maintenanceid: int
    partid: int