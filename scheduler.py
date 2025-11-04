from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import json
from models import db, Reminder, ReminderSchedule, User, AutoReminderLog
from email_utils import send_reminder_notification, send_auto_reminder
from config import Config

scheduler = BackgroundScheduler()

# --- CHECK_GOALS FUNCTION REMOVED ---

def check_reminders():
    """Check and send scheduled reminders"""
    with scheduler.app.app_context():
        now = datetime.now()
        
        schedules = ReminderSchedule.query.filter(
            ReminderSchedule.sent == False,
            ReminderSchedule.scheduled_datetime <= now
        ).all()
        
        for schedule in schedules:
            reminder = Reminder.query.get(schedule.reminder_id)
            
            if reminder and reminder.auto_complete:
                schedule.sent = True 
                db.session.commit()
                continue

            if reminder and reminder.is_active:
                user = User.query.get(reminder.user_id)
                if user:
                    send_reminder_notification(user.email, reminder.title, reminder.description)
                    schedule.sent = True
                    db.session.commit()

def check_auto_reminders():
    """Check and send auto-reminders every 30 seconds"""
    with scheduler.app.app_context():
        # --- Only check reminders that are active AND have auto_complete on ---
        reminders = Reminder.query.filter_by(auto_complete=True, is_active=True).all()
        now = datetime.now()
        
        for reminder in reminders:
            
            earliest_schedule = ReminderSchedule.query.filter_by(
                reminder_id=reminder.id
            ).order_by(ReminderSchedule.scheduled_datetime.asc()).first()
            
            if not earliest_schedule or now < earliest_schedule.scheduled_datetime:
                continue
            
            last_log = AutoReminderLog.query.filter_by(
                reminder_id=reminder.id
            ).order_by(AutoReminderLog.sent_at.desc()).first()
            
            should_send = False
            if not last_log:
                should_send = True
            else:
                time_diff = (now - last_log.sent_at).total_seconds()
                if time_diff >= Config.AUTO_REMINDER_INTERVAL_SECONDS:
                    should_send = True
            
            if should_send:
                user = User.query.get(reminder.user_id)
                if user:
                    send_auto_reminder(
                        user.email, 
                        reminder.title,
                        Config.AUTO_REMINDER_INTERVAL_SECONDS
                    )
                    new_log = AutoReminderLog(reminder_id=reminder.id)
                    db.session.add(new_log)
                    db.session.commit()

def init_scheduler(app):
    """Initialize the scheduler"""
    scheduler.app = app
    scheduler.add_job(check_reminders, 'cron', minute='*')
    scheduler.add_job(check_auto_reminders, 'interval', seconds=30)
    scheduler.start()