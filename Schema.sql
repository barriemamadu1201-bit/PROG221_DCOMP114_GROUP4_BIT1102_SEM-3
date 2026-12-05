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

CREATE TABLE patient (
    patient_id  SERIAL PRIMARY KEY,
    first_name  VARCHAR(50) NOT NULL,
    last_name   VARCHAR(50) NOT NULL,
    dob         DATE NOT NULL CHECK (dob <= CURRENT_DATE),
    gender      CHAR(1) NOT NULL CHECK (gender IN ('M','F')),
    phone       VARCHAR(20),
    address     VARCHAR(150),
    district_id INT NOT NULL REFERENCES district(district_id),
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE vaccine (
    vaccine_id     SERIAL PRIMARY KEY,
    name           VARCHAR(60) NOT NULL UNIQUE,
    manufacturer   VARCHAR(80),
    doses_required INT NOT NULL CHECK (doses_required BETWEEN 1 AND 5),
    interval_days  INT NOT NULL DEFAULT 0 CHECK (interval_days >= 0)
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

CREATE TABLE audit_log (
    log_id     SERIAL PRIMARY KEY,
    table_name VARCHAR(40) NOT NULL,
    action     VARCHAR(10) NOT NULL,
    record_id  INT,
    details    TEXT,
    changed_at TIMESTAMP NOT NULL DEFAULT NOW()
);

INSERT INTO district(name) 
VALUES ('Western Area Urban'),('Bo'),('Kenema'),('Bombali'),('Kono');

INSERT INTO facility(name,district_id) VALUES
 ('Connaught Hospital',1),('Bo Government Hospital',2),('Kenema Government Hospital',3),('Makeni Regional Hospital',4);

INSERT INTO health_worker(first_name,last_name,role,facility_id) VALUES
 ('Fatmata','Kamara','Nurse',1),('Mohamed','Sesay','Vaccinator',2),
 ('Aminata','Conteh','Midwife',3),('Ibrahim','Bangura','Doctor',4);

INSERT INTO vaccine(name,manufacturer,doses_required,interval_days) VALUES
 ('BCG','Serum Institute',1,0),('Polio (OPV)','Bio Farma',4,28),
 ('Pentavalent','Serum Institute',3,28),('Measles','Serum Institute',2,180),
 ('Yellow Fever','Sanofi',1,0),('COVID-19 (mRNA)','Pfizer',2,21);

INSERT INTO vaccine_stock(vaccine_id,facility_id,quantity)
 SELECT v.vaccine_id, f.facility_id, 100 FROM vaccine v CROSS JOIN facility f;

INSERT INTO patient(first_name,last_name,dob,gender,phone,address,district_id) VALUES
 ('Mariama','Turay','2025-03-14','F','+23276100001','12 Wilkinson Rd',1),
 ('Abdul','Koroma','2024-11-02','M','+23277100002','5 Tikonko St',2),
 ('Isatu','Jalloh','2023-06-21','F','+23278100003','8 Hangha Rd',3),
 ('Samuel','Kargbo','1990-01-30','M','+23279100004','21 Rogbaneh Rd',4),
 ('Hawa','Sillah','2026-08-05','F','+23276100005','3 Kissy Rd',1),
 ('Musa','Mansaray','2022-12-12','M','+23288100006','17 Bo-Kenema Hwy',2),
 ('Kadiatu','Fofanah','1985-09-09','F','+23277100007','44 Hill Station',1),
 ('Ibrahim','Barrie','2026-10-01','M','+23278100008','9 Njala Rd',3);

-- Trigger fills next_due_date automatically where the series is incomplete
INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number,date_given,batch_number) VALUES
 (1,1,1,1,'2025-03-15','BCG-2501'),
 (1,3,1,1,'2025-05-01','PEN-2502'),
 (1,3,1,2,'2025-06-01','PEN-2503'),
 (2,2,2,1,'2025-01-10','OPV-2501'),
 (2,4,2,1,'2025-06-10','MEA-2501'),
 (3,5,3,1,'2024-09-01','YF-2401'),
 (4,6,4,1,'2026-09-01','CVD-2609'),
 (5,1,1,1,'2026-08-06','BCG-2608'),
 (6,3,2,1,'2023-03-01','PEN-2301');

-- ===== INDEXES =====
CREATE INDEX idx_vacc_patient  ON vaccination(patient_id);
CREATE INDEX idx_vacc_vaccine  ON vaccination(vaccine_id);
CREATE INDEX idx_vacc_due      ON vaccination(next_due_date) WHERE next_due_date IS NOT NULL;
CREATE INDEX idx_patient_name  ON patient(last_name, first_name);

-- ===== FUNCTIONS =====
CREATE OR REPLACE FUNCTION fn_patient_age(p_dob DATE) RETURNS INT AS $$
    SELECT EXTRACT(YEAR FROM age(CURRENT_DATE, p_dob))::INT;
$$ LANGUAGE sql IMMUTABLE;

CREATE OR REPLACE FUNCTION fn_doses_received(p_patient INT, p_vaccine INT) RETURNS INT AS $$
    SELECT COUNT(*)::INT FROM vaccination WHERE patient_id = p_patient AND vaccine_id = p_vaccine;
$$ LANGUAGE sql STABLE;

-- ===== VIEWS =====
CREATE OR REPLACE VIEW v_vaccination_history AS
SELECT vc.vaccination_id, p.patient_id,
       p.first_name || ' ' || p.last_name AS patient,
       v.name AS vaccine, vc.dose_number || '/' || v.doses_required AS dose,
       vc.date_given, vc.next_due_date, vc.batch_number,
       w.first_name || ' ' || w.last_name AS administered_by
FROM vaccination vc
JOIN patient p ON p.patient_id = vc.patient_id
JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
JOIN health_worker w ON w.worker_id = vc.worker_id;

CREATE OR REPLACE VIEW v_overdue_vaccinations AS
SELECT p.patient_id, p.first_name || ' ' || p.last_name AS patient, p.phone,
       v.name AS vaccine, vc.next_due_date,
       (CURRENT_DATE - vc.next_due_date) AS days_overdue
FROM vaccination vc
JOIN patient p ON p.patient_id = vc.patient_id
JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
WHERE vc.next_due_date < CURRENT_DATE
  AND NOT EXISTS (SELECT 1 FROM vaccination n
                  WHERE n.patient_id = vc.patient_id AND n.vaccine_id = vc.vaccine_id
                    AND n.dose_number = vc.dose_number + 1);

CREATE OR REPLACE VIEW v_vaccine_coverage AS
SELECT v.name AS vaccine, COUNT(DISTINCT vc.patient_id) AS patients_vaccinated,
       ROUND(100.0 * COUNT(DISTINCT vc.patient_id) / NULLIF((SELECT COUNT(*) FROM patient),0), 1) AS coverage_pct
FROM vaccine v LEFT JOIN vaccination vc ON vc.vaccine_id = v.vaccine_id
GROUP BY v.name;

-- ===== TRIGGERS =====
-- 1) Validate dose order and auto-compute next due date
CREATE OR REPLACE FUNCTION trg_vaccination_before() RETURNS TRIGGER AS $$
DECLARE v RECORD; prev INT;
BEGIN
    SELECT doses_required, interval_days INTO v FROM vaccine WHERE vaccine_id = NEW.vaccine_id;
    IF NEW.dose_number > v.doses_required THEN
        RAISE EXCEPTION 'Dose % exceeds the % doses required for this vaccine', NEW.dose_number, v.doses_required;
    END IF;
    IF NEW.dose_number > 1 THEN
        SELECT COUNT(*) INTO prev FROM vaccination
         WHERE patient_id = NEW.patient_id AND vaccine_id = NEW.vaccine_id AND dose_number = NEW.dose_number - 1;
        IF prev = 0 THEN
            RAISE EXCEPTION 'Dose % cannot be given before dose %', NEW.dose_number, NEW.dose_number - 1;
        END IF;
    END IF;
    IF NEW.next_due_date IS NULL AND NEW.dose_number < v.doses_required THEN
        NEW.next_due_date := NEW.date_given + v.interval_days;
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_vaccination_before BEFORE INSERT ON vaccination
FOR EACH ROW EXECUTE FUNCTION trg_vaccination_before();

