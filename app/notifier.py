"""SMTP email digest sender for matched jobs and freelance opportunities."""

from __future__ import annotations

import html
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

from app.config import settings


def is_email_configured() -> bool:
    return bool(settings.mail_server and settings.mail_username and settings.mail_password)


def send_jobs_digest_email(
    items: list[dict[str, Any]],
    to_email: str | None = None,
    subject: str | None = None,
) -> dict[str, Any]:
    """Send a formatted HTML + plain-text digest of matched opportunities via SMTP."""
    if not is_email_configured():
        raise RuntimeError("SMTP credentials are not configured in .env")

    recipient = to_email or settings.notify_email or settings.mail_username
    sender = settings.mail_default_sender or settings.mail_username
    mail_subject = subject or f"Shabber Job Agent: {len(items)} Matched Opportunities"

    plain_lines = [f"Found {len(items)} matched opportunities:\n"]
    html_rows = []
    for idx, opp in enumerate(items, 1):
        title = opp.get("title", "Untitled")
        company = opp.get("company_or_client", "Unknown")
        score = opp.get("match_score", 0)
        salary_label = opp.get("salary_label", "Not disclosed")
        eligibility = opp.get("eligibility_status", "")
        url = opp.get("url", "")
        reasons = "; ".join(opp.get("match_reasons") or [])

        plain_lines.append(
            f"{idx}. [{score}/100] {title} — {company}\n"
            f"   Salary: {salary_label} | Eligibility: {eligibility}\n"
            f"   Why: {reasons}\n"
            f"   Link: {url}\n"
        )
        html_rows.append(
            f"""
            <div style="border:1px solid #e2e8f0;border-radius:8px;padding:12px 14px;margin-bottom:10px;background:#ffffff;">
              <div style="font-size:14px;font-weight:700;color:#0f172a;">
                <span style="background:#0d9488;color:#fff;padding:2px 7px;border-radius:4px;font-size:12px;margin-right:6px;">{score}/100</span>
                {html.escape(title)}
              </div>
              <div style="font-size:13px;color:#334155;margin-top:4px;">
                <strong>{html.escape(company)}</strong> &bull; {html.escape(opp.get('source', ''))} &bull; {html.escape(salary_label)}
              </div>
              <div style="font-size:12px;color:#475569;margin-top:4px;">
                <strong>Eligibility:</strong> {html.escape(eligibility)}
              </div>
              <div style="font-size:12px;color:#475569;margin-top:4px;">
                <strong>Why it matches:</strong> {html.escape(reasons)}
              </div>
              <div style="margin-top:8px;">
                <a href="{html.escape(url)}" style="display:inline-block;background:#0f172a;color:#fff;text-decoration:none;padding:6px 12px;border-radius:5px;font-size:12px;">View &amp; Apply</a>
              </div>
            </div>
            """
        )

    html_body = f"""
    <html>
      <body style="font-family:Arial,sans-serif;background:#f8fafc;padding:18px;color:#0f172a;">
        <div style="max-width:680px;margin:0 auto;">
          <h2 style="margin:0 0 6px;">Shabber Hussain — Matched Jobs Digest</h2>
          <p style="font-size:13px;color:#475569;margin:0 0 16px;">
            Showing top {len(items)} opportunities matched against your profile.
          </p>
          {''.join(html_rows)}
        </div>
      </body>
    </html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = mail_subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText("\n".join(plain_lines), "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(settings.mail_server, settings.mail_port, timeout=20) as server:
        if settings.mail_use_tls:
            server.starttls()
        server.login(settings.mail_username, settings.mail_password)
        server.sendmail(sender, [recipient], msg.as_string())

    return {"sent_to": recipient, "count": len(items), "subject": mail_subject}


def send_recruiter_application_email(
    to_email: str,
    subject: str,
    body_text: str,
    pdf_path: str,
) -> dict[str, Any]:
    """Send a verified job application email with the tailored Resume PDF attached."""
    if not is_email_configured():
        raise RuntimeError("SMTP credentials are not configured in .env")
    pdf = Path(pdf_path)
    if not pdf.exists():
        raise FileNotFoundError("Tailored Resume PDF not found. Generate it first.")

    sender = settings.mail_default_sender or settings.mail_username
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    with pdf.open("rb") as f:
        part = MIMEApplication(f.read(), _subtype="pdf")
        part.add_header("Content-Disposition", "attachment", filename=pdf.name)
        msg.attach(part)

    with smtplib.SMTP(settings.mail_server, settings.mail_port, timeout=20) as server:
        if settings.mail_use_tls:
            server.starttls()
        server.login(settings.mail_username, settings.mail_password)
        server.sendmail(sender, [to_email], msg.as_string())

    return {"sent_to": to_email, "subject": subject, "attachment": pdf.name}


def send_password_reset_email(to_email: str, otp_code: str) -> dict[str, Any]:
    """Send a 6-digit password reset code via SMTP."""
    if not is_email_configured():
        raise RuntimeError("SMTP credentials are not configured.")

    sender = settings.mail_default_sender or settings.mail_username
    subject = "CareerPilot AI — Password Reset Code"
    body = (
        f"Your 6-digit password reset code is: {otp_code}\n\n"
        "This code expires in 15 minutes. If you did not request a reset, you can safely ignore this email."
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email

    with smtplib.SMTP(settings.mail_server, settings.mail_port, timeout=20) as server:
        if settings.mail_use_tls:
            server.starttls()
        server.login(settings.mail_username, settings.mail_password)
        server.sendmail(sender, [to_email], msg.as_string())

    return {"sent_to": to_email}
