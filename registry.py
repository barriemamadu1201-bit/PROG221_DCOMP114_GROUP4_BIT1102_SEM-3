"""In-memory data structures (dict + list) used as a cache in front of PostgreSQL."""
from models import Patient


class PatientRegistry:
    def __init__(self):
        self._by_id: dict[int, Patient] = {}

    # --- basic operations -------------------------------------------------
    def add(self, p: Patient):
        if p.id is None:
            raise ValueError("Patient has no id")
        self._by_id[p.id] = p

    def update(self, p: Patient):
        if p.id not in self._by_id:
            raise KeyError("Patient not in registry")
        self._by_id[p.id] = p

    def delete(self, patient_id: int):
        self._by_id.pop(patient_id, None)

    def get(self, patient_id: int) -> Patient | None:
        return self._by_id.get(patient_id)

    def clear(self):
        self._by_id.clear()

    def all(self) -> list[Patient]:
        return sorted(self._by_id.values(), key=lambda p: (p.last_name, p.first_name))

    def display(self) -> list[str]:
        return [p.summary() for p in self.all()]

    # --- searching ---------------------------------------------------------
    @staticmethod
    def _matches(p: Patient, t: str) -> bool:
        phone = (p.phone or "").replace(" ", "").replace("-", "").lower()
        return (t in p.full_name.lower() or t in p.code.lower() or t in str(p.id)
                or t.replace(" ", "") in phone)

    def search(self, text: str) -> list[Patient]:
        t = text.lower().strip()
        return [p for p in self.all() if not t or self._matches(p, t)]

    def by_district(self, district_id) -> list[Patient]:
        return [p for p in self.all() if district_id is None or p.district_id == district_id]

    def filter(self, text: str = "", district_id=None, gender: str | None = None) -> list[Patient]:
        out = self.by_district(district_id)
        t = text.lower().strip()
        if t:
            out = [p for p in out if self._matches(p, t)]
        if gender:
            out = [p for p in out if p.gender == gender]
        return out

    def __len__(self):
        return len(self._by_id)

    def __iter__(self):
        return iter(self.all())

    def __contains__(self, patient_id):
        return patient_id in self._by_id