-- 2) Audit trail for patient changes
CREATE OR REPLACE FUNCTION trg_patient_audit() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log(table_name,action,record_id,details)
        VALUES ('patient','DELETE',OLD.patient_id, OLD.first_name || ' ' || OLD.last_name);
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log(table_name,action,record_id,details)
        VALUES ('patient','UPDATE',NEW.patient_id, OLD.first_name||' '||OLD.last_name||' -> '||NEW.first_name||' '||NEW.last_name);
        RETURN NEW;
    END IF;
    INSERT INTO audit_log(table_name,action,record_id,details)
    VALUES ('patient','INSERT',NEW.patient_id, NEW.first_name || ' ' || NEW.last_name);
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_patient_audit AFTER INSERT OR UPDATE OR DELETE ON patient
FOR EACH ROW EXECUTE FUNCTION trg_patient_audit();

-- ===== STORED PROCEDURE (transaction: stock deduction + record, all-or-nothing) =====
CREATE OR REPLACE PROCEDURE sp_record_vaccination(
    p_patient INT, p_vaccine INT, p_worker INT, p_dose INT, p_batch VARCHAR DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE fac INT; qty INT;
BEGIN
    SELECT facility_id INTO fac FROM health_worker WHERE worker_id = p_worker;
    SELECT quantity INTO qty FROM vaccine_stock
     WHERE vaccine_id = p_vaccine AND facility_id = fac FOR UPDATE;
    IF qty IS NULL OR qty < 1 THEN
        RAISE EXCEPTION 'No stock of vaccine % at facility %', p_vaccine, fac;
    END IF;
    UPDATE vaccine_stock SET quantity = quantity - 1 WHERE vaccine_id = p_vaccine AND facility_id = fac;
    INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number,batch_number)
    VALUES (p_patient,p_vaccine,p_worker,p_dose,p_batch);
