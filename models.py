"""OOP domain model for VaxTrack.

Concepts shown: classes/objects, instance/class/static methods, encapsulation
(private attrs + @property), single inheritance, multiple inheritance (mixin),
abstract base class, polymorphism, and tuples for immutable data.
"""
from abc import ABC, abstractmethod
from collections import namedtuple
from datetime import date, timedelta

# Immutable value object (tuple)
VaccineSchedule = namedtuple("VaccineSchedule", ["doses_required", "interval_days"])


class Printable:
    """Mixin used for multiple inheritance."""

    def __init__(self):
        self.full_name = None

    def summary(self) -> str:
        return f"[{self.__class__.__name__}] {self.full_name}"


class Person(ABC):
    """Abstract base class: every person has a name and must describe their role."""

    _count = 0  # class attribute

    def __init__(self, first_name: str, last_name: str, person_id: int | None = None):
        self.__first_name = None
        self.__last_name = None
        self.first_name = first_name
        self.last_name = last_name
        self._id = person_id
        Person._count += 1

    # --- encapsulation: getters/setters via @property ---
    @property
    def first_name(self) -> str:
        return self.__first_name

    @first_name.setter
    def first_name(self, value: str):
        if not value or not value.strip():
            raise ValueError("First name cannot be empty")
        self.__first_name = value.strip().title()

    @property
    def last_name(self) -> str:
        return self.__last_name

    @last_name.setter
    def last_name(self, value: str):
        if not value or not value.strip():
            raise ValueError("Last name cannot be empty")
        self.__last_name = value.strip().title()

    @property
    def id(self):
        return self._id

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @abstractmethod
    def role(self) -> str:
        """Polymorphic method implemented by each subclass."""

    @classmethod
    def total_created(cls) -> int:
        return Person._count

    def __str__(self):
        return f"{self.full_name} ({self.role()})"


class Patient(Person, Printable):  # single (Person) + multiple (Printable) inheritance
    GENDERS = {"F": "Female", "M": "Male"}

    def __init__(self, first_name, last_name, dob: date, gender: str, phone="", address="",
                 district="", patient_id=None, district_id=None):
        super().__init__(first_name, last_name, patient_id)
        self.__dob = None
        self.__gender = None
        self.dob = dob
        self.gender = gender
        self.phone = phone
        self.address = address
        self.district = district
        self.district_id = district_id

    @property
    def dob(self) -> date:
        return self.__dob

    @dob.setter
    def dob(self, value: date):
        if value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        self.__dob = value

    @property
    def gender(self) -> str:
        return self.__gender

    @gender.setter
    def gender(self, value: str):
        v = str(value or "").strip()
        if not v:
            raise ValueError("Gender is required")
        self.__gender = v[:1].upper() if v.lower() in ("f", "m", "female", "male") else v

    @property
    def gender_label(self) -> str | None:
        return self.GENDERS.get(self.__gender, self.__gender)

    @property
    def code(self) -> str:
        pid = self.id
        if pid is None:
            return "P-?????"
        return f"P-{int(pid):05d}"


    @property
    def age(self) -> int:
        t = date.today()
        return t.year - self.__dob.year - ((t.month, t.day) < (self.__dob.month, self.__dob.day))

    @property
    def is_adult(self) -> bool:
        return self.age >= 18

    @property
    def age_group(self) -> str:
        return "Adult" if self.is_adult else "Child"

    @staticmethod
    def is_valid_phone(phone: str) -> bool:
        digits = phone.replace("+", "").replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
        return digits == "" or (digits.isdigit() and 8 <= len(digits) <= 15)

    def to_row(self) -> dict:
        """Flat dictionary used by the GUI tables (keys starting with _ are not searched)."""
        return {"code": self.code, "first_name": self.first_name, "last_name": self.last_name,
                "dob": self.dob, "gender": self.gender_label, "phone": self.phone or "",
                "address": self.address or "", "district": self.district or "", "_obj": self}

    def role(self) -> str:
        return "Patient"


class HealthWorker(Person, Printable):
    ROLES = ("Nurse", "Doctor", "Vaccinator", "Midwife")

    def __init__(self, first_name, last_name, job_role: str, facility="", worker_id=None):
        super().__init__(first_name, last_name, worker_id)
        if job_role not in self.ROLES:
            raise ValueError(f"Role must be one of {self.ROLES}")
        self._job_role = job_role
        self.facility = facility

    def role(self) -> str:
        return self._job_role


