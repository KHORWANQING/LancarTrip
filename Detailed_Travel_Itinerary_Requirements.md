# FINAL YEAR PROJECT
# Detailed User Requirements Specification
# Travel Itinerary Recommendation System

**Prepared For:** DR. MUHAMMAD SYAFIQ BIN MOHD POZI  
**Prepared By:** KHOR WAN QING (299176)  
**Document Type:** Detailed User Requirements Specification  
**System Name:** Travel Itinerary Recommendation System  
**Version:** 1.0  

---

## 1.0 Introduction

### 1.1 Project Overview
The Travel Itinerary Recommendation System is a web-based or mobile-responsive system designed to help users generate travel itineraries automatically based on their travel destination, duration, and travel preferences. Instead of manually searching for tourist attractions, checking opening hours, arranging locations by day, and planning the trip sequence, users can submit a travel query in natural language and the system will recommend a structured travel itinerary.

The system is especially useful for users who want a quick, organized, and beginner-friendly travel plan. It allows users to enter queries such as:

> “Saya nak pergi ke Pulau Pinang 3 hari 2 malam”

The system will analyze the query, extract important travel information such as destination and duration, retrieve relevant tourism data, and generate an itinerary arranged by day. Each recommended place will include useful information such as place name, address, operating hours, category, and description.

The system will also include an administrator module. The administrator can manage tourism data by adding, editing, and deleting destination records. This ensures that itinerary recommendations are based on updated tourism information.

---

### 1.2 Purpose of the Document
The purpose of this document is to describe the detailed user requirements for the Travel Itinerary Recommendation System. It explains what the system must do, how users interact with the system, what functions are required, and what quality standards the system should achieve.

This document is prepared to guide the design, development, testing, and evaluation of the system. It also helps ensure that the final system meets user expectations and project objectives.

---

### 1.3 Scope of the System
The scope of the Travel Itinerary Recommendation System includes the following:

1. User account registration.
2. User login and authentication.
3. Natural language travel query submission.
4. Extraction of destination, duration, and travel intent from user input.
5. Automatic generation of travel itinerary.
6. Display of itinerary by day.
7. Display of tourism place details.
8. Save and print itinerary options.
9. Admin login.
10. Admin management of tourism destination data.

The system focuses on generating travel itinerary recommendations based on available tourism data stored in the system database. It does not cover flight booking, hotel booking, payment processing, ride booking, or real-time transportation ticket purchasing.

---

### 1.4 Target Users
The system is intended for the following users:

| User Type | Description |
|---|---|
| Traveller / Tourist | A normal user who wants to generate a travel itinerary based on destination and trip duration. |
| First-time Visitor | A user who is not familiar with a destination and needs a simple travel plan. |
| Student / Budget Traveller | A user who wants to organize a trip quickly without spending too much time researching. |
| Administrator | A system manager who maintains tourism destination data in the database. |

---

### 1.5 Priority Legend
The requirement priority follows the MoSCoW method:

| Priority Code | Meaning | Explanation |
|---|---|---|
| M | Must Have | Essential requirement. The system cannot function properly without it. |
| S | Should Have | Important requirement but not critical for the first working version. |
| C | Could Have | Useful enhancement that improves user experience. |
| W | Won't Have | Not included in the current project scope. |

---

## 2.0 Overall System Description

### 2.1 Product Perspective
The Travel Itinerary Recommendation System acts as a digital travel planning assistant. It receives user travel input, processes the input, retrieves matching tourism data, and produces a structured itinerary. The system includes two main modules:

1. **User Module**  
   This module allows users to register, log in, submit travel queries, view generated itineraries, view place details, save itineraries, and print itineraries.

2. **Admin Module**  
   This module allows administrators to log in and manage tourism data such as tourist attraction name, address, category, operating hours, description, and other relevant information.

---

### 2.2 Product Functions
The major functions of the system are:

1. Account registration.
2. Secure user login.
3. Natural language query input.
4. Query processing and information extraction.
5. Tourism data retrieval.
6. Automatic itinerary generation.
7. Itinerary display by day.
8. Place detail viewing.
9. Itinerary saving.
10. Itinerary printing.
11. Admin authentication.
12. Tourism data creation, update, and deletion.

---

### 2.3 User Characteristics
Users are expected to have basic digital literacy, such as the ability to use a smartphone, web browser, or simple application interface. The system should be simple enough for first-time users and should not require technical knowledge.

Administrators are expected to understand basic data entry and data management tasks. They should be able to manage tourism records through a user-friendly admin interface.

---

### 2.4 Assumptions and Dependencies
The system development is based on the following assumptions:

1. Users have access to an internet connection.
2. Users will provide a destination and travel duration in their query.
3. Tourism destination data is stored in the system database.
4. Admin users are responsible for keeping tourism data updated.
5. The system can generate recommendations only for destinations available in the database.
6. The system will use predefined rules or recommendation logic to arrange itinerary places.
7. The system will not guarantee real-time accuracy for sudden changes such as emergency closures unless the admin updates the database.

---

## 3.0 Functional Requirements

## TIS_01 Sign Up

### 3.1 Requirement Overview
The sign-up function allows first-time users to create a new account before using the itinerary recommendation features. This function is important because it allows the system to identify users, store their saved itineraries, and provide a more personalized experience.

### 3.2 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_01_01 | The system shall provide a sign-up page for first-time users. | M |
| TIS_01_02 | The system shall require users to enter their full name. | M |
| TIS_01_03 | The system shall require users to enter a valid email address. | M |
| TIS_01_04 | The system shall require users to create a password. | M |
| TIS_01_05 | The system shall require users to confirm the password before submitting the registration form. | S |
| TIS_01_06 | The system shall validate that the full name field is not empty. | M |
| TIS_01_07 | The system shall validate that the email follows a valid email format. | M |
| TIS_01_08 | The system shall check whether the email address has already been registered. | M |
| TIS_01_09 | The system shall validate password strength based on minimum length and character requirements. | M |
| TIS_01_10 | The system shall display an error message if any required field is empty or invalid. | M |
| TIS_01_11 | The system shall encrypt or hash the password before saving it into the database. | M |
| TIS_01_12 | The system shall save verified user details into the user database. | M |
| TIS_01_13 | The system shall display a successful registration message after the account is created. | M |
| TIS_01_14 | The system shall redirect users to the login page after successful registration. | S |
| TIS_01_15 | The system shall prevent duplicate user accounts with the same email address. | M |

