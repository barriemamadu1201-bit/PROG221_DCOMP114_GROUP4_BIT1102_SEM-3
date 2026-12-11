-- Removes every VaxTrack database object so the scripts can be run again from 01.
DROP VIEW IF EXISTS v_dose_status, v_vaccine_coverage, v_overdue_vaccinations, v_vaccination_history;
DROP PROCEDURE IF EXISTS sp_record_vaccination(INT, INT, INT, INT, VARCHAR, DATE);
DROP FUNCTION IF EXISTS fn_dose_due_date(INT, INT), fn_doses_received(INT, INT), fn_patient_age(DATE);
DROP TABLE IF EXISTS audit_log, clinic_setting, app_user, vt_appointment, vt_stock_batch,
                     vaccination, vaccine_stock, patient, vaccine, health_worker, facility, district CASCADE;
DROP FUNCTION IF EXISTS trg_vaccination_before(), trg_patient_audit();
