import smtplib
from email.message import EmailMessage
import os
from dotenv import load_dotenv, find_dotenv

# Load environment variables from .env file
load_dotenv(find_dotenv())

def send_mail(to, subject, body):
    """
    Send email using Gmail SMTP.
    Requires environment variables:
    - EMAIL_ADDRESS: Gmail address
    - EMAIL_PASSWORD: Gmail App Password (not regular password)
    """
    sender_email = os.getenv('EMAIL_ADDRESS')
    app_password = os.getenv('EMAIL_PASSWORD')

    if not sender_email or not app_password:
        raise ValueError("EMAIL_ADDRESS or EMAIL_PASSWORD environment variables are not set")

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender_email, app_password)
            msg = EmailMessage()
            msg['From'] = sender_email
            msg['To'] = to
            msg['Subject'] = subject
            msg.set_content(body)
            server.send_message(msg)
            print('Message sent successfully')
    except smtplib.SMTPAuthenticationError as e:
        print(f"Gmail authentication failed: {e}")
        print("Make sure you're using an App Password, not your regular Gmail password.")
        print("Your Gmail account must also have 2-Step Verification enabled.")
        print("Generate an App Password at: https://myaccount.google.com/apppasswords")
        raise ValueError(
            "SMTP authentication failed. Use a Gmail App Password and enable 2-Step Verification."
        ) from e
    except Exception as e:
        print(f"Error sending email: {e}")
        raise
