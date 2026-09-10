from flask import Flask, render_template, request, redirect, session
import mysql.connector
import os

app = Flask(__name__)

# =========================================================
# FLASK SECRET KEY
# =========================================================

app.secret_key = os.getenv(
    "SECRET_KEY",
    "college_event_management_local_key"
)


# =========================================================
# MYSQL DATABASE CONNECTION
# =========================================================

db = mysql.connector.connect(
    host=os.getenv("MYSQLHOST", "localhost"),
    port=int(os.getenv("MYSQLPORT", "3306")),
    user=os.getenv("MYSQLUSER", "root"),
    password=os.getenv("MYSQLPASSWORD"),
    database=os.getenv("MYSQLDATABASE", "college_event_db"),
    auth_plugin="caching_sha2_password",
    use_pure=True
)


# =========================================================
# USER LOGIN CHECK
# =========================================================

def is_user_logged_in():
    return "user_id" in session


# =========================================================
# ADMIN LOGIN CHECK
# =========================================================

def is_admin_logged_in():
    return "admin_id" in session


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================================
# USER LOGIN
# =========================================================

@app.route("/user_login", methods=["GET", "POST"])
def user_login():

    if is_user_logged_in():
        return redirect("/")

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        cursor = db.cursor()

        query = """
        SELECT user_id, username
        FROM user_accounts
        WHERE username = %s AND password = %s
        """

        cursor.execute(query, (username, password))

        user = cursor.fetchone()

        cursor.close()

        if user:

            session["user_id"] = user[0]
            session["username"] = user[1]

            return redirect("/")

        return render_template(
            "user_login.html",
            error="Invalid username or password."
        )

    return render_template("user_login.html")


# =========================================================
# USER LOGOUT
# =========================================================

@app.route("/user_logout")
def user_logout():

    session.pop("user_id", None)
    session.pop("username", None)

    return redirect("/user_login")


