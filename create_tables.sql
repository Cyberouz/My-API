-- create_tables.sql
CREATE TABLE IF NOT EXISTS Clients (
    ClientID SERIAL PRIMARY KEY,
    LastName VARCHAR(50) NOT NULL,
    FirstName VARCHAR(50) NOT NULL,
    MiddleName VARCHAR(50),
    PhoneNumber VARCHAR(20) NOT NULL,
    Email VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS Cars (
    VIN VARCHAR(17) PRIMARY KEY,
    Make VARCHAR(50) NOT NULL,
    Model VARCHAR(50) NOT NULL,
    Year INTEGER NOT NULL,
    Color VARCHAR(30),
    RegistrationNumber VARCHAR(15) NOT NULL UNIQUE,
    OwnerID INTEGER REFERENCES Clients(ClientID)
);

CREATE TABLE IF NOT EXISTS Mechanics (
    ID SERIAL PRIMARY KEY,
    FullName VARCHAR(100) NOT NULL,
    Specialization VARCHAR(100) NOT NULL,
    Qualification INTEGER CHECK (Qualification BETWEEN 1 AND 6),
    WorkSchedule VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS Parts (
    PartID SERIAL PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    SerialNumber VARCHAR(50),
    Type VARCHAR(50) NOT NULL,
    Quantity INTEGER DEFAULT 0 CHECK (Quantity >= 0),
    Price DECIMAL(10,2) CHECK (Price >= 0)
);

CREATE TABLE IF NOT EXISTS RepairBoxes (
    BoxID SERIAL PRIMARY KEY,
    Capacity INTEGER DEFAULT 1 CHECK (Capacity > 0),
    Equipment TEXT,
    Status VARCHAR(20) DEFAULT 'free'
);

CREATE TABLE IF NOT EXISTS Services (
    ServiceID SERIAL PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Description TEXT,
    StandardCost DECIMAL(10,2) CHECK (StandardCost >= 0),
    EstimatedDuration INTEGER,  -- в минутах
    RecommendedMaterials TEXT
);

CREATE TABLE IF NOT EXISTS Maintenance (
    MaintenanceID SERIAL PRIMARY KEY,
    CarVIN VARCHAR(17) REFERENCES Cars(VIN),
    StartDate TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PlannedEndDate TIMESTAMP,
    ActualEndDate TIMESTAMP,
    ProblemDescription TEXT NOT NULL,
    Status VARCHAR(50) DEFAULT 'registered',
    TotalCost DECIMAL(12,2) DEFAULT 0.0,
    BoxID INTEGER REFERENCES RepairBoxes(BoxID),
    ManagerNotes TEXT
);

CREATE TABLE IF NOT EXISTS Maintenance_Services (
    MaintenanceID INTEGER REFERENCES Maintenance(MaintenanceID),
    ServiceID INTEGER REFERENCES Services(ServiceID),
    MechanicID INTEGER REFERENCES Mechanics(ID),
    ActualDuration INTEGER,
    Notes TEXT,
    PRIMARY KEY (MaintenanceID, ServiceID)
);

CREATE TABLE IF NOT EXISTS UsedParts (
    MaintenanceID INTEGER REFERENCES Maintenance(MaintenanceID),
    PartID INTEGER REFERENCES Parts(PartID),
    QuantityUsed INTEGER CHECK (QuantityUsed > 0),
    UnitPriceAtTime DECIMAL(10,2),
    PRIMARY KEY (MaintenanceID, PartID)
);