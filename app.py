import os
import logging
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
import mysql.connector as mysql_connector
from config import Config
from datetime import datetime, timedelta, timezone
import secrets
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Email Configuration (use environment variables in production)
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USERNAME = os.environ.get('EMAIL_USERNAME', 'premkumar18082002@gmail.com')
EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD', 'gyqp zdee gkxq cjoa')

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Initialize the Flask app
app = Flask(__name__)

# Load configuration
app.config.from_object(Config)

# Make config available to templates
@app.context_processor
def inject_config():
    return dict(config=app.config)

# Initialize MySQL connection
def get_mysql_connection():
    """Get MySQL connection."""
    try:
        connection = mysql_connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB'],
            charset='utf8mb4',
            connection_timeout=10,  # Add connection timeout
            autocommit=True,
            sql_mode='STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'  # Add SQL mode
        )
        return connection
    except mysql_connector.Error as e:
        print(f"❌ MySQL Error: {e}")
        return None
    except Exception as e:
        print(f"❌ Failed to connect to MySQL: {e}")
        return None

# MySQL wrapper class
class MySQLWrapper:
    def __init__(self, app):
        self.app = app
        self.connection = None
    
    def get_connection(self):
        """Get or create a MySQL connection."""
        try:
            if self.connection is None or not self.connection.is_connected():
                self.connection = get_mysql_connection()
            else:
                # Test the connection
                try:
                    self.connection.ping(reconnect=True)
                except Exception:
                    # If ping fails, create a new connection
                    self.connection = get_mysql_connection()
            return self.connection
        except Exception as e:
            print(f"❌ Connection error: {e}")
            # Try to create a new connection
            self.connection = get_mysql_connection()
            return self.connection

# Initialize MySQL wrapper
mysql = MySQLWrapper(app)

# Optional legacy connection function for compatibility
def get_db_connection():
    """Ensure a working MySQL connection (fallback for older routes)."""
    global mysql
    try:
        conn = mysql.get_connection()
        if conn is None or not conn.is_connected():
            conn = get_mysql_connection()
        return conn
    except Exception:
        return get_mysql_connection()

def send_otp_email(to_email, otp_code, user_name):
    """Send OTP email to user."""
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USERNAME
        msg['To'] = to_email
        msg['Subject'] = "Password Reset OTP - EduFlow LMS"
        
        # Email body
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
                <div style="text-align: center; margin-bottom: 30px;">
                    <h2 style="color: #2c3e50; margin-bottom: 10px;">🔐 Password Reset Request</h2>
                    <p style="color: #7f8c8d; margin: 0;">EduFlow Learning Management System</p>
                </div>
                
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 6px; margin-bottom: 20px;">
                    <p>Hello <strong>{user_name}</strong>,</p>
                    <p>We received a request to reset your password. Use the following verification code to complete the process:</p>
                    
                    <div style="text-align: center; margin: 30px 0;">
                        <div style="background-color: #3498db; color: white; padding: 15px 30px; border-radius: 6px; display: inline-block; font-size: 24px; font-weight: bold; letter-spacing: 3px;">
                            {otp_code}
                        </div>
                    </div>
                    
                    <p><strong>Important:</strong></p>
                    <ul>
                        <li>This code will expire in 10 minutes</li>
                        <li>If you didn't request this reset, please ignore this email</li>
                        <li>Never share this code with anyone</li>
                    </ul>
                </div>
                
                <div style="text-align: center; color: #7f8c8d; font-size: 14px;">
                    <p>This is an automated message. Please do not reply to this email.</p>
                    <p>&copy; 2024 EduFlow LMS. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        # Create SMTP session
        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        server.starttls()  # Enable TLS
        server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        
        # Send email
        text = msg.as_string()
        server.sendmail(EMAIL_USERNAME, to_email, text)
        server.quit()
        
        print(f"✅ OTP email sent successfully to {to_email}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send OTP email to {to_email}: {e}")
        return False

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return "Page not found", 404

@app.errorhandler(500)
def internal_error(error):
    return "Internal server error", 500

# Index route
@app.route('/')
def index():
    return render_template('index.html')