### 3.3 Input Requirements
| Input Field | Description | Validation Rule |
|---|---|---|
| Full Name | User's full name | Required; letters and spaces allowed |
| Email | User's email address | Required; valid email format; must be unique |
| Password | User's password | Required; minimum 8 characters recommended |
| Confirm Password | Re-entered password | Must match password |

### 3.4 Output Requirements
The system should produce the following outputs:

1. Success message after registration.
2. Error message for invalid email format.
3. Error message for duplicate email.
4. Error message for weak password.
5. Error message if password and confirm password do not match.

### 3.5 Acceptance Criteria
The sign-up function is considered successful when:

1. A new user can register using valid information.
2. Invalid input is rejected with clear error messages.
3. Duplicate email registration is prevented.
4. The password is not stored in plain text.
5. The registered user record is saved correctly in the database.

---

## TIS_02 Login

### 3.6 Requirement Overview
The login function allows registered users to access the system securely. It ensures that only valid users can use account-related features such as saving itineraries.

### 3.7 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_02_01 | The system shall provide a login page for registered users. | M |
| TIS_02_02 | Users shall enter their registered email address and password. | M |
| TIS_02_03 | The system shall validate that both email and password fields are not empty. | M |
| TIS_02_04 | The system shall verify the email and password against the database. | M |
| TIS_02_05 | The system shall grant access if the credentials are correct. | M |
| TIS_02_06 | The system shall display an error message if the credentials are incorrect. | M |
| TIS_02_07 | The system shall count failed login attempts. | M |
| TIS_02_08 | The system shall lock the account after five consecutive failed login attempts. | M |
| TIS_02_09 | The system shall display an account locked message when the account is locked. | M |
| TIS_02_10 | The system shall redirect successfully logged-in users to the main dashboard. | M |
| TIS_02_11 | The system shall provide a logout function for authenticated users. | M |
| TIS_02_12 | The system shall end the user session after logout. | M |
| TIS_02_13 | The system shall prevent unauthenticated users from accessing protected pages. | M |

### 3.8 Input Requirements
| Input Field | Description | Validation Rule |
|---|---|---|
| Email | Registered email address | Required; valid email format |
| Password | Registered password | Required |

### 3.9 Output Requirements
The system should produce the following outputs:

1. Successful login message or direct dashboard access.
2. Error message for invalid email or password.
3. Account locked message after repeated failed attempts.
4. Logout success message.

### 3.10 Acceptance Criteria
The login function is considered successful when:

1. Registered users can log in using valid credentials.
2. Invalid credentials are rejected.
3. The system locks the account after five failed attempts.
4. Users can log out safely.
5. Protected pages cannot be accessed without login.

---

## TIS_03 Submit Travel Query

### 3.11 Requirement Overview
The submit travel query function allows users to enter their travel request using natural language. This is one of the core features of the system because it allows users to interact with the system in a simple and human-friendly way.

Users do not need to fill in many separate fields. Instead, they can type a sentence such as:

> “Saya nak pergi ke Pulau Pinang 3 hari 2 malam”

The system will extract important elements such as destination and travel duration, then convert the query into structured information for itinerary generation.

### 3.12 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_03_01 | The system shall provide a text input field for users to enter a travel query. | M |
| TIS_03_02 | The system shall accept natural language travel queries. | M |
| TIS_03_03 | The system shall accept destination names in the user query. | M |
| TIS_03_04 | The system shall accept travel duration such as number of days and nights. | M |
| TIS_03_05 | The system shall support queries written in simple Malay or English. | S |
| TIS_03_06 | The system shall extract the destination from the user query. | M |
| TIS_03_07 | The system shall extract travel duration from the user query. | M |
| TIS_03_08 | The system shall identify travel intent from the user query. | S |
| TIS_03_09 | The system shall convert extracted information into a structured format. | M |
| TIS_03_10 | The system shall validate whether the destination exists in the database. | M |
| TIS_03_11 | The system shall validate whether the travel duration is reasonable. | M |
| TIS_03_12 | The system shall ask users to clarify the query if the destination or duration is missing. | S |
| TIS_03_13 | The system shall display an error message if the query cannot be processed. | M |
| TIS_03_14 | The system shall pass valid structured data to the itinerary generation function. | M |
| TIS_03_15 | The system shall allow users to resubmit or edit their travel query. | S |

### 3.13 Extracted Data Elements
| Data Element | Description | Example |
|---|---|---|
| Destination | Place or state the user wants to visit | Pulau Pinang |
| Duration | Number of travel days and nights | 3 days 2 nights |
| Travel Intent | Purpose of the query | Generate itinerary |
| Preference | Optional user preference | Food, beach, culture, family trip |
| Budget Level | Optional budget preference | Low, medium, high |

### 3.14 Example Query Processing
| User Query | Extracted Destination | Extracted Duration | Structured Output |
|---|---|---|---|
| Saya nak pergi ke Pulau Pinang 3 hari 2 malam | Pulau Pinang | 3 days | Destination = Penang; Duration = 3 days |
| I want to visit Langkawi for 2 days | Langkawi | 2 days | Destination = Langkawi; Duration = 2 days |
| Plan my trip to Melaka for 1 day | Melaka | 1 day | Destination = Melaka; Duration = 1 day |

### 3.15 Output Requirements
The system should produce the following outputs:

