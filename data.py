from models import User, Course, Enrollment
from datetime import datetime
from werkzeug.security import generate_password_hash
import uuid

# In-memory storage
users = {}
courses = {}
enrollments = []
user_counter = 1
course_counter = 1

def initialize_data():
    """Initialize sample courses data"""
    global courses, course_counter
    
    sample_courses = [
        {
            "title": "Python Programming Fundamentals",
            "description": "Learn Python from scratch with hands-on projects and real-world applications. Perfect for beginners looking to start their programming journey.",
            "instructor": "Dr. Sarah Johnson",
            "duration": "8 weeks",
            "price": 299.99,
            "modules": [
                "Introduction to Python",
                "Variables and Data Types",
                "Control Flow and Functions",
                "Object-Oriented Programming",
                "File Handling and Error Management",
                "Web Development with Flask",
                "Database Integration",
                "Final Project"
            ],
            "video_urls": [
                "https://www.youtube.com/embed/kqtD5dpn9C8",
                "https://www.youtube.com/embed/rfscVS0vtbw",
                "https://www.youtube.com/embed/YYXdXT2l-Gg"
            ],
            "materials": [
                {"name": "Python Cheat Sheet", "url": "#"},
                {"name": "Practice Exercises", "url": "#"},
                {"name": "Project Templates", "url": "#"}
            ]
        },
        {
            "title": "Web Development Masterclass",
            "description": "Master modern web development with HTML5, CSS3, JavaScript, and popular frameworks. Build responsive and interactive websites.",
            "instructor": "Prof. Michael Chen",
            "duration": "12 weeks",
            "price": 499.99,
            "modules": [
                "HTML5 Fundamentals",
                "CSS3 and Responsive Design",
                "JavaScript Essentials",
                "DOM Manipulation",
                "AJAX and APIs",
                "Frontend Frameworks",
                "Backend Development",
                "Deployment and Optimization"
            ],
            "video_urls": [
                "https://www.youtube.com/embed/UB1O30fR-EE",
                "https://www.youtube.com/embed/1Rs2ND1ryYc",
                "https://www.youtube.com/embed/hdI2bqOjy3c"
            ],
            "materials": [
                {"name": "HTML Reference Guide", "url": "#"},
                {"name": "CSS Grid Cheat Sheet", "url": "#"},
                {"name": "JavaScript Best Practices", "url": "#"}
            ]
        },
        {
            "title": "Data Science with Python",
            "description": "Dive into data science using Python, pandas, numpy, and machine learning libraries. Analyze real datasets and build predictive models.",
            "instructor": "Dr. Emily Rodriguez",
            "duration": "10 weeks",
            "price": 399.99,
            "modules": [
                "Introduction to Data Science",
                "Python for Data Analysis",
                "Data Cleaning and Preprocessing",
                "Exploratory Data Analysis",
                "Statistical Analysis",
                "Machine Learning Basics",
                "Data Visualization",
                "Real-world Projects"
            ],
            "video_urls": [
                "https://www.youtube.com/embed/LHBE6Q9XlzI",
                "https://www.youtube.com/embed/7eh4d6sabA0",
                "https://www.youtube.com/embed/QUT1VHiLmmI"
            ],
            "materials": [
                {"name": "Data Science Toolkit", "url": "#"},
                {"name": "Sample Datasets", "url": "#"},
                {"name": "ML Algorithm Guide", "url": "#"}
            ]
        }
    ]
    
    for course_data in sample_courses:
        course = Course(
            id=course_counter,
            **course_data
        )
        courses[course_counter] = course
        course_counter += 1

def get_user_by_email(email):
    """Get user by email"""
    for user in users.values():
        if user.email == email:
            return user
    return None

def get_user_by_id(user_id):
    """Get user by ID"""
    return users.get(user_id)

def create_user(name, email, mobile, password):
    """Create a new user"""
    global user_counter
    
    password_hash = generate_password_hash(password)
    user = User(
        id=user_counter,
        name=name,
        email=email,
        mobile=mobile,
        password_hash=password_hash,
        created_at=datetime.now()
    )
    users[user_counter] = user
    user_counter += 1
    return user

def get_all_courses():
    """Get all courses"""
    return list(courses.values())

def get_course_by_id(course_id):
    """Get course by ID"""
    return courses.get(course_id)

def enroll_user(user_id, course_id):
    """Enroll user in a course"""
    # Generate unique login credentials for the course
    login_id = f"LMS{user_id:04d}{course_id:02d}"
    course_password = str(uuid.uuid4())[:8].upper()
    
    enrollment = Enrollment(
        user_id=user_id,
        course_id=course_id,
        enrolled_at=datetime.now(),
        login_id=login_id,
        course_password=course_password
    )
    enrollments.append(enrollment)
    
    # Add course to user's enrolled courses
    user = users[user_id]
    user.enrolled_courses.append(course_id)
    
    return enrollment

def is_user_enrolled(user_id, course_id):
    """Check if user is enrolled in course"""
    user = users.get(user_id)
    if user:
        return course_id in user.enrolled_courses
    return False

def get_enrollment(user_id, course_id):
    """Get enrollment details"""
    for enrollment in enrollments:
        if enrollment.user_id == user_id and enrollment.course_id == course_id:
            return enrollment
    return None

# Initialize data when module is imported
initialize_data()
