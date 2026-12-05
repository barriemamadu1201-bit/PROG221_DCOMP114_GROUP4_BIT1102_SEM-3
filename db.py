"""PostgreSQL access layer for VaxTrack (psycopg2). Configure via environment variables."""
import hashlib
import hmac
import os
import platform
import socket
from datetime import date

import psycopg2
from psycopg2.extras import RealDictCursor

DEFAULT_ADMIN = ("admin", "admin123")
ROLE_DEFAULTS = {"admin": (True, True, True), "doctor": (True, False, True), "nurse": (True, False, False)}
SETTING_DEFAULTS = {
    "clinic_name": "VaxTrack Clinic", "address": "", "phone": "", "email": "",
    "working_hours": "Mon - Fri • 8:00 AM – 5:00 PM", "logo_b64": "",
    "offered_vaccines": "", "low_stock_threshold": "100",
    "notify_email": "0", "notify_sms": "0", "auto_reminders": "1", "reminder_days": "1",
    "smtp_host": "", "smtp_port": "587", "smtp_user": "", "smtp_password": "", "smtp_from": "",
    "twilio_sid": "", "twilio_token": "", "twilio_from": "",
}
_device_cache = []


def _hash(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000).hex()


def _device() -> str:
    if not _device_cache:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"
        _device_cache.append(f"{ip} • {platform.node()} / {platform.system()} {platform.release()}")
    return _device_cache[0]


def patient_code(pid) -> str:
    return f"P-{int(pid):05d}"


