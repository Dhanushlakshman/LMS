import mysql.connector as mysql_connector
from datetime import datetime, timedelta
import hashlib
import secrets
import re

# Remove the standalone MySQL connection - we'll use Flask's MySQL connection
# mysql = MySQLdb.connect(
#     host='localhost',
#     user='root',
#     password='',
#     db='digidara_lms',
#     charset='utf8mb4'
# )

# =========================
# USER FUNCTIONS
# =========================

def get_connection(mysql):
    """Helper function to get connection from either MySQLWrapper or direct connection."""
    if hasattr(mysql, 'get_connection'):
        # MySQLWrapper class
        connection = mysql.get_connection()
        if not connection:
            print("[get_connection] ERROR: No connection available")
            return None
        return connection
    else:
        # Direct connection object
        return mysql

def create_user(name, email, mobile, password, mysql):
    """Create a new user account."""
    try:
        # Hash the password
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        connection = get_connection(mysql)
        if not connection:
            print("[create_user] ERROR: No connection available")
            return None
            
        cur = connection.cursor()
        cur.execute("INSERT INTO users (name, email, mobile, password_hash) VALUES (%s, %s, %s, %s)",
                    (name, email, mobile, password_hash))
        connection.commit()
        user_id = cur.lastrowid
        cur.close()
        return user_id
    except Exception as e:
        print("[create_user] ERROR:", e)
        return None

def login_user(email, password, mysql):
    """Authenticate user login."""
    try:
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        connection = get_connection(mysql)
        if not connection:
            print("[login_user] ERROR: No connection available")
            return None
            
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email = %s AND password_hash = %s", (email, password_hash))
        user = cur.fetchone()
        cur.close()
        return user
    except Exception as e:
        print("[login_user] ERROR:", e)
        return None

def get_user_by_email(email, mysql):
    """Get user by email."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_user_by_email] ERROR: No connection available")
            return None
            
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()
        return user
    except Exception as e:
        print(f"[get_user_by_email] ERROR: {e}")
        return None

def get_user_by_id(user_id, mysql):
    """Get user by ID."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_user_by_id] ERROR: No connection available")
            return None
            
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        cur.close()
        return user
    except Exception as e:
        print(f"[get_user_by_id] ERROR: {e}")
        return None

# =========================
# COURSE FUNCTIONS
# =========================

