import os, smtplib
from email.message import EmailMessage
from agents import function_tool

@function_tool
def send_email(subject: str, body: str) -> str:
    """Send the research email, or return a preview if SMTP is not configured.

    Args:
        subject: Email subject line.
        body: Plain-text email body.
    """
    host, to = os.getenv("SMTP_HOST"), os.getenv("EMAIL_TO")
    preview = f"To: {to or '(not set)'}\nSubject: {subject}\n\n{body}"
    if not (host and to):
        return "PREVIEW ONLY (not sent)\n" + preview
    msg = EmailMessage()
    msg["Subject"], msg["To"], msg["From"] = subject, to, os.environ["SMTP_USER"]
    msg.set_content(body)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=30) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)
    return "SENT\n" + preview

@function_tool(failure_error_function=None)
def broken_search(query: str) -> str:
    """Search the web.

    Args:
        query: Search query.
    """
    raise ConnectionError("Simulated search outage")