1. Extracted destination.
2. Extracted travel duration.
3. Structured query data.
4. Validation result.
5. Error message if required information is missing.

### 3.16 Acceptance Criteria
The submit travel query function is considered successful when:

1. Users can submit a natural language travel query.
2. The system can extract the destination correctly.
3. The system can extract the travel duration correctly.
4. The system can identify missing or invalid input.
5. The system can convert the query into structured data for itinerary generation.

---

## TIS_04 View Generated Itinerary

### 3.17 Requirement Overview
The view generated itinerary function allows users to see the travel plan generated by the system. The itinerary should be organized clearly by day so that users can understand where to go and what to do throughout the trip.

Each itinerary item should include useful place information such as name, address, operating hours, category, and short description.

### 3.18 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_04_01 | The system shall automatically generate an itinerary based on the structured travel query. | M |
| TIS_04_02 | The system shall retrieve tourism places that match the selected destination. | M |
| TIS_04_03 | The system shall arrange recommended places according to travel duration. | M |
| TIS_04_04 | The system shall display the itinerary by day. | M |
| TIS_04_05 | The system shall display recommended places under each day. | M |
| TIS_04_06 | The system shall display the place name for each itinerary item. | M |
| TIS_04_07 | The system shall display the address of each recommended place. | M |
| TIS_04_08 | The system shall display the operating hours of each recommended place. | M |
| TIS_04_09 | The system shall display the category of each place, such as food, nature, museum, shopping, or heritage. | S |
| TIS_04_10 | The system shall display a short description for each recommended place. | S |
| TIS_04_11 | The system shall avoid recommending places that are closed during the suggested visit time if operating hour data is available. | S |
| TIS_04_12 | The system shall display a message when no tourism data is found for the selected destination. | M |
| TIS_04_13 | The system shall allow users to regenerate the itinerary. | S |
| TIS_04_14 | The system shall allow users to return to the query page and modify the travel request. | M |
| TIS_04_15 | The system shall present the itinerary in a clean and readable layout. | M |

### 3.19 Itinerary Display Format
The itinerary should be displayed in the following structure:

#### Day 1
| Time / Sequence | Place Name | Category | Address | Operating Hours |
|---|---|---|---|---|
| Morning | Place 1 | Heritage | Address details | 9:00 AM - 5:00 PM |
| Afternoon | Place 2 | Food | Address details | 10:00 AM - 8:00 PM |
| Evening | Place 3 | Shopping | Address details | 11:00 AM - 10:00 PM |

#### Day 2
| Time / Sequence | Place Name | Category | Address | Operating Hours |
|---|---|---|---|---|
| Morning | Place 4 | Nature | Address details | 8:00 AM - 6:00 PM |
| Afternoon | Place 5 | Museum | Address details | 9:00 AM - 5:00 PM |
| Evening | Place 6 | Food | Address details | 6:00 PM - 11:00 PM |

### 3.20 Output Requirements
The system should produce the following outputs:

1. Generated itinerary title.
2. Destination name.
3. Travel duration.
4. Day-by-day itinerary.
5. Place name.
6. Place address.
7. Operating hours.
8. Place category.
9. Short place description.
10. No-data-found message if applicable.

### 3.21 Acceptance Criteria
The generated itinerary function is considered successful when:

1. The system generates an itinerary based on destination and duration.
2. The itinerary is organized by day.
3. Each recommended place includes important details.
4. The itinerary is easy to read and understand.
5. The system handles unavailable destination data properly.

---

## TIS_05 View Place Details

### 3.22 Requirement Overview
The view place details function allows users to obtain more information about a selected tourist location. This helps users understand why the place is recommended and decide whether they want to visit it.

### 3.23 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_05_01 | The system shall allow users to select a place from the generated itinerary. | M |
| TIS_05_02 | The system shall display detailed information about the selected place. | M |
| TIS_05_03 | The system shall display the place name. | M |
| TIS_05_04 | The system shall display the place category. | S |
| TIS_05_05 | The system shall display the full address. | M |
| TIS_05_06 | The system shall display operating hours. | M |
| TIS_05_07 | The system shall display a description of the place. | S |
| TIS_05_08 | The system shall display estimated visit duration if available. | C |
| TIS_05_09 | The system shall display entrance fee information if available. | C |
| TIS_05_10 | The system shall display contact information if available. | C |
| TIS_05_11 | The system shall allow users to return to the generated itinerary page. | M |

### 3.24 Place Detail Data Fields
| Field | Description |
|---|---|
| Place ID | Unique identifier for the tourism place |
| Place Name | Name of the attraction or destination |
| Category | Type of place, such as food, nature, shopping, museum, or heritage |
| Address | Full location address |
| Operating Hours | Opening and closing time |
| Description | Short explanation of the place |
| Estimated Visit Duration | Suggested time to spend at the place |
| Entrance Fee | Ticket price or free-entry status |
| Contact Information | Phone number, website, or social media link if available |

### 3.25 Acceptance Criteria
The view place details function is considered successful when:

1. Users can open detailed information from the itinerary page.
2. The system displays accurate details from the database.
3. Users can return to the itinerary page easily.
4. Missing optional information does not cause system errors.

---

## TIS_06 Save / Print Itinerary

### 3.26 Requirement Overview
The save and print function allows users to keep a copy of their generated itinerary. This function is useful because users may want to refer to the itinerary later or print it before travelling.

### 3.27 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_06_01 | The system shall allow logged-in users to save a generated itinerary. | S |
| TIS_06_02 | The system shall store saved itinerary records under the user's account. | S |
| TIS_06_03 | The system shall allow users to view previously saved itineraries. | C |
| TIS_06_04 | The system shall allow users to delete saved itineraries. | C |
| TIS_06_05 | The system shall allow users to print the generated itinerary. | S |
| TIS_06_06 | The print layout shall include destination, duration, itinerary days, place names, addresses, and operating hours. | S |
| TIS_06_07 | The system shall generate a print-friendly version of the itinerary. | S |
| TIS_06_08 | The system shall display a success message after saving an itinerary. | S |
| TIS_06_09 | The system shall display an error message if the itinerary cannot be saved. | S |
| TIS_06_10 | The system shall prevent users from saving an empty itinerary. | S |

