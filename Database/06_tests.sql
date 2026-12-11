-- =====================================================================
-- 06  DATABASE TESTS (run after 01-04 with UNMODIFIED sample data)
-- Each test runs inside BEGIN ... ROLLBACK, so data is unchanged afterwards.
-- Keep a record of the output (the "Database testing results" deliverable):
--   psql -U postgres -d VaxTrack_Project_Group4_BIT1102 -f 06_tests.sql 2>&1 | tee test_results.txt
-- Tests marked "Expected: ERROR" must fail; psql prints the error and ROLLBACK clears it.
-- =====================================================================
\echo '--- T01 CHECK: date of birth in the future'
BEGIN;
INSERT INTO patient(first_name,last_name,dob,gender,district_id) VALUES ('Test','Future', CURRENT_DATE + 1, 'F', 1);
-- Expected: ERROR  violates check constraint (dob <= CURRENT_DATE)
ROLLBACK;

\echo '--- T02 CHECK: invalid gender'
BEGIN;
INSERT INTO patient(first_name,last_name,dob,gender,district_id) VALUES ('Test','Gender','2020-01-01','X',1);
-- Expected: ERROR  violates check constraint (gender IN ('M','F'))
ROLLBACK;

\echo '--- T03 FOREIGN KEY: unknown district'
BEGIN;
INSERT INTO patient(first_name,last_name,dob,gender,district_id) VALUES ('Test','District','2020-01-01','F',99);
-- Expected: ERROR  violates foreign key constraint
ROLLBACK;

\echo '--- T04 CHECK: doses_required out of range'
BEGIN;
INSERT INTO vaccine(name,manufacturer,doses_required,interval_days) VALUES ('Test Vaccine','Test',9,0);
-- Expected: ERROR  violates check constraint (doses_required BETWEEN 1 AND 5)
ROLLBACK;

\echo '--- T05 CHECK: negative stock'
BEGIN;
UPDATE vaccine_stock SET quantity = -1 WHERE vaccine_id = 1 AND facility_id = 1;
-- Expected: ERROR  violates check constraint (quantity >= 0)
ROLLBACK;

\echo '--- T06 UNIQUE: same dose recorded twice (patient 1, BCG, dose 1)'
BEGIN;
INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number,batch_number) VALUES (1,1,1,1,'DUP-1');
-- Expected: ERROR  duplicate key value violates unique constraint
ROLLBACK;

\echo '--- T07 TRIGGER: dose above the number required (patient 3, Yellow Fever has 1 dose)'
BEGIN;
INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number,batch_number) VALUES (3,5,3,2,'YF-X');
-- Expected: ERROR  Dose 2 exceeds the 1 doses required for this vaccine
ROLLBACK;

\echo '--- T08 TRIGGER: dose 2 before dose 1 (patient 4, Polio)'
BEGIN;
INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number,batch_number) VALUES (4,2,4,2,'OPV-X');
-- Expected: ERROR  Dose 2 cannot be given before dose 1
ROLLBACK;

\echo '--- T09 TRIGGER: next due date filled in automatically (Pentavalent, interval 28 days)'
BEGIN;
INSERT INTO vaccination(patient_id,vaccine_id,worker_id,dose_number,date_given,batch_number)
VALUES (7,3,1,1,CURRENT_DATE,'PEN-T9');
SELECT dose_number, date_given, next_due_date, next_due_date - date_given AS days_gap
FROM vaccination WHERE patient_id = 7 AND vaccine_id = 3;
-- Expected: one row, days_gap = 28
ROLLBACK;

\echo '--- T10 PROCEDURE + TRANSACTION: record a dose and deduct one unit of stock'
BEGIN;
SELECT quantity AS stock_before FROM vaccine_stock WHERE vaccine_id = 3 AND facility_id = 1;
CALL sp_record_vaccination(7, 3, 1, 1, 'PEN-T10');
SELECT quantity AS stock_after FROM vaccine_stock WHERE vaccine_id = 3 AND facility_id = 1;
SELECT patient_id, vaccine_id, dose_number, batch_number, next_due_date
FROM vaccination WHERE patient_id = 7 AND vaccine_id = 3;
-- Expected: stock_after = stock_before - 1 (100 -> 99); one new row with next_due_date = today + 28
ROLLBACK;

