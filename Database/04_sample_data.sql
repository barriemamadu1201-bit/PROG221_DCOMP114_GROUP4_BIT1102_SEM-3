-- =====================================================================
-- 04  SAMPLE DATA (run after 03 so the triggers fire on the inserts)
-- =====================================================================
INSERT INTO district(name) VALUES ('Western Area Urban'),('Bo'),('Kenema'),('Bombali'),('Kono');

INSERT INTO facility(name, district_id) VALUES
 ('Connaught Hospital', 1), ('Bo Government Hospital', 2),
 ('Kenema Government Hospital', 3), ('Makeni Regional Hospital', 4);

INSERT INTO health_worker(first_name, last_name, role, facility_id) VALUES
 ('Fatmata','Kamara','Nurse',1), ('Mohamed','Sesay','Vaccinator',2),
 ('Aminata','Conteh','Midwife',3), ('Ibrahim','Bangura','Doctor',4);

INSERT INTO vaccine(name, manufacturer, doses_required, interval_days) VALUES
 ('BCG','Serum Institute',1,0), ('Polio (OPV)','Bio Farma',4,28),
 ('Pentavalent','Serum Institute',3,28), ('Measles','Serum Institute',2,180),
 ('Yellow Fever','Sanofi',1,0), ('COVID-19 (mRNA)','Pfizer',2,21);

INSERT INTO vaccine_stock(vaccine_id, facility_id, quantity)
SELECT v.vaccine_id, f.facility_id, 100 FROM vaccine v CROSS JOIN facility f;

INSERT INTO patient(first_name, last_name, dob, gender, phone, address, district_id) VALUES
 ('Mariama','Turay','2025-03-14','F','+23276100001','12 Wilkinson Rd',1),
 ('Abdul','Koroma','2024-11-02','M','+23277100002','5 Tikonko St',2),
 ('Isatu','Jalloh','2023-06-21','F','+23278100003','8 Hangha Rd',3),
 ('Samuel','Kargbo','1990-01-30','M','+23279100004','21 Rogbaneh Rd',4),
 ('Hawa','Sillah','2026-08-05','F','+23276100005','3 Kissy Rd',1),
 ('Musa','Mansaray','2022-12-12','M','+23288100006','17 Bo-Kenema Hwy',2),
 ('Kadiatu','Fofanah','1985-09-09','F','+23277100007','44 Hill Station',1),
 ('Ibrahim','Barrie','2026-10-01','M','+23278100008','9 Njala Rd',3);

-- next_due_date is filled in by trigger trg_vaccination_before where the series is incomplete
INSERT INTO vaccination(patient_id, vaccine_id, worker_id, dose_number, date_given, batch_number) VALUES
 (1,1,1,1,'2025-03-15','BCG-2501'),
 (1,3,1,1,'2025-05-01','PEN-2502'),
 (1,3,1,2,'2025-06-01','PEN-2503'),
 (2,2,2,1,'2025-01-10','OPV-2501'),
 (2,4,2,1,'2025-06-10','MEA-2501'),
 (3,5,3,1,'2024-09-01','YF-2401'),
 (4,6,4,1,'2026-09-01','CVD-2609'),
 (5,1,1,1,'2026-08-06','BCG-2608'),
 (6,3,2,1,'2023-03-01','PEN-2301');

INSERT INTO vt_stock_batch(vaccine_id, batch_number, quantity, expiry_date) VALUES
 (1,'BCG-2608',150,'2027-08-31'), (2,'OPV-2601',80,'2027-03-31'),
 (3,'PEN-2603',120,'2027-06-30'), (4,'MEA-2601',60,'2027-04-30'),
 (5,'YF-2601',40,'2027-01-31'),  (6,'CVD-2609',30,'2027-02-28');

INSERT INTO vt_appointment(patient_id, vaccine_id, worker_id, appt_date, appt_time, status, created_by) VALUES
 (1,3,1,'2027-01-10','10:30','Pending','system'),
 (4,6,4,'2027-01-12','09:00','Confirmed','system'),
 (2,2,2,'2027-01-15','11:00','Pending','system');
