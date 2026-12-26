import streamlit as st
import sqlite3
import hashlib
import secrets
from datetime import date

st.set_page_config(
    page_title="Smart Placement Tracker",
    page_icon="🎓",
    layout="wide"
)

DB = "placement.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def connect():
    return sqlite3.connect(DB)


def setup():
    con = connect()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        username TEXT UNIQUE,
        password TEXT,
        salt TEXT,
        branch TEXT DEFAULT '',
        semester TEXT DEFAULT '',
        cgpa REAL DEFAULT 0,
        skills TEXT DEFAULT ''
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS jobs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT,
        role TEXT,
        skills TEXT,
        deadline TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS applications(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        job_id INTEGER,
        status TEXT DEFAULT 'Applied'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS deadlines(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT,
        role TEXT,
        deadline TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    default_password = hashlib.sha256(
        b"Admin@123"
    ).hexdigest()

    cur.execute(
        "INSERT OR IGNORE INTO settings VALUES (?,?)",
        ("admin_password", default_password)
    )

    con.commit()
    con.close()


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()


setup()


# ==========================================
# SESSION SETTINGS
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "admin" not in st.session_state:
    st.session_state.admin = False


# ==========================================
# APPLICATION TITLE
# ==========================================

st.title("🎓 AI-Powered Smart Placement Tracker")

st.caption(
    "A student-friendly campus placement management system"
)


# ==========================================
# LOGIN AND REGISTRATION
# ==========================================

if not st.session_state.logged_in:

    login_tab, register_tab, admin_tab = st.tabs(
        ["Student Login", "Register", "Admin Login"]
    )

    # STUDENT LOGIN

    with login_tab:

        st.subheader("Student Login")

        username = st.text_input(
            "Username",
            key="login_user"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_pass"
        )

        if st.button("Login"):

            con = connect()

            user = con.execute(
                "SELECT password,salt FROM users WHERE username=?",
                (username,)
            ).fetchone()

            con.close()

            if user and hash_password(password, user[1]) == user[0]:

                st.session_state.logged_in = True
                st.session_state.username = username

                st.rerun()

            else:
                st.error("Incorrect username or password.")

    # STUDENT REGISTRATION

    with register_tab:

        st.subheader("Create Student Account")

        name = st.text_input("Full Name")

        new_user = st.text_input("Create Username")

        new_pass = st.text_input(
            "Create Password",
            type="password"
        )

        confirm = st.text_input(
            "Confirm Password",
            type="password"
        )

        if st.button("Register"):

            if not name or not new_user or not new_pass:

                st.error("Please fill all fields.")

            elif new_pass != confirm:

                st.error("Passwords do not match.")

            elif len(new_pass) < 6:

                st.error(
                    "Password must have at least 6 characters."
                )

            else:

                salt = secrets.token_hex(16)

                hashed = hash_password(new_pass, salt)

                try:

                    con = connect()

                    con.execute(
                        """
                        INSERT INTO users
                        (name,username,password,salt)
                        VALUES (?,?,?,?)
                        """,
                        (name, new_user, hashed, salt)
                    )

                    con.commit()
                    con.close()

                    st.success(
                        "Registration successful! Please log in."
                    )

                except sqlite3.IntegrityError:

                    st.error("Username already exists.")

    # ADMIN LOGIN

    with admin_tab:

        st.subheader("Administrator Login")

        admin_password = st.text_input(
            "Admin Password",
            type="password"
        )

        if st.button("Admin Login"):

            con = connect()

            saved = con.execute(
                "SELECT value FROM settings WHERE key=?",
                ("admin_password",)
            ).fetchone()

            con.close()

            if saved and hashlib.sha256(
                admin_password.encode()
            ).hexdigest() == saved[0]:

                st.session_state.logged_in = True
                st.session_state.admin = True

                st.rerun()

            else:

                st.error("Incorrect admin password.")

    st.stop()


# ==========================================
# STUDENT DASHBOARD
# ==========================================

if not st.session_state.admin:

    username = st.session_state.username

    st.sidebar.title("Student Menu")

    page = st.sidebar.radio(
        "Choose Section",
        [
            "Dashboard",
            "My Profile",
            "Job Opportunities",
            "My Applications",
            "Skill Matching",
            "Placement Deadlines"
        ]
    )

    if st.sidebar.button("Logout"):

        st.session_state.logged_in = False
        st.session_state.username = ""

        st.rerun()

    con = connect()

    # STUDENT DASHBOARD

    if page == "Dashboard":

        st.header("Student Dashboard")

        user = con.execute(
            """
            SELECT name,branch,semester,cgpa
            FROM users
            WHERE username=?
            """,
            (username,)
        ).fetchone()

        total = con.execute(
            """
            SELECT COUNT(*)
            FROM applications
            WHERE username=?
            """,
            (username,)
        ).fetchone()[0]

        st.write(
            "Welcome,",
            user[0] if user else username
        )

        a, b, c = st.columns(3)

        a.metric("Applications", total)

        b.metric(
            "Branch",
            user[1] or "Not added"
        )

        c.metric(
            "CGPA",
            user[3] or 0
        )

        st.info(
            "Use the menu to manage your placement activities."
        )

    # MY PROFILE

    elif page == "My Profile":

        st.header("My Student Profile")

        user = con.execute(
            """
            SELECT name,branch,semester,cgpa,skills
            FROM users
            WHERE username=?
            """,
            (username,)
        ).fetchone()

        with st.form("profile"):

            name = st.text_input(
                "Full Name",
                value=user[0] or ""
            )

            branch = st.text_input(
                "Branch",
                value=user[1] or ""
            )

            semester = st.text_input(
                "Semester",
                value=user[2] or ""
            )

            cgpa = st.number_input(
                "CGPA",
                0.0,
                10.0,
                float(user[3] or 0.0),
                step=0.1
            )

            skills = st.text_area(
                "Skills (separate using commas)",
                value=user[4] or ""
            )

            save = st.form_submit_button("Save Profile")

            if save:

                con.execute(
                    """
                    UPDATE users
                    SET name=?,branch=?,semester=?,cgpa=?,skills=?
                    WHERE username=?
                    """,
                    (
                        name,
                        branch,
                        semester,
                        cgpa,
                        skills,
                        username
                    )
                )

                con.commit()

                st.success("Profile saved successfully!")

    # JOB OPPORTUNITIES

    elif page == "Job Opportunities":

        st.header("Available Job Opportunities")

        jobs = con.execute(
            "SELECT * FROM jobs ORDER BY id DESC"
        ).fetchall()

        if not jobs:

            st.info("No jobs have been added yet.")

        for job in jobs:

            with st.container(border=True):

                st.subheader(job[1])

                st.write("Role:", job[2])

                st.write("Required Skills:", job[3])

                st.write("Deadline:", job[4])

                existing = con.execute(
                    """
                    SELECT id FROM applications
                    WHERE username=? AND job_id=?
                    """,
                    (username, job[0])
                ).fetchone()

                if existing:

                    st.info("You have already applied.")

                elif st.button(
                    "Apply Now",
                    key=f"apply{job[0]}"
                ):

                    con.execute(
                        """
                        INSERT INTO applications
                        (username,job_id)
                        VALUES (?,?)
                        """,
                        (username, job[0])
                    )

                    con.commit()

                    st.success("Application submitted!")

                    st.rerun()

    # MY APPLICATIONS

    elif page == "My Applications":

        st.header("My Job Applications")

        records = con.execute(
            """
            SELECT jobs.company,jobs.role,applications.status
            FROM applications
            JOIN jobs
            ON jobs.id=applications.job_id
            WHERE applications.username=?
            """,
            (username,)
        ).fetchall()

        if records:

            for record in records:

                st.write("**Company:**", record[0])

                st.write("**Role:**", record[1])

                st.write("**Status:**", record[2])

                st.divider()

        else:

            st.info(
                "You have not applied for any jobs."
            )

    # AI-BASED SKILL MATCHING

    elif page == "Skill Matching":

        st.header("AI-Based Job Recommendations")

        from sklearn.feature_extraction.text import TfidfVectorizer

        from sklearn.metrics.pairwise import cosine_similarity

        user = con.execute(
            """
            SELECT skills
            FROM users
            WHERE username=?
            """,
            (username,)
        ).fetchone()

        student_skills = {
            x.strip().lower()
            for x in (user[0] or "").split(",")
            if x.strip()
        }

        jobs = con.execute(
            "SELECT * FROM jobs"
        ).fetchall()

        if not jobs:

            st.info("No job opportunities available.")

        elif not student_skills:

            st.warning(
                "Add your skills in My Profile first."
            )

        else:

            student_text = " ".join(
                sorted(student_skills)
            )

            job_texts = [
                f"{job[2] or ''} {job[3] or ''}"
                for job in jobs
            ]

            documents = [student_text] + job_texts

            vectorizer = TfidfVectorizer(
                token_pattern=r"(?u)\b\w+\b"
            )

            matrix = vectorizer.fit_transform(documents)

            scores = cosine_similarity(
                matrix[0:1],
                matrix[1:]
            )[0]

            results = sorted(
                zip(jobs, scores),
                key=lambda item: item[1],
                reverse=True
            )

            st.subheader("Recommended Jobs")

            for job, score in results:

                required = {
                    x.strip().lower()
                    for x in (job[3] or "").split(",")
                    if x.strip()
                }

                matched = student_skills.intersection(
                    required
                )

                missing = required - student_skills

                with st.container(border=True):

                    st.subheader(job[1])

                    st.write("Role:", job[2])

                    st.write(
                        "AI Text Similarity:",
                        f"{score * 100:.1f}%"
                    )

                    st.write(
                        "Your matching skills:",
                        ", ".join(sorted(matched))
                        if matched else "None"
                    )

                    st.write(
                        "Skills you can learn:",
                        ", ".join(sorted(missing))
                        if missing else "None"
                    )

        st.caption(
            "This recommendation uses TF-IDF and cosine similarity. "
            "The percentage measures text similarity, not hiring probability."
        )

    # PLACEMENT DEADLINES

    elif page == "Placement Deadlines":

        st.header("Placement Deadlines")

        deadlines = con.execute(
            """
            SELECT * FROM deadlines
            ORDER BY deadline
            """
        ).fetchall()

        today = date.today()

        upcoming = 0
        overdue = 0

        for item in deadlines:

            try:

                deadline_date = date.fromisoformat(item[3])

                if deadline_date >= today:

                    upcoming += 1

                else:

                    overdue += 1

            except ValueError:

                pass

        a, b, c = st.columns(3)

        a.metric("Total Deadlines", len(deadlines))

        b.metric("Upcoming", upcoming)

        c.metric("Overdue", overdue)

        for item in deadlines:

            st.write("**Company:**", item[1])

            st.write("**Role:**", item[2])

            st.write("**Deadline:**", item[3])

            st.divider()

    con.close()


# ==========================================
# ADMIN DASHBOARD
# ==========================================

else:

    st.sidebar.title("Admin Panel")

    page = st.sidebar.radio(
        "Admin Menu",
        [
            "Admin Dashboard",
            "Manage Students",
            "Manage Jobs",
            "View Applications",
            "Manage Deadlines",
            "Change Admin Password"
        ]
    )

    if st.sidebar.button("Logout"):

        st.session_state.logged_in = False
        st.session_state.admin = False

        st.rerun()

    con = connect()

    # ADMIN DASHBOARD

    if page == "Admin Dashboard":

        st.header("Administrator Dashboard")

        students = con.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        jobs = con.execute(
            "SELECT COUNT(*) FROM jobs"
        ).fetchone()[0]

        applications = con.execute(
            "SELECT COUNT(*) FROM applications"
        ).fetchone()[0]

        deadlines = con.execute(
            "SELECT COUNT(*) FROM deadlines"
        ).fetchone()[0]

        a, b = st.columns(2)

        a.metric("Registered Students", students)

        b.metric("Job Opportunities", jobs)

        a, b = st.columns(2)

        a.metric("Applications", applications)

        b.metric("Placement Deadlines", deadlines)

        st.info(
            "Manage students, jobs, applications and deadlines here."
        )

    # MANAGE STUDENTS

    elif page == "Manage Students":

        st.header("Registered Students")

        students = con.execute(
            """
            SELECT name,username,branch,semester,cgpa,skills
            FROM users
            ORDER BY id DESC
            """
        ).fetchall()

        for student in students:

            with st.container(border=True):

                st.write("**Name:**", student[0])

                st.write("**Username:**", student[1])

                st.write("**Branch:**", student[2])

                st.write("**Semester:**", student[3])

                st.write("**CGPA:**", student[4])

                st.write("**Skills:**", student[5])

    # MANAGE JOBS

    elif page == "Manage Jobs":

        st.header("Manage Job Opportunities")

        with st.form("add_job"):

            company = st.text_input("Company Name")

            role = st.text_input("Job Role")

            skills = st.text_input(
                "Required Skills (comma separated)"
            )

            deadline = st.date_input(
                "Application Deadline"
            )

            add = st.form_submit_button("Add Job")

            if add:

                if company and role:

                    con.execute(
                        """
                        INSERT INTO jobs
                        (company,role,skills,deadline)
                        VALUES (?,?,?,?)
                        """,
                        (
                            company,
                            role,
                            skills,
                            str(deadline)
                        )
                    )

                    con.commit()

                    st.success("Job added successfully!")

                    st.rerun()

                else:

                    st.error("Enter company and role.")

        st.subheader("Existing Jobs")

        jobs = con.execute(
            "SELECT * FROM jobs"
        ).fetchall()

        for job in jobs:

            st.write(job[1], "-", job[2])

            if st.button(
                "Delete Job",
                key=f"deletejob{job[0]}"
            ):

                con.execute(
                    "DELETE FROM jobs WHERE id=?",
                    (job[0],)
                )

                con.execute(
                    "DELETE FROM applications WHERE job_id=?",
                    (job[0],)
                )

                con.commit()

                st.rerun()

    # VIEW APPLICATIONS

    elif page == "View Applications":

        st.header("Student Applications")

        records = con.execute(
            """
            SELECT applications.id,users.name,
            users.username,jobs.company,jobs.role,
            applications.status
            FROM applications
            JOIN users
            ON users.username=applications.username
            JOIN jobs
            ON jobs.id=applications.job_id
            ORDER BY applications.id DESC
            """
        ).fetchall()

        for record in records:

            with st.container(border=True):

                st.write("**Student:**", record[1])

                st.write("**Username:**", record[2])

                st.write("**Company:**", record[3])

                st.write("**Role:**", record[4])

                statuses = [
                    "Applied",
                    "Shortlisted",
                    "Selected",
                    "Rejected"
                ]

                current_status = (
                    record[5]
                    if record[5] in statuses
                    else "Applied"
                )

                status = st.selectbox(
                    "Application Status",
                    statuses,
                    index=statuses.index(current_status),
                    key=f"status{record[0]}"
                )

                if st.button(
                    "Update Status",
                    key=f"update{record[0]}"
                ):

                    con.execute(
                        """
                        UPDATE applications
                        SET status=?
                        WHERE id=?
                        """,
                        (status, record[0])
                    )

                    con.commit()

                    st.success("Status updated!")

                    st.rerun()

    # MANAGE DEADLINES

    elif page == "Manage Deadlines":

        st.header("Manage Placement Deadlines")

        with st.form("add_deadline"):

            company = st.text_input("Company")

            role = st.text_input("Role")

            deadline = st.date_input("Deadline")

            add = st.form_submit_button("Add Deadline")

            if add:

                if company and role:

                    con.execute(
                        """
                        INSERT INTO deadlines
                        (company,role,deadline)
                        VALUES (?,?,?)
                        """,
                        (
                            company,
                            role,
                            str(deadline)
                        )
                    )

                    con.commit()

                    st.success("Deadline added!")

                    st.rerun()

                else:

                    st.error("Enter company and role.")

        st.subheader("Existing Deadlines")

        records = con.execute(
            "SELECT * FROM deadlines"
        ).fetchall()

        for item in records:

            st.write(
                item[1],
                "-",
                item[2],
                "-",
                item[3]
            )

            if st.button(
                "Delete Deadline",
                key=f"deldeadline{item[0]}"
            ):

                con.execute(
                    "DELETE FROM deadlines WHERE id=?",
                    (item[0],)
                )

                con.commit()

                st.rerun()

    # CHANGE ADMIN PASSWORD

    elif page == "Change Admin Password":

        st.header("Change Admin Password")

        old = st.text_input(
            "Current Password",
            type="password"
        )

        new = st.text_input(
            "New Password",
            type="password"
        )

        confirm = st.text_input(
            "Confirm New Password",
            type="password"
        )

        if st.button("Change Password"):

            saved = con.execute(
                "SELECT value FROM settings WHERE key=?",
                ("admin_password",)
            ).fetchone()

            if hashlib.sha256(
                old.encode()
            ).hexdigest() != saved[0]:

                st.error("Incorrect current password.")

            elif len(new) < 8:

                st.error(
                    "New password must have at least 8 characters."
                )

            elif new != confirm:

                st.error("Passwords do not match.")

            else:

                hashed = hashlib.sha256(
                    new.encode()
                ).hexdigest()

                con.execute(
                    """
                    UPDATE settings
                    SET value=?
                    WHERE key=?
                    """,
                    (hashed, "admin_password")
                )

                con.commit()

                st.success(
                    "Admin password changed successfully!"
                )

    con.close()
