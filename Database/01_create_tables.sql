-- =====================================================================
-- VaxTrack | DCOMP 114 Database Systems | Group 4, BIT1102
-- 01  CREATE DATABASE AND TABLES
-- Run order: 01 -> 02 -> 03 -> 04 -> 05 (queries) -> 06 (tests)   or:  psql -f run_all.sql
-- ---------------------------------------------------------------------
-- Create the database once (from the postgres database, not inside this script):
--   CREATE DATABASE "VaxTrack_Project_Group4_BIT1102";
-- then connect:  psql -U postgres -d VaxTrack_Project_Group4_BIT1102
-- =====================================================================

-- ---------- Reference tables ----------
CREATE TABLE district (
    district_id SERIAL PRIMARY KEY,
    name        VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE facility (
    facility_id SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    district_id INT NOT NULL REFERENCES district(district_id)
);

CREATE TABLE health_worker (
    worker_id   SERIAL PRIMARY KEY,
    first_name  VARCHAR(50) NOT NULL,
    last_name   VARCHAR(50) NOT NULL,
    role        VARCHAR(30) NOT NULL CHECK (role IN ('Nurse','Doctor','Vaccinator','Midwife')),
    facility_id INT NOT NULL REFERENCES facility(facility_id)
);

CREATE TABLE vaccine (
    vaccine_id     SERIAL PRIMARY KEY,
    name           VARCHAR(60) NOT NULL UNIQUE,
    manufacturer   VARCHAR(80),
    doses_required INT NOT NULL CHECK (doses_required BETWEEN 1 AND 5),
    interval_days  INT NOT NULL DEFAULT 0 CHECK (interval_days >= 0)
);

-- ---------- Core clinical tables ----------
CREATE TABLE patient (
    patient_id  SERIAL PRIMARY KEY,
    first_name  VARCHAR(50) NOT NULL,
    last_name   VARCHAR(50) NOT NULL,
    dob         DATE NOT NULL CHECK (dob <= CURRENT_DATE),
    gender      CHAR(1) NOT NULL CHECK (gender IN ('M','F')),
    phone       VARCHAR(20),
    address     VARCHAR(150),
    email       TEXT,
    district_id INT NOT NULL REFERENCES district(district_id),
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE vaccine_stock (
    vaccine_id  INT REFERENCES vaccine(vaccine_id) ON DELETE CASCADE,
    facility_id INT REFERENCES facility(facility_id) ON DELETE CASCADE,
    quantity    INT NOT NULL CHECK (quantity >= 0),
    PRIMARY KEY (vaccine_id, facility_id)
);

CREATE TABLE vaccination (
    vaccination_id SERIAL PRIMARY KEY,
    patient_id     INT NOT NULL REFERENCES patient(patient_id) ON DELETE CASCADE,
    vaccine_id     INT NOT NULL REFERENCES vaccine(vaccine_id),
    worker_id      INT NOT NULL REFERENCES health_worker(worker_id),
    dose_number    INT NOT NULL CHECK (dose_number >= 1),
    date_given     DATE NOT NULL DEFAULT CURRENT_DATE CHECK (date_given <= CURRENT_DATE),
    batch_number   VARCHAR(30),
    next_due_date  DATE,
    notes          TEXT,
    UNIQUE (patient_id, vaccine_id, dose_number)
);

-- ---------- Application tables (the Python app also creates these with IF NOT EXISTS) ----------
CREATE TABLE vt_appointment (
    appt_id              SERIAL PRIMARY KEY,
    patient_id           INT NOT NULL REFERENCES patient(patient_id) ON DELETE CASCADE,
    vaccine_id           INT REFERENCES vaccine(vaccine_id) ON DELETE SET NULL,
    worker_id            INT REFERENCES health_worker(worker_id) ON DELETE SET NULL,
    appt_date            DATE NOT NULL,
    appt_time            TIME NOT NULL,
    status               TEXT NOT NULL DEFAULT 'Pending'
                         CHECK (status IN ('Pending','Confirmed','Completed','Cancelled','No-show')),
    notes                TEXT,
    created_by           TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    confirmation_sent_at TIMESTAMPTZ,
    reminder_sent_at     TIMESTAMPTZ
);

CREATE TABLE vt_stock_batch (
    batch_id     SERIAL PRIMARY KEY,
    vaccine_id   INT NOT NULL REFERENCES vaccine(vaccine_id) ON DELETE CASCADE,
    batch_number TEXT UNIQUE NOT NULL,
    quantity     INT NOT NULL CHECK (quantity >= 0),
    expiry_date  DATE NOT NULL,
    storage_temp TEXT NOT NULL DEFAULT '2-8°C',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE app_user (
    user_id       SERIAL PRIMARY KEY,
    username      TEXT UNIQUE NOT NULL,
    full_name     TEXT NOT NULL,
    email         TEXT,
    role          TEXT NOT NULL DEFAULT 'nurse' CONSTRAINT app_user_role_chk CHECK (role IN ('admin','doctor','nurse')),
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    active        BOOLEAN NOT NULL DEFAULT TRUE,
    can_add       BOOLEAN NOT NULL DEFAULT TRUE,
    can_delete    BOOLEAN NOT NULL DEFAULT FALSE,
    can_export    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE clinic_setting (
    setting_key   TEXT PRIMARY KEY,
    setting_value TEXT
);

-- One audit table shared by the database trigger (table_name, record_id) and the
-- application (at, username, patient_code, device). action is TEXT so long names fit.
CREATE TABLE audit_log (
    log_id       SERIAL PRIMARY KEY,
    table_name   VARCHAR(40),
    action       TEXT NOT NULL,
    record_id    INT,
    at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    username     TEXT,
    details      TEXT,
    patient_code TEXT,
    device       TEXT
);

-- The default administrator account is created by the application the first time main.py runs
-- (the password is hashed with PBKDF2 in Python, so it is not inserted here).
