"""VaxTrack notifications: appointment confirmations and reminders by email and SMS.

Email uses any SMTP server (Gmail, Outlook, your clinic's mail server).
SMS uses the Twilio REST API (no extra Python package needed).
Settings are read from the clinic_setting table (Settings page > Notifications).
"""
import base64
import json
import smtplib
import ssl
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage


def build_message(info: dict, clinic: dict, kind: str = "confirmation"):
    """info: patient, vaccine, appt_date, time, doctor. Returns (subject, body)."""
    clinic_name = clinic.get("clinic_name") or "VaxTrack Clinic"
    when = f"{info['appt_date']:%A, %d %B %Y} at {info['time']}"
    doctor = info.get("doctor") or "our clinic team"
    if kind == "reminder":
        subject = f"Reminder: vaccination appointment on {info['appt_date']:%d %b %Y}"
        intro = "This is a friendly reminder of your upcoming vaccination appointment."
    elif kind == "cancelled":
        subject = "Your vaccination appointment was cancelled"
        intro = "Your vaccination appointment has been cancelled."
    else:
        subject = f"Vaccination appointment booked for {info['appt_date']:%d %b %Y}"
        intro = "Your vaccination appointment has been booked."
    lines = [f"Dear {info['patient']},", "", intro, "",
             f"Vaccine: {info['vaccine']}",
             f"Date and time: {when}",
             f"Doctor / health worker: {doctor}"]
    if clinic.get("address"):
        lines.append(f"Place: {clinic_name}, {clinic['address']}")
    lines += ["", "Please bring your vaccination card if you have one."]
    if clinic.get("phone"):
        lines.append(f"To change or cancel, call {clinic['phone']}.")
    lines += ["", f"{clinic_name}"]
    return subject, "\n".join(lines)


def sms_text(info: dict, clinic: dict, kind: str) -> str:
    name = clinic.get("clinic_name") or "VaxTrack Clinic"
    head = {"reminder": "Reminder", "cancelled": "Cancelled"}.get(kind, "Booked")
    return (f"{name} - {head}: {info['vaccine']} vaccination for {info['patient']} on "
            f"{info['appt_date']:%d %b %Y} at {info['time']} with {info.get('doctor') or 'our team'}."
            + (f" Call {clinic['phone']} to change." if clinic.get("phone") else ""))


def send_email(cfg: dict, to: str, subject: str, body: str):
    host = cfg.get("smtp_host", "").strip()
    if not host:
        raise RuntimeError("Email is not set up (Settings > Notifications).")
    port = int(cfg.get("smtp_port") or 587)
    sender = cfg.get("smtp_from") or cfg.get("smtp_user")
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, sender, to
    msg.set_content(body)
    ctx = ssl.create_default_context()
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, context=ctx, timeout=20)
    else:
        server = smtplib.SMTP(host, port, timeout=20)
        server.starttls(context=ctx)
    with server:
        if cfg.get("smtp_user"):
            server.login(cfg["smtp_user"], cfg.get("smtp_password", ""))
        server.send_message(msg)


def send_sms(cfg: dict, to: str, text: str):
    sid, token, sender = cfg.get("twilio_sid", ""), cfg.get("twilio_token", ""), cfg.get("twilio_from", "")
    if not (sid and token and sender):
        raise RuntimeError("SMS is not set up (Settings > Notifications).")
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    data = urllib.parse.urlencode({"To": to, "From": sender, "Body": text}).encode()
    req = urllib.request.Request(url, data=data)
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode())
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            json.load(r)
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = json.load(e).get("message", "")
        except Exception:
            pass
        raise RuntimeError(f"SMS failed: {detail or e}") from None


def dispatch(cfg: dict, info: dict, kind: str = "confirmation"):
    """Send by every enabled channel the patient has details for.
    Returns a list of (channel, ok, message)."""
    results = []
    subject, body = build_message(info, cfg, kind)
    if cfg.get("notify_email") == "1":
        if not info.get("email"):
            results.append(("Email", False, "patient has no email address"))
        else:
            try:
                send_email(cfg, info["email"], subject, body)
                results.append(("Email", True, info["email"]))
            except Exception as e:
                results.append(("Email", False, str(e)))
    if cfg.get("notify_sms") == "1":
        if not info.get("phone"):
            results.append(("SMS", False, "patient has no phone number"))
        else:
            try:
                send_sms(cfg, info["phone"], sms_text(info, cfg, kind))
                results.append(("SMS", True, info["phone"]))
            except Exception as e:
                results.append(("SMS", False, str(e)))
    if not results:
        results.append(("Notifications", False, "no channel is switched on (Settings > Notifications)"))
    return results