### 3.28 Acceptance Criteria
The save and print function is considered successful when:

1. Users can save generated itineraries successfully.
2. Saved itineraries are linked to the correct user account.
3. Users can print the itinerary in a readable format.
4. The print version contains all important trip details.
5. The system does not allow empty itineraries to be saved.

---

## TIS_07 Admin Login

### 3.29 Requirement Overview
The admin login function allows authorized administrators to access the admin panel. This function protects tourism data from unauthorized changes.

### 3.30 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_07_01 | The system shall provide a separate admin login page or admin login access. | M |
| TIS_07_02 | Admin users shall enter an admin email or username and password. | M |
| TIS_07_03 | The system shall validate admin credentials against the admin database. | M |
| TIS_07_04 | The system shall grant admin panel access only to valid admin users. | M |
| TIS_07_05 | The system shall deny access to invalid admin users. | M |
| TIS_07_06 | The system shall display an error message for invalid admin login attempts. | M |
| TIS_07_07 | The system shall prevent normal users from accessing admin pages. | M |
| TIS_07_08 | The system shall provide an admin logout function. | M |
| TIS_07_09 | The system shall record admin activity logs for important data changes. | C |

### 3.31 Acceptance Criteria
The admin login function is considered successful when:

1. Valid administrators can access the admin panel.
2. Invalid users cannot access the admin panel.
3. Normal users are blocked from admin functions.
4. Admin sessions can be ended through logout.

---

## TIS_08 Manage Tourism Data

### 3.32 Requirement Overview
The manage tourism data function allows administrators to maintain destination and tourism place records. This is necessary because the quality of itinerary recommendations depends on accurate and updated tourism data.

### 3.33 Detailed Functional Requirements

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_08_01 | The system shall allow administrators to view a list of tourism destination records. | M |
| TIS_08_02 | The system shall allow administrators to add a new tourism place. | M |
| TIS_08_03 | The system shall allow administrators to edit existing tourism place information. | M |
| TIS_08_04 | The system shall allow administrators to delete tourism place records. | M |
| TIS_08_05 | The system shall ask for confirmation before deleting a record. | M |
| TIS_08_06 | The system shall validate required fields before saving a tourism record. | M |
| TIS_08_07 | The system shall display an error message if required fields are incomplete. | M |
| TIS_08_08 | The system shall display a success message after adding, editing, or deleting data. | M |
| TIS_08_09 | The system shall allow administrators to search tourism records by place name or destination. | S |
| TIS_08_10 | The system shall allow administrators to filter tourism records by category. | C |
| TIS_08_11 | The system shall prevent deletion of data that is currently linked to saved itineraries unless handled safely. | S |
| TIS_08_12 | The system shall update itinerary recommendation data after tourism data is changed. | M |

### 3.34 Tourism Data Input Fields
| Field | Description | Validation Rule | Priority |
|---|---|---|---|
| Place Name | Name of the tourist attraction | Required | M |
| Destination / State | Destination area where the place is located | Required | M |
| Category | Type of tourism place | Required | M |
| Address | Full address | Required | M |
| Operating Hours | Opening and closing time | Required | M |
| Description | Short explanation of the place | Optional but recommended | S |
| Estimated Visit Duration | Suggested visit time | Optional | C |
| Entrance Fee | Fee information | Optional | C |
| Contact Information | Phone, website, or social media | Optional | C |

### 3.35 Add Tourism Data Flow
1. Administrator opens the tourism data management page.
2. Administrator selects “Add New Place”.
3. System displays the data entry form.
4. Administrator enters tourism place information.
5. System validates required fields.
6. System saves the new record into the database.
7. System displays a successful add message.

### 3.36 Edit Tourism Data Flow
1. Administrator searches or selects an existing tourism record.
2. System displays the selected record details.
3. Administrator edits the necessary fields.
4. System validates the updated information.
5. System saves the changes.
6. System displays a successful update message.

### 3.37 Delete Tourism Data Flow
1. Administrator selects a tourism record.
2. Administrator clicks the delete button.
3. System displays a confirmation message.
4. Administrator confirms deletion.
5. System removes the record from the database or marks it as inactive.
6. System displays a successful delete message.

### 3.38 Acceptance Criteria
The manage tourism data function is considered successful when:

1. Admin can add valid tourism records.
2. Admin can edit existing tourism records.
3. Admin can delete records after confirmation.
4. Required fields are validated.
5. Recommendation results reflect updated tourism data.

---

## 4.0 Non-Functional Requirements

## 4.1 Security Requirements

### Requirement Overview
Security is important because the system stores user account information and admin-controlled tourism data. The system must protect user credentials and prevent unauthorized access.

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_NFR_SEC_01 | The system shall encrypt or hash user passwords before storing them in the database. | M |
| TIS_NFR_SEC_02 | The system shall protect data transmission using secure communication where applicable. | M |
| TIS_NFR_SEC_03 | The system shall lock an account after five failed login attempts. | M |
| TIS_NFR_SEC_04 | The system shall prevent unauthorized users from accessing protected pages. | M |
| TIS_NFR_SEC_05 | The system shall restrict admin functions to authenticated administrators only. | M |
| TIS_NFR_SEC_06 | The system shall validate user input to reduce risks such as invalid data submission. | M |
| TIS_NFR_SEC_07 | The system shall end user sessions after logout. | M |
| TIS_NFR_SEC_08 | The system shall not display sensitive password information on screen. | M |