def get_all_courses(mysql):
    """Get all available courses."""
    try:
        print(f"[get_all_courses] Starting with mysql object: {type(mysql)}")
        
        connection = get_connection(mysql)
        if not connection:
            print("[get_all_courses] ERROR: No connection available")
            return []
        
        cur = connection.cursor(dictionary=True)
        
        # Test if the courses table exists first
        cur.execute("SHOW TABLES LIKE 'courses'")
        table_exists = cur.fetchone()
        if not table_exists:
            print("[get_all_courses] ERROR: Courses table does not exist")
            cur.close()
            return []
        
        # Check table structure
        cur.execute("DESCRIBE courses")
        columns = cur.fetchall()
        column_names = [col['Field'] for col in columns]
        print(f"[get_all_courses] Available columns: {column_names}")
        
        # Build query based on available columns
        required_columns = ['id', 'title', 'description', 'instructor', 'duration', 'price']
        missing_columns = [col for col in required_columns if col not in column_names]
        
        if missing_columns:
            print(f"[get_all_courses] ERROR: Missing required columns: {missing_columns}")
            cur.close()
            return []
        
        # Check if optional columns exist
        has_status = 'status' in column_names
        has_category = 'category' in column_names
        has_level = 'level' in column_names
        has_created_at = 'created_at' in column_names
        
        # Build the query dynamically
        select_columns = ['id', 'title', 'description', 'instructor', 'duration', 'price']
        if has_status:
            select_columns.append("COALESCE(status, 'active') as status")
        else:
            select_columns.append("'active' as status")
            
        if has_category:
            select_columns.append("COALESCE(category, 'programming') as category")
        else:
            select_columns.append("'programming' as category")
            
        if has_level:
            select_columns.append("COALESCE(level, 'beginner') as level")
        else:
            select_columns.append("'beginner' as level")
        
        query = f"""
            SELECT {', '.join(select_columns)}
            FROM courses 
            WHERE COALESCE(status, 'active') = 'active'
        """
        
        if has_created_at:
            query += " ORDER BY created_at DESC"
        else:
            query += " ORDER BY id DESC"
        
        print(f"[get_all_courses] Executing query: {query}")
        
        cur.execute(query)
        rows = cur.fetchall()
        print(f"[get_all_courses] Found {len(rows)} courses")
        
        data = []
        for row in rows:
            try:
                course_data = {
                    "id": row["id"],
                    "title": row["title"],
                    "description": row["description"],
                    "instructor": row["instructor"],
                    "duration": row["duration"],
                    "price": float(row["price"]) if row["price"] else 0.0,
                    "status": row["status"],
                    "category": row["category"],
                    "level": row["level"],
                    "modules": []  # will be loaded separately
                }
                data.append(course_data)
            except Exception as row_error:
                print(f"[get_all_courses] ERROR processing row {row.get('id', 'unknown')}: {row_error}")
                continue
        
        cur.close()
        print(f"[get_all_courses] Successfully processed {len(data)} courses")
        return data
        
    except Exception as e:
        print(f"[get_all_courses] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return []

def get_course_by_id(course_id, mysql):
    """Get course by ID, with modules."""
    try:
        print(f"[get_course_by_id] Looking for course ID: {course_id}")
        connection = get_connection(mysql)
        if not connection:
            print("[get_course_by_id] ERROR: No connection available")
            return None
            
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT id, title, description, instructor, duration, price, 
                   COALESCE(status, 'active') as status,
                   COALESCE(category, 'programming') as category,
                   COALESCE(level, 'beginner') as level
            FROM courses WHERE id = %s
        """, (course_id,))
        row = cur.fetchone()
        cur.close()
        if not row:
            print(f"[get_course_by_id] Course ID {course_id} not found")
            return None
        print(f"[get_course_by_id] Found course: {row['title']}")
        return {
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "instructor": row["instructor"],
            "duration": row["duration"],
            "price": float(row["price"]),
            "status": row["status"],
            "category": row["category"],
            "level": row["level"],
            "modules": get_modules_by_course(row["id"], mysql)
        }
    except Exception as e:
        print(f"[get_course_by_id] ERROR: {e}")
        return None

def get_modules_by_course(course_id, mysql):
    """Return a list of modules for a given course."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_modules_by_course] ERROR: No connection available")
            return []
            
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT id, title, description, video_url, thumbnail_url, duration, order_index 
            FROM course_modules 
            WHERE course_id = %s 
            ORDER BY order_index
        """, (course_id,))
        modules = cur.fetchall()
        cur.close()
        return [{"id": m["id"], "name": m["title"], "description": m["description"], 
                "video_url": m["video_url"], "thumbnail_url": m.get("thumbnail_url"), "duration": m["duration"], "status": "active"} for m in modules]
    except Exception as e:
        print("[get_modules_by_course] ERROR:", e)
        return []

# =========================
# ENROLLMENT FUNCTIONS
# =========================

def is_user_enrolled(user_id, course_id, mysql):
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[is_user_enrolled] ERROR: No connection available")
            return False
            
        cur = connection.cursor()
        cur.execute("SELECT id FROM user_course WHERE user_id = %s AND course_id = %s", (user_id, course_id))
        res = cur.fetchone()
        cur.close()
        return res is not None
    except Exception as e:
        print(f"[is_user_enrolled] ERROR: {e}")
        return False

def enroll_user(user_id, course_id, mysql):
    try:
        if is_user_enrolled(user_id, course_id, mysql):
            return False
        connection = get_connection(mysql)
        if not connection:
            print("[enroll_user] ERROR: No connection available")
            return False
            
        cur = connection.cursor()
        cur.execute("INSERT INTO user_course (user_id, course_id, enrolled_at) VALUES (%s, %s, NOW())", (user_id, course_id))
        connection.commit()
        cur.close()
        return True
    except Exception as e:
        print("[enroll_user] ERROR:", e)
        return False

def get_enrollment(user_id, course_id, mysql):
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_enrollment] ERROR: No connection available")
            return None
            
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT * FROM user_course WHERE user_id = %s AND course_id = %s", (user_id, course_id))
        enrollment = cur.fetchone()
        cur.close()
        return enrollment
    except Exception as e:
        print(f"[get_enrollment] ERROR: {e}")
        return None

def get_enrolled_course_ids(user_id, mysql):
    try:
        # Handle both MySQLWrapper and direct connection objects
        if hasattr(mysql, 'get_connection'):
            # MySQLWrapper class
            connection = mysql.get_connection()
            if not connection:
                print("[get_enrolled_course_ids] ERROR: No connection available")
                return []
        else:
            # Direct connection object
            connection = mysql
        
        cur = connection.cursor(dictionary=True)
        cur.execute("SELECT course_id FROM user_course WHERE user_id = %s", (user_id,))
        rows = cur.fetchall()
        cur.close()
        return [r["course_id"] for r in rows]
    except Exception as e:
        print(f"[get_enrolled_course_ids] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return []

def get_courses_by_user(user_id, mysql):
    """Return all courses a user is enrolled in with progress."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_courses_by_user] ERROR: No connection available")
            return []
            
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT c.*, uc.progress, uc.enrolled_at, uc.completed_at
            FROM courses c
            JOIN user_course uc ON c.id = uc.course_id
            WHERE uc.user_id = %s
            ORDER BY uc.enrolled_at DESC
        """, (user_id,))
        rows = cur.fetchall()
        cur.close()
        return rows
    except Exception as e:
        print(f"[get_courses_by_user] ERROR: {e}")
        return []

# =========================
# PROGRESS TRACKING FUNCTIONS
# =========================

def get_user_course_progress(user_id, course_id, mysql):
    """Get detailed progress for a user in a specific course."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_user_course_progress] ERROR: No connection available")
            return []
            
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT 
                cm.id as module_id,
                cm.title as module_title,
                cm.duration as module_duration,
                COALESCE(ump.is_completed, FALSE) as is_completed,
                COALESCE(ump.watched_duration, 0) as watched_duration,
                COALESCE(ump.total_duration, 0) as total_duration,
                COALESCE(ump.last_watched_at, NULL) as last_watched_at
            FROM course_modules cm
            LEFT JOIN user_module_progress ump ON cm.id = ump.module_id AND ump.user_id = %s
            WHERE cm.course_id = %s
            ORDER BY cm.order_index
        """, (user_id, course_id))
        modules = cur.fetchall()
        cur.close()
        return modules
    except Exception as e:
        print(f"[get_user_course_progress] ERROR: {e}")
        return []

def update_module_progress(user_id, course_id, module_id, watched_duration, mysql, is_completed=False):
    """Update module progress for a user."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[update_module_progress] ERROR: No connection available")
            return False
            
        cur = connection.cursor()
        
        # Get module total duration
        cur.execute("SELECT duration FROM course_modules WHERE id = %s", (module_id,))
        module = cur.fetchone()
        if not module:
            return False
        
        # Convert duration string to seconds (format: MM:SS)
        duration_str = module[0]
        total_seconds = 0
        if ':' in duration_str:
            parts = duration_str.split(':')
            if len(parts) == 2:
                total_seconds = int(parts[0]) * 60 + int(parts[1])
        
        # Insert or update progress
        cur.execute("""
            INSERT INTO user_module_progress 
            (user_id, course_id, module_id, watched_duration, total_duration, is_completed, last_watched_at)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
            watched_duration = %s,
            is_completed = %s,
            last_watched_at = NOW()
        """, (user_id, course_id, module_id, watched_duration, total_seconds, is_completed, 
               watched_duration, is_completed))
        
        connection.commit()
        cur.close()
        
        # Recalculate course progress
        calculate_course_progress(user_id, course_id, mysql)
        return True
    except Exception as e:
        print(f"[update_module_progress] ERROR: {e}")
        return False

