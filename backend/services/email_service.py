
import os
import smtplib
from email.message import EmailMessage



import os
import smtplib
from email.message import EmailMessage


def send_email(to_email, subject, body, html=False):
    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = os.getenv("MAIL_DEFAULT_SENDER")
    message["To"] = to_email

    if html:
        message.set_content("Please view this email in an HTML-compatible email client.")
        message.add_alternative(body, subtype="html")
    else:
        message.set_content(body)

    smtp_server = os.getenv("MAIL_SERVER")
    smtp_port = int(os.getenv("MAIL_PORT", 587))

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(
            os.getenv("MAIL_USERNAME"),
            os.getenv("MAIL_PASSWORD")
        )
        server.send_message(message)

    return True

