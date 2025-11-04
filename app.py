from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
from datetime import datetime, timedelta
import json
from config import Config
# --- Removed Goal from models import ---
from models import db, User, OTP, Reminder, ReminderSchedule, AutoReminderLog
from email_utils import mail, send_otp_email
from scheduler import init_scheduler

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
mail.init_app(app)

CORS(app, 
     supports_credentials=True,
     resources={
         r"/*": {
             "origins": ["http://127.0.0.1:5000", "http://localhost:5000"],
             "allow_headers": ["Content-Type", "Authorization"],
             "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
             "expose_headers": ["Content-Type"]
         }
     })

@app.after_request
def after_request(response):
    origin = request.headers.get('Origin')
    if origin in ['http://127.0.0.1:5000', 'http://localhost:5000']:
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS')
        response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

with app.app_context():
    db.create_all()
    init_scheduler(app)

# ============= Authentication Routes =============

@app.route('/')
def index():
    # --- Point root to login ---
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html')
    
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 400
    
    new_user = User(email=email)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()
    
    otp_code = OTP.generate_otp()
    otp = OTP(
        user_id=new_user.id,
        otp_code=otp_code,
        otp_type='signup',
        expires_at=datetime.now() + timedelta(minutes=Config.OTP_EXPIRY_MINUTES)
    )
    db.session.add(otp)
    db.session.commit()
    
    send_otp_email(email, otp_code, 'signup')
    
    return jsonify({
        'message': 'OTP sent to your email',
        'user_id': new_user.id
    }), 200

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'GET':
        return render_template('verify_otp.htm')
    
    data = request.json
    
    try:
        user_id = int(data.get('user_id'))
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID format'}), 400
        
    otp_code = data.get('otp_code')
    
    otp = OTP.query.filter_by(
        user_id=user_id,
        otp_code=otp_code,
        used=False
    ).first()
    
    if not otp or datetime.now() > otp.expires_at:
        return jsonify({'error': 'Invalid or expired OTP'}), 400
    
    otp.used = True
    user = User.query.get(user_id)
    user.verified = True
    db.session.commit()
    
    session['user_id'] = user_id
    return jsonify({'message': 'Email verified successfully'}), 200

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = User.query.filter_by(email=email).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401
    
    if not user.verified:
        return jsonify({'error': 'Email not verified'}), 403
    
    otp_code = OTP.generate_otp()
    otp = OTP(
        user_id=user.id,
        otp_code=otp_code,
        otp_type='login',
        expires_at=datetime.now() + timedelta(minutes=Config.OTP_EXPIRY_MINUTES)
    )
    db.session.add(otp)
    db.session.commit()
    
    send_otp_email(email, otp_code, 'login')
    
    return jsonify({
        'message': 'OTP sent to your email',
        'user_id': user.id
    }), 200

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'GET':
        return render_template('forgot_password.html')
    
    data = request.json
    email = data.get('email')
    
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({'error': 'Email not found'}), 404
    
    otp_code = OTP.generate_otp()
    otp = OTP(
        user_id=user.id,
        otp_code=otp_code,
        otp_type='forgot_password',
        expires_at=datetime.now() + timedelta(minutes=Config.OTP_EXPIRY_MINUTES)
    )
    db.session.add(otp)
    db.session.commit()
    
    send_otp_email(email, otp_code, 'forgot_password')
    
    return jsonify({
        'message': 'Password reset OTP sent',
        'user_id': user.id
    }), 200

@app.route('/reset-password', methods=['POST'])
def reset_password():
    data = request.json
    
    try:
        user_id = int(data.get('user_id'))
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid user ID format'}), 400
        
    otp_code = data.get('otp_code')
    new_password = data.get('new_password')
    
    otp = OTP.query.filter_by(
        user_id=user_id,
        otp_code=otp_code,
        otp_type='forgot_password',
        used=False
    ).first()
    
    if not otp or datetime.now() > otp.expires_at:
        return jsonify({'error': 'Invalid or expired OTP'}), 400
    
    user = User.query.get(user_id)
    user.set_password(new_password)
    otp.used = True
    db.session.commit()
    
    return jsonify({'message': 'Password reset successful'}), 200

# ============= GOAL ROUTES REMOVED =============

# ============= Reminder Routes =============

def serialize_reminder(r):
    """Helper function to turn a Reminder object into a dictionary"""
    schedules = ReminderSchedule.query.filter_by(reminder_id=r.id).all()
    return {
        'id': r.id,
        'title': r.title,
        'description': r.description,
        'is_active': r.is_active,
        'auto_complete': r.auto_complete,
        'schedules': [{
            'id': s.id,
            'datetime': s.scheduled_datetime.isoformat(),
            'sent': s.sent
        } for s in schedules]
    }

@app.route('/reminders', methods=['GET', 'POST'])
def reminders():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    
    if request.method == 'GET':
        # --- MODIFIED: Only get ACTIVE reminders ---
        user_reminders = Reminder.query.filter_by(
            user_id=user_id, 
            is_active=True
        ).order_by(Reminder.created_at.desc()).all()
        
        result = [serialize_reminder(r) for r in user_reminders]
        return jsonify(result)
    
    # POST (Create New Reminder)
    data = request.json
    new_reminder = Reminder(
        user_id=user_id,
        title=data['title'],
        description=data.get('description', ''),
        auto_complete=data.get('auto_complete', False) # Allow setting auto-remind on create
    )
    db.session.add(new_reminder)
    db.session.flush()
    
    for schedule_time in data.get('schedules', []):
        schedule = ReminderSchedule(
            reminder_id=new_reminder.id,
            scheduled_datetime=datetime.fromisoformat(schedule_time)
        )
        db.session.add(schedule)
    
    db.session.commit()
    return jsonify(serialize_reminder(new_reminder)), 201

# --- NEW: Route to get COMPLETED reminders ---
@app.route('/reminders/history', methods=['GET'])
def get_history():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    user_id = session['user_id']
    
    user_reminders = Reminder.query.filter_by(
        user_id=user_id, 
        is_active=False
    ).order_by(Reminder.created_at.desc()).all()
    
    result = [serialize_reminder(r) for r in user_reminders]
    return jsonify(result)

# --- NEW: Route to Mark as Complete ---
@app.route('/reminders/complete/<int:reminder_id>', methods=['POST'])
def complete_reminder(reminder_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=session['user_id']).first()
    if not reminder:
        return jsonify({'error': 'Reminder not found'}), 404
    
    reminder.auto_complete = False
    reminder.is_active = False # This moves it to "History"
    db.session.commit()
    
    return jsonify({'message': 'Reminder completed'}), 200

# --- UPDATED: Delete Reminder Route ---
@app.route('/reminders/<int:reminder_id>', methods=['DELETE'])
def manage_reminder(reminder_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=session['user_id']).first()
    if not reminder:
        return jsonify({'error': 'Reminder not found'}), 404
    
    # --- SIMPLIFIED: Thanks to ON DELETE CASCADE, just delete the reminder ---
    db.session.delete(reminder)
    db.session.commit()
    return jsonify({'message': 'Reminder deleted'}), 200


# --- REMOVED old activate-auto and complete routes ---
# --- REMOVED countdown route, as UI is removed ---


# ============= HTML Page Routes =============

@app.route('/dashboard')
def dashboard_page():
    # --- This is the main page now ---
    if 'user_id' not in session:
        return render_template('login.html')
    return render_template('dashboard.html')

# --- REMOVED goals_page ---
# --- REMOVED reminders_page ---


if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=False)