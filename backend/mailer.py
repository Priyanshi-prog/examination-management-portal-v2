import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
load_dotenv()


def send_email(to, subject, html_body):
    """Send an HTML email via Gmail SMTP. If credentials are not set,
    print the email to the terminal instead (useful for local demos)."""
    user = os.environ.get("EMP_MAIL_USER")
    password = os.environ.get("EMP_MAIL_PASS")
    if not user or not password:
        print("[MAIL not configured] To:", to, "| Subject:", subject)
        print(html_body)
        return False

    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content("Please open this email in an HTML-capable mail client.")
    msg.add_alternative(html_body, subtype="html")
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return True