END; $$;

INSERT INTO patient(first_name,last_name,dob,gender,phone,address,district_id)
VALUES ('Test','Patient','2026-01-01','F','+23270000000','1 Test St',1);
-- READ
SELECT patient_id, first_name, last_name, fn_patient_age(dob) AS age FROM patient ORDER BY last_name;
SELECT * FROM v_vaccination_history WHERE patient_id = 1;
SELECT * FROM v_overdue_vaccinations ORDER BY days_overdue DESC;
SELECT * FROM v_vaccine_coverage ORDER BY coverage_pct DESC;
-- Vaccinations per district
SELECT d.name, COUNT(*) AS doses FROM vaccination vc
JOIN patient p USING (patient_id) JOIN district d USING (district_id) GROUP BY d.name ORDER BY doses DESC;
-- Patients with no vaccination at all
SELECT p.first_name, p.last_name FROM patient p LEFT JOIN vaccination vc USING (patient_id) WHERE vc.vaccination_id IS NULL;
-- UPDATE
UPDATE patient SET phone = '+23270999999' WHERE last_name = 'Patient';
-- DELETE
DELETE FROM patient WHERE last_name = 'Patient';
SELECT * FROM audit_log ORDER BY log_id DESC LIMIT 5;

\echo '--- TEST 1: procedure records dose and deducts stock (expect 1 new row, stock 99)'
CALL sp_record_vaccination(7, 6, 1, 1, 'CVD-TEST');
SELECT quantity FROM vaccine_stock WHERE vaccine_id=6 AND facility_id=1;

\echo '--- TEST 2: dose 3 before dose 2 must FAIL'
DO $$ BEGIN
  BEGIN
    INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number) VALUES (8,3,1,3);
    RAISE EXCEPTION 'TEST FAILED: insert should have been rejected';
  EXCEPTION WHEN raise_exception THEN RAISE NOTICE 'PASS: %', SQLERRM; END;
END $$;

\echo '--- TEST 3: duplicate dose must FAIL (unique constraint)'
DO $$ BEGIN
  BEGIN
    INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number) VALUES (1,1,1,1);
    RAISE EXCEPTION 'TEST FAILED';
  EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'PASS: duplicate rejected'; END;
END $$;

\echo '--- TEST 4: explicit transaction with ROLLBACK leaves data unchanged'
BEGIN;
  UPDATE vaccine_stock SET quantity = 0 WHERE vaccine_id = 1;
  SELECT SUM(quantity) AS stock_inside_tx FROM vaccine_stock WHERE vaccine_id = 1;
ROLLBACK;
SELECT SUM(quantity) AS stock_after_rollback FROM vaccine_stock WHERE vaccine_id = 1;

\echo '--- TEST 5: COMMIT persists'
BEGIN;
  UPDATE patient SET address = '12 Wilkinson Road' WHERE patient_id = 1;
COMMIT;
SELECT address FROM patient WHERE patient_id = 1;

\echo '--- TEST 6: next_due_date auto-set by trigger (Pentavalent dose 2 = given + 28 days)'
SELECT date_given, next_due_date, next_due_date - date_given AS gap FROM vaccination WHERE patient_id=1 AND vaccine_id=3 AND dose_number=2;
select from patient

SELECT patient_id, first_name, last_name, fn_patient_age(dob) AS age FROM patient ORDER BY last_name;




CREATE OR REPLACE PROCEDURE sp_record_vaccination(
    p_patient INT, p_vaccine INT, p_worker INT, p_dose INT,
    p_batch VARCHAR DEFAULT NULL,
    p_date_given DATE DEFAULT CURRENT_DATE)
LANGUAGE plpgsql AS $$
DECLARE
    fac      INT;
    qty      INT;
    v_req    INT;
    v_gap    INT;
    v_next   DATE;
