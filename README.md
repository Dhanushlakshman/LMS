# EduFlow LMS

EduFlow LMS is a full-stack Learning Management System built with Python Flask, MySQL, Bootstrap, and JavaScript. It provides online course enrollment, payment processing, video content delivery, and user management for students and administrators.

## Features

- User registration and login (with Google OAuth support)
- Course catalog and detailed course pages
- Payment simulation for course enrollment
- Video upload and playlist management (admin)
- Student dashboard with progress tracking
- Forgot password with OTP verification (email/SMS)
- Admin panel for managing users, courses, and videos
- Responsive design with Bootstrap 5 and Font Awesome icons

## Project Structure

```
.
├── app.py                  # Flask app initialization
├── main.py                 # Application entry point
├── config.py               # Configuration (DB, OAuth, etc.)
├── models.py               # Data models (User, Course, etc.)
├── data.py                 # Data management/sample data
├── setup_database.py       # Database setup/migration script
├── complete_database_schema.sql # Full MySQL schema
├── static/                 # CSS, JS, images
├── templates/              # Jinja2 HTML templates
├── test_forgot_password.py # Automated test for forgot password
├── test_video_upload.py    # Automated test for video upload
├── .env                    # Environment variables (not committed)
├── pyproject.toml          # Python dependencies
└── replit.md               # Replit deployment/config notes
```

## Setup Instructions

1. **Clone the repository**

   ```sh
   git clone <your-repo-url>
   cd <project-folder>
   ```

2. **Install dependencies**

   ```sh
   pip install -r requirements.txt
   # or if using pyproject.toml
   pip install -r <(poetry export --without-hashes)
   ```

3. **Configure environment variables**

   Create a `.env` file in the root directory:

   ```
   SECRET_KEY=your-secret-key
   GOOGLE_CLIENT_ID=your-google-client-id
   GOOGLE_CLIENT_SECRET=your-google-client-secret
   ```

4. **Set up the database**

   - Create a MySQL database and user.
   - Run the schema script:

     ```sh
     mysql -u <user> -p < database_name < complete_database_schema.sql
     ```

   - (Optional) Run `setup_database.py` for initial data.

5. **Run the application**

   ```sh
   python app.py
   # or for production
   gunicorn --bind 0.0.0.0:5000 main:app
   ```

6. **Access the app**

   Open [http://localhost:5000](http://localhost:5000) in your browser.

## Testing

- Run forgot password tests:  
  `python test_forgot_password.py`
- Run video upload tests:  
  `python test_video_upload.py`

## Deployment

- See [replit.md](replit.md) for deployment and environment details.

## License

This project is for educational purposes.

---

For more details, see the [FORGOT_PASSWORD_README.md](FORGOT_PASSWORD_README.md) and [GOOGLE_OAUTH_SETUP.md](GOOGLE_OAUTH_SETUP.md).