### Security Acceptance Criteria
1. Passwords are not stored in plain text.
2. Unauthorized users cannot open protected pages.
3. Normal users cannot access admin functions.
4. Repeated failed login attempts trigger account lock.
5. User sessions are cleared after logout.

---

## 4.2 Performance Requirements

### Requirement Overview
The system should respond quickly because users expect itinerary recommendations to be generated in a short time.

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_NFR_PER_01 | The system shall generate an itinerary within 5 seconds under normal operating conditions. | M |
| TIS_NFR_PER_02 | The system shall load normal pages within 3 seconds under normal internet conditions. | M |
| TIS_NFR_PER_03 | The system shall process user travel queries without noticeable delay. | S |
| TIS_NFR_PER_04 | The system shall retrieve tourism data efficiently from the database. | S |
| TIS_NFR_PER_05 | The system shall support multiple users using the system at the same time during normal usage. | S |

### Performance Acceptance Criteria
1. Itinerary generation completes within 5 seconds for normal queries.
2. Login, sign-up, and dashboard pages load within 3 seconds.
3. Tourism data retrieval does not cause system freezing.
4. The system remains usable during normal concurrent access.

---

## 4.3 Reliability Requirements

### Requirement Overview
The system should operate consistently and handle incomplete, ambiguous, or invalid input safely.

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_NFR_REL_01 | The system shall handle incomplete travel queries without crashing. | M |
| TIS_NFR_REL_02 | The system shall display clear messages when input cannot be processed. | M |
| TIS_NFR_REL_03 | The system shall display a no-data-found message when tourism data is unavailable. | M |
| TIS_NFR_REL_04 | The system shall maintain data consistency when records are added, edited, or deleted. | M |
| TIS_NFR_REL_05 | The system shall target 99.5% uptime during normal operation. | S |
| TIS_NFR_REL_06 | The system shall recover safely from network or database errors. | S |

### Reliability Acceptance Criteria
1. The system does not crash when users submit incomplete queries.
2. The system provides helpful error messages.
3. Database operations do not create duplicate or broken records.
4. The system continues functioning after minor input errors.

---

## 4.4 Usability Requirements

### Requirement Overview
The system should be easy to understand and use, especially for first-time users. Users should be able to generate an itinerary without needing technical knowledge.

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_NFR_USE_01 | The system shall provide a user-friendly interface. | M |
| TIS_NFR_USE_02 | The system shall provide clear instructions for new users. | M |
| TIS_NFR_USE_03 | The system shall use simple and understandable labels. | M |
| TIS_NFR_USE_04 | The system shall display clear error messages. | M |
| TIS_NFR_USE_05 | The system shall organize itinerary results clearly by day. | M |
| TIS_NFR_USE_06 | The system shall minimize the number of steps needed to generate an itinerary. | S |
| TIS_NFR_USE_07 | The system shall provide navigation buttons such as Back, Save, Print, and Logout where appropriate. | S |
| TIS_NFR_USE_08 | The system shall use a readable font size and consistent layout. | S |

### Usability Acceptance Criteria
1. First-time users can register, log in, and submit a query without confusion.
2. The itinerary result is clear and readable.
3. Users can understand system errors and know what to correct.
4. Important buttons are easy to find.

---

## 4.5 Compatibility Requirements

### Requirement Overview
The system should be accessible on common browsers and different device screen sizes.

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_NFR_COM_01 | The system shall support Google Chrome. | M |
| TIS_NFR_COM_02 | The system shall support Mozilla Firefox. | M |
| TIS_NFR_COM_03 | The system shall support Microsoft Edge. | M |
| TIS_NFR_COM_04 | The system shall support Safari. | S |
| TIS_NFR_COM_05 | The system shall use a responsive design for desktop, tablet, and mobile screens. | M |
| TIS_NFR_COM_06 | The system shall maintain readable layout on smaller screens. | M |

### Compatibility Acceptance Criteria
1. The system works on major browsers.
2. Page layout remains readable on desktop and mobile devices.
3. Users can submit queries and view itineraries from different devices.

---

## 4.6 Maintainability Requirements

### Requirement Overview
The system should be easy to maintain and update, especially because tourism information may change over time.

| ID | Requirement Description | Priority |
|---|---|---|
| TIS_NFR_MAI_01 | The system shall allow new tourism destination records to be added without redesigning the system. | M |
| TIS_NFR_MAI_02 | The system shall allow recommendation rules to be updated without major changes to the system structure. | S |
| TIS_NFR_MAI_03 | The system shall organize code and database structure clearly for future maintenance. | S |
| TIS_NFR_MAI_04 | The system shall use meaningful names for database tables, fields, and functions. | S |
| TIS_NFR_MAI_05 | The system shall support future expansion such as additional destinations, preferences, and recommendation filters. | C |

### Maintainability Acceptance Criteria
1. Admin can add new destination records easily.
2. The system database can be updated without affecting user login functions.
3. Future developers can understand the system structure.
4. New destination categories can be added with minimal changes.

---

## 5.0 Use Case Specifications

## Use Case 1: Sign Up

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_01 |
| Use Case Name | Sign Up |
| Primary Actor | First-time User |
| Supporting Actor | Database |
| Related Requirement | TIS_01 |
| Priority | Must Have |

### Preconditions
1. User has not registered an account before.
2. Internet connection is available.
3. The database is operational.
4. The sign-up page is accessible.

### Trigger
The user clicks the sign-up or register button.

### Basic Flow
1. The user opens the sign-up page.
2. The system displays the registration form.
3. The user enters full name, email, password, and confirm password.
4. The user submits the form.
5. The system validates all input fields.
6. The system checks whether the email already exists.
7. The system encrypts or hashes the password.
8. The system saves the user record into the database.
9. The system displays a registration success message.
10. The system redirects the user to the login page.

### Alternative Flow
**A1: User wants to cancel registration**
1. User clicks Back or Cancel.
2. System returns the user to the home page or login page.