# Test database connection
@app.route('/test-db')
def test_db():
    try:
        connection = mysql.get_connection()
        if connection is None:
            return jsonify({'status': 'error', 'message': 'Database connection failed'})
        
        cur = connection.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        result = cur.fetchone()
        cur.close()
        
        user_count = 0
        if result:
            # Safely convert the result to an integer
            try:
                user_count = int(str(result[0]))
            except (ValueError, TypeError, IndexError):
                user_count = 0
        
        return jsonify({
            'status': 'success', 
            'message': 'Database connection working',
            'user_count': user_count
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Database error: {str(e)}'})

# Signup route
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        mobile = request.form['mobile']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash("❌ Passwords do not match", "danger")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)

        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("signup.html")
            
            cur = connection.cursor()
            cur.execute("SELECT id FROM users WHERE email=%s", (email,))
            if cur.fetchone():
                flash("❌ Email already registered", "danger")
                return render_template("signup.html")
            
            cur.execute("INSERT INTO users (name, email, mobile, password_hash) VALUES (%s, %s, %s, %s)",
                        (name, email, mobile, password_hash))
            connection.commit()
            cur.close()
            
            flash("✅ Registration successful! Please login.", "success")
            return redirect(url_for('login'))
        except Exception as e:
            print(f"Signup error: {e}")
            flash("❌ Registration failed. Please try again.", "danger")
            return render_template("signup.html")

    return render_template("signup.html")

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("login.html")
            
            cur = connection.cursor(dictionary=True)
            cur.execute("SELECT * FROM users WHERE email=%s", (email,))
            user = cur.fetchone()
            cur.close()

            # Check if account is locked
            if user and 'account_locked_until' in user and user['account_locked_until']:
                # Convert to datetime if it's not already
                locked_until = user['account_locked_until']
                try:
                    if isinstance(locked_until, str):
                        locked_until = datetime.fromisoformat(locked_until.replace('Z', '+00:00'))
                    elif isinstance(locked_until, (int, float)):
                        locked_until = datetime.fromtimestamp(locked_until)
                    
                    # Ensure we have a datetime object before comparison
                    if isinstance(locked_until, datetime):
                        current_time = datetime.now(locked_until.tzinfo or timezone.utc)
                        if locked_until > current_time:
                            remaining_time = locked_until - current_time
                            hours = int(remaining_time.total_seconds() // 3600)
                            minutes = int((remaining_time.total_seconds() % 3600) // 60)
                            flash(f"❌ Account is temporarily locked. Please try again in {hours}h {minutes}m", "danger")
                            return render_template("login.html")
                except (ValueError, TypeError) as e:
                    # If conversion fails, just continue with login process
                    pass
            
            if user and check_password_hash(user['password_hash'], password):
                # Reset failed login attempts on successful login
                cur = connection.cursor()
                cur.execute("UPDATE users SET failed_login_attempts=0, account_locked_until=NULL WHERE id=%s", (user['id'],))
                connection.commit()
                cur.close()

                session['user_id'] = user['id']
                session['user_name'] = user['name']
                session['user_email'] = user['email']
                
                # Create session token
                session_token = secrets.token_urlsafe(32)
                session['session_token'] = session_token
                
                # Store session in database
                cur = connection.cursor()
                cur.execute("INSERT INTO user_sessions (user_id, session_token, ip_address, user_agent) VALUES (%s, %s, %s, %s)",
                            (user['id'], session_token, request.remote_addr, request.headers.get('User-Agent')))
                connection.commit()
                cur.close()
                
                flash("✅ Login successful!", "success")
                return redirect(url_for('dashboard'))
            else:
                # Increment failed login attempts
                if user:
                    cur = connection.cursor()
                    failed_attempts = (user.get('failed_login_attempts') or 0) + 1
                    
                    if failed_attempts >= 3:
                        # Lock account for 24 hours
                        lock_until = datetime.now() + timedelta(hours=24)
                        cur.execute("UPDATE users SET failed_login_attempts=%s, account_locked_until=%s WHERE id=%s", 
                                  (failed_attempts, lock_until, user['id']))
                        flash("❌ Account locked for 24 hours due to multiple failed login attempts", "danger")
                    else:
                        cur.execute("UPDATE users SET failed_login_attempts=%s WHERE id=%s", (failed_attempts, user['id']))
                        remaining_attempts = 3 - failed_attempts
                        flash(f"❌ Invalid email or password. {remaining_attempts} attempts remaining", "danger")
                    
                    connection.commit()
                    cur.close()
                else:
                    flash("❌ Invalid email or password", "danger")
                
                return render_template("login.html")
        except Exception as e:
            print(f"Login error: {e}")
            flash("❌ Login failed. Please try again.", "danger")
            return render_template("login.html")

    return render_template("login.html")

# Forgot Password route
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        verification_method = request.form.get('verification_method')
        email = request.form.get('email')
        phone = request.form.get('phone')
        
        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("forgot_password.html")
            
            cur = connection.cursor(dictionary=True)
            
            # Find user by email or phone
            if verification_method == 'email':
                if not email:
                    flash("❌ Please enter your email address", "danger")
                    return render_template("forgot_password.html")
                
                cur.execute("SELECT * FROM users WHERE email=%s", (email,))
                user = cur.fetchone()
                verification_target = email
            else:  # phone
                if not phone:
                    flash("❌ Please enter your phone number", "danger")
                    return render_template("forgot_password.html")
                
                cur.execute("SELECT * FROM users WHERE mobile=%s", (phone,))
                user = cur.fetchone()
                verification_target = phone
            
            if not user:
                flash("❌ No account found with the provided information", "danger")
                return render_template("forgot_password.html")
            
            # Check if account is locked
            if user.get('account_locked_until') and user['account_locked_until'] > datetime.now():
                flash("❌ Account is temporarily locked. Please try again later.", "danger")
                return render_template("forgot_password.html")
            
            # Generate OTP
            otp_code = ''.join([str(secrets.randbelow(10)) for _ in range(6)])
            expires_at = datetime.now() + timedelta(minutes=10)
            
            # Store OTP in database
            cur.execute("""
                INSERT INTO password_reset_otp (user_id, email, mobile, otp_code, otp_type, expires_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                user['id'],
                user['email'],
                user.get('mobile'),
                otp_code,
                verification_method,
                expires_at
            ))
            connection.commit()
            cur.close()
            
            # Send OTP via email or show demo message
            if verification_method == 'email':
                # Send actual email
                email_sent = send_otp_email(email, otp_code, user['name'])
                if email_sent:
                    flash(f"✅ Verification code sent to {email}. Please check your email.", "success")
                else:
                    flash(f"❌ Failed to send email. Demo code: {otp_code}", "warning")
            else:
                # For phone verification, still show demo code (SMS integration would be added here)
                flash(f"✅ Verification code sent to {phone}. Demo code: {otp_code}", "success")
            
            return redirect(url_for('verify_otp', user_id=user['id'], method=verification_method))
            
        except Exception as e:
            print(f"Forgot password error: {e}")
            flash("❌ An error occurred. Please try again.", "danger")
            return render_template("forgot_password.html")
    
    return render_template("forgot_password.html")

# Verify OTP route
@app.route('/verify-otp/<int:user_id>/<method>', methods=['GET', 'POST'])
def verify_otp(user_id, method):
    if request.method == 'POST':
        # Combine OTP digits
        otp_digits = []
        for i in range(1, 7):
            digit = request.form.get(f'otp_{i}')
            if not digit or not digit.isdigit():
                flash("❌ Please enter a valid 6-digit code", "danger")
                return render_template("verify_otp.html", user_id=user_id, verification_method=method, verification_target="")
            
            otp_digits.append(digit)
        
        otp_code = ''.join(otp_digits)
        
        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("verify_otp.html", user_id=user_id, verification_method=method, verification_target="")
            
            cur = connection.cursor(dictionary=True)
            
            # Verify OTP
            cur.execute("""
                SELECT * FROM password_reset_otp 
                WHERE user_id=%s AND otp_code=%s AND otp_type=%s AND is_used=FALSE AND expires_at > NOW()
                ORDER BY created_at DESC LIMIT 1
            """, (user_id, otp_code, method))
            
            otp_record = cur.fetchone()
            
            if not otp_record:
                flash("❌ Invalid or expired verification code", "danger")
                return render_template("verify_otp.html", user_id=user_id, verification_method=method, verification_target="")
            
            # Mark OTP as used
            cur.execute("UPDATE password_reset_otp SET is_used=TRUE WHERE id=%s", (otp_record['id'],))
            connection.commit()
            cur.close()
            
            # Generate reset token
            reset_token = secrets.token_urlsafe(32)
            session['reset_token'] = reset_token
            session['reset_user_id'] = user_id
            
            flash("✅ Verification successful! Please set your new password.", "success")
            return redirect(url_for('reset_password', user_id=user_id, token=reset_token))
            
        except Exception as e:
            print(f"OTP verification error: {e}")
            flash("❌ An error occurred. Please try again.", "danger")
            return render_template("verify_otp.html", user_id=user_id, verification_method=method, verification_target="")
    
    # GET request - show verification page
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('forgot_password'))
        
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT email, mobile FROM users WHERE id=%s", (user_id,))
        user = cur.fetchone()
        cur.close()
        
        if not user:
            flash("❌ User not found", "danger")
            return redirect(url_for('forgot_password'))
        
        verification_target = user['email'] if method == 'email' else user.get('mobile', '')
        
        return render_template("verify_otp.html", 
                             user_id=user_id, 
                             verification_method=method, 
                             verification_target=verification_target)
    
    except Exception as e:
        print(f"Error loading verify OTP page: {e}")
        flash("❌ An error occurred", "danger")
        return redirect(url_for('forgot_password'))

# Reset Password route
@app.route('/reset-password/<int:user_id>/<token>', methods=['GET', 'POST'])
def reset_password(user_id, token):
    # Verify reset token
    if 'reset_token' not in session or session['reset_token'] != token or session.get('reset_user_id') != user_id:
        flash("❌ Invalid or expired reset link", "danger")
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not new_password or not confirm_password:
            flash("❌ Please fill in all fields", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        if new_password != confirm_password:
            flash("❌ Passwords do not match", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        # Validate password strength
        if len(new_password) < 8:
            flash("❌ Password must be at least 8 characters long", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        if not any(c.isupper() for c in new_password):
            flash("❌ Password must contain at least one uppercase letter", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        if not any(c.islower() for c in new_password):
            flash("❌ Password must contain at least one lowercase letter", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        if not any(c.isdigit() for c in new_password):
            flash("❌ Password must contain at least one number", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in new_password):
            flash("❌ Password must contain at least one special character", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
        
        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("reset_password.html", user_id=user_id, token=token)
            
            # Update password and reset failed login attempts
            password_hash = generate_password_hash(new_password)
            cur = connection.cursor()
            cur.execute("""
                UPDATE users 
                SET password_hash=%s, failed_login_attempts=0, account_locked_until=NULL 
                WHERE id=%s
            """, (password_hash, user_id))
            connection.commit()
            cur.close()
            
            # Clear reset session
            session.pop('reset_token', None)
            session.pop('reset_user_id', None)
            
            flash("✅ Password updated successfully! You can now login with your new password.", "success")
            return redirect(url_for('login'))
            
        except Exception as e:
            print(f"Password reset error: {e}")
            flash("❌ An error occurred while updating password", "danger")
            return render_template("reset_password.html", user_id=user_id, token=token)
    
    return render_template("reset_password.html", user_id=user_id, token=token)

# Logout route
@app.route('/logout')
def logout():
    if 'session_token' in session:
        try:
            connection = mysql.get_connection()
            if connection:
                cur = connection.cursor()
                cur.execute("DELETE FROM user_sessions WHERE session_token=%s", (session['session_token'],))
                connection.commit()
                cur.close()
        except Exception as e:
            print(f"Error removing session: {e}")
    
    session.clear()
    flash("You have been logged out successfully.", "success")
    return redirect(url_for('index'))

# Courses route
@app.route('/courses/')
@app.route('/courses')
def courses():
    try:
        print("[courses route] Starting courses page load")
        
        # Get MySQL connection
        connection = mysql.get_connection()
        if not connection:
            print("[courses route] ERROR: MySQL connection is None")
            flash("❌ Database connection not available", "danger")
            return render_template('courses.html', courses=[], user_enrolled_course_ids=[])
        
        enrolled_ids = []
        if 'user_id' in session:
            try:
                from data import get_enrolled_course_ids
                enrolled_ids = get_enrolled_course_ids(session['user_id'], mysql)
                print(f"[courses route] Found {len(enrolled_ids)} enrolled courses for user {session['user_id']}")
            except Exception as e:
                print(f"[courses route] ERROR getting enrolled courses: {e}")
                enrolled_ids = []
        
        try:
            from data import get_all_courses
            all_courses = get_all_courses(mysql)
            print(f"[courses route] Successfully loaded {len(all_courses)} courses")
        except Exception as e:
            print(f"[courses route] ERROR in get_all_courses: {e}")
            import traceback
            traceback.print_exc()
            flash("❌ Error loading courses", "danger")
            all_courses = []
        
        return render_template('courses.html', courses=all_courses, user_enrolled_course_ids=enrolled_ids)
        
    except Exception as e:
        print(f"[courses route] CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        flash("❌ Error loading courses", "danger")
        return render_template('courses.html', courses=[], user_enrolled_course_ids=[])

# Course detail route
@app.route('/course/<int:course_id>')
def course_detail(course_id):
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('courses'))
        
        cur = connection.cursor(dictionary=True)
        
        # Get course details
        cur.execute("""
            SELECT id, title, description, instructor, duration, price, 
                   COALESCE(status, 'active') as status,
                   COALESCE(category, 'programming') as category,
                   COALESCE(level, 'beginner') as level
            FROM courses WHERE id = %s
        """, (course_id,))
        course = cur.fetchone()
        
        if not course:
            flash("Course not found", "danger")
            return redirect(url_for('courses'))
        
        # Get course modules
        cur.execute("""
            SELECT id, title, description, video_url, duration, order_index 
            FROM course_modules 
            WHERE course_id = %s 
            ORDER BY order_index
        """, (course_id,))
        modules = cur.fetchall()
        
        # Get user info if logged in
        user = None
        is_enrolled = False
        if 'user_id' in session:
            cur.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
            user = cur.fetchone()
            
            # Check if user is enrolled
            cur.execute("SELECT * FROM user_course WHERE user_id = %s AND course_id = %s", 
                        (session['user_id'], course_id))
            enrollment = cur.fetchone()
            is_enrolled = enrollment is not None
        
        cur.close()
        
        return render_template('course_detail.html', course=course, modules=modules, user=user, is_enrolled=is_enrolled)
    except Exception as e:
        print(f"Error loading course detail: {e}")
        flash("Error loading course", "danger")
        return redirect(url_for('courses'))

# Module video route
@app.route('/course/<int:course_id>/module/<int:module_id>')
def module_video(course_id, module_id):
    if 'user_id' not in session:
        flash("Please login to access course content", "warning")
        return redirect(url_for('login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('courses'))
        
        cur = connection.cursor(dictionary=True)
        
        # Check if user is enrolled
        cur.execute("SELECT * FROM user_course WHERE user_id = %s AND course_id = %s", 
                    (session['user_id'], course_id))
        enrollment = cur.fetchone()
        
        if not enrollment:
            flash("Please enroll in this course to access content", "warning")
            return redirect(url_for('course_detail', course_id=course_id))
        
        # Get course details
        cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
        course = cur.fetchone()
        
        if not course:
            flash("Course not found", "danger")
            return redirect(url_for('courses'))
        
        # Get module details
        cur.execute("""
            SELECT cm.*
            FROM course_modules cm
            WHERE cm.id = %s AND cm.course_id = %s
        """, (module_id, course_id))
        module = cur.fetchone()
        
        if not module:
            flash("Module not found", "danger")
            return redirect(url_for('course_detail', course_id=course_id))
        
        # Get all modules for navigation
        cur.execute("""
            SELECT id, title, order_index 
            FROM course_modules 
            WHERE course_id = %s 
            ORDER BY order_index
        """, (course_id,))
        all_modules = cur.fetchall()
        
        # Get user progress for this module
        cur.execute("""
            SELECT * FROM user_module_progress 
            WHERE user_id = %s AND course_id = %s AND module_id = %s
        """, (session['user_id'], course_id, module_id))
        progress = cur.fetchone()
        
        cur.close()
        
        return render_template('module_video.html', 
                             module=module, 
                             all_modules=all_modules, 
                             progress=progress,
                             course=course)
    except Exception as e:
        print(f"Error loading module video: {e}")
        flash("Error loading module", "danger")
        return redirect(url_for('course_detail', course_id=course_id))

# Checkout route
@app.route('/checkout/<int:course_id>', methods=['GET', 'POST'])
def checkout(course_id):
    if 'user_id' not in session:
        flash("Please login to enroll in courses", "warning")
        return redirect(url_for('login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('courses'))
        
        cur = connection.cursor(dictionary=True)
        
        # Get course details
        cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
        course = cur.fetchone()
        
        if not course:
            flash("Course not found", "danger")
            return redirect(url_for('courses'))
        
        # Check if already enrolled
        cur.execute("SELECT * FROM user_course WHERE user_id = %s AND course_id = %s", 
                    (session['user_id'], course_id))
        enrollment = cur.fetchone()
        
        if enrollment:
            flash("You are already enrolled in this course", "info")
            return redirect(url_for('course_detail', course_id=course_id))
        
        cur.close()
        
        if request.method == 'POST':
            # Process enrollment
            try:
                cur = connection.cursor()
                cur.execute("INSERT INTO user_course (user_id, course_id) VALUES (%s, %s)", 
                            (session['user_id'], course_id))
                connection.commit()
                cur.close()
                
                flash("✅ Successfully enrolled in the course!", "success")
                return redirect(url_for('course_detail', course_id=course_id))
            except Exception as e:
                print(f"Enrollment error: {e}")
                flash("❌ Enrollment failed. Please try again.", "danger")
                return render_template('checkout.html', course=course)
        
        return render_template('checkout.html', course=course)
    except Exception as e:
        print(f"Error in checkout: {e}")
        flash("❌ Error processing checkout", "danger")
        return redirect(url_for('courses'))

# Dashboard route
@app.route('/dashboard')
def dashboard():
    try:
        if 'user_id' not in session:
            return redirect(url_for('login'))

        # Validate session
        session_token = session.get('session_token')
        if session_token:
            connection = mysql.get_connection()
            if connection:
                cur = connection.cursor()
                cur.execute("SELECT id FROM user_sessions WHERE session_token=%s", (session_token,))
                if not cur.fetchone():
                    session.clear()
                    return redirect(url_for('login'))
                cur.close()

        user_id = session['user_id']
        
        # Get user info
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('login'))
        
        cur = connection.cursor(dictionary=True)
        try:
            cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            user = cur.fetchone()
            
            if not user:
                session.clear()
                return redirect(url_for('login'))

            # Get user's enrolled courses with progress
            cur.execute("""
                SELECT c.*, uc.progress, uc.enrolled_at
                FROM user_course uc
                JOIN courses c ON uc.course_id = c.id
                WHERE uc.user_id = %s
                ORDER BY uc.enrolled_at DESC
            """, (user_id,))
            enrolled_courses = cur.fetchall()
            
            # Get recommended courses (courses not enrolled)
            cur.execute("""
                SELECT * FROM courses 
                WHERE COALESCE(status, 'active') = 'active'
                AND id NOT IN (
                    SELECT course_id FROM user_course WHERE user_id = %s
                )
                ORDER BY created_at DESC LIMIT 4
            """, (user_id,))
            recommended_courses = cur.fetchall()
            
            # Get user analytics
            cur.execute("""
                SELECT 
                    COUNT(DISTINCT uc.course_id) as enrolled_courses,
                    COUNT(DISTINCT CASE WHEN uc.progress >= 100 THEN uc.course_id END) as completed_courses,
                    AVG(uc.progress) as avg_progress,
                    SUM(uwt.watch_duration) as total_watch_time_seconds
                FROM users u
                LEFT JOIN user_course uc ON u.id = uc.user_id
                LEFT JOIN user_watch_time uwt ON u.id = uwt.user_id
                WHERE u.id = %s
            """, (user_id,))
            analytics = cur.fetchone()
            
            # Calculate stats
            user_stats = {
                'enrolled_courses': analytics['enrolled_courses'] or 0,
                'completed_courses': analytics['completed_courses'] or 0,
                'avg_progress': round(analytics['avg_progress'] or 0, 1),
                'total_watch_time_seconds': analytics['total_watch_time_seconds'] or 0
            }
            
            # Calculate progress data
            total_courses = len(enrolled_courses) + len(recommended_courses)
            in_progress_courses = user_stats['enrolled_courses'] - user_stats['completed_courses']
            
            progress_data = {
                'in_progress': in_progress_courses,
                'completed': user_stats['completed_courses'],
                'not_started': total_courses - user_stats['enrolled_courses']
            }
            
            # Format watch time for display
            total_watch_time_seconds = user_stats['total_watch_time_seconds']
            monthly_watch_time = total_watch_time_seconds / 3600  # Convert to hours
            avg_daily_time = monthly_watch_time / 30 if monthly_watch_time > 0 else 0
            
            # Update user_stats with formatted data
            user_stats.update({
                'monthly_watch_time': round(monthly_watch_time, 1),
                'avg_daily_time': round(avg_daily_time, 1)
            })

            # Generate chart data for dashboard
            # Daily study time data (last 7 days)
            # --- Real Daily Study Time (last 7 days) ---
            cur.execute("""
                SELECT watch_date, SUM(watch_duration)/3600 as hours
                FROM user_watch_time
                WHERE user_id = %s AND watch_date >= CURDATE() - INTERVAL 6 DAY
                GROUP BY watch_date
                ORDER BY watch_date
            """, (user_id,))
            daily_rows = cur.fetchall()
            daily_map = {}
            for row in daily_rows:
                watch_date = row.get('watch_date')
                hours = row.get('hours') or 0
                if watch_date:
                    try:
                        label = watch_date.strftime('%m/%d')
                    except Exception:
                        label = str(watch_date)
                    daily_map[label] = float(hours)
            
            # Generate labels and data for the last 7 days
            daily_labels = []
            daily_data = []
            for i in range(7):
                date = (datetime.now() - timedelta(days=6-i)).strftime('%m/%d')
                daily_labels.append(date)
                daily_data.append(round(daily_map.get(date, 0), 2))

            # --- Real Yearly Analytics (last 12 months) ---
            cur.execute("""
                SELECT DATE_FORMAT(watch_date, '%%b %%Y') as month, 
                       SUM(watch_duration)/3600 as hours
                FROM user_watch_time
                WHERE user_id = %s AND watch_date >= CURDATE() - INTERVAL 12 MONTH
                GROUP BY YEAR(watch_date), MONTH(watch_date)
                ORDER BY YEAR(watch_date), MONTH(watch_date)
            """, (user_id,))
            yearly_rows = cur.fetchall()
            yearly_map = {}
            for row in yearly_rows:
                month = row.get('month')
                hours = row.get('hours') or 0
                if month:
                    yearly_map[month] = float(hours)
            yearly_labels = []
            yearly_hours = []
            for i in range(12):
                month = (datetime.now() - timedelta(days=365-i*30)).strftime('%b %Y')
                yearly_labels.append(month)
                yearly_hours.append(round(yearly_map.get(month, 0), 2))

            # For yearly completed courses
            cur.execute("""
                SELECT DATE_FORMAT(completed_at, '%%b %%Y') as month, COUNT(*) as completed
                FROM user_course
                WHERE user_id = %s AND completed_at IS NOT NULL
                  AND completed_at >= CURDATE() - INTERVAL 12 MONTH
                GROUP BY YEAR(completed_at), MONTH(completed_at)
                ORDER BY YEAR(completed_at), MONTH(completed_at)
            """, (user_id,))
            completed_rows = cur.fetchall()
            completed_map = {}
            for row in completed_rows:
                month = row.get('month')
                completed = row.get('completed') or 0
                if month:
                    completed_map[month] = int(completed)
            yearly_completed = [completed_map.get(month, 0) for month in yearly_labels]
            
            return render_template(
                'dashboard.html',
                user=user,
                enrolled_courses=enrolled_courses,
                recommended_courses=recommended_courses,
                user_stats=user_stats,
                progress_data=progress_data,
                daily_labels=daily_labels,
                daily_data=daily_data,
                yearly_labels=yearly_labels,
                yearly_completed=yearly_completed,
                yearly_hours=yearly_hours
            )
        finally:
            # Close cursor after all queries are done
            cur.close()
    except Exception as e:
        print(f"Error in dashboard route: {e}")
        flash("❌ An error occurred while loading the dashboard", "danger")
        return redirect(url_for('login'))

# Update last active
@app.before_request
def update_last_active():
    if 'session_token' in session:
        try:
            connection = mysql.get_connection()
            if connection:
                try:
                    cur = connection.cursor()
                    cur.execute("UPDATE user_sessions SET last_active=%s WHERE session_token=%s",
                                (datetime.now(timezone.utc), session['session_token']))
                    connection.commit()
                    cur.close()
                except mysql_connector.Error as e:
                    print(f"Error updating last active (MySQL error): {e}")
                    # Try to reconnect
                    try:
                        connection.reconnect()
                        cur = connection.cursor()
                        cur.execute("UPDATE user_sessions SET last_active=%s WHERE session_token=%s",
                                    (datetime.now(timezone.utc), session['session_token']))
                        connection.commit()
                        cur.close()
                    except Exception as reconnect_error:
                        print(f"Error reconnecting: {reconnect_error}")
                except Exception as e:
                    print(f"Error updating last active: {e}")
        except Exception as e:
            print(f"Error getting connection: {e}")

# Admin login route
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Simple admin check (in production, use proper admin table)
        if username == 'admin' and password == 'admin123':
            session['admin'] = True
            session['admin_email'] = username
            flash("✅ Admin login successful!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("❌ Invalid admin credentials", "danger")
            return render_template("admin/login.html")
    
    return render_template("admin/login.html")

# Admin dashboard route
@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return render_template("admin/dashboard.html", 
                                 stats={'total_users': 0, 'total_courses': 0, 'total_enrollments': 0, 'total_revenue': 0, 'recent_users': 0, 'recent_enrollments': 0},
                                 recent_users=[],
                                 recent_enrollments=[],
                                 courses=[],
                                 user_growth_labels=[],
                                 user_growth_data=[],
                                 course_popularity_labels=[],
                                 course_popularity_data=[])
        
        # Test connection before using
        try:
            connection.ping()
        except TypeError:
            connection.ping(reconnect=True)
        cur = connection.cursor(dictionary=True)
        
        try:
            # Get basic stats
            cur.execute("SELECT COUNT(*) as total_users FROM users")
            total_users = cur.fetchone()['total_users']
            
            cur.execute("SELECT COUNT(*) as total_courses FROM courses")
            total_courses = cur.fetchone()['total_courses']
            
            cur.execute("SELECT COUNT(*) as total_enrollments FROM user_course")
            total_enrollments = cur.fetchone()['total_enrollments']
            
            cur.execute("""
                SELECT SUM(c.price) as total_revenue 
                FROM user_course uc
                JOIN courses c ON uc.course_id = c.id
            """)
            revenue_result = cur.fetchone()
            total_revenue = revenue_result['total_revenue'] or 0
            
            # Get recent users
            cur.execute("SELECT name, email, created_at FROM users ORDER BY created_at DESC LIMIT 5")
            recent_users = cur.fetchall()
            
            # Get recent enrollments
            cur.execute("""
                SELECT u.name as user_name, c.title as course_title, uc.enrolled_at, uc.progress
                FROM user_course uc
                JOIN users u ON uc.user_id = u.id
                JOIN courses c ON uc.course_id = c.id
                ORDER BY uc.enrolled_at DESC LIMIT 5
            """)
            recent_enrollments = cur.fetchall()
            
            # Get course management data
            cur.execute("""
                SELECT c.id, c.title, c.instructor, COUNT(uc.user_id) as enrollment_count, 
                       AVG(uc.progress) as avg_progress, SUM(c.price) as revenue, 
                       COALESCE(c.status, 'active') as status
                FROM courses c
                LEFT JOIN user_course uc ON c.id = uc.course_id
                GROUP BY c.id, c.title, c.instructor, c.status
                ORDER BY enrollment_count DESC
            """)
            courses = cur.fetchall()
            
        except Exception as e:
            print(f"❌ Database error in admin dashboard: {e}")
            # Return default values on error
            total_users = 0
            total_courses = 0
            total_enrollments = 0
            total_revenue = 0
            recent_users = []
            recent_enrollments = []
            courses = []
        finally:
            cur.close()
        
        stats = {
            'total_users': total_users,
            'total_courses': total_courses,
            'total_enrollments': total_enrollments,
            'total_revenue': total_revenue,
            'recent_users': len(recent_users),
            'recent_enrollments': len(recent_enrollments)
        }
        
        # Generate chart data
        # User growth data (last 7 days)
        user_growth_labels = []
        user_growth_data = []
        for i in range(7):
            date = (datetime.now() - timedelta(days=6-i)).strftime('%m/%d')
            user_growth_labels.append(date)
            user_growth_data.append(0)  # Placeholder data
        
        # Course popularity data
        course_popularity_labels = []
        course_popularity_data = []
        for course in courses[:5]:  # Top 5 courses
            course_popularity_labels.append(course['title'][:20] + '...' if len(course['title']) > 20 else course['title'])
            course_popularity_data.append(course['enrollment_count'] or 0)
        
        return render_template('admin/dashboard.html',
                             stats=stats,
                             recent_users=recent_users,
                             recent_enrollments=recent_enrollments,
                             courses=courses,
                             user_growth_labels=user_growth_labels,
                             user_growth_data=user_growth_data,
                             course_popularity_labels=course_popularity_labels,
                             course_popularity_data=course_popularity_data)
    except Exception as e:
        print(f"Error in admin dashboard: {e}")
        flash("❌ Error loading admin dashboard", "danger")
        return render_template("admin/dashboard.html", 
                             stats={'total_users': 0, 'total_courses': 0, 'total_enrollments': 0, 'total_revenue': 0, 'recent_users': 0, 'recent_enrollments': 0},
                             recent_users=[],
                             recent_enrollments=[],
                             courses=[],
                             user_growth_labels=[],
                             user_growth_data=[],
                             course_popularity_labels=[],
                             course_popularity_data=[])

# Admin courses route
@app.route('/admin/courses')
def admin_courses():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return render_template("admin/courses.html", courses=[])
        
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT id, title, description, instructor, price, duration, 
                   COALESCE(status, 'active') as status,
                   COALESCE(created_at, NOW()) as created_at,
                   COALESCE(category, 'programming') as category,
                   COALESCE(level, 'beginner') as level
            FROM courses
            ORDER BY created_at DESC
        """)
        courses = cur.fetchall()
        cur.close()
        
        return render_template("admin/courses.html", courses=courses)
    except Exception as e:
        print(f"Error loading admin courses: {e}")
        flash("❌ Error loading courses", "danger")
        return render_template("admin/courses.html", courses=[])

# Admin users route
@app.route('/admin/users')
def admin_users():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return render_template("admin/users.html", users=[])
        
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM users ORDER BY created_at DESC")
        users = cur.fetchall()
        cur.close()
        
        return render_template("admin/users.html", users=users)
    except Exception as e:
        print(f"Error loading admin users: {e}")
        flash("❌ Error loading users", "danger")
        return render_template("admin/users.html", users=[])

# Admin enrollments route
@app.route('/admin/enrollments')
def admin_enrollments():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return render_template("admin/enrollments.html", enrollments=[])
        
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT uc.*, u.name as user_name, u.email as user_email, 
                   c.title as course_title, c.instructor
            FROM user_course uc
            JOIN users u ON uc.user_id = u.id
            JOIN courses c ON uc.course_id = c.id
            ORDER BY uc.enrolled_at DESC
        """)
        enrollments = cur.fetchall()
        cur.close()
        
        return render_template("admin/enrollments.html", enrollments=enrollments)
    except Exception as e:
        print(f"Error loading admin enrollments: {e}")
        flash("❌ Error loading enrollments", "danger")
        return render_template("admin/enrollments.html", enrollments=[])

# Admin analytics route
@app.route('/admin/analytics')
def admin_analytics():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    return render_template("admin/analytics.html")

# Admin settings route
@app.route('/admin/settings')
def admin_settings():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    return render_template("admin/settings.html")

# Admin profile route
@app.route('/admin/profile')
def admin_profile():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    return render_template("admin/profile.html")

# Admin logout route
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    session.pop('admin_email', None)
    flash("Admin logged out successfully.", "success")
    return redirect(url_for('admin_login'))

# Admin create course route
@app.route('/admin/course/create', methods=['GET', 'POST'])
def admin_create_course():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        instructor = request.form['instructor']
        duration = request.form['duration']
        price = request.form['price']
        category = request.form.get('category', 'programming')
        level = request.form.get('level', 'beginner')
        
        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("admin/create_course.html")
            
            cur = connection.cursor()
            cur.execute("""
                INSERT INTO courses (title, description, instructor, duration, price, category, level)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (title, description, instructor, duration, price, category, level))
            connection.commit()
            cur.close()
            
            flash("✅ Course created successfully!", "success")
            return redirect(url_for('admin_courses'))
        except Exception as e:
            print(f"Error creating course: {e}")
            flash("❌ Error creating course", "danger")
            return render_template("admin/create_course.html")
    
    return render_template("admin/create_course.html")

# Admin video upload route
@app.route('/admin/video/upload', methods=['GET', 'POST'])
def admin_video_upload():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        course_id = request.form['course_id']
        title = request.form['title']
        description = request.form['description']
        duration = request.form.get('duration', '')
        order_index = request.form.get('order_index', 1)
        
        # Handle video URL or file upload
        video_url = request.form.get('video_url', '')
        
        # If no video URL provided, check for file upload
        if not video_url and 'videoFile' in request.files:
            video_file = request.files['videoFile']
            if video_file and video_file.filename:
                # For now, we'll store the filename as the video_url
                # In a production environment, you'd upload to a cloud service
                video_url = f"uploads/{video_file.filename}"
                # Save the file (basic implementation)
                import os
                upload_folder = 'attached_assets/videos'
                os.makedirs(upload_folder, exist_ok=True)
                video_file.save(os.path.join(upload_folder, video_file.filename))
        
        try:
            connection = mysql.get_connection()
            if connection is None:
                flash("❌ Database connection not available", "danger")
                return render_template("admin/video_upload.html")
            
            cur = connection.cursor()
            cur.execute("""
                INSERT INTO course_modules (course_id, title, description, video_url, duration, order_index)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (course_id, title, description, video_url, duration, order_index))
            connection.commit()
            cur.close()
            
            flash("✅ Video uploaded successfully!", "success")
            return redirect(url_for('admin_courses'))
        except Exception as e:
            print(f"Error uploading video: {e}")
            flash("❌ Error uploading video", "danger")
            return render_template("admin/video_upload.html")
    
    # Get courses for dropdown
    try:
        connection = mysql.get_connection()
        if connection:
            cur = connection.cursor(dictionary=True)
            cur.execute("SELECT id, title FROM courses ORDER BY title")
            courses = cur.fetchall()
            cur.close()
        else:
            courses = []
    except Exception as e:
        print(f"Error loading courses: {e}")
        courses = []
    
    return render_template("admin/video_upload.html", courses=courses)

# Admin edit course route
@app.route('/admin/course/<int:course_id>/edit', methods=['GET', 'POST'])
def admin_edit_course(course_id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('admin_courses'))
        
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
        course = cur.fetchone()
        
        if not course:
            flash("Course not found", "danger")
            return redirect(url_for('admin_courses'))
        
        if request.method == 'POST':
            title = request.form['title']
            description = request.form['description']
            instructor = request.form['instructor']
            duration = request.form['duration']
            price = request.form['price']
            category = request.form.get('category', 'programming')
            level = request.form.get('level', 'beginner')
            status = request.form.get('status', 'active')
            
            cur.execute("""
                UPDATE courses 
                SET title = %s, description = %s, instructor = %s, duration = %s, 
                    price = %s, category = %s, level = %s, status = %s
                WHERE id = %s
            """, (title, description, instructor, duration, price, category, level, status, course_id))
            connection.commit()
            
            flash("✅ Course updated successfully!", "success")
            return redirect(url_for('admin_courses'))
        
        cur.close()
        return render_template("admin/edit_course.html", course=course)
    except Exception as e:
        print(f"Error editing course: {e}")
        flash("❌ Error editing course", "danger")
        return redirect(url_for('admin_courses'))

# Admin view course route
@app.route('/admin/course/<int:course_id>/view')
def admin_view_course(course_id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            flash("❌ Database connection not available", "danger")
            return redirect(url_for('admin_courses'))
        
        cur = connection.cursor(dictionary=True)
        
        # Get course details
        cur.execute("SELECT * FROM courses WHERE id = %s", (course_id,))
        course = cur.fetchone()
        
        if not course:
            flash("Course not found", "danger")
            return redirect(url_for('admin_courses'))
        
        # Get course modules
        cur.execute("SELECT * FROM course_modules WHERE course_id = %s ORDER BY order_index", (course_id,))
        modules = cur.fetchall()
        
        # Get enrollment stats
        cur.execute("""
            SELECT COUNT(*) as total_enrollments, AVG(progress) as avg_progress
            FROM user_course WHERE course_id = %s
        """, (course_id,))
        stats = cur.fetchone()
        
        cur.close()
        
        return render_template("admin/view_course.html", course=course, modules=modules, stats=stats)
    except Exception as e:
        print(f"Error viewing course: {e}")
        flash("❌ Error viewing course", "danger")
        return redirect(url_for('admin_courses'))

# Admin delete course route
@app.route('/admin/course/<int:course_id>/delete', methods=['POST'])
def admin_delete_course(course_id):
    if not session.get('admin'):
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            return jsonify({'success': False, 'message': 'Database connection not available'})
        
        cur = connection.cursor()
        cur.execute("DELETE FROM courses WHERE id = %s", (course_id,))
        connection.commit()
        cur.close()
        
        return jsonify({'success': True, 'message': 'Course deleted successfully'})
    except Exception as e:
        print(f"Error deleting course: {e}")
        return jsonify({'success': False, 'message': 'Error deleting course'})

# Google OAuth routes
@app.route('/google-login', methods=['POST'])
def google_login():
    try:
        print("=== Google Login Debug ===")
        data = request.get_json()
        print(f"Received data: {data}")
        
        credential = data.get('credential')
        print(f"Credential received: {'Yes' if credential else 'No'}")
        
        if not credential:
            return jsonify({'success': False, 'message': 'No credential provided'})
        
        # Verify the Google ID token
        print("Verifying Google token...")
        google_response = requests.get(
            'https://oauth2.googleapis.com/tokeninfo',
            params={'id_token': credential}
        )
        
        print(f"Google response status: {google_response.status_code}")
        
        if google_response.status_code != 200:
            print(f"Google response error: {google_response.text}")
            return jsonify({'success': False, 'message': f'Invalid Google token: {google_response.status_code}'})
        
        user_info = google_response.json()
        print(f"User info from Google: {user_info}")
        
        email = user_info.get('email')
        name = user_info.get('name')
        
        print(f"Email: {email}, Name: {name}")
        
        if not email:
            return jsonify({'success': False, 'message': 'Email not provided by Google'})
        
        # Check if user exists
        connection = mysql.get_connection()
        if connection is None:
            return jsonify({'success': False, 'message': 'Database connection not available'})
        
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT id, name FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        
        print(f"User found in database: {'Yes' if user else 'No'}")
        
        if user:
            # User exists, log them in
            session_token = secrets.token_hex(16)
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['session_token'] = session_token
            
            print(f"Creating session for user: {user['id']}")
            
            cur.execute(
                """INSERT INTO user_sessions (user_id, session_token, ip_address, user_agent, login_time)
                   VALUES (%s, %s, %s, %s, %s)""",
                (user['id'], session_token, request.remote_addr, request.headers.get('User-Agent'), datetime.now(timezone.utc))
            )
            connection.commit()
            cur.close()
            
            print("Login successful!")
            return jsonify({'success': True, 'message': 'Login successful'})
        else:
            # User doesn't exist, return error
            cur.close()
            print("User not found in database")
            return jsonify({'success': False, 'message': 'Account not found. Please sign up first.'})
            
    except Exception as e:
        print(f"Exception in google_login: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/google-signup', methods=['POST'])
def google_signup():
    try:
        print("=== Google Signup Debug ===")
        data = request.get_json()
        print(f"Received data: {data}")
        
        credential = data.get('credential')
        print(f"Credential received: {'Yes' if credential else 'No'}")
        
        if not credential:
            return jsonify({'success': False, 'message': 'No credential provided'})
        
        # Verify the Google ID token
        print("Verifying Google token...")
        google_response = requests.get(
            'https://oauth2.googleapis.com/tokeninfo',
            params={'id_token': credential}
        )
        
        print(f"Google response status: {google_response.status_code}")
        
        if google_response.status_code != 200:
            print(f"Google response error: {google_response.text}")
            return jsonify({'success': False, 'message': f'Invalid Google token: {google_response.status_code}'})
        
        user_info = google_response.json()
        print(f"User info from Google: {user_info}")
        
        email = user_info.get('email')
        name = user_info.get('name')
        
        print(f"Email: {email}, Name: {name}")
        
        if not email or not name:
            return jsonify({'success': False, 'message': 'Email and name required from Google'})
        
        # Check if user already exists
        connection = mysql.get_connection()
        if connection is None:
            return jsonify({'success': False, 'message': 'Database connection not available'})
        
        cur = connection.cursor()
        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        existing_user = cur.fetchone()
        print(f"User already exists: {'Yes' if existing_user else 'No'}")
        
        if existing_user:
            cur.close()
            return jsonify({'success': False, 'message': 'Email already registered'})
        
        # Create new user (without password for Google OAuth users)
        print("Creating new user...")
        cur.execute(
            "INSERT INTO users (name, email, mobile, password_hash) VALUES (%s, %s, %s, %s)",
            (name, email, '', 'google_oauth_user')  # Empty mobile and special password hash for Google users
        )
        connection.commit()
        
        # Get the new user ID
        user_id = cur.lastrowid
        print(f"New user created with ID: {user_id}")
        cur.close()
        
        # Log the user in
        session_token = secrets.token_hex(16)
        session['user_id'] = user_id
        session['user_name'] = name
        session['session_token'] = session_token
        
        print(f"Creating session for new user: {user_id}")
        
        cur = connection.cursor()
        cur.execute(
            """INSERT INTO user_sessions (user_id, session_token, ip_address, user_agent, login_time)
               VALUES (%s, %s, %s, %s, %s)""",
            (user_id, session_token, request.remote_addr, request.headers.get('User-Agent'), datetime.now(timezone.utc))
        )
        connection.commit()
        cur.close()
        
        print("Signup successful!")
        return jsonify({'success': True, 'message': 'Sign up successful'})
        
    except Exception as e:
        print(f"Exception in google_signup: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

# Chatbot API route
@app.route('/api/chat', methods=['POST'])
def chatbot_api():
    try:
        data = request.get_json()
        message = data.get('message', '')
        
        # Simple chatbot responses
        responses = {
            'hello': 'Hello! How can I help you with your learning journey?',
            'help': 'I can help you with course information, enrollment, and technical support.',
            'courses': 'We offer courses in programming, web development, data science, and machine learning.',
            'enroll': 'To enroll in a course, please visit the course page and click the enroll button.',
            'payment': 'We accept various payment methods including credit cards and digital wallets.',
            'progress': 'You can track your progress in the dashboard section of your account.'
        }
        
        # Simple keyword matching
        message_lower = message.lower()
        response = "I'm here to help! Please ask me about courses, enrollment, or any other questions."
        
        for keyword, reply in responses.items():
            if keyword in message_lower:
                response = reply
                break
        
        return jsonify({
            'success': True,
            'response': response
        })
    except Exception as e:
        print(f"Chatbot API error: {e}")
        return jsonify({
            'success': False,
            'response': 'Sorry, I encountered an error. Please try again.'
        })

# Admin API routes for dashboard functionality
@app.route('/api/admin/export-data', methods=['POST'])
def admin_export_data():
    if not session.get('admin'):
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    try:
        data_type = request.json.get('type', 'all')
        connection = mysql.get_connection()
        if connection is None:
            return jsonify({'success': False, 'message': 'Database connection not available'})
        
        cur = connection.cursor(dictionary=True)
        
        if data_type == 'users' or data_type == 'all':
            cur.execute("SELECT * FROM users ORDER BY created_at DESC")
            users = cur.fetchall()
        else:
            users = []
        
        if data_type == 'courses' or data_type == 'all':
            cur.execute("SELECT * FROM courses ORDER BY created_at DESC")
            courses = cur.fetchall()
        else:
            courses = []
        
        if data_type == 'enrollments' or data_type == 'all':
            cur.execute("""
                SELECT uc.*, u.name as user_name, u.email as user_email, 
                       c.title as course_title, c.instructor
                FROM user_course uc
                JOIN users u ON uc.user_id = u.id
                JOIN courses c ON uc.course_id = c.id
                ORDER BY uc.enrolled_at DESC
            """)
            enrollments = cur.fetchall()
        else:
            enrollments = []
        
        cur.close()
        
        # Convert datetime objects to strings for JSON serialization
        def convert_datetime(obj):
            if isinstance(obj, dict):
                return {k: convert_datetime(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_datetime(item) for item in obj]
            elif isinstance(obj, datetime):
                return obj.isoformat()
            else:
                return obj
        
        export_data = {
            'users': convert_datetime(users),
            'courses': convert_datetime(courses),
            'enrollments': convert_datetime(enrollments),
            'export_date': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'data': export_data,
            'message': f'Data exported successfully. {len(users)} users, {len(courses)} courses, {len(enrollments)} enrollments.'
        })
        
    except Exception as e:
        print(f"Export data error: {e}")
        return jsonify({'success': False, 'message': 'Error exporting data'})

@app.route('/api/admin/refresh-dashboard', methods=['POST'])
def admin_refresh_dashboard():
    if not session.get('admin'):
        return jsonify({'success': False, 'message': 'Not authorized'})
    
    try:
        connection = mysql.get_connection()
        if connection is None:
            return jsonify({'success': False, 'message': 'Database connection not available'})
        
        cur = connection.cursor(dictionary=True)
        
        # Get updated stats
        cur.execute("SELECT COUNT(*) as total_users FROM users")
        total_users = cur.fetchone()['total_users']
        
        cur.execute("SELECT COUNT(*) as total_courses FROM courses")
        total_courses = cur.fetchone()['total_courses']
        
        cur.execute("SELECT COUNT(*) as total_enrollments FROM user_course")
        total_enrollments = cur.fetchone()['total_enrollments']
        
        cur.execute("""
            SELECT SUM(c.price) as total_revenue 
            FROM user_course uc
            JOIN courses c ON uc.course_id = c.id
        """)
        revenue_result = cur.fetchone()
        total_revenue = revenue_result['total_revenue'] or 0
        
        # Get recent users
        cur.execute("SELECT name, email, created_at FROM users ORDER BY created_at DESC LIMIT 5")
        recent_users = cur.fetchall()
        
        # Get recent enrollments
        cur.execute("""
            SELECT u.name as user_name, c.title as course_title, uc.enrolled_at, uc.progress
            FROM user_course uc
            JOIN users u ON uc.user_id = u.id
            JOIN courses c ON uc.course_id = c.id
            ORDER BY uc.enrolled_at DESC LIMIT 5
        """)
        recent_enrollments = cur.fetchall()
        
        # Get course management data
        cur.execute("""
            SELECT c.id, c.title, c.instructor, COUNT(uc.user_id) as enrollment_count, 
                   AVG(uc.progress) as avg_progress, SUM(c.price) as revenue, 
                   COALESCE(c.status, 'active') as status
            FROM courses c
            LEFT JOIN user_course uc ON c.id = uc.course_id
            GROUP BY c.id, c.title, c.instructor, c.status
            ORDER BY enrollment_count DESC
        """)
        courses = cur.fetchall()
        
        cur.close()
        
        # Convert datetime objects to strings
        def convert_datetime(obj):
            if isinstance(obj, dict):
                return {k: convert_datetime(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_datetime(item) for item in obj]
            elif isinstance(obj, datetime):
                return obj.isoformat()
            else:
                return obj
        
        dashboard_data = {
            'stats': {
                'total_users': total_users,
                'total_courses': total_courses,
                'total_enrollments': total_enrollments,
                'total_revenue': total_revenue,
                'recent_users': len(recent_users),
                'recent_enrollments': len(recent_enrollments)
            },
            'recent_users': convert_datetime(recent_users),
            'recent_enrollments': convert_datetime(recent_enrollments),
            'courses': convert_datetime(courses)
        }
        
        return jsonify({
            'success': True,
            'data': dashboard_data,
            'message': 'Dashboard data refreshed successfully'
        })
        
    except Exception as e:
        print(f"Refresh dashboard error: {e}")
        return jsonify({'success': False, 'message': 'Error refreshing dashboard data'})

# Run the app
if __name__ == '__main__':
    print("🚀 Starting Flask app...")
    print(f"📋 Registered routes: {[rule.rule for rule in app.url_map.iter_rules()]}")
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False, threaded=True) 