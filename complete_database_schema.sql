-- Complete Database Schema for Learning Management System
-- This file contains all tables, indexes, and sample data

CREATE DATABASE IF NOT EXISTS digidara_lms;
USE digidara_lms;

-- =========================
-- USERS TABLE
-- =========================
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    mobile VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    failed_login_attempts INT DEFAULT 0,
    account_locked_until TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =========================
-- PASSWORD RESET OTP TABLE
-- =========================
CREATE TABLE IF NOT EXISTS password_reset_otp (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    email VARCHAR(100) NOT NULL,
    mobile VARCHAR(20) NULL,
    otp_code VARCHAR(6) NOT NULL,
    otp_type ENUM('email', 'sms') NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    is_used BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- =========================
-- USER SESSIONS TABLE
-- =========================
CREATE TABLE IF NOT EXISTS user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- =========================
-- COURSES TABLE
-- =========================
CREATE TABLE IF NOT EXISTS courses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    requirements TEXT,
    outcomes TEXT,
    instructor VARCHAR(100),
    category VARCHAR(50) DEFAULT 'programming',
    level ENUM('beginner', 'intermediate', 'advanced') DEFAULT 'beginner',
    duration VARCHAR(50),
    status ENUM('active', 'draft', 'archived') DEFAULT 'active',
    price DECIMAL(10,2) DEFAULT 0.00,
    image_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =========================
-- COURSE MODULES TABLE
-- =========================
CREATE TABLE IF NOT EXISTS course_modules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    video_url VARCHAR(255),
    thumbnail_url VARCHAR(255),
    duration VARCHAR(50),
    order_index INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- =========================
-- USER COURSE ENROLLMENTS TABLE
-- =========================
CREATE TABLE IF NOT EXISTS user_course (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    course_id INT NOT NULL,
    login_id VARCHAR(100),
    course_password VARCHAR(100),
    enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    progress DECIMAL(5,2) DEFAULT 0.00,
    completed_at TIMESTAMP NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    UNIQUE KEY unique_enrollment (user_id, course_id)
);

-- =========================
-- USER MODULE PROGRESS TABLE
-- =========================
CREATE TABLE IF NOT EXISTS user_module_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    course_id INT NOT NULL,
    module_id INT NOT NULL,
    watched_duration INT DEFAULT 0, -- in seconds
    total_duration INT DEFAULT 0, -- in seconds
    is_completed BOOLEAN DEFAULT FALSE,
    completed_at TIMESTAMP NULL,
    last_watched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE CASCADE,
    UNIQUE KEY unique_progress (user_id, course_id, module_id)
);

-- =========================
-- USER WATCH TIME TRACKING TABLE
-- =========================
CREATE TABLE IF NOT EXISTS user_watch_time (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    course_id INT NOT NULL,
    module_id INT NOT NULL,
    watch_date DATE NOT NULL,
    watch_duration INT DEFAULT 0, -- in seconds
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (module_id) REFERENCES course_modules(id) ON DELETE CASCADE
);

-- =========================
-- SAMPLE DATA
-- =========================

-- Insert sample courses
INSERT INTO courses (title, description, instructor, duration, price, category, level) VALUES
('Python Programming Fundamentals', 'Learn Python from scratch with hands-on projects. Master variables, data types, control structures, functions, and object-oriented programming.', 'Dr. Sarah Johnson', '8 weeks', 299.99, 'programming', 'beginner'),
('Web Development with Flask', 'Build modern web applications using Python Flask framework. Learn routing, templates, forms, and database integration.', 'Prof. Michael Chen', '6 weeks', 249.99, 'web-development', 'intermediate'),
('Data Science Essentials', 'Master data analysis and visualization techniques using Python. Learn pandas, numpy, matplotlib, and seaborn.', 'Dr. Emily Rodriguez', '10 weeks', 399.99, 'data-science', 'intermediate'),
('Machine Learning Basics', 'Introduction to machine learning algorithms and applications. Learn supervised and unsupervised learning techniques.', 'Prof. David Kim', '12 weeks', 449.99, 'machine-learning', 'advanced');