def calculate_course_progress(user_id, course_id, mysql):
    """Calculate and update overall course progress for a user."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[calculate_course_progress] ERROR: No connection available")
            return 0
            
        cur = connection.cursor()
        
        # Get total modules for the course
        cur.execute("SELECT COUNT(*) FROM course_modules WHERE course_id = %s", (course_id,))
        result = cur.fetchone()
        total_modules = result[0] if result and result[0] is not None else 0
        
        if total_modules == 0:
            return 0
        
        # Get completed modules
        cur.execute("""
            SELECT COUNT(*) FROM user_module_progress 
            WHERE user_id = %s AND course_id = %s AND is_completed = TRUE
        """, (user_id, course_id))
        result = cur.fetchone()
        completed_modules = result[0] if result and result[0] is not None else 0
        
        # Calculate progress percentage
        progress_percentage = (completed_modules / total_modules) * 100 if total_modules > 0 else 0
        
        # Update user_course table
        cur.execute("""
            UPDATE user_course 
            SET progress = %s,
                completed_at = CASE WHEN %s >= 100 THEN NOW() ELSE NULL END
            WHERE user_id = %s AND course_id = %s
        """, (progress_percentage, progress_percentage, user_id, course_id))
        
        connection.commit()
        cur.close()
        return progress_percentage
    except Exception as e:
        print(f"[calculate_course_progress] ERROR: {e}")
        return 0

# =========================
# WATCH TIME TRACKING FUNCTIONS
# =========================

def record_watch_time(user_id, course_id, module_id, watch_duration, mysql):
    """Record watch time for analytics."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[record_watch_time] ERROR: No connection available")
            return False
            
        cur = connection.cursor()
        cur.execute("""
            INSERT INTO user_watch_time 
            (user_id, course_id, module_id, watch_date, watch_duration)
            VALUES (%s, %s, %s, CURDATE(), %s)
        """, (user_id, course_id, module_id, watch_duration))
        connection.commit()
        cur.close()
        return True
    except Exception as e:
        print(f"[record_watch_time] ERROR: {e}")
        return False

def get_user_watch_time(user_id, mysql, days=7):
    """Get user's watch time for the last N days."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_user_watch_time] ERROR: No connection available")
            return []
            
        cur = connection.cursor(dictionary=True)
        cur.execute("""
            SELECT 
                watch_date,
                SUM(watch_duration) as total_watch_time_seconds,
                COUNT(DISTINCT course_id) as courses_watched
            FROM user_watch_time 
            WHERE user_id = %s AND watch_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
            GROUP BY watch_date
            ORDER BY watch_date DESC
        """, (user_id, days))
        data = cur.fetchall()
        cur.close()
        return data
    except Exception as e:
        print(f"[get_user_watch_time] ERROR: {e}")
        return []

# =========================
# ANALYTICS FUNCTIONS
# =========================

def get_user_analytics(user_id, mysql):
    """Get comprehensive analytics for a user."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_user_analytics] ERROR: No connection available")
            return {}
            
        cur = connection.cursor(dictionary=True)
        
        # Basic user stats
        cur.execute("""
            SELECT 
                u.name,
                u.email,
                COALESCE(COUNT(DISTINCT uc.course_id), 0) as enrolled_courses,
                COALESCE(COUNT(DISTINCT CASE WHEN uc.progress >= 100 THEN uc.course_id END), 0) as completed_courses,
                COALESCE(AVG(uc.progress), 0) as avg_progress,
                COALESCE(SUM(uwt.watch_duration), 0) as total_watch_time_seconds,
                COALESCE(COUNT(DISTINCT uwt.watch_date), 0) as active_days
            FROM users u
            LEFT JOIN user_course uc ON u.id = uc.user_id
            LEFT JOIN user_watch_time uwt ON u.id = uwt.user_id
            WHERE u.id = %s
            GROUP BY u.id, u.name, u.email
        """, (user_id,))
        user_stats = cur.fetchone()
        
        # Recent activity
        cur.execute("""
            SELECT 
                c.title as course_title,
                COALESCE(uc.progress, 0) as progress,
                uc.enrolled_at,
                uc.completed_at
            FROM user_course uc
            JOIN courses c ON uc.course_id = c.id
            WHERE uc.user_id = %s
            ORDER BY uc.enrolled_at DESC
            LIMIT 5
        """, (user_id,))
        recent_courses = cur.fetchall()
        
        # Daily watch time for charts
        cur.execute("""
            SELECT 
                watch_date,
                COALESCE(SUM(watch_duration), 0) as watch_time_seconds
            FROM user_watch_time 
            WHERE user_id = %s AND watch_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            GROUP BY watch_date
            ORDER BY watch_date
        """, (user_id,))
        daily_watch_time = cur.fetchall()
        
        cur.close()
        
        return {
            'user_stats': user_stats or {},
            'recent_courses': recent_courses,
            'daily_watch_time': daily_watch_time
        }
    except Exception as e:
        print(f"[get_user_analytics] ERROR: {e}")
        return {}

