# VaxTrack

A desktop vaccination tracking system for clinics and healthcare providers, built with Python, PyQt6 and PostgreSQL.

## Overview

VaxTrack helps clinic staff register patients, record vaccine doses, follow up on due and overdue vaccinations, book appointments and monitor vaccine stock.

## Features

- **Patients:** register, update, search, filter by district and import from CSV
- **Vaccinations:** record doses, view history and track next due dates
- **Appointments:** weekly schedule, status tracking, and email and SMS notices
- **Stock:** batch numbers, expiry dates and low-stock alerts
- **Reports and analytics:** coverage by district, uptake trends, CSV and PDF export
- **Security:** hashed passwords, user roles, permissions, login lockout and audit log
- **Interface:** light and dark themes

## Screenshot
**Login DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 103627" src="https://github.com/user-attachments/assets/7c1200dd-09df-45e7-8a76-4cd25f847c94" />

**Home DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 105148" src="https://github.com/user-attachments/assets/7fb2707e-cf12-4c87-b1d8-c66c004e55e8" />

**Patient DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 104147" src="https://github.com/user-attachments/assets/81956bb8-4715-4370-9afe-bc4e9a898917" />

**Vaccinations DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 104200" src="https://github.com/user-attachments/assets/6d4b4473-faf6-4792-9444-3a9cad3c84ca" />

**Appointments DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 104217" src="https://github.com/user-attachments/assets/1b61cc3e-8637-4e3a-b8d6-9a06ef8d831e" />

**Reports DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 105202 - Copy" src="https://github.com/user-attachments/assets/3ba22d33-cc71-42c6-b581-3b827528e123" />

**Analytic DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 105217" src="https://github.com/user-attachments/assets/b81fd4be-f0e8-4d92-b89c-8d360e93519b" />

**Stock/ Inventory DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 105230" src="https://github.com/user-attachments/assets/400827f6-7f6d-41a4-971b-793eefbe95c8" />

**Audit log DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 105245" src="https://github.com/user-attachments/assets/07ecde70-cbe5-43eb-8a23-45fd2a45c612" />

**Settings/ Clinic Profile DashBoard**
<img width="1366" height="768" alt="Screenshot 2026-12-05 105301" src="https://github.com/user-attachments/assets/5ae2b767-6aab-42e4-8872-6ffeb2834338" />

**Database**
<img width="1366" height="768" alt="Screenshot 2026-12-10 185719" src="https://github.com/user-attachments/assets/6c7fb5e9-6b16-4b2d-a769-2a2f4a79e4d9" />

**Code**
<img width="1366" height="768" alt="Screenshot 2026-12-10 190138" src="https://github.com/user-attachments/assets/2a350aef-71af-4d55-b7d7-bdde0911532b" />

## Technology

| Layer | Technology | Used for |
|---|---| ---|
| Language | Python 3.10+ | All application logic |
| Interface (GUI) | PyQt6 | Windows, forms, tables and custom-drawn charts |
| Database | PostgreSQL | Stores patients, vaccinations, appointments, stock, users and audit logs |
| Database driver | psycopg2 | Connects Python to PostgreSQL |
| Notifications | SMTP (email), Twilio (SMS) | Appointment confirmations and reminders over SMTP |
|Security |	PBKDF2-SHA256 with salt (hashlib, hmac) |	Password hashing |
| Files and reports |	csv, json, QPrinter |	CSV import and export, settings export, PDF reports |
| Styling	| Qt Style Sheets (QSS) |	Light and dark themes |

## Project Structure

| File | Purpose |
|---|---|
| `main.py` | User interface and application entry point |
| `db.py` | Database access |
| `demo_oop.py` | demo for demonstration |
| `models.py` | Object-oriented domain model |
| `registry.py` | In-memory patient cache and search |
| `notifier.py` | Email and SMS notifications |
| `schema.sql` | Database tables, views, functions, triggers and sample data |

## Installation

1. Install Python 3.10 or later and PostgreSQL.
2. Download or clone this repository and open a terminal in its folder.
3. Create a virtual environment and install the packages (Windows Command Prompt):

```
python -m venv .venv
.venv\Scripts\activate
pip install PyQt6 psycopg2-binary
```

4. Create the database and load the schema:

```
psql -U postgres -c "CREATE DATABASE \"VaxTrack_Project_Group4_BIT1102\";"
psql -U postgres -d VaxTrack_Project_Group4_BIT1102 -f schema.sql
```

5. Set your database password and run the application:

```
set VAX_PASSWORD=your_postgres_password
python main.py
```

On macOS or Linux, use `python3`, `source .venv/bin/activate` and `export`.

## Configuration

| Variable | Default |
|---|---|
| `VAX_DB` | `VaxTrack_Project_Group4_BIT1102` |
| `VAX_USER` | `postgres` |
| `VAX_PASSWORD` | Set this to your own password |
| `VAX_HOST` | `localhost` |
| `VAX_PORT` | `5432` |

Email and SMS are set up in the application under **Settings / Clinic Profile**.

## First Login

On a new installation, sign in with username `admin` and password `admin123`. **Change this password immediately.**

## Example Usage

1. Sign in.
2. Open **Patients**, enter the patient's details and click **Add**.
3. Open **Vaccinations**, choose the patient, vaccine, health worker, dose and batch number, then click **Record vaccination**.
4. Open **Appointments** to book the next visit.
5. Open **Reports** to view due and overdue doses.

## Digital Public Good Alignment

| Area | Current position |
|---|---|
| Sustainable Development Goal | Supports SDG 3: Good Health and Well-being |
| Open licence | Source code released under the MIT License |
| Open technology | Built with Python and PostgreSQL |
| Data export | Records can be exported as CSV |
| Privacy and security | Role-based access, password hashing and audit logging |

VaxTrack is a student project. It has not been assessed or registered as a Digital Public Good. Before use with real patient data it would need a privacy and security review, including stronger protection for stored email and SMS credentials.

## Known Limitations

- Stock added in the application is held separately from the stock used by the database recording procedure.
- Google and Microsoft sign-in are not enabled.

## Authors

Group 4 (BIT1102), PROG211 Object-Oriented Programming and DCOMP114 Database Systems, Limkokwing University, Sierra Leone.

- Mamadu Barrie 905005802
- Hawa Bah 905005961
- Arthur S. Leigh 905005571
- Ismatu Kamara 905005885
- Samuel Charlse Kamara 905006180
- Alpha Dumbuya 905007050

## License

Released under the MIT License. See [LICENSE](LICENSE). PyQt6 is licensed separately under GPL v3 or a commercial license.
#