### Exception Flow
**E1: Invalid input**
1. User submits incomplete or invalid information.
2. System displays an error message.
3. User corrects the information and resubmits.

**E2: Email already registered**
1. User enters an email that already exists in the database.
2. System displays a duplicate email message.
3. User enters another email or proceeds to login.

**E3: Password confirmation mismatch**
1. User enters different password and confirm password values.
2. System displays a password mismatch error.
3. User corrects the password fields.

### Postconditions
1. A new user account is created.
2. User details are stored in the database.
3. User can log in using the registered email and password.

---

## Use Case 2: Login

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_02 |
| Use Case Name | Login |
| Primary Actor | Registered User |
| Supporting Actor | Database |
| Related Requirement | TIS_02 |
| Priority | Must Have |

### Preconditions
1. User has already registered an account.
2. User account is active and not locked.
3. Database is operational.
4. Login page is accessible.

### Trigger
The user enters login details and clicks the login button.

### Basic Flow
1. User opens the login page.
2. System displays the login form.
3. User enters registered email and password.
4. User submits the login form.
5. System validates that both fields are completed.
6. System verifies the credentials with the database.
7. System grants access if the credentials are correct.
8. System redirects the user to the main dashboard.

### Alternative Flow
**A1: User chooses to register**
1. User clicks the sign-up link.
2. System redirects the user to the sign-up page.

### Exception Flow
**E1: Invalid credentials**
1. User enters an incorrect email or password.
2. System displays an invalid credentials message.
3. System increases the failed login attempt count.

**E2: Account locked**
1. User fails login five consecutive times.
2. System locks the account.
3. System displays an account locked message.

**E3: Network or database error**
1. System cannot verify credentials due to a technical issue.
2. System displays a temporary error message.
3. User may try again later.

### Postconditions
1. User session is created after successful login.
2. User can access protected user functions.
3. Failed login attempts are recorded if login fails.

---

## Use Case 3: Submit Travel Query

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_03 |
| Use Case Name | Submit Travel Query |
| Primary Actor | Registered User |
| Supporting Actor | Query Processing Module, Tourism Database |
| Related Requirement | TIS_03 |
| Priority | Must Have |

### Preconditions
1. User is logged in.
2. Travel query page is accessible.
3. Tourism database contains destination records.
4. Query processing function is available.

### Trigger
The user submits a travel query.

### Basic Flow
1. User opens the travel query page.
2. System displays a text input field.
3. User enters a natural language travel query.
4. User clicks the generate itinerary button.
5. System receives the query.
6. System extracts destination from the query.
7. System extracts travel duration from the query.
8. System identifies travel intent.
9. System converts extracted information into structured format.
10. System validates the extracted destination and duration.
11. System retrieves relevant tourism data from the database.
12. System sends the validated data to the itinerary generation module.

### Example Input
> Saya nak pergi ke Pulau Pinang 3 hari 2 malam

### Example Structured Output
| Data | Value |
|---|---|
| Destination | Pulau Pinang |
| Duration | 3 days |
| Intent | Generate itinerary |

### Alternative Flow
**A1: User edits query before submission**
1. User changes the query text.
2. System processes the final submitted query only.

### Exception Flow
**E1: Destination missing**
1. User submits a query without destination.
2. System displays a message asking the user to include destination.

**E2: Duration missing**
1. User submits a query without travel duration.
2. System displays a message asking the user to include duration.

**E3: Destination not found**
1. System cannot find matching destination data.
2. System displays a no destination found message.

**E4: Query cannot be understood**
1. System fails to extract required information.
2. System asks the user to rephrase the query.

### Postconditions
1. Valid travel query is converted into structured data.
2. Structured data is ready for itinerary generation.
3. Invalid query is rejected with a clear message.

---

## Use Case 4: View Generated Itinerary

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_04 |
| Use Case Name | View Generated Itinerary |
| Primary Actor | Registered User |
| Supporting Actor | Itinerary Recommendation Module, Tourism Database |
| Related Requirement | TIS_04 |
| Priority | Must Have |

### Preconditions
1. User has submitted a valid travel query.
2. The system has extracted destination and duration.
3. Tourism data is available for the selected destination.

### Trigger
The system completes itinerary generation.

### Basic Flow
1. System receives structured travel data.
2. System retrieves matching tourism places.
3. System arranges places according to travel duration.
4. System groups recommendations by day.
5. System displays the itinerary result page.
6. User views the generated itinerary.
7. User can select a place to view more details.
8. User can save, print, regenerate, or edit the itinerary.

### Alternative Flow
**A1: User regenerates itinerary**
1. User clicks regenerate.
2. System creates a new arrangement based on available tourism data.
3. System displays the updated itinerary.

**A2: User edits query**
1. User clicks edit query.
2. System returns to the query page.
3. User modifies the travel request.

### Exception Flow
**E1: No tourism data found**
1. System cannot find any matching tourism records.
2. System displays a message explaining that no data is available.
3. User may enter another destination.

**E2: Not enough places for duration**
1. System has limited tourism places for the requested duration.
2. System generates the best available itinerary.
3. System displays a notice that recommendations may be limited.

### Postconditions
1. User can view a complete or partial itinerary.
2. User can proceed to view place details, save, or print the itinerary.

---

## Use Case 5: View Place Details

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_05 |
| Use Case Name | View Place Details |
| Primary Actor | Registered User |
| Supporting Actor | Tourism Database |
| Related Requirement | TIS_05 |
| Priority | Must Have |

### Preconditions
1. User is viewing a generated itinerary.
2. The selected place exists in the database.

### Trigger
User clicks a place name or detail button.

### Basic Flow
1. User selects a place from the itinerary.
2. System retrieves the selected place information from the database.
3. System displays detailed place information.
4. User reads the information.
5. User clicks Back to return to the itinerary.

