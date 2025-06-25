from flask import render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash
from app import app
import data
import re

@app.route('/')
def index():
    """Landing page"""
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """User registration"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        errors = []
        
        if not name:
            errors.append("Name is required")
        
        if not email or not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
            errors.append("Valid email is required")
            
        if not mobile or not re.match(r'^\+?[\d\s\-\(\)]{10,}$', mobile):
            errors.append("Valid mobile number is required")
            
        if len(password) < 6:
            errors.append("Password must be at least 6 characters")
            
        if password != confirm_password:
            errors.append("Passwords do not match")
            
        # Check if email already exists
        if data.get_user_by_email(email):
            errors.append("Email already registered")
            
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('signup.html')
        
        # Create user
        user = data.create_user(name, email, mobile, password)
        session['user_id'] = user.id
        flash('Registration successful!', 'success')
        return redirect(url_for('payment'))
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        user = data.get_user_by_email(email)
        
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            flash('Login successful!', 'success')
            
            # Redirect to dashboard if user has enrolled courses
            if user.enrolled_courses:
                return redirect(url_for('dashboard', course_id=user.enrolled_courses[0]))
            else:
                return redirect(url_for('courses'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout"""
    session.pop('user_id', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@app.route('/courses')
def courses():
    """Course catalog"""
    all_courses = data.get_all_courses()
    return render_template('courses.html', courses=all_courses)

@app.route('/course/<int:course_id>')
def course_detail(course_id):
    """Course detail page"""
    course = data.get_course_by_id(course_id)
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('courses'))
    
    return render_template('course_detail.html', course=course)

@app.route('/payment')
def payment():
    """Payment page"""
    if 'user_id' not in session:
        flash('Please log in to access payment', 'error')
        return redirect(url_for('login'))
    
    all_courses = data.get_all_courses()
    user = data.get_user_by_id(session['user_id'])
    
    return render_template('payment.html', courses=all_courses, user=user)

@app.route('/process_payment', methods=['POST'])
def process_payment():
    """Process course payment"""
    if 'user_id' not in session:
        flash('Please log in to make a payment', 'error')
        return redirect(url_for('login'))
    
    course_id = int(request.form.get('course_id'))
    user_id = session['user_id']
    
    course = data.get_course_by_id(course_id)
    user = data.get_user_by_id(user_id)
    
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('payment'))
    
    # Check if already enrolled
    if data.is_user_enrolled(user_id, course_id):
        flash('You are already enrolled in this course', 'info')
        return redirect(url_for('dashboard', course_id=course_id))
    
    # Simulate payment processing
    enrollment = data.enroll_user(user_id, course_id)
    
    flash(f'Payment successful! You are now enrolled in {course.title}', 'success')
    flash(f'Your course login ID: {enrollment.login_id}', 'info')
    flash(f'Your course password: {enrollment.course_password}', 'info')
    
    return redirect(url_for('dashboard', course_id=course_id))

@app.route('/dashboard/<int:course_id>')
def dashboard(course_id):
    """Course dashboard"""
    if 'user_id' not in session:
        flash('Please log in to access the dashboard', 'error')
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    user = data.get_user_by_id(user_id)
    course = data.get_course_by_id(course_id)
    
    if not course:
        flash('Course not found', 'error')
        return redirect(url_for('courses'))
    
    if not data.is_user_enrolled(user_id, course_id):
        flash('Access Denied: You are not enrolled in this course', 'error')
        return redirect(url_for('courses'))
    
    enrollment = data.get_enrollment(user_id, course_id)
    
    return render_template('dashboard.html', 
                         course=course, 
                         user=user, 
                         enrollment=enrollment)

@app.route('/chatbot_response', methods=['POST'])
def chatbot_response():
    """Handle chatbot queries"""
    user_message = request.json.get('message', '').lower().strip()
    
    # Simple chatbot responses
    responses = {
        'hello': 'Hello! How can I help you with your learning journey today?',
        'hi': 'Hi there! What can I assist you with?',
        'help': 'I can help you with course information, enrollment, and general questions about our LMS.',
        'courses': 'We offer Python Programming, Web Development, and Data Science courses. Would you like to know more about any of these?',
        'payment': 'You can enroll in courses through our payment page. We accept all major payment methods.',
        'support': 'For technical support, you can contact us via WhatsApp or email at support@lms.com',
        'price': 'Our courses range from $299 to $499. Check the course details for specific pricing.',
        'certificate': 'Yes! You will receive a certificate upon successful completion of any course.',
        'duration': 'Course durations vary from 8 to 12 weeks depending on the program.',
        'instructor': 'All our instructors are industry experts with years of teaching experience.'
    }
    
    # Find matching response
    response = "I'm sorry, I didn't understand that. Can you please rephrase your question? You can ask about courses, payments, support, or certificates."
    
    for keyword, reply in responses.items():
        if keyword in user_message:
            response = reply
            break
    
    return jsonify({'response': response})

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500
