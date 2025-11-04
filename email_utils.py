import logging
from flask_mail import Message, Mail
from datetime import datetime, timedelta
from config import Config

mail = Mail()
logging.basicConfig(level=logging.INFO)

def send_otp_email(to_email, otp_code, purpose='verification'):
    """Send OTP verification email"""
    try:
        subject_map = {
            'signup': 'Email Verification - Your OTP Code',
            'login': 'Login Verification - Your OTP Code',
            'forgot_password': 'Password Reset - Your OTP Code'
        }
        
        msg = Message(
            subject=subject_map.get(purpose, 'Your OTP Code'),
            recipients=[to_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif; padding: 20px;">
                    <h2 style="color: #4A90E2;">Your Verification Code</h2>
                    <p>Your OTP code is:</p>
                    <h1 style="color: #2ECC71; font-size: 36px; letter-spacing: 5px;">{otp_code}</h1>
                    <p>This code will expire in {Config.OTP_EXPIRY_MINUTES} minutes.</p>
                    <p>If you didn't request this code, please ignore this email.</p>
                </body>
            </html>
            """
        )
        mail.send(msg)
        logging.info(f"OTP email sent to {to_email}")
        return True
    except Exception as e:
        logging.error(f"Failed to send OTP email: {str(e)}")
        return False

def send_reminder_notification(to_email, reminder_title, reminder_description):
    """Send reminder notification email"""
    try:
        msg = Message(
            subject=f'Reminder: {reminder_title}',
            recipients=[to_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif; padding: 20px;">
                    <h2 style="color: #E67E22;">⏰ Reminder Alert</h2>
                    <h3>{reminder_title}</h3>
                    <p>{reminder_description}</p>
                    <p style="color: #7F8C8D;">This is your scheduled reminder.</p>
                </body>
            </html>
            """
        )
        mail.send(msg)
        return True
    except Exception as e:
        logging.error(f"Failed to send reminder: {str(e)}")
        return False

def send_auto_reminder(to_email, reminder_title, countdown_seconds):
    """Send auto-reminder with countdown"""
    try:
        msg = Message(
            subject=f'Auto Reminder: {reminder_title}',
            recipients=[to_email],
            html=f"""
            <html>
                <body style="font-family: Arial, sans-serif; padding: 20px;">
                    <h2 style="color: #E74C3C;">🔔 Auto Reminder</h2>
                    <h3>{reminder_title}</h3>
                    <p><strong>Next reminder in: {countdown_seconds} seconds</strong></p>
                    <p>Click "Complete" on the website to stop these reminders.</p>
                </body>
            </html>
            """
        )
        mail.send(msg)
        return True
    except Exception as e:
        logging.error(f"Failed to send auto reminder: {str(e)}")
        return False