-- =====================================================================
-- 05  SQL QUERIES USED IN THE PROJECT (run after 01-04)
-- =====================================================================

-- ---------- 1. CRUD (the statements the PyQt6 pages send through psycopg2) ----------
-- CREATE
INSERT INTO patient(first_name, last_name, dob, gender, phone, address, district_id)
VALUES ('Fatmata', 'Bangura', '2025-08-20', 'F', '+23276200010', '14 Circular Rd', 1)
RETURNING patient_id;

-- READ: patient list with district name (Patients page)
SELECT p.patient_id, p.first_name, p.last_name, p.dob, p.gender, p.phone, p.address, d.name AS district
FROM patient p
LEFT JOIN district d ON d.district_id = p.district_id
ORDER BY p.last_name, p.first_name;

-- UPDATE
UPDATE patient SET phone = '+23276200099' WHERE first_name = 'Fatmata' AND last_name = 'Bangura';

-- DELETE (vaccinations and appointments of the patient go too: ON DELETE CASCADE)
DELETE FROM patient WHERE first_name = 'Fatmata' AND last_name = 'Bangura';

-- ---------- 2. Filtering, sorting, pattern matching ----------
SELECT patient_id, first_name, last_name FROM patient WHERE last_name ILIKE '%o%' ORDER BY last_name;
SELECT * FROM patient WHERE gender = 'F' AND district_id = 1;
SELECT first_name, last_name, dob FROM patient WHERE dob >= CURRENT_DATE - INTERVAL '5 years';

-- ---------- 3. Joins ----------
-- Vaccination history of one patient (Vaccinations page)
SELECT v.name AS vaccine, vc.dose_number, vc.date_given, vc.batch_number, vc.next_due_date,
       w.first_name || ' ' || w.last_name AS administered_by
FROM vaccination vc
JOIN vaccine v       ON v.vaccine_id = vc.vaccine_id
JOIN health_worker w ON w.worker_id  = vc.worker_id
WHERE vc.patient_id = 1
ORDER BY vc.date_given;

-- Health workers with facility and district
SELECT w.first_name || ' ' || w.last_name AS worker, w.role, f.name AS facility, d.name AS district
FROM health_worker w
JOIN facility f ON f.facility_id = w.facility_id
JOIN district d ON d.district_id = f.district_id
ORDER BY d.name;

-- LEFT JOIN: patients never vaccinated
SELECT p.patient_id, p.first_name, p.last_name
FROM patient p
LEFT JOIN vaccination vc ON vc.patient_id = p.patient_id
WHERE vc.vaccination_id IS NULL;

-- Upcoming appointments with patient, vaccine and worker
SELECT a.appt_date, a.appt_time, a.status, p.first_name || ' ' || p.last_name AS patient,
       v.name AS vaccine, w.first_name || ' ' || w.last_name AS worker
FROM vt_appointment a
JOIN patient p            ON p.patient_id = a.patient_id
LEFT JOIN vaccine v       ON v.vaccine_id = a.vaccine_id
LEFT JOIN health_worker w ON w.worker_id  = a.worker_id
WHERE a.appt_date >= CURRENT_DATE
ORDER BY a.appt_date, a.appt_time;

-- ---------- 4. Aggregation (Dashboard, Reports, Analytics) ----------
SELECT v.name AS vaccine, COUNT(*) AS doses_given
FROM vaccination vc JOIN vaccine v ON v.vaccine_id = vc.vaccine_id
GROUP BY v.name ORDER BY doses_given DESC;

-- Coverage by district
SELECT d.name AS district,
       COUNT(DISTINCT p.patient_id)  AS registered,
       COUNT(DISTINCT vc.patient_id) AS vaccinated,
       ROUND(100.0 * COUNT(DISTINCT vc.patient_id) / NULLIF(COUNT(DISTINCT p.patient_id), 0), 1) AS coverage_pct
FROM district d
LEFT JOIN patient p      ON p.district_id = d.district_id
LEFT JOIN vaccination vc ON vc.patient_id = p.patient_id
GROUP BY d.name
ORDER BY coverage_pct DESC NULLS LAST;