### Exception Flow
**E1: Place data unavailable**
1. System cannot retrieve the selected place details.
2. System displays an error message.
3. User returns to the itinerary page.

### Postconditions
1. User understands more information about the selected place.
2. User can continue reviewing the itinerary.

---

## Use Case 6: Save / Print Itinerary

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_06 |
| Use Case Name | Save / Print Itinerary |
| Primary Actor | Registered User |
| Supporting Actor | Database, Browser Print Function |
| Related Requirement | TIS_06 |
| Priority | Should Have |

### Preconditions
1. User is logged in.
2. A generated itinerary is available.

### Trigger
User clicks Save or Print.

### Basic Flow: Save Itinerary
1. User clicks Save Itinerary.
2. System checks whether the itinerary is valid.
3. System saves the itinerary under the user's account.
4. System displays a save success message.

### Basic Flow: Print Itinerary
1. User clicks Print Itinerary.
2. System generates a print-friendly itinerary layout.
3. Browser print dialog opens.
4. User prints or saves the itinerary as PDF.

### Exception Flow
**E1: Empty itinerary**
1. User attempts to save an empty itinerary.
2. System prevents the action and displays an error message.

**E2: Save failure**
1. System fails to save itinerary due to database error.
2. System displays a save failed message.

### Postconditions
1. Saved itinerary is stored in the user account.
2. Printed itinerary is available for offline reference.

---

## Use Case 7: Admin Login

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_07 |
| Use Case Name | Admin Login |
| Primary Actor | Administrator |
| Supporting Actor | Admin Database |
| Related Requirement | TIS_07 |
| Priority | Must Have |

### Preconditions
1. Administrator account exists.
2. Admin login page is accessible.
3. Database is operational.

### Trigger
Administrator submits login credentials.

### Basic Flow
1. Administrator opens the admin login page.
2. System displays the admin login form.
3. Administrator enters admin credentials.
4. System validates the credentials.
5. System grants admin panel access if credentials are correct.
6. Administrator enters the admin dashboard.

### Exception Flow
**E1: Invalid admin credentials**
1. Administrator enters incorrect credentials.
2. System denies access.
3. System displays an invalid login message.

**E2: Normal user attempts admin access**
1. Normal user tries to access an admin page.
2. System blocks access.
3. System redirects the user to the login page or dashboard.

### Postconditions
1. Administrator session is created.
2. Administrator can manage tourism data.

---

## Use Case 8: Manage Tourism Data

| Item | Description |
|---|---|
| Use Case ID | UC_TIS_08 |
| Use Case Name | Manage Tourism Data |
| Primary Actor | Administrator |
| Supporting Actor | Tourism Database |
| Related Requirement | TIS_08 |
| Priority | Must Have |

### Preconditions
1. Administrator is logged in.
2. Admin panel is accessible.
3. Tourism database is operational.

### Trigger
Administrator selects the tourism data management function.

### Basic Flow: Add Record
1. Administrator clicks Add New Place.
2. System displays the tourism data form.
3. Administrator enters required place information.
4. System validates the data.
5. System saves the new record.
6. System displays a success message.

### Basic Flow: Edit Record
1. Administrator selects an existing record.
2. System displays the record details.
3. Administrator edits the information.
4. System validates the updated data.
5. System saves changes.
6. System displays an update success message.

### Basic Flow: Delete Record
1. Administrator selects a record.
2. Administrator clicks Delete.
3. System displays a confirmation message.
4. Administrator confirms deletion.
5. System deletes or deactivates the record.
6. System displays a delete success message.

### Exception Flow
**E1: Required fields missing**
1. Administrator submits incomplete data.
2. System displays required field errors.
3. Administrator completes the missing information.

**E2: Delete cancelled**
1. Administrator clicks Delete but cancels confirmation.
2. System keeps the record unchanged.

**E3: Database error**
1. System fails to add, edit, or delete a record.
2. System displays an error message.
3. Administrator may try again.

### Postconditions
1. Tourism data is added, updated, or removed.
2. Recommendation results use the updated tourism data.

---

## 6.0 Data Requirements

### 6.1 User Data
| Field Name | Description | Example |
|---|---|---|
| UserID | Unique user identifier | U001 |
| FullName | Full name of user | Khor Wan Qing |
| Email | User email address | user@email.com |
| PasswordHash | Encrypted or hashed password | Hashed value |
| FailedLoginAttempts | Number of failed login attempts | 0 |
| AccountStatus | Active or locked account status | Active |
| CreatedDate | Registration date | 2026-06-20 |

### 6.2 Admin Data
| Field Name | Description | Example |
|---|---|---|
| AdminID | Unique admin identifier | A001 |
| AdminName | Name of administrator | Admin User |
| AdminEmail | Admin login email | admin@email.com |
| PasswordHash | Encrypted or hashed password | Hashed value |
| Role | Admin role | Super Admin |

### 6.3 Tourism Place Data
| Field Name | Description | Example |
|---|---|---|
| PlaceID | Unique place identifier | P001 |
| PlaceName | Name of tourist place | Penang Hill |
| Destination | Destination or state | Pulau Pinang |
| Category | Tourism category | Nature |
| Address | Location address | Jalan Stesen Bukit Bendera |
| OperatingHours | Opening and closing hours | 6:30 AM - 11:00 PM |
| Description | Short description | A famous hill attraction in Penang. |
| EstimatedVisitDuration | Suggested visit duration | 2 hours |
| EntranceFee | Ticket or entry fee | RM12 |
| ContactInfo | Contact number or website | Website / phone |
| Status | Active or inactive | Active |

### 6.4 Itinerary Data
| Field Name | Description | Example |
|---|---|---|
| ItineraryID | Unique itinerary identifier | I001 |
| UserID | Owner of itinerary | U001 |
| Destination | Trip destination | Pulau Pinang |
| Duration | Number of travel days | 3 days |
| GeneratedDate | Date itinerary was generated | 2026-06-20 |
| SavedStatus | Whether itinerary is saved | Saved |