-- Insert sample modules for Python course
INSERT INTO course_modules (course_id, title, description, video_url, thumbnail_url, duration, order_index) VALUES
(1, 'Introduction to Python', 'Learn the basics of Python programming language', 'https://www.youtube.com/embed/kqtD5dpn9C8', NULL, '15:30', 1),
(1, 'Variables and Data Types', 'Understanding variables, strings, numbers, and data types', 'https://www.youtube.com/embed/rfscVS0vtbw', NULL, '20:15', 2),
(1, 'Control Structures', 'Learn about loops, conditionals, and program flow', 'https://www.youtube.com/embed/YYXdXT2l-Gg', NULL, '25:45', 3),
(1, 'Functions and Modules', 'Creating reusable code with functions and modules', 'https://www.youtube.com/embed/9Os0o3wzS_I', NULL, '30:20', 4);

-- Insert sample modules for Web Development course
INSERT INTO course_modules (course_id, title, description, video_url, thumbnail_url, duration, order_index) VALUES
(2, 'Flask Introduction', 'Introduction to Flask web framework', 'https://www.youtube.com/embed/mvZHDpCHphk', NULL, '18:30', 1),
(2, 'Routing and Views', 'Learn about Flask routing and view functions', 'https://www.youtube.com/embed/3XaXKiXtNjw', NULL, '22:15', 2),
(2, 'Templates and Jinja2', 'Working with HTML templates and Jinja2 templating engine', 'https://www.youtube.com/embed/3XaXKiXtNjw', NULL, '28:45', 3),
(2, 'Forms and User Input', 'Handling forms and user input in Flask applications', 'https://www.youtube.com/embed/3XaXKiXtNjw', NULL, '35:20', 4);

-- Insert sample modules for Data Science course
INSERT INTO course_modules (course_id, title, description, video_url, thumbnail_url, duration, order_index) VALUES
(3, 'Introduction to Data Science', 'Overview of data science and its applications', 'https://www.youtube.com/embed/ua-CiDNNj30', NULL, '20:30', 1),
(3, 'Pandas Basics', 'Working with pandas for data manipulation', 'https://www.youtube.com/embed/dcqPhpY7tWk', NULL, '25:15', 2),
(3, 'Data Visualization', 'Creating charts and graphs with matplotlib and seaborn', 'https://www.youtube.com/embed/ua-CiDNNj30', NULL, '30:45', 3),
(3, 'Statistical Analysis', 'Basic statistical analysis and hypothesis testing', 'https://www.youtube.com/embed/dcqPhpY7tWk', NULL, '40:20', 4);

-- Insert sample modules for Machine Learning course
INSERT INTO course_modules (course_id, title, description, video_url, thumbnail_url, duration, order_index) VALUES
(4, 'Introduction to Machine Learning', 'Overview of machine learning concepts and types', 'https://www.youtube.com/embed/KNAWp2S3w94', NULL, '25:30', 1),
(4, 'Supervised Learning', 'Understanding supervised learning algorithms', 'https://www.youtube.com/embed/KNAWp2S3w94', NULL, '30:15', 2),
(4, 'Unsupervised Learning', 'Exploring unsupervised learning techniques', 'https://www.youtube.com/embed/KNAWp2S3w94', NULL, '35:45', 3),
(4, 'Model Evaluation', 'Evaluating and improving machine learning models', 'https://www.youtube.com/embed/KNAWp2S3w94', NULL, '45:20', 4);

-- =========================
-- INDEXES FOR PERFORMANCE
-- =========================

-- User indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_created_at ON users(created_at);
CREATE INDEX idx_users_mobile ON users(mobile);
CREATE INDEX idx_users_failed_login_attempts ON users(failed_login_attempts);
CREATE INDEX idx_users_account_locked_until ON users(account_locked_until);