# =========================================================
# STUDENT REGISTRATION
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if not is_user_logged_in():
        return redirect("/user_login")

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        course = request.form["course"]
        semester = request.form["semester"]

        cursor = db.cursor()

        query = """
        INSERT INTO students
        (name, email, phone, course, semester)
        VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (name, email, phone, course, semester)
        )

        db.commit()
        cursor.close()

        return redirect("/students")

    return render_template("register.html")


# =========================================================
# VIEW EVENTS
# =========================================================

@app.route("/events")
def events():

    cursor = db.cursor()

    cursor.execute(
        "SELECT * FROM events ORDER BY event_date ASC"
    )

    events_data = cursor.fetchall()

    cursor.close()

    return render_template(
        "events.html",
        events=events_data
    )


# =========================================================
# EVENT REGISTRATION
# =========================================================

@app.route("/event_register/<int:event_id>", methods=["GET", "POST"])
def event_register(event_id):

    if not is_user_logged_in():
        return redirect("/user_login")

    cursor = db.cursor()

    cursor.execute(
        "SELECT * FROM events WHERE event_id = %s",
        (event_id,)
    )

    event = cursor.fetchone()

    if event is None:

        cursor.close()

        return "Event not found."

    if request.method == "POST":

        student_id = request.form["student_id"]

        # Check student
        cursor.execute(
            """
            SELECT *
            FROM students
            WHERE student_id = %s
            """,
            (student_id,)
        )

        student = cursor.fetchone()

        if student is None:

            cursor.close()

            return "Student ID not found. Please register the student first."

        # Check duplicate registration
        cursor.execute(
            """
            SELECT *
            FROM registrations
            WHERE student_id = %s
            AND event_id = %s
            """,
            (student_id, event_id)
        )

        existing = cursor.fetchone()

        if existing:

            cursor.close()

            return "You are already registered for this event."

        # Insert registration
        cursor.execute(
            """
            INSERT INTO registrations
            (student_id, event_id)
            VALUES (%s, %s)
            """,
            (student_id, event_id)
        )

        db.commit()
        cursor.close()

        return redirect("/registrations")

    cursor.close()

    return render_template(
        "event_register.html",
        event=event
    )


# =========================================================
# VIEW EVENT REGISTRATIONS
# =========================================================

@app.route("/registrations")
def registrations():

    if not is_user_logged_in() and not is_admin_logged_in():
        return redirect("/user_login")

    cursor = db.cursor()

    query = """
    SELECT
        registrations.registration_id,
        students.student_id,
        students.name,
        students.email,
        events.event_name,
        events.event_date,
        events.venue
    FROM registrations
    JOIN students
        ON registrations.student_id = students.student_id
    JOIN events
        ON registrations.event_id = events.event_id
    ORDER BY registrations.registration_id DESC
    """

    cursor.execute(query)

    registrations_data = cursor.fetchall()

    cursor.close()

    return render_template(
        "registrations.html",
        registrations=registrations_data
    )


# =========================================================
# VIEW STUDENTS
# =========================================================

@app.route("/students")
def students():

    if not is_user_logged_in() and not is_admin_logged_in():
        return redirect("/user_login")

    cursor = db.cursor()

    cursor.execute(
        "SELECT * FROM students ORDER BY student_id DESC"
    )

    students_data = cursor.fetchall()

    cursor.close()

    return render_template(
        "students.html",
        students=students_data
    )


# =========================================================
# EDIT STUDENT
# =========================================================

@app.route("/edit_student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):

    if not is_admin_logged_in():
        return redirect("/admin")

    cursor = db.cursor()

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        course = request.form["course"]
        semester = request.form["semester"]

        query = """
        UPDATE students
        SET
            name = %s,
            email = %s,
            phone = %s,
            course = %s,
            semester = %s
        WHERE student_id = %s
        """

        cursor.execute(
            query,
            (
                name,
                email,
                phone,
                course,
                semester,
                student_id
            )
        )

        db.commit()
        cursor.close()

        return redirect("/students")

    cursor.execute(
        "SELECT * FROM students WHERE student_id = %s",
        (student_id,)
    )

    student = cursor.fetchone()

    cursor.close()

    if student is None:
        return "Student not found."

    return render_template(
        "edit_student.html",
        student=student
    )


# =========================================================
# DELETE STUDENT
# =========================================================

@app.route("/delete_student/<int:student_id>")
def delete_student(student_id):

    if not is_admin_logged_in():
        return redirect("/admin")

    cursor = db.cursor()

    try:

        # Delete registrations first
        cursor.execute(
            """
            DELETE FROM registrations
            WHERE student_id = %s
            """,
            (student_id,)
        )

        # Delete student
        cursor.execute(
            """
            DELETE FROM students
            WHERE student_id = %s
            """,
            (student_id,)
        )

        db.commit()

    except Exception as e:

        db.rollback()
        cursor.close()

        return "Error deleting student: " + str(e)

    cursor.close()

    return redirect("/students")


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route("/admin", methods=["GET", "POST"])
def admin_login():

    if is_admin_logged_in():
        return redirect("/dashboard")

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        cursor = db.cursor()

        query = """
        SELECT *
        FROM admins
        WHERE username = %s
        AND password = %s
        """

        cursor.execute(
            query,
            (username, password)
        )

        admin = cursor.fetchone()

        cursor.close()

        if admin:

            session["admin_id"] = admin[0]
            session["admin_username"] = username

            return redirect("/dashboard")

        return render_template(
            "login.html",
            error="Invalid admin username or password."
        )

    return render_template("login.html")


# =========================================================
# ADMIN LOGOUT
# =========================================================

@app.route("/admin_logout")
def admin_logout():

    session.pop("admin_id", None)
    session.pop("admin_username", None)

    return redirect("/admin")


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if not is_admin_logged_in():
        return redirect("/admin")

    cursor = db.cursor()

    # Total students
    cursor.execute(
        "SELECT COUNT(*) FROM students"
    )

    total_students = cursor.fetchone()[0]

    # Total events
    cursor.execute(
        "SELECT COUNT(*) FROM events"
    )

    total_events = cursor.fetchone()[0]

    # Total registrations
    cursor.execute(
        "SELECT COUNT(*) FROM registrations"
    )

    total_registrations = cursor.fetchone()[0]

    cursor.close()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_events=total_events,
        total_registrations=total_registrations
    )


# =========================================================
# ADD EVENT
# =========================================================

@app.route("/add_event", methods=["GET", "POST"])
def add_event():

    if not is_admin_logged_in():
        return redirect("/admin")

    if request.method == "POST":

        event_name = request.form["event_name"]
        event_date = request.form["event_date"]
        venue = request.form["venue"]
        description = request.form["description"]

        cursor = db.cursor()

        query = """
        INSERT INTO events
        (event_name, event_date, venue, description)
        VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (
                event_name,
                event_date,
                venue,
                description
            )
        )

        db.commit()
        cursor.close()

        return redirect("/events")

    return render_template("add_event.html")


# =========================================================
# EDIT EVENT
# =========================================================

@app.route("/edit_event/<int:event_id>", methods=["GET", "POST"])
def edit_event(event_id):

    if not is_admin_logged_in():
        return redirect("/admin")

    cursor = db.cursor()

    if request.method == "POST":

        event_name = request.form["event_name"]
        event_date = request.form["event_date"]
        venue = request.form["venue"]
        description = request.form["description"]

        query = """
        UPDATE events
        SET
            event_name = %s,
            event_date = %s,
            venue = %s,
            description = %s
        WHERE event_id = %s
        """

        cursor.execute(
            query,
            (
                event_name,
                event_date,
                venue,
                description,
                event_id
            )
        )

        db.commit()
        cursor.close()

        return redirect("/events")

    cursor.execute(
        "SELECT * FROM events WHERE event_id = %s",
        (event_id,)
    )

    event = cursor.fetchone()

    cursor.close()

    if event is None:
        return "Event not found."

    return render_template(
        "edit_event.html",
        event=event
    )


# =========================================================
# DELETE EVENT
# =========================================================

@app.route("/delete_event/<int:event_id>")
def delete_event(event_id):

    if not is_admin_logged_in():
        return redirect("/admin")

    cursor = db.cursor()

    try:

        # Delete registrations first
        cursor.execute(
            """
            DELETE FROM registrations
            WHERE event_id = %s
            """,
            (event_id,)
        )

        # Delete event
        cursor.execute(
            """
            DELETE FROM events
            WHERE event_id = %s
            """,
            (event_id,)
        )

        db.commit()

    except Exception as e:

        db.rollback()
        cursor.close()

        return "Error deleting event: " + str(e)

    cursor.close()

    return redirect("/events")


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )