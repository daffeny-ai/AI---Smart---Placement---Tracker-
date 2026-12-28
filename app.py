import streamlit as st
import sqlite3
import hashlib
import secrets
from datetime import date, datetime

# ============================================================
# AI-POWERED SMART PLACEMENT TRACKER
# Beginner-friendly implementation inspired by:
# "Campus Recruitment Management System", Pratheek T M (2024)
# ============================================================

st.set_page_config(
    page_title="AI-Powered Smart Placement Tracker",
    page_icon="🎓",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #07182E;
    color: #F5F5F5;
}

[data-testid="stSidebar"] {
    background-color: #3B2418;
}

h1, h2, h3 {
    color: #E6C27A !important;
    font-weight: 800;
    letter-spacing: 0.5px;
}

p, label {
    color: #F2F2F2;
}

.stButton > button {
    background: linear-gradient(135deg, #B8864B, #E6C27A);
    color: #07182E !important;
    border: 1px solid #E6C27A;
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: 700;
    transition: 0.3s ease;
}

.stButton > button:hover {
    background: #F1D69B;
    color: #3B2418 !important;
    border: 1px solid #F1D69B;
    transform: translateY(-2px);
}

[data-testid="stMetric"] {
    background: linear-gradient(135deg, #102744, #3B2418);
    border: 1px solid #D6A85F;
    padding: 22px;
    border-radius: 16px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.25);
}

input, textarea {
    background-color: #102744 !important;
    color: #FFFFFF !important;
    border: 1px solid #B8864B !important;
    border-radius: 10px !important;
}

input:focus, textarea:focus {
    border: 1px solid #E6C27A !important;
    box-shadow: 0 0 6px rgba(230,194,122,0.4);
}

/* Premium layout */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1200px;
}

/* Elegant section dividers */
hr {
    border-color: #B8864B;
}

/* Premium links */
a {
    color: #E6C27A !important;
}

/* Smooth card corners */
div[data-testid="stContainer"] {
    border-radius: 14px;
}

/* Sidebar text */
[data-testid="stSidebar"] * {
    color: #F5E6D3;
}

</style>
""", unsafe_allow_html=True)

DB_NAME = "placement_tracker.db"

# ------------------------- DATABASE -------------------------

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def setup_database():
    con = get_connection()
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            branch TEXT DEFAULT '',
            semester INTEGER DEFAULT 1,
            cgpa REAL DEFAULT 0,
            skills TEXT DEFAULT ''
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            description TEXT DEFAULT '',
            required_branch TEXT DEFAULT 'Any',
            minimum_cgpa REAL DEFAULT 0,
            required_skills TEXT DEFAULT '',
            deadline TEXT NOT NULL,
            created_by TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            job_id INTEGER NOT NULL,
            applied_on TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Applied',
            UNIQUE(username, job_id),
            FOREIGN KEY(job_id) REFERENCES jobs(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS consents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            consent_text TEXT NOT NULL,
            accepted INTEGER NOT NULL,
            accepted_on TEXT NOT NULL
        )
    """)

    # Create a default administrator account once.
    cur.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if cur.fetchone() is None:
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256(("Admin@123" + salt).encode()).hexdigest()
        cur.execute("""
            INSERT INTO users
            (name, username, password_hash, salt, role)
            VALUES (?, ?, ?, ?, ?)
        """, ("Placement Administrator", "admin", password_hash, salt, "admin"))

    con.commit()
    con.close()

def hash_password(password, salt):
    return hashlib.sha256((password + salt).encode()).hexdigest()

def create_user(name, username, password, branch, semester, cgpa, skills):
    con = get_connection()
    cur = con.cursor()
    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)
    try:
        cur.execute("""
            INSERT INTO users
            (name, username, password_hash, salt, role, branch, semester, cgpa, skills)
            VALUES (?, ?, ?, ?, 'student', ?, ?, ?, ?)
        """, (name, username, password_hash, salt, branch, semester, cgpa, skills))
        con.commit()
        return True, "Account created successfully. Please log in."
    except sqlite3.IntegrityError:
        return False, "That username already exists. Choose another one."
    finally:
        con.close()