def get_admin_analytics(mysql):
    """Get comprehensive analytics for admin dashboard."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_admin_analytics] ERROR: No connection available")
            return {}
            
        cur = connection.cursor(dictionary=True)
        
        # Basic stats
        cur.execute("SELECT COUNT(*) as total_users FROM users")
        result = cur.fetchone()
        total_users = result['total_users'] if result else 0
        
        cur.execute("SELECT COUNT(*) as total_courses FROM courses")
        result = cur.fetchone()
        total_courses = result['total_courses'] if result else 0
        
        cur.execute("SELECT COUNT(*) as total_enrollments FROM user_course")
        result = cur.fetchone()
        total_enrollments = result['total_enrollments'] if result else 0
        
        # Revenue calculation
        cur.execute("""
            SELECT COALESCE(SUM(c.price), 0) as total_revenue 
            FROM user_course uc
            JOIN courses c ON uc.course_id = c.id
        """)
        result = cur.fetchone()
        total_revenue = result['total_revenue'] if result else 0
        
        # Recent activity
        cur.execute("""
            SELECT COUNT(*) as recent_users 
            FROM users 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        """)
        result = cur.fetchone()
        recent_users = result['recent_users'] if result else 0
        
        cur.execute("""
            SELECT COUNT(*) as recent_enrollments 
            FROM user_course 
            WHERE enrolled_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        """)
        result = cur.fetchone()
        recent_enrollments = result['recent_enrollments'] if result else 0
        
        # Course popularity
        cur.execute("""
            SELECT 
                c.title,
                COALESCE(COUNT(uc.user_id), 0) as enrollment_count,
                COALESCE(AVG(uc.progress), 0) as avg_progress,
                COALESCE(SUM(c.price), 0) as revenue
            FROM courses c
            LEFT JOIN user_course uc ON c.id = uc.course_id
            GROUP BY c.id, c.title
            ORDER BY enrollment_count DESC
            LIMIT 5
        """)
        popular_courses = cur.fetchall()
        
        # User growth (last 30 days)
        cur.execute("""
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as new_users
            FROM users 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
            GROUP BY DATE(created_at)
            ORDER BY date
        """)
        user_growth = cur.fetchall()
        
        # Daily watch time
        cur.execute("""
            SELECT 
                watch_date,
                COALESCE(COUNT(DISTINCT user_id), 0) as active_users,
                COALESCE(SUM(watch_duration), 0) as total_watch_time_seconds
            FROM user_watch_time 
            WHERE watch_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            GROUP BY watch_date
            ORDER BY watch_date
        """)
        daily_watch_stats = cur.fetchall()
        
        cur.close()
        
        return {
            'total_users': total_users,
            'total_courses': total_courses,
            'total_enrollments': total_enrollments,
            'total_revenue': total_revenue,
            'recent_users': recent_users,
            'recent_enrollments': recent_enrollments,
            'popular_courses': popular_courses,
            'user_growth': user_growth,
            'daily_watch_stats': daily_watch_stats
        }
    except Exception as e:
        print(f"[get_admin_analytics] ERROR: {e}")
        return {
            'total_users': 0,
            'total_courses': 0,
            'total_enrollments': 0,
            'total_revenue': 0,
            'recent_users': 0,
            'recent_enrollments': 0,
            'popular_courses': [],
            'user_growth': [],
            'daily_watch_stats': []
        }

def get_course_analytics(course_id, mysql):
    """Get analytics for a specific course."""
    try:
        connection = get_connection(mysql)
        if not connection:
            print("[get_course_analytics] ERROR: No connection available")
            return {}
            
        cur = connection.cursor(dictionary=True)
        
        # Course stats
        cur.execute("""
            SELECT 
                c.title,
                c.instructor,
                COUNT(DISTINCT uc.user_id) as total_enrollments,
                COUNT(DISTINCT CASE WHEN uc.progress >= 100 THEN uc.user_id END) as completed_enrollments,
                AVG(uc.progress) as avg_progress,
                SUM(c.price) as total_revenue
            FROM courses c
            LEFT JOIN user_course uc ON c.id = uc.course_id
            WHERE c.id = %s
            GROUP BY c.id, c.title, c.instructor
        """, (course_id,))
        course_stats = cur.fetchone()
        
        # Module completion rates
        cur.execute("""
            SELECT 
                cm.title as module_title,
                COUNT(DISTINCT ump.user_id) as users_started,
                COUNT(DISTINCT CASE WHEN ump.is_completed THEN ump.user_id END) as users_completed,
                AVG(CASE WHEN ump.is_completed THEN 100 ELSE ump.watched_duration / ump.total_duration * 100 END) as avg_progress
            FROM course_modules cm
            LEFT JOIN user_module_progress ump ON cm.id = ump.module_id
            WHERE cm.course_id = %s
            GROUP BY cm.id, cm.title
            ORDER BY cm.order_index
        """, (course_id,))
        module_stats = cur.fetchall()
        
        cur.close()
        
        return {
            'course_stats': course_stats,
            'module_stats': module_stats
        }
    except Exception as e:
        print(f"[get_course_analytics] ERROR: {e}")
        return {}

# =========================
# UTILITY FUNCTIONS
# =========================

def format_duration(seconds):
    """Convert seconds to MM:SS format."""
    if not seconds:
        return "00:00"
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    return f"{minutes:02d}:{remaining_seconds:02d}"

def format_watch_time(seconds):
    """Convert seconds to human readable format."""
    if not seconds:
        return "0 minutes"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    
    if hours > 0:
        return f"{hours}h {minutes}m"
    else:
        return f"{minutes}m"

def calculate_completion_percentage(completed_modules, total_modules):
    """Calculate completion percentage."""
    if total_modules == 0:
        return 0
    return round((completed_modules / total_modules) * 100, 2)
