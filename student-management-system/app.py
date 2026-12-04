
import streamlit as st
import sqlite3
import pandas as pd

# Database connection
conn = sqlite3.connect("students.db", check_same_thread=False)
cursor = conn.cursor()

# Create student table
cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    roll_no INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    course TEXT NOT NULL,
    semester INTEGER,
    marks REAL,
    grade TEXT
)
""")
conn.commit()

# Page configuration
st.set_page_config(
    page_title="Student Academic Record System",
    page_icon="🎓",
    layout="wide"
)

# Main heading
st.title("🎓 Student Academic Record Management System")
st.write("Manage student academic records easily.")

# Sidebar menu
menu = st.sidebar.selectbox(
    "Select Operation",
    ["Dashboard", "Create Record", "Read Records",
     "Update Record", "Delete Record"]
)

# DASHBOARD
if menu == "Dashboard":
    st.header("Dashboard")

    total = cursor.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    average = cursor.execute(
        "SELECT AVG(marks) FROM students"
    ).fetchone()[0]

    col1, col2 = st.columns(2)

    col1.metric("Total Students", total)
    col2.metric("Average Marks", round(average, 2) if average else 0)

    st.subheader("All Student Records")

    df = pd.read_sql_query("SELECT * FROM students", conn)
    st.dataframe(df, use_container_width=True, hide_index=True)


# CREATE RECORD
elif menu == "Create Record":
    st.header("➕ Create Student Record")

    with st.form("create_form"):
        roll = st.number_input("Roll Number", min_value=1, step=1)
        name = st.text_input("Student Name")
        course = st.text_input("Course")
        semester = st.number_input("Semester", 1, 8, 1)
        marks = st.number_input("Marks", 0.0, 100.0)
        grade = st.selectbox("Grade", ["A", "B", "C", "D", "F"])

        submit = st.form_submit_button("Add Student")

        if submit:
            if not name.strip() or not course.strip():
                st.error("Please enter student name and course.")
            else:
                try:
                    cursor.execute("""
                        INSERT INTO students
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (roll, name, course, semester, marks, grade))

                    conn.commit()
                    st.success("Student record created successfully!")

                except sqlite3.IntegrityError:
                    st.error("Roll number already exists!")


# READ RECORDS
elif menu == "Read Records":
    st.header("📋 Read Student Records")

    df = pd.read_sql_query("SELECT * FROM students", conn)

    search = st.text_input("Search by name or roll number")

    if search:
        df = df[
            df["name"].str.contains(search, case=False, na=False) |
            df["roll_no"].astype(str).str.contains(search)
        ]

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.info(f"Total records: {len(df)}")


# UPDATE RECORD
elif menu == "Update Record":
    st.header("✏️ Update Student Record")

    students = cursor.execute(
        "SELECT * FROM students ORDER BY roll_no"
    ).fetchall()

    if students:
        selected = st.selectbox(
            "Select Student",
            students,
            format_func=lambda x: f"{x[0]} - {x[1]}"
        )

        with st.form("update_form"):
            name = st.text_input("Student Name", selected[1])
            course = st.text_input("Course", selected[2])

            semester = st.number_input(
                "Semester", 1, 8, selected[3]
            )

            marks = st.number_input(
                "Marks", 0.0, 100.0, float(selected[4])
            )

            grade = st.selectbox(
                "Grade",
                ["A", "B", "C", "D", "F"],
                index=["A", "B", "C", "D", "F"].index(selected[5])
            )

            update = st.form_submit_button("Update Record")

            if update:
                if not name.strip() or not course.strip():
                    st.error("Name and course cannot be empty.")
                else:
                    cursor.execute("""
                        UPDATE students
                        SET name=?, course=?, semester=?, marks=?, grade=?
                        WHERE roll_no=?
                    """, (
                        name, course, semester,
                        marks, grade, selected[0]
                    ))

                    conn.commit()
                    st.success("Record updated successfully!")
                    st.rerun()

    else:
        st.warning("No student records available.")


# DELETE RECORD
elif menu == "Delete Record":
    st.header("🗑️ Delete Student Record")

    students = cursor.execute(
        "SELECT roll_no, name FROM students ORDER BY roll_no"
    ).fetchall()

    if students:
        selected = st.selectbox(
            "Select Student",
            students,
            format_func=lambda x: f"{x[0]} - {x[1]}"
        )

        confirm = st.checkbox(
            "I confirm that I want to delete this record."
        )

        if st.button("Delete Student", disabled=not confirm):
            cursor.execute(
                "DELETE FROM students WHERE roll_no=?",
                (selected[0],)
            )

            conn.commit()
            st.success("Student deleted successfully!")
            st.rerun()

    else:
        st.warning("No student records available.")

conn.close()
