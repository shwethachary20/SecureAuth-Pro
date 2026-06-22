import os
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, flash, request, session, jsonify
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, current_user, logout_user, login_required
from functools import wraps
import random

from config import Config, BASE_DIR
from models import db, User, ActivityLog, OTP
from forms import RegistrationForm, LoginForm, OTPForm

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def log_activity(user_id, action, ip_address):
    log = ActivityLog(user_id=user_id, action=action, ip_address=ip_address)
    db.session.add(log)
    db.session.commit()

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(fullname=form.fullname.data, username=form.username.data, email=form.email.data, password_hash=hashed_password)
        db.session.add(user)
        db.session.commit()
        
        log_activity(user.id, 'User registration', request.remote_addr)
        
        flash('Your account has been created! You are now able to log in', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter((User.username == form.login_id.data) | (User.email == form.login_id.data)).first()
        
        if user:
            if user.is_locked and user.locked_until and user.locked_until > datetime.utcnow():
                flash(f'Account is locked until {user.locked_until.strftime("%Y-%m-%d %H:%M:%S")} UTC.', 'danger')
                return render_template('login.html', title='Login', form=form)
            elif user.is_locked and user.locked_until and user.locked_until <= datetime.utcnow():
                # Unlock account
                user.is_locked = False
                user.locked_until = None
                user.failed_logins = 0
                db.session.commit()

            if bcrypt.check_password_hash(user.password_hash, form.password.data):
                # Password is correct. Generate OTP for 2FA.
                otp_code = str(random.randint(100000, 999999))
                expiry_time = datetime.utcnow() + timedelta(minutes=5)
                
                # Delete existing OTPs for this user
                OTP.query.filter_by(user_id=user.id).delete()
                
                otp_entry = OTP(user_id=user.id, otp_code=otp_code, expiry_time=expiry_time)
                db.session.add(otp_entry)
                
                # Reset failed logins
                user.failed_logins = 0
                db.session.commit()
                
                session['pending_2fa_user_id'] = user.id
                session['remember_me'] = form.remember.data
                
                # DEMO MODE: Print to console and flash message
                print(f"\n--- [DEMO 2FA] OTP for {user.username} is: {otp_code} ---\n")
                flash(f'DEMO MODE: Your OTP is {otp_code}', 'info')
                
                return redirect(url_for('verify_otp'))
            else:
                user.failed_logins += 1
                log_activity(user.id, 'Failed login attempt', request.remote_addr)
                if user.failed_logins >= 5:
                    user.is_locked = True
                    user.locked_until = datetime.utcnow() + timedelta(minutes=15)
                    log_activity(user.id, 'Account locked', request.remote_addr)
                    flash('Account locked due to too many failed attempts. Try again in 15 minutes.', 'danger')
                else:
                    flash('Login Unsuccessful. Please check username and password', 'danger')
                db.session.commit()
        else:
            flash('Login Unsuccessful. Please check username and password', 'danger')
    return render_template('login.html', title='Login', form=form)

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'pending_2fa_user_id' not in session:
        return redirect(url_for('login'))
        
    form = OTPForm()
    user_id = session['pending_2fa_user_id']
    user = User.query.get(user_id)
    
    if form.validate_on_submit():
        otp_entry = OTP.query.filter_by(user_id=user_id).order_by(OTP.id.desc()).first()
        
        if otp_entry and otp_entry.otp_code == form.otp_code.data:
            if datetime.utcnow() <= otp_entry.expiry_time:
                # OTP is valid and not expired
                OTP.query.filter_by(user_id=user_id).delete()
                user.last_login = datetime.utcnow()
                db.session.commit()
                
                remember = session.get('remember_me', False)
                login_user(user, remember=remember)
                session.pop('pending_2fa_user_id', None)
                session.pop('remember_me', None)
                
                log_activity(user.id, 'Successful login', request.remote_addr)
                
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('dashboard'))
            else:
                flash('OTP has expired. Please login again.', 'danger')
                session.pop('pending_2fa_user_id', None)
                return redirect(url_for('login'))
        else:
            flash('Invalid OTP code.', 'danger')
            
    return render_template('otp.html', title='Verify OTP', form=form)

@app.route('/logout')
@login_required
def logout():
    log_activity(current_user.id, 'Logout', request.remote_addr)
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', title='Dashboard')

@app.route('/admin')
@login_required
@admin_required
def admin():
    users = User.query.all()
    recent_logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(20).all()
    return render_template('admin.html', title='Admin Dashboard', users=users, recent_logs=recent_logs)

@app.route('/api/stats')
@login_required
@admin_required
def api_stats():
    total_users = User.query.count()
    successful_logins = ActivityLog.query.filter_by(action='Successful login').count()
    failed_logins = ActivityLog.query.filter_by(action='Failed login attempt').count()
    account_lockouts = ActivityLog.query.filter_by(action='Account locked').count()
    
    return jsonify({
        'total_users': total_users,
        'successful_logins': successful_logins,
        'failed_logins': failed_logins,
        'account_lockouts': account_lockouts,
        'security_score': max(0, 100 - (failed_logins * 2) - (account_lockouts * 10))
    })

@app.route('/api/activity')
@login_required
@admin_required
def api_activity():
    # Get last 7 days of activity
    days = 7
    start_date = datetime.utcnow() - timedelta(days=days)
    
    success_data = []
    failed_data = []
    labels = []
    
    for i in range(days):
        date = start_date + timedelta(days=i)
        next_date = date + timedelta(days=1)
        labels.append(date.strftime('%Y-%m-%d'))
        
        success = ActivityLog.query.filter(
            ActivityLog.action == 'Successful login',
            ActivityLog.timestamp >= date,
            ActivityLog.timestamp < next_date
        ).count()
        success_data.append(success)
        
        failed = ActivityLog.query.filter(
            ActivityLog.action == 'Failed login attempt',
            ActivityLog.timestamp >= date,
            ActivityLog.timestamp < next_date
        ).count()
        failed_data.append(failed)

    return jsonify({
        'labels': labels,
        'success': success_data,
        'failed': failed_data
    })

if __name__ == '__main__':
    # Initialize the database file if it doesn't exist
    if not os.path.exists(os.path.join(BASE_DIR, 'database')):
        os.makedirs(os.path.join(BASE_DIR, 'database'))
    app.run(debug=True)