-- Password reset OTP indexes
CREATE INDEX idx_password_reset_otp_user_id ON password_reset_otp(user_id);
CREATE INDEX idx_password_reset_otp_email ON password_reset_otp(email);
CREATE INDEX idx_password_reset_otp_mobile ON password_reset_otp(mobile);
CREATE INDEX idx_password_reset_otp_otp_code ON password_reset_otp(otp_code);
CREATE INDEX idx_password_reset_otp_expires_at ON password_reset_otp(expires_at);
CREATE INDEX idx_password_reset_otp_is_used ON password_reset_otp(is_used);

-- Session indexes
CREATE INDEX idx_user_sessions_token ON user_sessions(session_token);
CREATE INDEX idx_user_sessions_user_id ON user_sessions(user_id);
CREATE INDEX idx_user_sessions_last_active ON user_sessions(last_active);

-- Course indexes
CREATE INDEX idx_courses_status ON courses(status);
CREATE INDEX idx_courses_category ON courses(category);
CREATE INDEX idx_courses_level ON courses(level);
CREATE INDEX idx_courses_created_at ON courses(created_at);
CREATE INDEX idx_courses_instructor ON courses(instructor);

-- Module indexes
CREATE INDEX idx_course_modules_course_id ON course_modules(course_id);
CREATE INDEX idx_course_modules_order_index ON course_modules(order_index);

-- Enrollment indexes
CREATE INDEX idx_user_course_user_id ON user_course(user_id);
CREATE INDEX idx_user_course_course_id ON user_course(course_id);
CREATE INDEX idx_user_course_enrolled_at ON user_course(enrolled_at);

-- Progress indexes
CREATE INDEX idx_user_module_progress_user_id ON user_module_progress(user_id);
CREATE INDEX idx_user_module_progress_course_id ON user_module_progress(course_id);
CREATE INDEX idx_user_module_progress_module_id ON user_module_progress(module_id);
CREATE INDEX idx_user_module_progress_completed ON user_module_progress(is_completed);

-- Watch time indexes
CREATE INDEX idx_user_watch_time_user_id ON user_watch_time(user_id);
CREATE INDEX idx_user_watch_time_course_id ON user_watch_time(course_id);
CREATE INDEX idx_user_watch_time_date ON user_watch_time(watch_date);

-- =========================
-- VIEWS FOR ANALYTICS
-- =========================

-- Course completion view
CREATE OR REPLACE VIEW course_completion_stats AS
SELECT 
    c.id as course_id,
    c.title as course_title,
    c.instructor,
    COUNT(DISTINCT uc.user_id) as total_enrollments,
    COUNT(DISTINCT CASE WHEN uc.progress >= 100 THEN uc.user_id END) as completed_enrollments,
    AVG(uc.progress) as avg_progress,
    SUM(c.price) as total_revenue
FROM courses c
LEFT JOIN user_course uc ON c.id = uc.course_id
GROUP BY c.id, c.title, c.instructor;

-- User progress view
CREATE OR REPLACE VIEW user_progress_stats AS
SELECT 
    u.id as user_id,
    u.name as user_name,
    u.email,
    COUNT(DISTINCT uc.course_id) as enrolled_courses,
    COUNT(DISTINCT CASE WHEN uc.progress >= 100 THEN uc.course_id END) as completed_courses,
    AVG(uc.progress) as avg_progress,
    SUM(uwt.watch_duration) as total_watch_time_seconds
FROM users u
LEFT JOIN user_course uc ON u.id = uc.user_id
LEFT JOIN user_watch_time uwt ON u.id = uwt.user_id
GROUP BY u.id, u.name, u.email;

-- Daily watch time view
CREATE OR REPLACE VIEW daily_watch_stats AS
SELECT 
    watch_date,
    COUNT(DISTINCT user_id) as active_users,
    SUM(watch_duration) as total_watch_time_seconds,
    AVG(watch_duration) as avg_watch_time_seconds
FROM user_watch_time
GROUP BY watch_date
ORDER BY watch_date DESC;

-- =========================
-- STORED PROCEDURES
-- =========================

