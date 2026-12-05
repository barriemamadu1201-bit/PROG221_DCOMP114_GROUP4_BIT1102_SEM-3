"""Console demo of OOP concepts (no database needed). Run: python demo_oop.py"""
from datetime import date
from models import Patient, HealthWorker, Vaccine, VaccineSchedule, VaccinationRecord, Person
from registry import PatientRegistry

p = Patient("mariama", "turay", date(2025, 3, 14), "F", "+23276100001", patient_id=1)
w = HealthWorker("Fatmata", "Kamara", "Nurse", "Connaught Hospital", 1)
penta = Vaccine("Pentavalent", "Serum Institute", VaccineSchedule(3, 28), 3)
rec = VaccinationRecord(p, penta, w, 1, date(2026, 1, 1))

for person in (p, w):          # polymorphism
    print(person, "|", person.summary())
print("Age:", p.age, "| Next due:", rec.next_due, "| Overdue:", rec.is_overdue)
print("Valid phone?", Patient.is_valid_phone("+23276100001"), "| People created:", Person.total_created())
reg = PatientRegistry(); reg.add(p); print(reg.display(), len(reg))
try:
    p.first_name = ""
except ValueError as e:
    print("Encapsulation check:", e)
