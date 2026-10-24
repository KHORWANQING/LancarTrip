# Travel Itinerary Recommendation System
## Implementation Plan (Python + Flask + SQLite)

### 1. Technology Stack

| Component | Technology |
|------------|------------|
| Backend | Python 3.12 |
| Web Framework | Flask |
| Database | SQLite |
| ORM | SQLAlchemy |
| Authentication | Flask-Login |
| Password Hashing | Werkzeug Security |
| Forms Validation | Flask-WTF |
| Frontend | HTML, CSS, Bootstrap 5, JavaScript |
| PDF / Print Support | Browser Print + Optional ReportLab |
| Database Migration | Flask-Migrate |
| Testing | Pytest |
| Deployment | Render / Railway / PythonAnywhere |

---

# 2. System Architecture

User Browser
↓
Flask Routes
↓
Service Layer
↓
SQLAlchemy Models
↓
SQLite Database

Main Modules:

1. Authentication Module
2. Travel Query Processing Module
3. Itinerary Recommendation Module
4. Tourism Data Management Module
5. Saved Itinerary Module
6. Admin Module

---

# 3. Recommended Project Structure

travel-itinerary-system/
│
├── app.py
├── config.py
├── requirements.txt
│
├── models/
│   ├── user.py
│   ├── admin.py
│   ├── place.py
│   ├── itinerary.py
│
├── services/
│   ├── auth_service.py
│   ├── query_service.py
│   ├── itinerary_service.py
│   ├── admin_service.py
│
├── routes/
│   ├── auth_routes.py
│   ├── user_routes.py
│   ├── admin_routes.py
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── query.html
│   ├── itinerary.html
│   ├── place_details.html
│   ├── saved_itineraries.html
│   └── admin/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── database/
│   └── travel.db
│
└── tests/

---

# 4. Database Design

## users

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    failed_attempts INTEGER DEFAULT 0,
    account_status TEXT DEFAULT 'active',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

## admins

CREATE TABLE admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'admin'
);

## tourism_places

CREATE TABLE tourism_places (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    place_name TEXT NOT NULL,
    destination TEXT NOT NULL,
    category TEXT NOT NULL,
    address TEXT NOT NULL,
    operating_hours TEXT NOT NULL,
    description TEXT,
    estimated_visit_duration TEXT,
    entrance_fee TEXT,
    price_range TEXT,
    contact_info TEXT,
    status TEXT DEFAULT 'active'
);

## itineraries

CREATE TABLE itineraries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    destination TEXT,
    duration INTEGER,
    generated_date DATETIME,
    saved_status INTEGER DEFAULT 0,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

## itinerary_details

CREATE TABLE itinerary_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    itinerary_id INTEGER,
    day_number INTEGER,
    sequence_number INTEGER,
    place_id INTEGER,
    suggested_time TEXT,
    FOREIGN KEY(itinerary_id) REFERENCES itineraries(id),
    FOREIGN KEY(place_id) REFERENCES tourism_places(id)
);

---

# 5. Functional Requirement Mapping

## TIS_01 Sign Up

Implementation:

- Flask route: /signup
- Validate:
  - Name not empty
  - Email format
  - Unique email
  - Password length ≥ 8
  - Confirm password match
- Hash password using generate_password_hash()

Files:

auth_routes.py
auth_service.py

---

## TIS_02 Login

Implementation:

- Flask-Login session management
- check_password_hash()
- Track failed login attempts
- Lock account after 5 failures
- Protected pages via @login_required

Routes:

/login
/logout

---

## TIS_03 Submit Travel Query

Route:

/query

Example Input:

Saya nak pergi ke Pulau Pinang 3 hari 2 malam

Processing Flow:

1. Receive text
2. Extract destination
3. Extract duration
4. Validate database destination
5. Send structured data to itinerary engine

Example Output:

{
  "destination": "Pulau Pinang",
  "duration": 3
}

---

# 6. Natural Language Processing Strategy

Since this is an undergraduate FYP, full AI is unnecessary.

Recommended approach:

Regex + Rule-Based Extraction

Examples:

Pattern 1:

(\d+)\s*hari

Extracts:

3 hari
2 hari
5 hari

Destination Detection:

SELECT DISTINCT destination
FROM tourism_places

Compare extracted text against destination list.

Example:

