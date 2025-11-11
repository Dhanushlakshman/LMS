import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    
    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID') or '183344713868-dibcqoh3k9j9kc7oti8ik9o6ln697odd.apps.googleusercontent.com'
    GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET') or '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'
    
    # Database Configuration - Flask-MySQLdb expects these specific keys
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or '127.0.0.1'  # Changed from 'localhost' to '127.0.0.1'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'Dhanush@12'
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'digidara_lms'
    MYSQL_CURSORCLASS = 'DictCursor'
    
    # App Configuration
    DEBUG = os.environ.get('DEBUG') or True