class Database:
    def __init__(self):
        self.conn = psycopg2.connect(
            dbname=os.getenv("VAX_DB", "VaxTrack_Project_Group4_BIT1102"),
            user=os.getenv("VAX_USER", "postgres"),
            password=os.getenv("VAX_PASSWORD", "2007"),
            host=os.getenv("VAX_HOST", "localhost"),
            port=os.getenv("VAX_PORT", "5432"),
        )

    # ================================================================ core
    def query(self, sql, params=None):
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params)
                rows = cur.fetchall()
            self.conn.commit()
            return rows
        except Exception:
            self.conn.rollback()
            raise

    def execute(self, sql, params=None):
        """Run a write; commit on success, ROLLBACK on error and re-raise."""
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # ================================================================ schema
    def ensure_schema(self):
        """Create / upgrade the application tables and seed the default admin."""
        steps = [
            """CREATE TABLE IF NOT EXISTS app_user (
                   user_id SERIAL PRIMARY KEY,
                   username TEXT UNIQUE NOT NULL,
                   full_name TEXT NOT NULL,
                   role TEXT NOT NULL DEFAULT 'nurse',
                   password_hash TEXT NOT NULL,
                   salt TEXT NOT NULL,
                   active BOOLEAN NOT NULL DEFAULT TRUE,
                   created_at TIMESTAMPTZ NOT NULL DEFAULT now())""",
            "ALTER TABLE app_user ADD COLUMN IF NOT EXISTS email TEXT",
            "ALTER TABLE app_user ADD COLUMN IF NOT EXISTS can_add BOOLEAN NOT NULL DEFAULT TRUE",
            "ALTER TABLE app_user ADD COLUMN IF NOT EXISTS can_delete BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE app_user ADD COLUMN IF NOT EXISTS can_export BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE app_user DROP CONSTRAINT IF EXISTS app_user_role_check",
            "UPDATE app_user SET role='nurse' WHERE role='staff'",
            "ALTER TABLE app_user DROP CONSTRAINT IF EXISTS app_user_role_chk",
            "ALTER TABLE app_user ADD CONSTRAINT app_user_role_chk CHECK (role IN ('admin','doctor','nurse'))",
            "UPDATE app_user SET can_add=TRUE, can_delete=TRUE, can_export=TRUE WHERE role='admin'",
            """CREATE TABLE IF NOT EXISTS audit_log (
                   log_id SERIAL PRIMARY KEY,
                   at TIMESTAMPTZ NOT NULL DEFAULT now(),
                   username TEXT,
                   action TEXT NOT NULL,
                   details TEXT)""",
            "ALTER TABLE audit_log ADD COLUMN IF NOT EXISTS patient_code TEXT",
            "ALTER TABLE audit_log ADD COLUMN IF NOT EXISTS device TEXT",
            """CREATE TABLE IF NOT EXISTS clinic_setting (
                   setting_key TEXT PRIMARY KEY,
                   setting_value TEXT)""",
            """CREATE TABLE IF NOT EXISTS vt_appointment (
                   appt_id SERIAL PRIMARY KEY,
                   patient_id INT NOT NULL REFERENCES patient(patient_id) ON DELETE CASCADE,
                   vaccine_id INT REFERENCES vaccine(vaccine_id) ON DELETE SET NULL,
                   appt_date DATE NOT NULL,
                   appt_time TIME NOT NULL,
                   status TEXT NOT NULL DEFAULT 'Pending'
                          CHECK (status IN ('Pending','Confirmed','Completed','Cancelled','No-show')),
                   notes TEXT,
                   created_by TEXT,
                   created_at TIMESTAMPTZ NOT NULL DEFAULT now())""",
            "ALTER TABLE patient ADD COLUMN IF NOT EXISTS email TEXT",
            "ALTER TABLE vt_appointment ADD COLUMN IF NOT EXISTS worker_id INT REFERENCES health_worker(worker_id) ON DELETE SET NULL",
            "ALTER TABLE vt_appointment ADD COLUMN IF NOT EXISTS confirmation_sent_at TIMESTAMPTZ",
            "ALTER TABLE vt_appointment ADD COLUMN IF NOT EXISTS reminder_sent_at TIMESTAMPTZ",
            """CREATE TABLE IF NOT EXISTS vt_stock_batch (
                   batch_id SERIAL PRIMARY KEY,
                   vaccine_id INT NOT NULL REFERENCES vaccine(vaccine_id) ON DELETE CASCADE,
                   batch_number TEXT UNIQUE NOT NULL,
                   quantity INT NOT NULL CHECK (quantity >= 0),
                   expiry_date DATE NOT NULL,
                   storage_temp TEXT NOT NULL DEFAULT '2-8°C',
                   created_at TIMESTAMPTZ NOT NULL DEFAULT now())""",
        ]
        for sql in steps:
            self.execute(sql)
        self._repair_audit_table()
        if self.query("SELECT COUNT(*) AS n FROM app_user")[0]["n"] == 0:
            self.create_user(DEFAULT_ADMIN[0], "System Administrator", "admin", DEFAULT_ADMIN[1],
                             email="admin@vaxtrackclinic.com")
        self.execute("UPDATE app_user SET email='admin@vaxtrackclinic.com' WHERE username=%s AND email IS NULL",
                     (DEFAULT_ADMIN[0],))

    # ================================================================ auth
    def _repair_audit_table(self):
        """Older databases have an audit_log with different column names. Add the columns
        this app needs and copy existing data across so the Audit Log page works."""
        cols = {r["column_name"] for r in self.query(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = 'audit_log'")}
        wanted = {
            "username": ("user_name", "user", "app_user", "performed_by", "actor", "user_id", "login"),
            "action":   ("event", "activity", "action_type"),
            "details":  ("detail", "description", "message", "notes"),
            "at":       ("logged_at", "created_at", "timestamp", "log_time", "event_time", "time"),
        }
        ddl = {"username": "TEXT", "action": "TEXT", "details": "TEXT",
               "at": "TIMESTAMPTZ NOT NULL DEFAULT now()"}
        for col, old_names in wanted.items():
            if col in cols:
                continue
            self.execute(f'ALTER TABLE audit_log ADD COLUMN "{col}" {ddl[col]}')
            for old in old_names:
                if old in cols:
                    try:
                        self.execute(f'UPDATE audit_log SET "{col}" = "{old}"::{ "timestamptz" if col == "at" else "text" }')
                    except Exception:
                        pass
                    break
        self.execute("UPDATE audit_log SET action = 'Event' WHERE action IS NULL")

    def authenticate(self, username, password):
        rows = self.query("""SELECT user_id, username, full_name, email, role, can_add, can_delete,
                                    can_export, active, password_hash, salt
                             FROM app_user WHERE username=%s AND active""", (username.strip().lower(),))
        if not rows:
            return None
        r = rows[0]
        if not hmac.compare_digest(_hash(password, bytes.fromhex(r["salt"])), r["password_hash"]):
            return None
        return {k: r[k] for k in ("user_id", "username", "full_name", "email", "role",
                                  "can_add", "can_delete", "can_export", "active")}

    def default_admin_active(self) -> bool:
        rows = self.query("SELECT password_hash, salt FROM app_user WHERE username=%s AND active", (DEFAULT_ADMIN[0],))
        return bool(rows) and hmac.compare_digest(
            _hash(DEFAULT_ADMIN[1], bytes.fromhex(rows[0]["salt"])), rows[0]["password_hash"])

    def create_user(self, username, full_name, role, password, email="", active=True):
        salt = os.urandom(16)
        a, d, e = ROLE_DEFAULTS[role]
        self.execute("""INSERT INTO app_user(username, full_name, email, role, password_hash, salt, active,
                                             can_add, can_delete, can_export)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                     (username.strip().lower(), full_name.strip(), email.strip() or None, role,
                      _hash(password, salt), salt.hex(), active, a, d, e))

    def list_users(self):
        return self.query("""SELECT user_id, username, full_name, COALESCE(email,'') AS email, role,
                                    can_add, can_delete, can_export, active
                             FROM app_user ORDER BY user_id""")

    def update_access(self, user_id, role, can_add, can_delete, can_export, active):
        self.execute("""UPDATE app_user SET role=%s, can_add=%s, can_delete=%s, can_export=%s, active=%s
                        WHERE user_id=%s""", (role, can_add, can_delete, can_export, active, user_id))

    def set_password(self, user_id, password):
        salt = os.urandom(16)
        self.execute("UPDATE app_user SET password_hash=%s, salt=%s WHERE user_id=%s",
                     (_hash(password, salt), salt.hex(), user_id))

    def delete_user(self, user_id):
        self.execute("DELETE FROM app_user WHERE user_id=%s", (user_id,))

    # ================================================================ audit
    def log(self, username, action, details="", patient=None):
        try:
            self.execute("""INSERT INTO audit_log(username, action, details, patient_code, device)
                            VALUES (%s,%s,%s,%s,%s)""", (username, action, details, patient, _device()))
        except Exception:
            pass

    def audit_filters(self):
        users = [r["username"] for r in self.query(
            "SELECT DISTINCT username FROM audit_log WHERE username IS NOT NULL ORDER BY 1")]
        actions = [r["action"] for r in self.query("SELECT DISTINCT action FROM audit_log ORDER BY 1")]
        return users, actions

    def audit_rows(self, d_from, d_to, user=None, action=None, limit=2000):
        return self.query(
            """SELECT to_char(at,'YYYY-MM-DD HH24:MI:SS') AS timestamp, username AS "user", action,
                      COALESCE(patient_code,'') AS patient_id, COALESCE(details,'') AS details,
                      COALESCE(device,'') AS ip_device
               FROM audit_log
               WHERE at::date BETWEEN %s AND %s
                 AND (%s::text IS NULL OR username = %s)
                 AND (%s::text IS NULL OR action = %s)
               ORDER BY log_id DESC LIMIT %s""",
            (d_from, d_to, user, user, action, action, limit))

    def audit_stats(self):
        return self.query(
            """SELECT COUNT(*) AS total,
                      COUNT(*) FILTER (WHERE action = 'Login') AS logins,
                      COUNT(*) FILTER (WHERE action ~ %s) AS edits,
                      COUNT(*) FILTER (WHERE action ~ %s) AS deletes
               FROM audit_log WHERE at::date = CURRENT_DATE""",
            ("^(Added|Updated|Recorded|Booked|Changed|Imported)", "^Deleted"))[0]

    # ================================================================ settings
    def get_settings(self):
        s = dict(SETTING_DEFAULTS)
        s.update({r["setting_key"]: r["setting_value"] or "" for r in
                  self.query("SELECT setting_key, setting_value FROM clinic_setting")})
        return s

    def save_settings(self, values: dict):
        for k, v in values.items():
            self.execute("""INSERT INTO clinic_setting(setting_key, setting_value) VALUES (%s,%s)
                            ON CONFLICT (setting_key) DO UPDATE SET setting_value = EXCLUDED.setting_value""",
                         (k, v))

    def low_threshold(self) -> int:
        try:
            return int(self.get_settings()["low_stock_threshold"])
        except ValueError:
            return 100

    # ================================================================ patients
    def list_patients(self):
        return self.query(
            """SELECT p.patient_id, p.first_name, p.last_name, p.dob, p.gender, p.phone, p.address,
                      p.district_id, d.name AS district
               FROM patient p LEFT JOIN district d ON d.district_id = p.district_id
               ORDER BY p.last_name, p.first_name""")

    def add_patient(self, p, district_id):
        rows = self.query(
            """INSERT INTO patient(first_name,last_name,dob,gender,phone,address,district_id)
               VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING patient_id""",
            (p.first_name, p.last_name, p.dob, p.gender, p.phone, p.address, district_id))
        return rows[0]["patient_id"]

    def update_patient(self, pid, p, district_id):
        self.execute(
            """UPDATE patient SET first_name=%s,last_name=%s,dob=%s,gender=%s,phone=%s,
               address=%s,district_id=%s WHERE patient_id=%s""",
            (p.first_name, p.last_name, p.dob, p.gender, p.phone, p.address, district_id, pid))

    def delete_patient(self, pid):
        self.execute("DELETE FROM patient WHERE patient_id=%s", (pid,))

    # ================================================================ lookups
    def districts(self):
        return self.query("SELECT district_id, name FROM district ORDER BY name")

    def vaccines(self):
        return self.query("SELECT * FROM vaccine ORDER BY name")

    def offered_vaccines(self):
        names = [n for n in self.get_settings()["offered_vaccines"].split("|") if n]
        allv = self.vaccines()
        return [v for v in allv if v["name"] in names] if names else allv

    def workers(self):
        return self.query("SELECT worker_id, first_name||' '||last_name AS name FROM health_worker ORDER BY 2")

    # ================================================================ vaccinations
    def history(self, patient_id):
        return self.query("SELECT vaccine, dose, date_given, next_due_date, batch_number, administered_by "
                          "FROM v_vaccination_history WHERE patient_id=%s ORDER BY date_given", (patient_id,))

    def record_vaccination(self, patient_id, vaccine_id, worker_id, dose, batch):
        self.execute("CALL sp_record_vaccination(%s,%s,%s,%s,%s)",
                     (patient_id, vaccine_id, worker_id, dose, batch or None))

    def vaccination_log(self):
        return self.query(
            """SELECT h.patient_id, p.first_name || ' ' || p.last_name AS patient, h.vaccine, h.dose,
                      h.batch_number, h.date_given, h.administered_by, h.next_due_date
               FROM v_vaccination_history h JOIN patient p ON p.patient_id = h.patient_id
               ORDER BY h.date_given DESC, h.dose DESC""")

    # ================================================================ due / overdue
    def due_list(self):
        """Next due date per patient and vaccine, using only the latest dose given."""
        return self.query(
            """SELECT patient_id, patient, phone, vaccine, due_date, age,
                      CASE WHEN due_date < CURRENT_DATE THEN CURRENT_DATE - due_date ELSE NULL END AS days_overdue,
                      CASE WHEN due_date < CURRENT_DATE THEN 'Overdue'
                           WHEN due_date <= CURRENT_DATE + 7 THEN 'Due soon'
                           ELSE 'Upcoming' END AS status
               FROM (
                   SELECT DISTINCT ON (h.patient_id, h.vaccine)
                          h.patient_id, p.first_name || ' ' || p.last_name AS patient, p.phone,
                          h.vaccine, h.next_due_date AS due_date, fn_patient_age(p.dob) AS age
                   FROM v_vaccination_history h JOIN patient p ON p.patient_id = h.patient_id
                   ORDER BY h.patient_id, h.vaccine, h.date_given DESC, h.dose DESC
               ) latest
               WHERE due_date IS NOT NULL
               ORDER BY due_date""")

    def dose_status(self):
        """Latest dose of every vaccine for every vaccinated patient, with its next due date
        (which may be empty when the series is complete). Used by the Reports search."""
        return self.query(
            """SELECT patient_id, patient, phone, vaccine, dose, date_given, due_date, age,
                      CASE WHEN due_date < CURRENT_DATE THEN CURRENT_DATE - due_date ELSE NULL END AS days_overdue,
                      CASE WHEN due_date IS NULL THEN 'Complete'
                           WHEN due_date < CURRENT_DATE THEN 'Overdue'
                           WHEN due_date <= CURRENT_DATE + 7 THEN 'Due soon'
                           ELSE 'Upcoming' END AS status
               FROM (
                   SELECT DISTINCT ON (h.patient_id, h.vaccine)
                          h.patient_id, p.first_name || ' ' || p.last_name AS patient, p.phone,
                          h.vaccine, h.dose::text AS dose, h.date_given, h.next_due_date AS due_date,
                          fn_patient_age(p.dob) AS age
                   FROM v_vaccination_history h JOIN patient p ON p.patient_id = h.patient_id
                   ORDER BY h.patient_id, h.vaccine, h.date_given DESC, h.dose DESC
               ) latest
               ORDER BY patient, vaccine""")

    # ================================================================ dashboard / reports
    def vaccinated_counts(self):
        return self.query(
            """SELECT COUNT(DISTINCT h.patient_id) AS total,
                      COUNT(DISTINCT h.patient_id) FILTER (WHERE fn_patient_age(p.dob) >= 18) AS adults,
                      COUNT(DISTINCT h.patient_id) FILTER (WHERE fn_patient_age(p.dob) < 18) AS children
               FROM v_vaccination_history h JOIN patient p ON p.patient_id = h.patient_id""")[0]

    def vaccinated_this_month(self):
        return self.query(
            """WITH firsts AS (SELECT patient_id, MIN(date_given) AS d FROM v_vaccination_history GROUP BY patient_id)
               SELECT COUNT(*) FILTER (WHERE f.d >= date_trunc('month', CURRENT_DATE)) AS total,
                      COUNT(*) FILTER (WHERE f.d >= date_trunc('month', CURRENT_DATE)
                                         AND fn_patient_age(p.dob) >= 18) AS adults,
                      COUNT(*) FILTER (WHERE f.d >= date_trunc('month', CURRENT_DATE)
                                         AND fn_patient_age(p.dob) < 18) AS children
               FROM firsts f JOIN patient p ON p.patient_id = f.patient_id""")[0]

    def doses_by_vaccine(self, days=30):
        return self.query(
            """SELECT vaccine, COUNT(*) AS doses FROM v_vaccination_history
               WHERE date_given >= CURRENT_DATE - %s GROUP BY vaccine ORDER BY doses DESC""", (days,))

    def dashboard_stats(self):
        c = self.vaccinated_counts()
        due = self.due_list()
        t = self.query("""SELECT COUNT(*) FILTER (WHERE date_given = CURRENT_DATE) AS today,
                                 COUNT(*) FILTER (WHERE date_given = CURRENT_DATE - 1) AS yesterday
                          FROM v_vaccination_history""")[0]
        thr = self.low_threshold()
        low = sorted({r["vaccine"] for r in self.stock_list()
                      if r["expiry_date"] >= date.today() and r["quantity"] < thr})
        return {"patients": self.query("SELECT COUNT(*) AS n FROM patient")[0]["n"],
                "vaccinated": c["total"], "today": t["today"], "yesterday": t["yesterday"],
                "overdue": sum(1 for r in due if r["status"] == "Overdue"),
                "soon": sum(1 for r in due if r["status"] == "Due soon"), "low_stock": low}

    # ================================================================ analytics
    def coverage_by_district(self, vaccine=None, d_from=None, d_to=None):
        rows = self.query(
            """SELECT d.district_id, d.name AS district,
                      COUNT(DISTINCT p.patient_id) AS patients,
                      COUNT(DISTINCT h.patient_id) AS vaccinated
               FROM district d
               LEFT JOIN patient p ON p.district_id = d.district_id
               LEFT JOIN v_vaccination_history h ON h.patient_id = p.patient_id
                    AND (%s::text IS NULL OR h.vaccine = %s) AND h.date_given BETWEEN %s AND %s
               GROUP BY d.district_id, d.name ORDER BY d.name""", (vaccine, vaccine, d_from, d_to))
        for r in rows:
            r["coverage_pct"] = round(100.0 * r["vaccinated"] / r["patients"], 1) if r["patients"] else 0.0
        return rows

    def uptake_trend(self, d_from, d_to, vaccine=None, district_id=None):
        rows = self.query(
            """SELECT date_trunc('month', h.date_given)::date AS m, COUNT(*) AS doses
               FROM v_vaccination_history h JOIN patient p ON p.patient_id = h.patient_id
               WHERE h.date_given BETWEEN %s AND %s
                 AND (%s::text IS NULL OR h.vaccine = %s)
                 AND (%s::int IS NULL OR p.district_id = %s)
               GROUP BY 1 ORDER BY 1""", (d_from, d_to, vaccine, vaccine, district_id, district_id))
        have = {r["m"].strftime("%Y-%m"): r["doses"] for r in rows}
        out, y, m = [], d_from.year, d_from.month
        while (y, m) <= (d_to.year, d_to.month):
            out.append((date(y, m, 1).strftime("%b"), have.get(f"{y}-{m:02d}", 0)))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return out

    def missed_stats(self, d_from, d_to):
        return self.query(
            """SELECT COUNT(*) AS total,
                      COUNT(*) FILTER (WHERE status = 'No-show') AS no_show,
                      COUNT(*) FILTER (WHERE status = 'Cancelled') AS cancelled
               FROM vt_appointment WHERE appt_date BETWEEN %s AND LEAST(%s::date, CURRENT_DATE)""",
            (d_from, d_to))[0]

    # ================================================================ appointments
    def add_appointment(self, patient_id, vaccine_id, appt_date, appt_time, notes, user, worker_id=None):
        return self.query(
            """INSERT INTO vt_appointment(patient_id, vaccine_id, appt_date, appt_time, notes, created_by, worker_id)
               VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING appt_id""",
            (patient_id, vaccine_id, appt_date, appt_time, notes or None, user, worker_id))[0]["appt_id"]

    def appointments(self, d_from, d_to):
        return self.query(
            """SELECT a.appt_id, a.patient_id, p.first_name || ' ' || p.last_name AS patient,
                      COALESCE(v.name, '—') AS vaccine, a.appt_date, to_char(a.appt_time,'HH24:MI') AS time,
                      a.status, COALESCE(a.notes,'') AS notes,
                      COALESCE(w.first_name || ' ' || w.last_name, '') AS doctor
               FROM vt_appointment a JOIN patient p ON p.patient_id = a.patient_id
               LEFT JOIN vaccine v ON v.vaccine_id = a.vaccine_id
               LEFT JOIN health_worker w ON w.worker_id = a.worker_id
               WHERE a.appt_date BETWEEN %s AND %s ORDER BY a.appt_date, a.appt_time""", (d_from, d_to))

    # ---- notifications
    _INFO_SQL = """SELECT a.appt_id, a.patient_id, p.first_name || ' ' || p.last_name AS patient,
                          p.phone, p.email, COALESCE(v.name, 'Vaccination') AS vaccine, a.appt_date,
                          to_char(a.appt_time,'HH24:MI') AS time,
                          COALESCE(w.first_name || ' ' || w.last_name, '') AS doctor
                   FROM vt_appointment a JOIN patient p ON p.patient_id = a.patient_id
                   LEFT JOIN vaccine v ON v.vaccine_id = a.vaccine_id
                   LEFT JOIN health_worker w ON w.worker_id = a.worker_id"""

    def appointment_info(self, appt_id):
        rows = self.query(self._INFO_SQL + " WHERE a.appt_id = %s", (appt_id,))
        return rows[0] if rows else None

    def due_reminders(self, days_before):
        """Pending / confirmed appointments within the next N days that have not been reminded."""
        return self.query(
            self._INFO_SQL + """ WHERE a.status IN ('Pending','Confirmed') AND a.reminder_sent_at IS NULL
                                  AND a.appt_date BETWEEN CURRENT_DATE AND CURRENT_DATE + %s
                                ORDER BY a.appt_date, a.appt_time""", (int(days_before),))

    def mark_notified(self, appt_id, kind):
        col = "reminder_sent_at" if kind == "reminder" else "confirmation_sent_at"
        self.execute(f"UPDATE vt_appointment SET {col} = now() WHERE appt_id = %s", (appt_id,))

    def patient_email(self, pid):
        r = self.query("SELECT COALESCE(email,'') AS email FROM patient WHERE patient_id=%s", (pid,))
        return r[0]["email"] if r else ""

    def set_patient_email(self, pid, email):
        self.execute("UPDATE patient SET email=%s WHERE patient_id=%s", (email.strip() or None, pid))

    def set_appointment_status(self, appt_id, status):
        self.execute("UPDATE vt_appointment SET status=%s WHERE appt_id=%s", (status, appt_id))

    def appointment_stats(self):
        return self.query(
            """SELECT COUNT(*) FILTER (WHERE appt_date = CURRENT_DATE) AS today,
                      COUNT(*) FILTER (WHERE appt_date = CURRENT_DATE AND status IN ('Pending','Confirmed')) AS remaining,
                      COUNT(*) FILTER (WHERE appt_date = CURRENT_DATE AND status = 'Completed') AS completed,
                      COUNT(*) FILTER (WHERE appt_date > CURRENT_DATE AND appt_date <= CURRENT_DATE + 7
                                         AND status IN ('Pending','Confirmed')) AS upcoming,
                      COUNT(*) FILTER (WHERE status = 'No-show' AND appt_date >= CURRENT_DATE - 7) AS missed
               FROM vt_appointment""")[0]

    # ================================================================ stock
    def stock_list(self):
        return self.query(
            """SELECT b.batch_id, b.vaccine_id, v.name AS vaccine, b.batch_number, b.quantity,
                      b.expiry_date, b.storage_temp
               FROM vt_stock_batch b JOIN vaccine v ON v.vaccine_id = b.vaccine_id
               ORDER BY v.name, b.expiry_date""")

    def get_batch(self, batch_number):
        rows = self.query(
            """SELECT b.batch_id, b.vaccine_id, v.name AS vaccine, b.batch_number, b.quantity,
                      b.expiry_date, b.storage_temp
               FROM vt_stock_batch b JOIN vaccine v ON v.vaccine_id = b.vaccine_id
               WHERE b.batch_number = %s""", (batch_number,))
        return rows[0] if rows else None

    def batches_for_vaccine(self, vaccine_id):
        return self.query(
            """SELECT batch_number, quantity, expiry_date FROM vt_stock_batch
               WHERE vaccine_id = %s AND quantity > 0 AND expiry_date >= CURRENT_DATE
               ORDER BY expiry_date""", (vaccine_id,))

    def add_stock(self, vaccine_id, batch, qty, expiry, temp):
        self.execute(
            """INSERT INTO vt_stock_batch(vaccine_id, batch_number, quantity, expiry_date, storage_temp)
               VALUES (%s,%s,%s,%s,%s)
               ON CONFLICT (batch_number) DO UPDATE SET quantity = vt_stock_batch.quantity + EXCLUDED.quantity""",
            (vaccine_id, batch.strip(), qty, expiry, temp.strip() or "2-8°C"))

    def consume_dose(self, batch_number) -> bool:
        rows = self.query("UPDATE vt_stock_batch SET quantity = quantity - 1 "
                          "WHERE batch_number = %s AND quantity > 0 RETURNING quantity", (batch_number,))
        return bool(rows)