Input:
Saya nak pergi ke Langkawi 3 hari

Output:

Destination = Langkawi
Duration = 3

Advantages:

- Fast
- Easy to explain
- Easy to evaluate
- Meets URS requirements

---

# 7. Itinerary Recommendation Engine

File:

itinerary_service.py

Algorithm:

Step 1:

Get destination

Step 2:

Retrieve places

SELECT *
FROM tourism_places
WHERE destination='Pulau Pinang'
AND status='active'

Step 3:

Group by category

- Nature
- Food
- Heritage
- Shopping
- Museum

Step 4:

Distribute places across trip days

Example:

3 Days Trip

Day 1:
Morning → Heritage
Afternoon → Food
Evening → Shopping

Day 2:
Morning → Nature
Afternoon → Museum
Evening → Food

Day 3:
Morning → Nature
Afternoon → Heritage
Evening → Shopping

Step 5:

Generate itinerary JSON

---

# 8. View Generated Itinerary

Route:

/itinerary/<id>

Display:

Day 1
- Place Name
- Address
- Hours
- Category

Day 2
- Place Name
- Address
- Hours
- Category

Bootstrap Cards recommended.

---

# 9. View Place Details

Route:

/place/<id>

Display:

- Name
- Category
- Address
- Description
- Operating Hours
- Entrance Fee
- Contact Information

Data source:

tourism_places table

---

# 10. Save Itinerary

Route:

/save_itinerary/<id>

Logic:

1. Verify login
2. Verify itinerary exists
3. Save record
4. Link itinerary to user

Database:

itineraries
itinerary_details

---

# 11. Print Itinerary

Option A (Recommended)

window.print()

Advantages:

- Simple
- Fast
- Meets requirement

Option B

Generate PDF using ReportLab

---

# 12. Admin Module

Admin Routes:

/admin/login
/admin/dashboard
/admin/places
/admin/place/add
/admin/place/edit/<id>
/admin/place/delete/<id>

Functions:

- Add Place
- Edit Place
- Delete Place
- Search Place
- Filter Category

---

# 13. Security Implementation

Requirement Mapping:

TIS_NFR_SEC_01

Password Hashing

generate_password_hash()

TIS_NFR_SEC_03

Account Lock

failed_attempts >= 5

TIS_NFR_SEC_04

Protected Routes

@login_required

TIS_NFR_SEC_05

Admin Middleware

@admin_required

Additional Security:

- CSRF Protection
- Form Validation
- Session Timeout
- Input Sanitization

---

# 14. UI Pages

User Pages

1. Home
2. Sign Up
3. Login
4. Dashboard
5. Travel Query
6. Generated Itinerary
7. Place Details
8. Saved Itinerary

Admin Pages

1. Admin Login
2. Admin Dashboard
3. Manage Tourism Data
4. Add Place
5. Edit Place

---

# 15. Development Phases

Phase 1
Authentication Module

Deliverables:
- Signup
- Login
- Logout

Phase 2
Tourism Data Management

Deliverables:
- CRUD Tourism Places
- Admin Dashboard

Phase 3
Travel Query Processing

Deliverables:
- Destination Extraction
- Duration Extraction

Phase 4
Itinerary Generation

Deliverables:
- Recommendation Algorithm
- Day Arrangement

Phase 5
Save and Print

Deliverables:
- Save Itinerary
- Print View

Phase 6
Testing

Deliverables:
- Unit Testing
- Integration Testing
- User Acceptance Testing

---

# 16. Recommended Python Packages

flask
flask-sqlalchemy
flask-login
flask-wtf
flask-migrate
email-validator
werkzeug
pytest

Install:

pip install flask flask-sqlalchemy flask-login flask-wtf flask-migrate email-validator pytest

---

# 17. Minimum Viable Product (MVP)

Features required for final year project:

✔ User Registration
✔ User Login
✔ Travel Query Submission
✔ Destination Extraction
✔ Duration Extraction
✔ Itinerary Generation
✔ View Itinerary
✔ View Place Details
✔ Admin Login
✔ Manage Tourism Data

Optional Enhancements:

• Save Itinerary
• PDF Export
• User Preferences
• Budget Filtering
• AI Recommendation Engine

This implementation fully satisfies all Must Have requirements defined in the URS while remaining achievable using Python, Flask, and SQLite within a final year project timeline.
