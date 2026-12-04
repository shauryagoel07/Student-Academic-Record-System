# Student Management System

A compact admin-only Student Management System built with **Streamlit**, **Supabase Auth**, and **PostgreSQL**.

## Included features

- **Dashboard:** student/course totals and the five most recent enrollments.
- **Manage Students:** list, add, change status, and delete students.
- **Manage Courses:** list and add courses.
- **Enrollments & Grades:** enroll a student in a course and add/update a grade.
- **Authentication:** email/password sign-in using Supabase Auth.
- **Database security:** Row Level Security (RLS) policies allow access only to authenticated users.

This is intentionally an MVP. It does not include role management, public registration, attendance, fee management, reporting exports, or a separate API server.

## 1. Create the Supabase project

1. Create a project at [Supabase](https://supabase.com/).
2. Open **SQL Editor** in the project dashboard.
3. Choose **New query**, paste the contents of `schema.sql`, and run it.
4. Open **Project Settings → API** (or the API Keys area in the current dashboard).
5. Copy the Project URL and the publishable key. The legacy `anon` key can also be used. Do **not** put a `service_role` or secret key in this app.

## 2. Create administrator accounts

1. Open **Authentication → Users** in the Supabase dashboard.
2. Add an administrator user with an email and password.
3. Repeat for each person who should use the tool.
4. Keep public sign-ups disabled. The app intentionally has no sign-up page.

The SQL enables RLS on all three tables. The policies grant CRUD access to authenticated users, which is appropriate for a small internal MVP where every account is an administrator. For a larger deployment, add role-based authorization and restrict policies accordingly.

## 3. Configure the app secrets

Create a local secrets file by copying `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, then fill in your values:

```toml
[supabase]
url = "https://YOUR_PROJECT_ID.supabase.co"
key = "YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
```

The app also accepts `SUPABASE_URL` and `SUPABASE_KEY` as environment variables. Streamlit secrets take precedence. Never commit `secrets.toml` to Git.

## 4. Install and run

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
```

Activate the environment:

- **Windows PowerShell:** `.venv\\Scripts\\Activate.ps1`
- **macOS/Linux:** `source .venv/bin/activate`

Then install and start the app:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`.

## Notes

- Students and courses are intentionally kept simple: no profile photos, attendance, or timetable modules.
- Deleting a student or course also deletes its related enrollments because the foreign keys use `ON DELETE CASCADE`.
- The database prevents duplicate enrollment of the same student in the same course.
- The Supabase client is cached per Streamlit browser session so authenticated sessions are not shared between users.
