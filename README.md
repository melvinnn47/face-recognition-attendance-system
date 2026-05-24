# AI-Powered Face Recognition Attendance System

## Features
- Real-time face detection and recognition
- Anti-spoof liveness detection (blink verification)
- Automatic attendance logging to SQLite database
- Analytics dashboard with charts and records

## Setup
1. Install dependencies:
   pip install -r requirements.txt

2. Register faces:
   python register.py

3. Run recognition:
   python recognize.py

4. View dashboard:
   cd dashboard
   python app.py
   Open http://127.0.0.1:5000

## Project Structure
attendance-system/
├── register.py
├── recognize.py
├── antispoofing.py
├── attendance.py
├── encodings/
├── database/
├── antispoofing_model/
└── dashboard/
    ├── app.py
    └── templates/index.html