def authenticate(username, password, role):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT name, username, password_hash, salt, role
        FROM users WHERE username = ?
    """, (username,))
    user = cur.fetchone()
    con.close()

    if not user:
        return None
    name, saved_username, saved_hash, salt, saved_role = user
    if hash_password(password, salt) == saved_hash and saved_role == role:
        return {"name": name, "username": saved_username, "role": saved_role}
    return None

def get_student(username):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT name, branch, semester, cgpa, skills
        FROM users WHERE username = ?
    """, (username,))
    row = cur.fetchone()
    con.close()
    if row:
        return {
            "name": row[0], "branch": row[1], "semester": row[2],
            "cgpa": row[3], "skills": row[4]
        }
    return None

def update_student(username, name, branch, semester, cgpa, skills):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        UPDATE users
        SET name=?, branch=?, semester=?, cgpa=?, skills=?
        WHERE username=? AND role='student'
    """, (name, branch, semester, cgpa, skills, username))
    con.commit()
    con.close()

def add_job(company, role, description, branch, minimum_cgpa,
            required_skills, deadline, created_by):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO jobs
        (company, role, description, required_branch, minimum_cgpa,
         required_skills, deadline, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (company, role, description, branch, minimum_cgpa,
          required_skills, str(deadline), created_by))
    con.commit()
    con.close()

def get_jobs():
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT id, company, role, description, required_branch,
               minimum_cgpa, required_skills, deadline
        FROM jobs ORDER BY deadline
    """)
    rows = cur.fetchall()
    con.close()
    return rows

def apply_for_job(username, job_id):
    con = get_connection()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO applications (username, job_id, applied_on, status)
            VALUES (?, ?, ?, 'Applied')
        """, (username, job_id, str(date.today())))
        con.commit()
        return True, "Application submitted successfully."
    except sqlite3.IntegrityError:
        return False, "You have already applied for this job."
    finally:
        con.close()

def get_student_applications(username):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT a.id, j.company, j.role, a.applied_on, a.status,
               j.deadline, j.id
        FROM applications a
        JOIN jobs j ON a.job_id = j.id
        WHERE a.username = ?
        ORDER BY a.id DESC
    """, (username,))
    rows = cur.fetchall()
    con.close()
    return rows