### 6.5 Itinerary Detail Data
| Field Name | Description | Example |
|---|---|---|
| ItineraryDetailID | Unique itinerary detail identifier | ID001 |
| ItineraryID | Related itinerary | I001 |
| DayNumber | Day of trip | Day 1 |
| SequenceNumber | Order of visit | 1 |
| PlaceID | Recommended place | P001 |
| SuggestedTime | Suggested time of visit | Morning |

---

## 7.0 Business Rules

| Rule ID | Business Rule |
|---|---|
| BR_01 | A user must register before saving an itinerary. |
| BR_02 | A user must log in before accessing account-related features. |
| BR_03 | A user email address must be unique. |
| BR_04 | Passwords must not be stored in plain text. |
| BR_05 | An account shall be locked after five consecutive failed login attempts. |
| BR_06 | A travel query must include at least destination and duration to generate an itinerary. |
| BR_07 | The system shall generate itinerary recommendations only from available tourism data. |
| BR_08 | If no tourism data is found, the system shall display a no-data-found message. |
| BR_09 | Admin users must log in before managing tourism data. |
| BR_10 | Only administrators can add, edit, or delete tourism destination data. |
| BR_11 | Required tourism place fields must be completed before saving a record. |
| BR_12 | The system should request confirmation before deleting any tourism record. |

---

## 8.0 User Interface Requirements

### 8.1 General Interface Requirements
1. The interface should be clean, simple, and user-friendly.
2. The system should use consistent buttons, fonts, and colors.
3. Important buttons should be clearly visible.
4. Error messages should be displayed near the relevant input field.
5. The itinerary result should be organized by day.
6. The interface should be responsive for desktop and mobile screens.

### 8.2 Main Pages
| Page | Purpose |
|---|---|
| Home Page | Introduces the system and provides navigation to login or sign up. |
| Sign Up Page | Allows new users to register an account. |
| Login Page | Allows registered users to log in. |
| Dashboard | Allows users to access itinerary generation features. |
| Travel Query Page | Allows users to submit natural language travel queries. |
| Generated Itinerary Page | Displays the recommended day-by-day itinerary. |
| Place Details Page | Displays detailed information about selected places. |
| Saved Itinerary Page | Displays previously saved itineraries. |
| Admin Login Page | Allows administrator login. |
| Admin Dashboard | Allows admin to manage tourism data. |
| Manage Tourism Data Page | Allows admin to add, edit, delete, search, and filter tourism records. |

---

## 9.0 Error Handling Requirements

| Error Situation | System Response |
|---|---|
| Empty sign-up field | Display required field message. |
| Invalid email format | Display invalid email message. |
| Duplicate email | Display email already registered message. |
| Weak password | Display password requirement message. |
| Wrong login details | Display invalid email or password message. |
| Five failed login attempts | Lock account and display account locked message. |
| Missing destination in query | Ask user to include destination. |
| Missing duration in query | Ask user to include travel duration. |
| Destination not found | Display destination unavailable message. |
| No tourism data available | Display no-data-found message. |
| Database save error | Display data could not be saved message. |
| Unauthorized admin access | Redirect to login or display access denied message. |

---

## 10.0 Traceability Matrix

| Requirement ID | Related Use Case | Description |
|---|---|---|
| TIS_01 | UC_TIS_01 | Sign Up |
| TIS_02 | UC_TIS_02 | Login |
| TIS_03 | UC_TIS_03 | Submit Travel Query |
| TIS_04 | UC_TIS_04 | View Generated Itinerary |
| TIS_05 | UC_TIS_05 | View Place Details |
| TIS_06 | UC_TIS_06 | Save / Print Itinerary |
| TIS_07 | UC_TIS_07 | Admin Login |
| TIS_08 | UC_TIS_08 | Manage Tourism Data |
| TIS_NFR_SEC | UC_TIS_01, UC_TIS_02, UC_TIS_07 | Security Requirements |
| TIS_NFR_PER | UC_TIS_03, UC_TIS_04 | Performance Requirements |
| TIS_NFR_REL | All Use Cases | Reliability Requirements |
| TIS_NFR_USE | All User-Facing Use Cases | Usability Requirements |
| TIS_NFR_COM | All Pages | Compatibility Requirements |
| TIS_NFR_MAI | UC_TIS_08 | Maintainability Requirements |

---

## 11.0 System Limitations

The system has the following limitations:

1. The system can only recommend places that exist in the database.
2. The system does not provide real-time booking for hotels, flights, or transport.
3. The system does not guarantee real-time operating hour updates unless the administrator updates the data.
4. The recommendation quality depends on the completeness and accuracy of tourism data.
5. The system may not fully understand complex or unclear natural language queries.
6. The system may generate limited recommendations if the destination has insufficient tourism records.

---

## 12.0 Expected Benefits

The Travel Itinerary Recommendation System is expected to provide the following benefits:

1. Helps users plan trips more quickly.
2. Reduces the need for manual travel research.
3. Provides organized day-by-day itinerary recommendations.
4. Helps first-time visitors discover suitable attractions.
5. Allows tourism information to be managed systematically by administrators.
6. Improves travel planning convenience through natural language input.
7. Supports better decision-making by displaying place details, addresses, and operating hours.

---

## 13.0 Conclusion

This detailed user requirements specification explains the functional and non-functional requirements of the Travel Itinerary Recommendation System. The system is designed to help users generate travel itineraries automatically using natural language travel queries. It includes essential user functions such as sign up, login, query submission, itinerary viewing, place detail viewing, and save or print options. It also includes admin functions for managing tourism data.

The requirements described in this document provide a clear foundation for system design, database development, interface design, implementation, and testing. By fulfilling these requirements, the system will be able to support users in creating structured and convenient travel plans while allowing administrators to maintain accurate tourism data.