-- Procedure to calculate course progress
DELIMITER //
CREATE PROCEDURE CalculateCourseProgress(IN user_id_param INT, IN course_id_param INT)
BEGIN
    DECLARE total_modules INT;
    DECLARE completed_modules INT;
    DECLARE progress_percentage DECIMAL(5,2);
    
    -- Get total modules for the course
    SELECT COUNT(*) INTO total_modules 
    FROM course_modules 
    WHERE course_id = course_id_param;
    
    -- Get completed modules for the user
    SELECT COUNT(*) INTO completed_modules 
    FROM user_module_progress 
    WHERE user_id = user_id_param 
    AND course_id = course_id_param 
    AND is_completed = TRUE;
    
    -- Calculate progress percentage
    IF total_modules > 0 THEN
        SET progress_percentage = (completed_modules / total_modules) * 100;
    ELSE
        SET progress_percentage = 0;
    END IF;
    
    -- Update user_course table
    UPDATE user_course 
    SET progress = progress_percentage,
        completed_at = CASE WHEN progress_percentage >= 100 THEN NOW() ELSE NULL END
    WHERE user_id = user_id_param AND course_id = course_id_param;
    
    SELECT progress_percentage as progress;
END //
DELIMITER ;

-- Procedure to get user analytics
DELIMITER //
CREATE PROCEDURE GetUserAnalytics(IN user_id_param INT)
BEGIN
    SELECT 
        u.name,
        u.email,
        COUNT(DISTINCT uc.course_id) as enrolled_courses,
        COUNT(DISTINCT CASE WHEN uc.progress >= 100 THEN uc.course_id END) as completed_courses,
        AVG(uc.progress) as avg_progress,
        SUM(uwt.watch_duration) as total_watch_time_seconds,
        COUNT(DISTINCT uwt.watch_date) as active_days
    FROM users u
    LEFT JOIN user_course uc ON u.id = uc.user_id
    LEFT JOIN user_watch_time uwt ON u.id = uwt.user_id
    WHERE u.id = user_id_param
    GROUP BY u.id, u.name, u.email;
END //
DELIMITER ;

-- Procedure to get admin analytics
DELIMITER //
CREATE PROCEDURE GetAdminAnalytics()
BEGIN
    -- Total users
    SELECT COUNT(*) as total_users FROM users;
    
    -- Total courses
    SELECT COUNT(*) as total_courses FROM courses;
    
    -- Total enrollments
    SELECT COUNT(*) as total_enrollments FROM user_course;
    
    -- Total revenue
    SELECT SUM(c.price) as total_revenue 
    FROM user_course uc
    JOIN courses c ON uc.course_id = c.id;
    
    -- Recent users (last 7 days)
    SELECT COUNT(*) as recent_users 
    FROM users 
    WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY);
    
    -- Recent enrollments (last 7 days)
    SELECT COUNT(*) as recent_enrollments 
    FROM user_course 
    WHERE enrolled_at >= DATE_SUB(NOW(), INTERVAL 7 DAY);
END //
DELIMITER ;

-- =========================
-- TRIGGERS
-- =========================

-- Trigger to update course progress when module is completed
DELIMITER //
CREATE TRIGGER after_module_completion
AFTER UPDATE ON user_module_progress
FOR EACH ROW
BEGIN
    IF NEW.is_completed = TRUE AND OLD.is_completed = FALSE THEN
        CALL CalculateCourseProgress(NEW.user_id, NEW.course_id);
    END IF;
END //
DELIMITER ;

-- Trigger to update watch time when progress is updated
DELIMITER //
CREATE TRIGGER after_watch_time_update
AFTER INSERT ON user_watch_time
FOR EACH ROW
BEGIN
    -- Update module progress if watch duration is significant
    IF NEW.watch_duration >= 60 THEN -- At least 1 minute watched
        UPDATE user_module_progress 
        SET watched_duration = watched_duration + NEW.watch_duration,
            last_watched_at = NOW()
        WHERE user_id = NEW.user_id 
        AND course_id = NEW.course_id 
        AND module_id = NEW.module_id;
    END IF;