class User(Person, Printable):
    """A person who signs in to VaxTrack. Permissions drive what the GUI allows."""
    ROLES = ("admin", "doctor", "nurse")
    ROLE_PERMS = {"admin": (True, True, True), "doctor": (True, False, True), "nurse": (True, False, False)}

    def __init__(self, username, full_name, role_key="nurse", email="", can_add=None, can_delete=None,
                 can_export=None, user_id=None, active=True):
        parts = (full_name or "").strip().split(None, 1) or [username]
        super().__init__(parts[0], parts[1] if len(parts) > 1 else ".", user_id)
        if role_key not in self.ROLES:
            raise ValueError(f"Role must be one of {self.ROLES}")
        self.username = username
        self.display_name = (full_name or username).strip()
        self.email = email or ""
        self.role_key = role_key
        self.active = active
        d = self.ROLE_PERMS[role_key]
        self._perms = {"add": d[0] if can_add is None else bool(can_add),
                       "delete": d[1] if can_delete is None else bool(can_delete),
                       "export": d[2] if can_export is None else bool(can_export)}

    @classmethod
    def from_row(cls, r: dict) -> "User":
        return cls(r["username"], r["full_name"], r["role"], r.get("email") or "", r.get("can_add"),
                   r.get("can_delete"), r.get("can_export"), r.get("user_id"), r.get("active", True))

    @property
    def is_admin(self) -> bool:
        return self.role_key == "admin"

    @property
    def first_name_only(self) -> str:
        return self.display_name.split()[0]

    def can(self, action: str) -> bool:
        return True if self.is_admin else self._perms.get(action, False)

    def role(self) -> str:
        return self.role_key.title()


class Vaccine:
    def __init__(self, name: str, manufacturer: str, schedule: VaccineSchedule, vaccine_id=None):
        self.id = vaccine_id
        self.name = name
        self.manufacturer = manufacturer
        self.schedule = schedule

    def next_due(self, dose_given: int, given_on: date) -> date | None:
        if dose_given >= self.schedule.doses_required:
            return None
        return given_on + timedelta(days=self.schedule.interval_days)


class VaccinationRecord:
    def __init__(self, patient: Patient, vaccine: Vaccine, worker: HealthWorker,
                 dose_number: int, date_given: date | None = None, batch: str = ""):
        self.patient, self.vaccine, self.worker = patient, vaccine, worker
        self.dose_number = dose_number
        self.date_given = date_given or date.today()
        self.batch = batch
        self.next_due = vaccine.next_due(dose_number, self.date_given)

    @property
    def is_overdue(self) -> bool:
        return self.next_due is not None and self.next_due < date.today()


class StockBatch:
    """One batch of a vaccine in the clinic fridge."""

    def __init__(self, vaccine: str, batch_number: str, quantity: int, expiry: date,
                 storage_temp="2-8°C", batch_id=None, vaccine_id=None):
        if quantity < 0:
            raise ValueError("Quantity cannot be negative")
        self.vaccine, self.batch_number, self.quantity = vaccine, batch_number, quantity
        self.expiry, self.storage_temp = expiry, storage_temp
        self.id, self.vaccine_id = batch_id, vaccine_id

    @classmethod
    def from_row(cls, r: dict) -> "StockBatch":
        return cls(r["vaccine"], r["batch_number"], int(r["quantity"]), r["expiry_date"],
                   r.get("storage_temp") or "2-8°C", r.get("batch_id"), r.get("vaccine_id"))

    @property
    def expired(self) -> bool:
        return self.expiry < date.today()

    @property
    def usable(self) -> bool:
        return not self.expired and self.quantity > 0

    def status(self, low_threshold: int = 100) -> str:
        if self.expired:
            return "Expired"
        if self.quantity <= 0:
            return "Out of Stock"
        return "Low Stock" if self.quantity < low_threshold else "In Stock"


class Appointment:
    STATUSES = ("Pending", "Confirmed", "Completed", "Cancelled", "No-show")

    def __init__(self, when: date, at, status="Pending", notes="", allow_past=False):
        if status not in self.STATUSES:
            raise ValueError(f"Status must be one of {self.STATUSES}")
        if when < date.today() and not allow_past:
            raise ValueError("Appointments cannot be booked in the past")
        self.when, self.at, self.status, self.notes = when, at, status, notes
