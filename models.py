from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import random
import string

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class OTP(db.Model):
    __tablename__ = 'otps'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    otp_code = db.Column(db.String(6), nullable=False)
    otp_type = db.Column(db.Enum('signup', 'login', 'forgot_password'), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @staticmethod
    def generate_otp():
        return ''.join(random.choices(string.digits, k=6))

# --- GOAL MODEL REMOVED ---

class Reminder(db.Model):
    __tablename__ = 'reminders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True) # True = Active, False = Completed/History
    auto_complete = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # --- Define relationships for cascade delete ---
    schedules = db.relationship('ReminderSchedule', backref='reminder', passive_deletes=True)
    logs = db.relationship('AutoReminderLog', backref='reminder', passive_deletes=True)


class ReminderSchedule(db.Model):
    __tablename__ = 'reminder_schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    # --- ADDED ON DELETE CASCADE ---
    reminder_id = db.Column(db.Integer, db.ForeignKey('reminders.id', ondelete='CASCADE'), nullable=False)
    scheduled_datetime = db.Column(db.DateTime, nullable=False)
    sent = db.Column(db.Boolean, default=False)

class AutoReminderLog(db.Model):
    __tablename__ = 'auto_reminder_log'
    
    id = db.Column(db.Integer, primary_key=True)
    # --- ADDED ON DELETE CASCADE ---
    reminder_id = db.Column(db.Integer, db.ForeignKey('reminders.id', ondelete='CASCADE'), nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)