BEGIN
    SELECT doses_required, interval_days INTO v_req, v_gap
      FROM vaccine WHERE vaccine_id = p_vaccine;
    IF v_req IS NULL THEN
        RAISE EXCEPTION 'Vaccine % does not exist', p_vaccine;
    END IF;

    IF p_date_given > CURRENT_DATE THEN
        RAISE EXCEPTION 'Date given cannot be in the future';
    END IF;

    -- Earliest allowed date for this dose = previous dose + interval
    IF p_dose > 1 AND EXISTS (
        SELECT 1 FROM vaccination
         WHERE patient_id = p_patient AND vaccine_id = p_vaccine
           AND dose_number = p_dose - 1 AND date_given > p_date_given) THEN
        RAISE EXCEPTION 'Dose % cannot be dated before dose %', p_dose, p_dose - 1;
    END IF;

    -- Stock deduction at the worker's facility (all-or-nothing)
    SELECT facility_id INTO fac FROM health_worker WHERE worker_id = p_worker;
    SELECT quantity INTO qty FROM vaccine_stock
     WHERE vaccine_id = p_vaccine AND facility_id = fac FOR UPDATE;
    IF qty IS NULL OR qty < 1 THEN
        RAISE EXCEPTION 'No stock of vaccine % at facility %', p_vaccine, fac;
    END IF;
    UPDATE vaccine_stock SET quantity = quantity - 1
     WHERE vaccine_id = p_vaccine AND facility_id = fac;

    -- Next due date only while the series is incomplete
    IF p_dose < v_req THEN
        v_next := p_date_given + COALESCE(v_gap, 0);
    END IF;

    INSERT INTO vaccination(patient_id, vaccine_id, worker_id, dose_number,
                            date_given, batch_number, next_due_date)
    VALUES (p_patient, p_vaccine, p_worker, p_dose,
            p_date_given, p_batch, v_next);
END; $$;


-- 2) Show / tell the due date of any dose for a patient
--    SELECT * FROM fn_dose_due_date(1, 3);   -- patient 1, Pentavalent
CREATE OR REPLACE FUNCTION fn_dose_due_date(p_patient INT, p_vaccine INT)
RETURNS TABLE (
    vaccine        TEXT,
    dose_given     TEXT,
    date_given     DATE,
    next_dose      INT,
    due_date       DATE,
    days_overdue   INT,
    status         TEXT)
LANGUAGE sql STABLE AS $$
    SELECT v.name::text,
           vc.dose_number || '/' || v.doses_required,
           vc.date_given,
           CASE WHEN vc.dose_number < v.doses_required THEN vc.dose_number + 1 END,
           vc.next_due_date,
           CASE WHEN vc.next_due_date < CURRENT_DATE
                THEN CURRENT_DATE - vc.next_due_date END,
           CASE WHEN vc.dose_number >= v.doses_required THEN 'Series complete'
                WHEN vc.next_due_date < CURRENT_DATE        THEN 'Overdue'
                WHEN vc.next_due_date <= CURRENT_DATE + 7   THEN 'Due soon'
                ELSE 'Upcoming' END
      FROM vaccination vc
      JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
     WHERE vc.patient_id = p_patient AND vc.vaccine_id = p_vaccine
     ORDER BY vc.dose_number DESC
     LIMIT 1;
$$;


-- 3) Every patient + vaccine with its next due date (used by Reports search)
CREATE OR REPLACE VIEW v_dose_status AS
SELECT DISTINCT ON (vc.patient_id, vc.vaccine_id)
       p.patient_id,
       p.first_name || ' ' || p.last_name AS patient,
       p.phone,
       v.name AS vaccine,
       vc.dose_number || '/' || v.doses_required AS dose,
       vc.date_given,
       vc.next_due_date AS due_date,
       CASE WHEN vc.next_due_date < CURRENT_DATE
            THEN CURRENT_DATE - vc.next_due_date END AS days_overdue,
       CASE WHEN vc.dose_number >= v.doses_required THEN 'Complete'
            WHEN vc.next_due_date < CURRENT_DATE        THEN 'Overdue'
            WHEN vc.next_due_date <= CURRENT_DATE + 7   THEN 'Due soon'
            ELSE 'Upcoming' END AS status
  FROM vaccination vc
  JOIN patient p ON p.patient_id = vc.patient_id
  JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
 ORDER BY vc.patient_id, vc.vaccine_id, vc.dose_number DESC;


-- 4) Back-fill due dates for old rows that were saved without one
UPDATE vaccination vc
   SET next_due_date = vc.date_given + v.interval_days
  FROM vaccine v
 WHERE v.vaccine_id = vc.vaccine_id
   AND vc.next_due_date IS NULL
   AND vc.dose_number < v.doses_required;

DROP PROCEDURE IF EXISTS sp_record_vaccination(INT, INT, INT, INT, VARCHAR);

SELECT oid::regprocedure FROM pg_proc WHERE proname = 'sp_record_vaccination';