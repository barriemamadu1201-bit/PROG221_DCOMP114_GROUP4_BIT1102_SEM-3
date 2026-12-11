-- =====================================================================
-- 02  INDEXES, FUNCTIONS AND VIEWS
-- =====================================================================

-- ---------- INDEXES ----------
CREATE INDEX idx_vacc_patient ON vaccination(patient_id);
CREATE INDEX idx_vacc_vaccine ON vaccination(vaccine_id);
CREATE INDEX idx_vacc_due     ON vaccination(next_due_date) WHERE next_due_date IS NOT NULL;
CREATE INDEX idx_patient_name ON patient(last_name, first_name);
CREATE INDEX idx_appt_date    ON vt_appointment(appt_date, status);
CREATE INDEX idx_batch_expiry ON vt_stock_batch(expiry_date);

-- ---------- FUNCTIONS ----------
CREATE OR REPLACE FUNCTION fn_patient_age(p_dob DATE) RETURNS INT AS $$
    SELECT EXTRACT(YEAR FROM age(CURRENT_DATE, p_dob))::INT;
$$ LANGUAGE sql STABLE;

CREATE OR REPLACE FUNCTION fn_doses_received(p_patient INT, p_vaccine INT) RETURNS INT AS $$
    SELECT COUNT(*)::INT FROM vaccination WHERE patient_id = p_patient AND vaccine_id = p_vaccine;
$$ LANGUAGE sql STABLE;

-- Latest dose of a vaccine for a patient, with next dose number, due date and status
CREATE OR REPLACE FUNCTION fn_dose_due_date(p_patient INT, p_vaccine INT)
RETURNS TABLE (
    vaccine      TEXT,
    dose_given   TEXT,
    date_given   DATE,
    next_dose    INT,
    due_date     DATE,
    days_overdue INT,
    status       TEXT)
LANGUAGE sql STABLE AS $$
    SELECT v.name::text,
           vc.dose_number || '/' || v.doses_required,
           vc.date_given,
           CASE WHEN vc.dose_number < v.doses_required THEN vc.dose_number + 1 END,
           vc.next_due_date,
           CASE WHEN vc.next_due_date < CURRENT_DATE THEN CURRENT_DATE - vc.next_due_date END,
           CASE WHEN vc.dose_number >= v.doses_required THEN 'Series complete'
                WHEN vc.next_due_date < CURRENT_DATE      THEN 'Overdue'
                WHEN vc.next_due_date <= CURRENT_DATE + 7 THEN 'Due soon'
                ELSE 'Upcoming' END
      FROM vaccination vc
      JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
     WHERE vc.patient_id = p_patient AND vc.vaccine_id = p_vaccine
     ORDER BY vc.dose_number DESC
     LIMIT 1;
$$;

-- ---------- VIEWS ----------
CREATE OR REPLACE VIEW v_vaccination_history AS
SELECT vc.vaccination_id, p.patient_id,
       p.first_name || ' ' || p.last_name AS patient,
       v.name AS vaccine, vc.dose_number || '/' || v.doses_required AS dose,
       vc.date_given, vc.next_due_date, vc.batch_number,
       w.first_name || ' ' || w.last_name AS administered_by
FROM vaccination vc
JOIN patient p       ON p.patient_id = vc.patient_id
JOIN vaccine v       ON v.vaccine_id = vc.vaccine_id
JOIN health_worker w ON w.worker_id  = vc.worker_id;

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
       ROUND(100.0 * COUNT(DISTINCT vc.patient_id) / NULLIF((SELECT COUNT(*) FROM patient), 0), 1) AS coverage_pct
FROM vaccine v LEFT JOIN vaccination vc ON vc.vaccine_id = v.vaccine_id
GROUP BY v.name;

CREATE OR REPLACE VIEW v_dose_status AS
SELECT DISTINCT ON (vc.patient_id, vc.vaccine_id)
       p.patient_id,
       p.first_name || ' ' || p.last_name AS patient,
       p.phone,
       v.name AS vaccine,
       vc.dose_number || '/' || v.doses_required AS dose,
       vc.date_given,
       vc.next_due_date AS due_date,
       CASE WHEN vc.next_due_date < CURRENT_DATE THEN CURRENT_DATE - vc.next_due_date END AS days_overdue,
       CASE WHEN vc.dose_number >= v.doses_required THEN 'Complete'
            WHEN vc.next_due_date < CURRENT_DATE      THEN 'Overdue'
            WHEN vc.next_due_date <= CURRENT_DATE + 7 THEN 'Due soon'
            ELSE 'Upcoming' END AS status
FROM vaccination vc
JOIN patient p ON p.patient_id = vc.patient_id
JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
ORDER BY vc.patient_id, vc.vaccine_id, vc.dose_number DESC;
