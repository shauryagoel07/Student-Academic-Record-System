"""A small, admin-facing Student Management System using Streamlit + Supabase."""

from __future__ import annotations

import os
from datetime import date
from typing import Any, Callable

import streamlit as st
from supabase import Client, create_client


st.set_page_config(
    page_title="Student Management System",
    page_icon="SMS",
    layout="wide",
    initial_sidebar_state="expanded",
)


# -----------------------------------------------------------------------------
# Configuration and Supabase connection
# -----------------------------------------------------------------------------
def get_setting(name: str) -> str | None:
    """Read a setting from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        # secrets.toml is optional when environment variables are used.
        pass

    try:
        supabase_secrets = st.secrets.get("supabase", {})
        nested_name = {"SUPABASE_URL": "url", "SUPABASE_KEY": "key"}.get(name, name.lower())
        value = supabase_secrets.get(nested_name) if hasattr(supabase_secrets, "get") else None
        if value:
            return str(value)
    except Exception:
        pass

    return os.getenv(name)


@st.cache_resource(scope="session")
def get_supabase_client(supabase_url: str, supabase_key: str) -> Client:
    """Create one Supabase client per browser session, reused across reruns."""
    return create_client(supabase_url, supabase_key)


def safe_db_call(operation: Callable[[], Any], failure_message: str = "Database request failed") -> Any:
    """Run a Supabase operation and show a readable error instead of crashing."""
    try:
        return operation()
    except Exception as exc:  # Supabase client raises for API/network errors.
        st.error(f"{failure_message}: {exc}")
        return None


def fetch_rows(client: Client, table: str, columns: str = "*") -> list[dict[str, Any]]:
    response = safe_db_call(
        lambda: client.table(table).select(columns).execute(),
        f"Could not load {table}",
    )
    return (response.data or []) if response is not None else []


def show_login(client: Client) -> None:
    """Render the login screen and stop before displaying protected data."""
    st.title("Student Management System")
    st.caption("Administrator sign-in")

    with st.form("login_form"):
        email = st.text_input("Email", placeholder="admin@school.edu")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)

    if submitted:
        if not email.strip() or not password:
            st.warning("Enter both your email and password.")
        else:
            response = safe_db_call(
                lambda: client.auth.sign_in_with_password(
                    {"email": email.strip(), "password": password}
                ),
                "Sign-in failed",
            )
            if response is not None and response.session is not None:
                st.session_state["sms_authenticated"] = True
                st.session_state["sms_user_email"] = email.strip()
                st.rerun()
            elif response is not None:
                st.error("Sign-in did not return a session. Check your account and email confirmation settings.")

    st.info("Administrator accounts are created in the Supabase dashboard. Public registration is not available in this app.")


def format_student(student: dict[str, Any]) -> str:
    full_name = f"{student.get('first_name', '')} {student.get('last_name', '')}".strip()
    return f"{full_name} — {student.get('email', '')}"


def format_course(course: dict[str, Any]) -> str:
    return f"{course.get('course_code', '')} — {course.get('course_name', '')}"


# -----------------------------------------------------------------------------
# Dashboard
# -----------------------------------------------------------------------------
def dashboard_page(client: Client) -> None:
    st.title("Dashboard")
    st.caption("A quick overview of students, courses, and recent enrollments.")

    students = fetch_rows(client, "students", "id, first_name, last_name, email, status")
    courses = fetch_rows(client, "courses", "id, course_code, course_name")
    enrollments = fetch_rows(
        client,
        "enrollments",
        "id, student_id, course_id, grade, enrolled_at",
    )

    metric_cols = st.columns(3)
    metric_cols[0].metric("Total Students", len(students))
    metric_cols[1].metric("Total Courses", len(courses))
    metric_cols[2].metric("Total Enrollments", len(enrollments))

    st.subheader("Recent Enrollments")
    if not enrollments:
        st.info("No enrollments yet. Add students and courses, then enroll a student in a course.")
        return

    student_names = {student["id"]: format_student(student) for student in students}
    course_names = {course["id"]: format_course(course) for course in courses}
    recent = sorted(
        enrollments,
        key=lambda row: row.get("enrolled_at") or "",
        reverse=True,
    )[:5]

    display_rows = [
        {
            "Student": student_names.get(row.get("student_id"), "Unknown student"),
            "Course": course_names.get(row.get("course_id"), "Unknown course"),
            "Grade": row.get("grade") or "—",
            "Enrolled At": row.get("enrolled_at") or "—",
        }
        for row in recent
    ]
    st.dataframe(display_rows, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# Students
# -----------------------------------------------------------------------------
def students_page(client: Client) -> None:
    st.title("Manage Students")

    students = fetch_rows(
        client,
        "students",
        "id, first_name, last_name, email, date_of_birth, enrollment_date, status",
    )

    with st.expander("Add a student", expanded=not students):
        with st.form("add_student_form", clear_on_submit=True):
            first_col, last_col = st.columns(2)
            first_name = first_col.text_input("First name*")
            last_name = last_col.text_input("Last name*")
            email = st.text_input("Email address*")
            dob_text = st.text_input("Date of birth (YYYY-MM-DD, optional)", placeholder="2005-01-31")
            submitted = st.form_submit_button("Add student", type="primary")

        if submitted:
            if not first_name.strip() or not last_name.strip() or not email.strip():
                st.warning("First name, last name, and email are required.")
            else:
                payload = {
                    "first_name": first_name.strip(),
                    "last_name": last_name.strip(),
                    "email": email.strip().lower(),
                }
                if dob_text.strip():
                    try:
                        payload["date_of_birth"] = date.fromisoformat(dob_text.strip()).isoformat()
                    except ValueError:
                        st.warning("Enter the date of birth in YYYY-MM-DD format.")
                        return

                response = safe_db_call(
                    lambda: client.table("students").insert(payload).execute(),
                    "Could not add student. The email may already exist.",
                )
                if response is not None:
                    st.success("Student added successfully.")
                    st.rerun()

    st.subheader("Student Records")
    if students:
        st.dataframe(
            [
                {
                    "First Name": row.get("first_name"),
                    "Last Name": row.get("last_name"),
                    "Email": row.get("email"),
                    "Date of Birth": row.get("date_of_birth") or "—",
                    "Enrollment Date": row.get("enrollment_date") or "—",
                    "Status": row.get("status"),
                }
                for row in sorted(students, key=lambda item: (item.get("last_name") or "", item.get("first_name") or ""))
            ],
            use_container_width=True,
            hide_index=True,
        )

        student_by_id = {row["id"]: row for row in students}
        selected_id = st.selectbox(
            "Choose a student to manage",
            options=list(student_by_id),
            format_func=lambda student_id: format_student(student_by_id[student_id]),
            key="manage_student_id",
        )
        selected_student = student_by_id[selected_id]

        with st.form("update_student_status_form"):
            status_options = ["Active", "Inactive", "Graduated"]
            current_status = selected_student.get("status", "Active")
            status = st.selectbox(
                "Student status",
                status_options,
                index=status_options.index(current_status) if current_status in status_options else 0,
            )
            update_submitted = st.form_submit_button("Update status")

        if update_submitted:
            response = safe_db_call(
                lambda: client.table("students").update({"status": status}).eq("id", selected_id).execute(),
                "Could not update student status",
            )
            if response is not None:
                st.success("Student status updated.")
                st.rerun()

        confirm_delete = st.checkbox(
            "I understand that deleting this student also deletes their enrollments.",
            key="confirm_student_delete",
        )
        if st.button("Delete selected student", type="secondary", disabled=not confirm_delete):
            response = safe_db_call(
                lambda: client.table("students").delete().eq("id", selected_id).execute(),
                "Could not delete student",
            )
            if response is not None:
                st.session_state["confirm_student_delete"] = False
                st.success("Student and related enrollments deleted.")
                st.rerun()
    else:
        st.info("No students found. Use the form above to add your first student.")


# -----------------------------------------------------------------------------
# Courses
# -----------------------------------------------------------------------------
def courses_page(client: Client) -> None:
    st.title("Manage Courses")

    with st.expander("Add a course", expanded=False):
        with st.form("add_course_form", clear_on_submit=True):
            course_code = st.text_input("Course code*")
            course_name = st.text_input("Course name*")
            credits = st.number_input("Credits", min_value=0, max_value=30, value=3, step=1)
            submitted = st.form_submit_button("Add course", type="primary")

        if submitted:
            if not course_code.strip() or not course_name.strip():
                st.warning("Course code and course name are required.")
            else:
                response = safe_db_call(
                    lambda: client.table("courses").insert(
                        {
                            "course_code": course_code.strip().upper(),
                            "course_name": course_name.strip(),
                            "credits": int(credits),
                        }
                    ).execute(),
                    "Could not add course. The course code may already exist.",
                )
                if response is not None:
                    st.success("Course added successfully.")
                    st.rerun()

    st.subheader("Course Records")
    courses = fetch_rows(client, "courses", "id, course_code, course_name, credits")
    if courses:
        st.dataframe(
            [
                {
                    "Course Code": row.get("course_code"),
                    "Course Name": row.get("course_name"),
                    "Credits": row.get("credits") if row.get("credits") is not None else "—",
                }
                for row in sorted(courses, key=lambda item: item.get("course_code") or "")
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No courses found. Use the form above to add your first course.")


# -----------------------------------------------------------------------------
# Enrollments and grades
# -----------------------------------------------------------------------------
def enrollments_page(client: Client) -> None:
    st.title("Enrollments & Grades")

    students = fetch_rows(client, "students", "id, first_name, last_name, email")
    courses = fetch_rows(client, "courses", "id, course_code, course_name")
    enrollments = fetch_rows(
        client,
        "enrollments",
        "id, student_id, course_id, grade, enrolled_at",
    )

    student_by_id = {row["id"]: row for row in students}
    course_by_id = {row["id"]: row for row in courses}

    st.subheader("Enroll a Student")
    if not students or not courses:
        st.info("Add at least one student and one course before creating an enrollment.")
    else:
        with st.form("create_enrollment_form"):
            student_id = st.selectbox(
                "Student",
                options=list(student_by_id),
                format_func=lambda value: format_student(student_by_id[value]),
            )
            course_id = st.selectbox(
                "Course",
                options=list(course_by_id),
                format_func=lambda value: format_course(course_by_id[value]),
            )
            submitted = st.form_submit_button("Enroll student", type="primary")

        if submitted:
            response = safe_db_call(
                lambda: client.table("enrollments").insert(
                    {"student_id": student_id, "course_id": course_id}
                ).execute(),
                "Could not create enrollment. This student may already be enrolled in this course.",
            )
            if response is not None:
                st.success("Student enrolled successfully.")
                st.rerun()

    st.divider()
    st.subheader("Current Enrollments")
    if enrollments:
        display_rows = []
        for row in sorted(enrollments, key=lambda item: item.get("enrolled_at") or "", reverse=True):
            student = student_by_id.get(row.get("student_id"), {})
            course = course_by_id.get(row.get("course_id"), {})
            display_rows.append(
                {
                    "Student": format_student(student) if student else "Unknown student",
                    "Course": format_course(course) if course else "Unknown course",
                    "Grade": row.get("grade") or "—",
                    "Enrolled At": row.get("enrolled_at") or "—",
                }
            )
        st.dataframe(display_rows, use_container_width=True, hide_index=True)

        enrollment_by_id = {row["id"]: row for row in enrollments}
        st.subheader("Add or Update a Grade")
        selected_enrollment_id = st.selectbox(
            "Choose an enrollment",
            options=list(enrollment_by_id),
            format_func=lambda value: (
                f"{format_student(student_by_id.get(enrollment_by_id[value].get('student_id'), {}))}"
                f" | {format_course(course_by_id.get(enrollment_by_id[value].get('course_id'), {}))}"
            ),
        )
        current_grade = enrollment_by_id[selected_enrollment_id].get("grade") or ""
        with st.form("update_grade_form"):
            grade = st.text_input(
                "Grade",
                value=current_grade,
                max_chars=20,
                help="Examples: A, B, C, or F. Leave blank to clear the grade.",
            )
            grade_submitted = st.form_submit_button("Save grade")

        if grade_submitted:
            response = safe_db_call(
                lambda: client.table("enrollments").update(
                    {"grade": grade.strip() or None}
                ).eq("id", selected_enrollment_id).execute(),
                "Could not update grade",
            )
            if response is not None:
                st.success("Grade saved.")
                st.rerun()
    else:
        st.info("There are no enrollments yet.")


# -----------------------------------------------------------------------------
# App entry point
# -----------------------------------------------------------------------------
def main() -> None:
    supabase_url = get_setting("SUPABASE_URL")
    supabase_key = get_setting("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        st.title("Student Management System")
        st.error("Supabase configuration is missing.")
        st.markdown(
            "Add `url` and `key` under `[supabase]` in `.streamlit/secrets.toml`, "
            "or set the `SUPABASE_URL` and `SUPABASE_KEY` environment variables. "
            "See `README.md` for setup instructions."
        )
        st.stop()

    try:
        client = get_supabase_client(supabase_url, supabase_key)
    except Exception as exc:
        st.error(f"Could not initialize Supabase: {exc}")
        st.stop()

    if not st.session_state.get("sms_authenticated", False):
        show_login(client)
        st.stop()

    with st.sidebar:
        st.title("Student Manager")
        st.caption(st.session_state.get("sms_user_email", "Signed in"))
        page = st.radio(
            "Navigation",
            ["Dashboard", "Manage Students", "Manage Courses", "Enrollments & Grades"],
            label_visibility="collapsed",
        )
        if st.button("Sign out", use_container_width=True):
            safe_db_call(lambda: client.auth.sign_out(), "Sign-out failed")
            st.session_state["sms_authenticated"] = False
            st.session_state.pop("sms_user_email", None)
            st.rerun()

    if page == "Dashboard":
        dashboard_page(client)
    elif page == "Manage Students":
        students_page(client)
    elif page == "Manage Courses":
        courses_page(client)
    else:
        enrollments_page(client)


if __name__ == "__main__":
    main()
