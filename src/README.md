# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- View active announcements and manage announcements after signing in

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Start MongoDB on `localhost:27017`, then run from the repository root:

   ```
   python -m uvicorn src.app:app --reload
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| POST   | `/auth/login?username=...&password=...`                           | Sign in and receive a session cookie                               |
| GET    | `/auth/check-session`                                             | Retrieve the currently signed-in user                               |
| POST   | `/auth/logout`                                                    | Revoke the current session                                         |
| GET    | `/announcements`                                                  | List active announcements                                          |
| GET    | `/announcements?manage=true`                                      | List all announcements (requires a session)                       |
| POST   | `/announcements`                                                  | Create an announcement (requires a session)                         |
| PUT    | `/announcements/{id}`                                             | Update an announcement (requires a session)                         |
| DELETE | `/announcements/{id}`                                             | Delete an announcement (requires a session)                         |

Announcement writes accept JSON with `message`, required `expiration_date` and
optional `start_date` (dates use `YYYY-MM-DD`). Both dates are inclusive, and
the start date cannot be after the expiration date. Dates use the server's
local calendar. The session cookie returned by login is required for management
requests; supplying a teacher username alone does not authenticate a request.
Existing clients using username-only session checks must sign in again.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

3. **Announcements** - Stored in MongoDB with a message, optional start date
   and required expiration date. An example is added when the collection is
   first created.

Data is stored in MongoDB and persists across application restarts.