-- Doses per month (uptake trend)
SELECT date_trunc('month', date_given)::date AS month, COUNT(*) AS doses
FROM vaccination GROUP BY 1 ORDER BY 1;

-- Districts with more than one patient
SELECT d.name, COUNT(*) AS patients
FROM patient p JOIN district d ON d.district_id = p.district_id
GROUP BY d.name HAVING COUNT(*) > 1;

-- ---------- 5. Subqueries, CTEs, window functions ----------
SELECT patient_id, COUNT(*) AS doses
FROM vaccination GROUP BY patient_id
HAVING COUNT(*) > (SELECT AVG(c) FROM (SELECT COUNT(*) AS c FROM vaccination GROUP BY patient_id) t);

WITH latest AS (
    SELECT DISTINCT ON (patient_id, vaccine_id) patient_id, vaccine_id, dose_number, next_due_date
    FROM vaccination
    ORDER BY patient_id, vaccine_id, dose_number DESC
)
SELECT p.first_name || ' ' || p.last_name AS patient, v.name AS vaccine, l.dose_number, l.next_due_date
FROM latest l
JOIN patient p ON p.patient_id = l.patient_id
JOIN vaccine v ON v.vaccine_id = l.vaccine_id
ORDER BY l.next_due_date NULLS LAST;

SELECT patient_id, date_given,
       ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY date_given) AS dose_sequence
FROM vaccination;

-- ---------- 6. Views and functions ----------
SELECT * FROM v_vaccination_history WHERE patient_id = 1;
SELECT * FROM v_overdue_vaccinations ORDER BY days_overdue DESC;
SELECT * FROM v_vaccine_coverage ORDER BY coverage_pct DESC;
SELECT * FROM v_dose_status WHERE status IN ('Overdue', 'Due soon') ORDER BY due_date;
SELECT patient_id, first_name, fn_patient_age(dob) AS age FROM patient;
SELECT fn_doses_received(1, 3) AS pentavalent_doses_for_patient_1;
SELECT * FROM fn_dose_due_date(1, 3);

-- ---------- 7. Stock, batches, audit ----------
SELECT v.name AS vaccine, f.name AS facility, s.quantity
FROM vaccine_stock s
JOIN vaccine v  ON v.vaccine_id  = s.vaccine_id
JOIN facility f ON f.facility_id = s.facility_id
WHERE s.quantity < 100 ORDER BY s.quantity;

-- Batches expiring within 90 days
SELECT v.name AS vaccine, b.batch_number, b.quantity, b.expiry_date, b.expiry_date - CURRENT_DATE AS days_left
FROM vt_stock_batch b JOIN vaccine v ON v.vaccine_id = b.vaccine_id
WHERE b.expiry_date <= CURRENT_DATE + 90 ORDER BY b.expiry_date;

SELECT table_name, action, record_id, details FROM audit_log ORDER BY log_id DESC LIMIT 10;

-- ---------- 8. Transactions (BEGIN, COMMIT, ROLLBACK) ----------
BEGIN;
UPDATE vaccine_stock SET quantity = quantity - 10 WHERE vaccine_id = 1 AND facility_id = 1;
SELECT quantity FROM vaccine_stock WHERE vaccine_id = 1 AND facility_id = 1;   -- 90 inside the transaction
ROLLBACK;
SELECT quantity FROM vaccine_stock WHERE vaccine_id = 1 AND facility_id = 1;   -- back to 100

BEGIN;
UPDATE patient SET address = '12 Wilkinson Road' WHERE patient_id = 1;
COMMIT;                                                                         -- change is kept

-- ---------- 9. Recording a dose through the stored procedure ----------
-- CALL sp_record_vaccination(patient_id, vaccine_id, worker_id, dose_number, batch [, date_given]);
-- Example (leaves a new row; see 06_tests.sql for roll-back-safe versions):
-- CALL sp_record_vaccination(7, 3, 1, 1, 'PEN-2603');