def get_all_applications():
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT a.id, u.name, u.username, j.company, j.role,
               a.applied_on, a.status, u.branch, u.cgpa
        FROM applications a
        JOIN users u ON a.username = u.username
        JOIN jobs j ON a.job_id = j.id
        ORDER BY a.id DESC
    """)
    rows = cur.fetchall()
    con.close()
    return rows

def update_application_status(application_id, status):
    con = get_connection()
    cur = con.cursor()
    cur.execute("UPDATE applications SET status=? WHERE id=?",
                (status, application_id))
    con.commit()
    con.close()

def save_consent(username, accepted):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO consents (username, consent_text, accepted, accepted_on)
        VALUES (?, ?, ?, ?)
    """, (
        username,
        "I agree that my placement profile and application information may be used by the placement department for recruitment activities.",
        1 if accepted else 0,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    con.commit()
    con.close()

def consent_status(username):
    con = get_connection()
    cur = con.cursor()
    cur.execute("""
        SELECT accepted FROM consents
        WHERE username=? ORDER BY id DESC LIMIT 1
    """, (username,))
    row = cur.fetchone()
    con.close()
    return bool(row[0]) if row else False

# ---------------------- SIMPLE SKILL MATCH ------------------

def skill_match(student_skills, required_skills):
    """Simple keyword overlap; does not require scikit-learn."""
    student_set = {
        item.strip().lower()
        for item in student_skills.replace(";", ",").split(",")
        if item.strip()
    }
    required_set = {
        item.strip().lower()
        for item in required_skills.replace(";", ",").split(",")
        if item.strip()
    }

    if not required_set:
        return 100, [], []
    matched = sorted(student_set.intersection(required_set))
    missing = sorted(required_set.difference(student_set))
    percentage = round((len(matched) / len(required_set)) * 100)
    return percentage, matched, missing

def is_eligible(student, job):
    job_id, company, role, description, branch, min_cgpa, req_skills, deadline = job
    branch_ok = branch == "Any" or branch.lower() == student["branch"].lower()
    cgpa_ok = float(student["cgpa"] or 0) >= float(min_cgpa or 0)
    deadline_ok = deadline >= str(date.today())
    return branch_ok and cgpa_ok and deadline_ok

# ------------------------- APP START ------------------------

setup_database()

if "user" not in st.session_state:
    st.session_state.user = None

st.title("🎓 AI-Powered Smart Placement Tracker")
st.caption("A student-friendly campus recruitment management application")

# -------------------------- LOGIN ---------------------------

if st.session_state.user is None:
    login_tab, register_tab = st.tabs(["Login", "Student Registration"])

    with login_tab:
        st.subheader("Login")
        role_choice = st.selectbox("Login as", ["Student", "Admin"])
        login_username = st.text_input("Username", key="login_username")
        login_password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login", type="primary"):
            account = authenticate(
                login_username.strip(),
                login_password,
                role_choice.lower()
            )
            if account:
                st.session_state.user = account
                st.rerun()
            else:
                st.error("Invalid username, password, or account type.")

        st.info("Default admin login: username `admin`, password `Admin@123`. Change this before real use.")

    with register_tab:
        st.subheader("Create Student Account")
        with st.form("register_form"):
            reg_name = st.text_input("Full name")
            reg_username = st.text_input("Create username")
            reg_password = st.text_input("Create password", type="password")
            reg_branch = st.selectbox(
                "Branch",
                ["CSE", "AIML", "ISE", "ECE", "EEE", "ME", "Civil", "Other"]
            )
            reg_semester = st.selectbox("Semester", list(range(1, 9)), index=0)
            reg_cgpa = st.number_input("CGPA", min_value=0.0, max_value=10.0,
                                       value=0.0, step=0.1)
            reg_skills = st.text_input("Skills (comma-separated)",
                                       placeholder="Python, C, HTML")
            submitted = st.form_submit_button("Register")

        if submitted:
            if not reg_name.strip() or not reg_username.strip() or len(reg_password) < 6:
                st.error("Enter your name and username. Password must contain at least 6 characters.")
            else:
                ok, message = create_user(
                    reg_name.strip(), reg_username.strip(), reg_password,
                    reg_branch, reg_semester, reg_cgpa, reg_skills.strip()
                )
                if ok:
                    st.success(message)
                else:
                    st.error(message)

# ------------------------ LOGGED IN -------------------------

else:
    user = st.session_state.user
    with st.sidebar:
        st.write(f"Logged in: **{user['name']}**")
        st.write(f"Account type: **{user['role'].title()}**")
        if st.button("Logout"):
            st.session_state.user = None
            st.rerun()

    # ========================= ADMIN =========================
    if user["role"] == "admin":
        st.header("Admin Dashboard")

        jobs = get_jobs()
        applications = get_all_applications()
        students_count_con = get_connection()
        students_count = students_count_con.execute(
            "SELECT COUNT(*) FROM users WHERE role='student'"
        ).fetchone()[0]
        students_count_con.close()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Registered students", students_count)
        col2.metric("Job opportunities", len(jobs))
        col3.metric("Applications", len(applications))
        col4.metric("Shortlisted", sum(1 for a in applications if a[6] == "Shortlisted"))

        admin_tabs = st.tabs([
            "Add Job", "Manage Jobs", "Applications & Shortlisting",
            "Student Records", "Consent Records"
        ])

        with admin_tabs[0]:
            st.subheader("Add a Company / Job Opportunity")
            with st.form("add_job_form"):
                company = st.text_input("Company name")
                job_role = st.text_input("Job role")
                description = st.text_area("Job description")
                eligible_branch = st.selectbox(
                    "Eligible branch", ["Any", "CSE", "AIML", "ISE", "ECE", "EEE", "ME", "Civil", "Other"]
                )
                min_cgpa = st.number_input("Minimum CGPA", 0.0, 10.0, 0.0, 0.1)
                required_skills = st.text_input(
                    "Required skills (comma-separated)",
                    placeholder="Python, SQL, Communication"
                )
                job_deadline = st.date_input("Application deadline", min_value=date.today())
                add_submitted = st.form_submit_button("Publish Job")

            if add_submitted:
                if company.strip() and job_role.strip():
                    add_job(company.strip(), job_role.strip(), description,
                            eligible_branch, min_cgpa, required_skills,
                            job_deadline, user["username"])
                    st.success("Job opportunity published.")
                    st.rerun()
                else:
                    st.error("Company name and job role are required.")

        with admin_tabs[1]:
            st.subheader("Published Job Opportunities")
            if jobs:
                for job in jobs:
                    with st.expander(f"{job[1]} — {job[2]}"):
                        st.write(job[3] or "No description provided.")
                        st.write(f"Branch: {job[4]} | Minimum CGPA: {job[5]}")
                        st.write(f"Required skills: {job[6] or 'Not specified'}")
                        st.write(f"Deadline: {job[7]}")
            else:
                st.info("No job opportunities have been added.")

        with admin_tabs[2]:
            st.subheader("Review Applications and Update Status")
            if applications:
                for app in applications:
                    app_id, name, username, company, role, applied_on, status, branch, cgpa = app
                    with st.expander(f"{name} — {company} / {role} — {status}"):
                        st.write(f"Username: {username}")
                        st.write(f"Branch: {branch} | CGPA: {cgpa}")
                        st.write(f"Applied on: {applied_on}")
                        new_status = st.selectbox(
                            "Application status",
                            ["Applied", "Shortlisted", "Selected", "Rejected"],
                            index=["Applied", "Shortlisted", "Selected", "Rejected"].index(status),
                            key=f"status_{app_id}"
                        )
                        if st.button("Save status", key=f"save_{app_id}"):
                            update_application_status(app_id, new_status)
                            st.success("Application status updated.")
                            st.rerun()
            else:
                st.info("No student applications yet.")

        with admin_tabs[3]:
            st.subheader("Registered Student Records")
            con = get_connection()
            student_rows = con.execute("""
                SELECT name, username, branch, semester, cgpa, skills
                FROM users WHERE role='student' ORDER BY name
            """).fetchall()
            con.close()
            if student_rows:
                st.dataframe(
                    [{
                        "Name": r[0], "Username": r[1], "Branch": r[2],
                        "Semester": r[3], "CGPA": r[4], "Skills": r[5]
                    } for r in student_rows],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No students have registered.")

        with admin_tabs[4]:
            st.subheader("Student Consent Records")
            con = get_connection()
            consent_rows = con.execute("""
                SELECT username, accepted, accepted_on
                FROM consents ORDER BY id DESC
            """).fetchall()
            con.close()
            if consent_rows:
                st.dataframe(
                    [{
                        "Username": r[0],
                        "Consent": "Accepted" if r[1] else "Not accepted",
                        "Date": r[2]
                    } for r in consent_rows],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No consent responses have been recorded.")

    # ======================== STUDENT ========================
    else:
        student = get_student(user["username"])
        st.header(f"Welcome, {student['name']}")

        student_tabs = st.tabs([
            "Dashboard", "My Profile", "Job Opportunities",
            "My Applications", "Skill Matching", "Consent"
        ])

        with student_tabs[0]:
            my_apps = get_student_applications(user["username"])
            st.subheader("Student Dashboard")
            c1, c2, c3 = st.columns(3)
            c1.metric("Available opportunities", len(get_jobs()))
            c2.metric("Applications submitted", len(my_apps))
            c3.metric("Shortlisted", sum(1 for a in my_apps if a[4] == "Shortlisted"))

            st.markdown("#### Recent application activity")
            if my_apps:
                st.dataframe(
                    [{
                        "Company": a[1], "Role": a[2],
                        "Applied on": a[3], "Status": a[4],
                        "Deadline": a[5]
                    } for a in my_apps],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("You have not applied for any job yet.")

        with student_tabs[1]:
            st.subheader("Student Profile")
            with st.form("profile_form"):
                profile_name = st.text_input("Full name", student["name"])
                profile_branch = st.selectbox(
                    "Branch",
                    ["CSE", "AIML", "ISE", "ECE", "EEE", "ME", "Civil", "Other"],
                    index=(["CSE", "AIML", "ISE", "ECE", "EEE", "ME", "Civil", "Other"].index(student["branch"])
                           if student["branch"] in ["CSE", "AIML", "ISE", "ECE", "EEE", "ME", "Civil", "Other"] else 0)
                )
                profile_semester = st.selectbox(
                    "Semester", list(range(1, 9)),
                    index=max(0, min(7, int(student["semester"] or 1) -1))              
                )
                profile_cgpa = st.number_input(
                    "CGPA", 0.0, 10.0, float(student["cgpa"] or 0), 0.1
                )
                profile_skills = st.text_input("Skills (comma-separated)", student["skills"] or "")
                profile_submit = st.form_submit_button("Save Profile")

            if profile_submit:
                update_student(
                    user["username"], profile_name.strip(), profile_branch,
                    profile_semester, profile_cgpa, profile_skills.strip()
                )
                st.success("Profile updated successfully.")
                st.rerun()

        with student_tabs[2]:
            st.subheader("Job Opportunities")
            jobs = get_jobs()
            if jobs:
                for job in jobs:
                    job_id, company, role, description, branch, min_cgpa, req_skills, deadline = job
                    with st.container(border=True):
                        st.markdown(f"### {role} — {company}")
                        st.write(description or "No description provided.")
                        st.write(f"Eligible branch: {branch}")
                        st.write(f"Minimum CGPA: {min_cgpa}")
                        st.write(f"Required skills: {req_skills or 'Not specified'}")
                        st.write(f"Deadline: {deadline}")

                        eligible = is_eligible(student, job)
                        if eligible:
                            st.success("You meet the branch, CGPA and deadline criteria.")
                        else:
                            st.warning("You do not currently meet all eligibility criteria.")
                        if st.button("Apply", key=f"apply_{job_id}", disabled=not eligible):
                            ok, message = apply_for_job(user["username"], job_id)
                            if ok:
                                st.success(message)
                            else:
                                st.warning(message)
            else:
                st.info("No job opportunities available at the moment.")

        with student_tabs[3]:
            st.subheader("My Applications")
            my_apps = get_student_applications(user["username"])
            if my_apps:
                st.dataframe(
                    [{
                        "Company": a[1], "Role": a[2], "Applied on": a[3],
                        "Status": a[4], "Deadline": a[5]
                    } for a in my_apps],
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("You have not applied for any jobs.")

        with student_tabs[4]:
            st.subheader("Skill Matching")
            st.write("Compare the skills in your profile with the skills requested by a company.")
            jobs = get_jobs()
            if jobs:
                selected_job_id = st.selectbox(
                    "Select a job",
                    [j[0] for j in jobs],
                    format_func=lambda x: next(
                        f"{j[1]} — {j[2]}" for j in jobs if j[0] == x
                    )
                )
                selected_job = next(j for j in jobs if j[0] == selected_job_id)
                percentage, matched, missing = skill_match(
                    student["skills"] or "", selected_job[6] or ""
                )
                st.metric("Skill match", f"{percentage}%")
                st.write("**Matching skills:** " + (", ".join(matched) if matched else "None yet"))
                st.write("**Skills you can learn:** " + (", ".join(missing) if missing else "No missing listed skills"))
                st.caption("This is a basic keyword-overlap recommendation, not a trained machine-learning model.")
            else:
                st.info("Skill matching will appear after the admin adds job opportunities.")

        with student_tabs[5]:
            st.subheader("Consent Form")
            st.write(
                "I agree that my placement profile and application information "
                "may be used by the placement department for campus recruitment activities."
            )
            st.write("Latest consent status: " +
                     ("Accepted" if consent_status(user["username"]) else "Not accepted"))
            consent_choice = st.checkbox(
                "I have read and agree to the statement above.",
                key="consent_checkbox"
            )
            if st.button("Submit Consent"):
                save_consent(user["username"], consent_choice)
                st.success("Consent response saved.")
                st.rerun()

st.divider()
st.caption("Academic prototype. Use sample data for demonstrations; do not enter sensitive personal information.")