\echo '--- T11 PROCEDURE: no stock available'
BEGIN;
UPDATE vaccine_stock SET quantity = 0 WHERE vaccine_id = 3 AND facility_id = 1;
CALL sp_record_vaccination(7, 3, 1, 1, 'PEN-T11');
-- Expected: ERROR  No stock of vaccine 3 at facility 1
ROLLBACK;

\echo '--- T12 ATOMICITY with SAVEPOINT: a failed procedure call must not change stock'
BEGIN;
SELECT quantity AS stock_before FROM vaccine_stock WHERE vaccine_id = 1 AND facility_id = 1;
SAVEPOINT before_call;
CALL sp_record_vaccination(1, 1, 1, 1, 'BCG-DUP');       -- patient 1 already has BCG dose 1
-- Expected: ERROR  duplicate key value violates unique constraint
ROLLBACK TO SAVEPOINT before_call;
SELECT quantity AS stock_after FROM vaccine_stock WHERE vaccine_id = 1 AND facility_id = 1;
-- Expected: stock_after = stock_before (100)
ROLLBACK;

\echo '--- T13 TRIGGER: patient changes are written to audit_log'
BEGIN;
INSERT INTO patient(first_name,last_name,dob,gender,district_id) VALUES ('Audit','Check','2024-05-05','M',2);
UPDATE patient SET last_name = 'Checked' WHERE first_name = 'Audit';
DELETE FROM patient WHERE first_name = 'Audit';
SELECT action, details FROM audit_log WHERE table_name = 'patient' ORDER BY log_id DESC LIMIT 3;
-- Expected: DELETE (Audit Checked), UPDATE (Audit Check -> Audit Checked), INSERT (Audit Check)
ROLLBACK;

\echo '--- T14 CASCADE: deleting a patient removes their vaccinations'
BEGIN;
SELECT COUNT(*) AS doses_before FROM vaccination WHERE patient_id = 1;
DELETE FROM patient WHERE patient_id = 1;
SELECT COUNT(*) AS doses_after FROM vaccination WHERE patient_id = 1;
-- Expected: doses_before = 3, doses_after = 0
ROLLBACK;

\echo '--- T15 COMMIT: a change that is kept, then cleaned up'
BEGIN;
INSERT INTO patient(first_name,last_name,dob,gender,district_id) VALUES ('Commit','Demo','2025-01-01','F',1);
COMMIT;
SELECT patient_id, first_name, last_name FROM patient WHERE first_name = 'Commit';
-- Expected: one row (the insert survived the COMMIT)
DELETE FROM patient WHERE first_name = 'Commit' AND last_name = 'Demo';

\echo '--- T16 VIEWS on unmodified sample data (expected values calculated for 11 Dec 2026)'
SELECT patient, vaccine, next_due_date, days_overdue FROM v_overdue_vaccinations ORDER BY patient_id, vaccine;
-- Expected: 5 rows: Mariama Turay (Pentavalent), Abdul Koroma (Polio, Measles), Samuel Kargbo (COVID-19), Musa Mansaray (Pentavalent)
SELECT vaccine, patients_vaccinated, coverage_pct FROM v_vaccine_coverage ORDER BY vaccine;
-- Expected (8 patients): BCG 2 / 25.0; COVID-19 1 / 12.5; Measles 1 / 12.5; Pentavalent 2 / 25.0; Polio 1 / 12.5; Yellow Fever 1 / 12.5

\echo '--- T17 INDEX: the partial index on next_due_date is usable'
BEGIN;
SET LOCAL enable_seqscan = off;
EXPLAIN SELECT * FROM vaccination WHERE next_due_date < CURRENT_DATE;
-- Expected: plan mentions idx_vacc_due (Index Scan or Bitmap Index Scan)
ROLLBACK;
