# EduTrack – Online Course & Test Management (Flask + SQLite)

## Features
- User Auth (student/admin), profile with picture
- Admin dashboard, manage users, course stats
- Course add/edit/delete with image & link
- Enrollment, quiz with timer, attempts tracking
- Certificate PDF generation (ReportLab)
- Discussion comments per course
- Dark/Light theme toggle
- Responsive Bootstrap UI

## Quick Start
```bash
cd edutrack
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

# Initialize DB with sample data
python database_setup.py

# Run
python app.py
# Open http://127.0.0.1:5000
```

## Logins
- Admin: `admin / admin123`
- Student: `student1 / pass123`

## Notes
- For demo simplicity, passwords are plain text (do NOT use in production).
- Uploaded files saved to `static/uploads`.
- Certificates saved to `static/certificates`.