END //
DELIMITER ;

-- =========================
-- SAMPLE USER DATA (for testing)
-- =========================

-- Insert sample users (password: password123)
INSERT INTO users (name, email, mobile, password_hash) VALUES
('John Doe', 'john@example.com', '+1234567890', 'pbkdf2:sha256:600000$hash$password123'),
('Jane Smith', 'jane@example.com', '+1234567891', 'pbkdf2:sha256:600000$hash$password123'),
('Bob Johnson', 'bob@example.com', '+1234567892', 'pbkdf2:sha256:600000$hash$password123'),
('Alice Brown', 'alice@example.com', '+1234567893', 'pbkdf2:sha256:600000$hash$password123');

-- Insert sample enrollments
INSERT INTO user_course (user_id, course_id, enrolled_at) VALUES
(1, 1, NOW()),
(1, 2, NOW()),
(2, 1, NOW()),
(2, 3, NOW()),
(3, 2, NOW()),
(4, 1, NOW()),
(4, 4, NOW());

-- Insert sample module progress
INSERT INTO user_module_progress (user_id, course_id, module_id, watched_duration, total_duration, is_completed) VALUES
(1, 1, 1, 900, 930, TRUE),  -- 15 minutes watched, 15:30 total
(1, 1, 2, 1200, 1215, TRUE), -- 20 minutes watched, 20:15 total
(1, 1, 3, 0, 1545, FALSE),   -- Not started
(1, 1, 4, 0, 1820, FALSE),   -- Not started
(1, 2, 5, 1100, 1110, TRUE), -- 18:20 watched, 18:30 total
(1, 2, 6, 0, 1335, FALSE),   -- Not started
(2, 1, 1, 930, 930, TRUE),   -- Completed
(2, 1, 2, 1215, 1215, TRUE), -- Completed
(2, 1, 3, 1545, 1545, TRUE), -- Completed
(2, 1, 4, 1820, 1820, TRUE); -- Completed

-- Insert sample watch time data
INSERT INTO user_watch_time (user_id, course_id, module_id, watch_date, watch_duration) VALUES
(1, 1, 1, CURDATE(), 900),
(1, 1, 2, CURDATE(), 1200),
(1, 2, 5, CURDATE(), 1100),
(2, 1, 1, CURDATE(), 930),
(2, 1, 2, CURDATE(), 1215),
(2, 1, 3, CURDATE(), 1545),
(2, 1, 4, CURDATE(), 1820);

-- Update course progress based on module completion
UPDATE user_course SET progress = 50.00 WHERE user_id = 1 AND course_id = 1;
UPDATE user_course SET progress = 25.00 WHERE user_id = 1 AND course_id = 2;
UPDATE user_course SET progress = 100.00 WHERE user_id = 2 AND course_id = 1;
UPDATE user_course SET progress = 0.00 WHERE user_id = 2 AND course_id = 3;
UPDATE user_course SET progress = 0.00 WHERE user_id = 3 AND course_id = 2;
UPDATE user_course SET progress = 0.00 WHERE user_id = 4 AND course_id = 1;
UPDATE user_course SET progress = 0.00 WHERE user_id = 4 AND course_id = 4;

-- =========================
-- FINAL VERIFICATION
-- =========================

-- Show table structure
SHOW TABLES;

-- Show sample data
SELECT 'Users' as table_name, COUNT(*) as count FROM users
UNION ALL
SELECT 'Courses', COUNT(*) FROM courses
UNION ALL
SELECT 'Modules', COUNT(*) FROM course_modules
UNION ALL
SELECT 'Enrollments', COUNT(*) FROM user_course
UNION ALL
SELECT 'Progress', COUNT(*) FROM user_module_progress
UNION ALL
SELECT 'Watch Time', COUNT(*) FROM user_watch_time;

-- Show course completion stats
SELECT * FROM course_completion_stats;

-- Show user progress stats
SELECT * FROM user_progress_stats LIMIT 5; 