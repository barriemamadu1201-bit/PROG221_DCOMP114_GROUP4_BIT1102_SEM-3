-- =====================================================================
-- 03  TRIGGERS AND STORED PROCEDURE (with transaction behaviour)
-- =====================================================================

-- ---------- TRIGGER 1: dose rules and automatic next due date ----------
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

-- ---------- TRIGGER 2: audit trail for patient changes ----------
CREATE OR REPLACE FUNCTION trg_patient_audit() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log(table_name, action, record_id, details)
        VALUES ('patient', 'DELETE', OLD.patient_id, OLD.first_name || ' ' || OLD.last_name);
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log(table_name, action, record_id, details)
        VALUES ('patient', 'UPDATE', NEW.patient_id,
                OLD.first_name || ' ' || OLD.last_name || ' -> ' || NEW.first_name || ' ' || NEW.last_name);
        RETURN NEW;
    END IF;
    INSERT INTO audit_log(table_name, action, record_id, details)
    VALUES ('patient', 'INSERT', NEW.patient_id, NEW.first_name || ' ' || NEW.last_name);
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER trg_patient_audit AFTER INSERT OR UPDATE OR DELETE ON patient
FOR EACH ROW EXECUTE FUNCTION trg_patient_audit();

-- ---------- STORED PROCEDURE: record a dose and deduct stock in ONE transaction ----------
-- If any step raises an error (no stock, duplicate dose, trigger rule) PostgreSQL rolls the
-- whole call back, so stock and vaccination records can never disagree.
CREATE OR REPLACE PROCEDURE sp_record_vaccination(
    p_patient    INT,
    p_vaccine    INT,
    p_worker     INT,
    p_dose       INT,
    p_batch      VARCHAR DEFAULT NULL,
    p_date_given DATE DEFAULT CURRENT_DATE)
LANGUAGE plpgsql AS $$
DECLARE
    fac    INT;
    qty    INT;
    v_req  INT;
    v_gap  INT;
    v_next DATE;
BEGIN
    SELECT doses_required, interval_days INTO v_req, v_gap FROM vaccine WHERE vaccine_id = p_vaccine;
    IF v_req IS NULL THEN
        RAISE EXCEPTION 'Vaccine % does not exist', p_vaccine;
    END IF;

    IF p_date_given > CURRENT_DATE THEN
        RAISE EXCEPTION 'Date given cannot be in the future';
    END IF;

    IF p_dose > 1 AND EXISTS (
        SELECT 1 FROM vaccination
         WHERE patient_id = p_patient AND vaccine_id = p_vaccine
           AND dose_number = p_dose - 1 AND date_given > p_date_given) THEN
        RAISE EXCEPTION 'Dose % cannot be dated before dose %', p_dose, p_dose - 1;
    END IF;

    SELECT facility_id INTO fac FROM health_worker WHERE worker_id = p_worker;
    SELECT quantity INTO qty FROM vaccine_stock
     WHERE vaccine_id = p_vaccine AND facility_id = fac FOR UPDATE;      -- row lock
    IF qty IS NULL OR qty < 1 THEN
        RAISE EXCEPTION 'No stock of vaccine % at facility %', p_vaccine, fac;
    END IF;
    UPDATE vaccine_stock SET quantity = quantity - 1
     WHERE vaccine_id = p_vaccine AND facility_id = fac;

    IF p_dose < v_req THEN
        v_next := p_date_given + COALESCE(v_gap, 0);
    END IF;

    INSERT INTO vaccination(patient_id, vaccine_id, worker_id, dose_number, date_given, batch_number, next_due_date)
    VALUES (p_patient, p_vaccine, p_worker, p_dose, p_date_given, p_batch, v_next);
END; $$;
