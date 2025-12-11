import re

from flask import Flask, render_template, redirect, session, request, jsonify
import pymysql
import os
from datetime import datetime, timedelta

from google import genai

conn = pymysql.connect(host="localhost", user="root",password="MySql@0028",db="Lisa_Chatbot")
cursor =conn.cursor()

# -------------------------
try:
    client = genai.Client(api_key="AIzaSyAN6y4-hcxDB5fHFJfslkKDYc-gKfYW1Jc")  # Replace with your key
except Exception as e:
    print(f"Error initializing Gemini client: {e}")
    client = None  # Set client to None if initialization fails

# Optional: start a global chat session (or per user session)
chat_session = client.chats.create(model="gemini-2.5-flash") if client else None


app = Flask(__name__)
APP_ROOT=os.path.dirname(os.path.abspath(__file__))
BOOKS_PROFILES_PATH=APP_ROOT + "./static/books"
app.secret_key="doctor"

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
APP_ROOT = APP_ROOT + "/static"
UPLOAD_REPORTS_PATH=APP_ROOT + "/static/reports"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/admin_login")
def admin_login():
    return render_template("admin_login.html")


@app.route("/admin_login_action",methods=['post'])
def admin_login_action():
    Username = request.form.get("Username")
    Password = request.form.get("Password")
    if Username != 'admin':
        return render_template("msg.html", msg="Invalid  Username  ("+str(Username)+") ", color='text-danger')
    elif Password != 'admin':
        return render_template("msg.html", msg="Invalid  Password", color='text-danger')
    if Username == 'admin' and Password:
        session['role'] = 'admin'
        return render_template("admin_home.html")


@app.route("/admin_home")
def admin_home():
    cursor.execute("SELECT specialization_id, specialization FROM specialization")
    specializations = cursor.fetchall()
    return render_template("admin_home.html",specializations=specializations)



@app.route("/admin/search_appointments", methods=["POST"])
def search_appointments():
    data = request.json

    from_date = data.get("from_date")
    to_date = data.get("to_date")
    doctor_name = data.get("doctor_name", "").strip()
    specialization_id = data.get("specialization_id", "")
    sort_order = data.get("sort_order", "DESC")  # DESC = latest first

    if not from_date or not to_date:
        return {"error": "from_date and to_date are required."}

    query = """
        SELECT 
            a.appointment_id,
            a.purpose,
            a.appointment_date,
            a.status,
            u.name AS patient_name,
            d.name AS doctor_name,
            s.specialization
        FROM appointments a
        INNER JOIN users u ON a.user_id = u.user_id
        INNER JOIN slots sl ON a.slot_id = sl.slot_id
        INNER JOIN doctor_timings dt ON sl.doctor_timing_id = dt.doctor_timing_id
        INNER JOIN doctors d ON dt.doctor_id = d.doctor_id
        INNER JOIN specialization s ON d.specialization_id = s.specialization_id
        WHERE a.appointment_date BETWEEN %s AND %s
    """

    params = [from_date, to_date]

    # Filter by doctor name
    if doctor_name:
        query += " AND d.name LIKE %s"
        params.append(f"%{doctor_name}%")

    # Filter by specialization
    if specialization_id:
        query += " AND s.specialization_id = %s"
        params.append(specialization_id)

    # Sorting
    if sort_order.upper() == "ASC":
        query += " ORDER BY a.appointment_date ASC"
    else:
        query += " ORDER BY a.appointment_date DESC"

    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()

    result = []
    for r in rows:
        result.append({
            "appointment_id": r[0],
            "purpose": r[1],
            "appointment_date": r[2],
            "status": r[3],
            "patient_name": r[4],
            "doctor_name": r[5],
            "specialization": r[6],
        })

    return {
        "total_appointments": len(result),
        "appointments": result
    }



@app.route("/user_login")
def user_login():

    return render_template("user_login.html")


@app.route("/user_registration")
def user_registration():
    return render_template("user_registration.html")


@app.route("/user_registration_action",methods=['post'])
def user_registration_action():
    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    phone = request.form.get("phone")
    gender = request.form.get("gender")
    address = request.form.get("address")
    bloodGroup = request.form.get("bloodGroup")
    age = request.form.get("age")
    try:
        cursor.execute("insert into users(name,email,phone,bloodGroup,password,gender,age,address) values('" + str(
                name) + "','" + str(email) + "','" + str(phone) + "','" + str(bloodGroup) + "','" + str(
                password) + "','" + str(gender) + "','" + str(age) + "','" + str(
                address) + "')")
        conn.commit()
        return render_template("msg.html", msg="User Registered Successfully", color='text-success')
    except Exception as e:
        print(e)
        return render_template("msg.html", msg="Something Went Wrong", color='text-danger')



@app.route("/user_login_action",methods=['post'])
def user_login_action():
    email = request.form.get("email")
    password = request.form.get("password")
    a = cursor.execute("select * from users where email='" + str(email) + "' and password='" + str(password) + "'")
    details = cursor.fetchall()
    if a > 0:
        user = details[0]
        session['user_id'] = user[0]
        session['role'] = 'user'
        return redirect('user_home')
    else:
        return render_template("msg.html", msg='Invalid login details', color="text-danger")



@app.route("/user_home")
def user_home():
    return render_template("user_home.html")

@app.route("/doctor_login")
def doctor_login():
    return render_template("doctor_login.html")


@app.route("/doctor_registration")
def doctor_registration():
    cursor.execute("select * from specialization")
    specializations = cursor.fetchall()
    return render_template("doctor_registration.html",specializations=specializations)


@app.route("/doctor_registration_action",methods=['post'])
def doctor_registration_action():
    specialization_id = request.form.get("specialization_id")
    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    picture = request.files['picture']
    path = APP_ROOT + "/DoctorPictures/" + picture.filename
    picture.save(path)
    phone = request.form.get("phone")
    qualification = request.form.get("qualification")
    experience = request.form.get("experience")
    about = request.form.get("about")
    address = request.form.get("address")
    a = cursor.execute("select * from doctors where email='" + str(email) + "'")
    conn.commit()
    count = cursor.execute("select * from doctors where phone='" + str(phone) + "'")
    conn.commit()
    print(a)
    if a > 0:
        return render_template("msg.html", msg="Email " + str(email) + " Exists", color='text-danger')
    elif count > 0:
        return render_template("msg.html", msg="Phone Number " + str(phone) + " Exists", color='text-danger')

    try:
        cursor.execute("""
                INSERT INTO doctors
                (name, email, phone, picture, password, qualification, address, experience, about, specialization_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
        name, email, phone, picture.filename, password, qualification, address, experience, about, specialization_id))
        conn.commit()
        return render_template("msg.html", msg="Doctor Registered Successfully", color='text-success')
    except Exception as e:
        print("Error:", e)
        return render_template("msg.html", msg="Something Went Wrong", color='text-danger')




@app.route("/doctor_login_action",methods=['post'])
def doctor_login_action():
    email = request.form.get("email")
    password = request.form.get("password")
    a = cursor.execute("select * from doctors where email='" + str(email) + "' and password='" + str(password) + "'")
    details = cursor.fetchall()
    if a > 0:
        doctor = details[0]
        session['doctor_id'] = doctor[0]
        session['role'] = 'doctor'
        return redirect('doctor_home')
    else:
        return render_template("msg.html", msg='Invalid login details', color="text-danger")


@app.route("/doctor_home")
def doctor_home():
    cursor.execute("select * from doctors where doctor_id='"+str(session['doctor_id'])+"'")
    doctor = cursor.fetchall()
    return render_template("doctor_home.html",doctor = doctor[0])


def get_specialization_by_specialization_id(specialization_id):
    cursor.execute("select * from specialization where specialization_id='"+str(specialization_id)+"'")
    specializations=cursor.fetchall()
    return specializations[0]


@app.route("/add_specializations")
def add_specializations():
    cursor.execute("select * from specialization")
    specializations =cursor.fetchall()
    return render_template("add_specializations.html",specializations=specializations)


@app.route("/add_specialization_action", methods=["post"])
def add_specialization_action():
    specialization=request.form.get("specialization")
    count=cursor.execute("select * from specialization where specialization='"+str(specialization)+"'")
    if count >0:
        return redirect("add_specializations?message=duplicate specialization")
    cursor.execute("insert into specialization(specialization) value('"+str(specialization)+"')")
    conn.commit()
    return redirect("add_specializations?message=Location Add Successfully")


@app.route("/add_timings")
def add_timings():
    return render_template("add_timings.html")


@app.route("/add_timings_action",methods=['post'])
def add_timings_action():
    week_days = []
    for week_day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
        week_day = request.form.get(week_day)
        if week_day is not None :
             week_days.append(week_day)
    fromTime = request.form.get("fromTime")
    toTime = request.form.get("toTime")
    today = datetime.today().strftime("%Y-%m-%d %H:%M:%S")
    today = datetime.today().strftime('%Y-%m-%d')
    new_from_time = str(today) + " " + (fromTime)
    new_to_time = str(today) + " " + (toTime)
    new_from_time = datetime.today().strptime(new_from_time, "%Y-%m-%d %H:%M")
    new_to_time = datetime.today().strptime(new_to_time, "%Y-%m-%d %H:%M")
    cursor.execute("select * from doctor_timings where doctor_id='"+str(session['doctor_id'])+"' ")
    doctor_timings = cursor.fetchall()
    for doctor_timing in doctor_timings:
        old_from_time = doctor_timing[2]
        old_to_time = doctor_timing[3]
        today = datetime.today().strftime("%Y-%m-%d %H:%M:%S")
        today = datetime.today().strftime('%Y-%m-%d')
        old_from_time = str(today) + " " + (old_from_time)
        old_to_time = str(today) + " " + (old_to_time)
        old_from_time = datetime.today().strptime(old_from_time, "%Y-%m-%d %H:%M")
        old_to_time = datetime.today().strptime(old_to_time, "%Y-%m-%d %H:%M")
        for day in week_days:
            if(day == doctor_timing[1]):
                if (old_from_time >= new_from_time and old_from_time <= new_to_time) and (
                        old_to_time >= new_from_time and old_to_time >= new_to_time):
                    return render_template("message1.html", message='Time Conflict occurred for this doctor.', color='text-danger')
                elif (old_from_time <= new_from_time and old_from_time <= new_to_time) and (
                        old_to_time >= new_from_time and old_to_time <= new_to_time):
                    return render_template("message1.html", message='Time Conflict occurred for this doctor.', color='text-danger')
                elif (old_from_time <= new_from_time and old_from_time <= new_to_time) and (
                        old_to_time >= new_from_time and old_to_time >= new_to_time):
                    return render_template("message1.html", message='Time Conflict occurred for this doctor.', color='text-danger')
                elif (old_from_time >= new_from_time and old_from_time <= new_to_time) and (
                        old_to_time >= new_from_time and old_to_time <= new_to_time):
                    return render_template("message1.html", message='Time Conflict occurred for this doctor.', color='text-danger')
    for day in week_days:
        cursor.execute("insert into doctor_timings(day,fromTime,toTime,doctor_id) values('"+str(day)+"','"+str(fromTime)+"','"+str(toTime)+"','"+str(session['doctor_id'])+"')")
        conn.commit()
    return render_template("message1.html",message='Timings Added Successfully',color='text-primary')

#
# @app.route("/view_doctor_timings")
# def view_doctor_timings():
#     query = ""
#     query = "select * from doctor_timings where doctor_id='"+str(session['doctor_id'])+"' "
#     cursor.execute(query)
#     doctor_timings = cursor.fetchall()
#     print(doctor_timings)
#     return render_template("view_doctor_timings.html")

#
# @app.route("/add_slots",methods=['post'])
# def add_slots():
#     cursor.execute("select * from doctor_timings")
#     doctor_timings = cursor.fetchall()
#     return render_template("add_slots.html",doctor_timings=doctor_timings)
#
#
#
# @app.route("/add_slots_action",methods=['post'])
# def add_slots_action():
#     doctor_timing_id = request.form.get("doctor_timing_id")
#     cursor.execute("select * from doctor_timings where doctor_id='" + str(session['doctor_id']) + "' ")
#     conn.commit()
#     results = cursor.fetchall()
#     for result in results:
#         FromTime = result[2]
#         ToTime = result[3]
#         dd = datetime.date(datetime.now())
#         dd2 = datetime.date(datetime.now())
#         date = str(dd) + " " + (FromTime)
#         date2 = str(dd2) + " " + (ToTime)
#         dt = datetime.strptime(date, '%Y-%m-%d %H:%M')
#         dt2 = datetime.strptime(date2, '%Y-%m-%d %H:%M')
#         slot_number = 0
#         while dt < dt2:
#             from_dt = dt
#             to_dt = from_dt + timedelta(minutes=20)
#             dt = to_dt
#             fromTime = from_dt.strftime('%H:%M')
#             toTime = to_dt.strftime('%H:%M')
#             slot_number = slot_number + 1
#             cursor.execute("insert into slots(fromTime,toTime,slot_number,day,doctor_timing_id) values('"+str(fromTime)+"','"+str(toTime)+"','"+str(slot_number)+"','"+str(result[1])+"','"+str(result[0])+"')")
#             conn.commit()
#     return render_template("msg.html",msg='Doctor Request Accepted',color='text-success')

@app.route("/add_slots")
def add_slots():
    doctor_id = session.get("doctor_id")
    cursor.execute("SELECT doctor_timing_id, day, fromTime, toTime FROM doctor_timings WHERE doctor_id=%s", (doctor_id,))
    doctor_timings = cursor.fetchall()

    # Fetch existing slots
    cursor.execute("""
        SELECT s.slot_id, s.fromTime, s.toTime, s.slot_number, d.day
        FROM slots s 
        JOIN doctor_timings d ON s.doctor_timing_id = d.doctor_timing_id
        WHERE d.doctor_id = %s
        ORDER BY d.day, s.fromTime
    """, (doctor_id,))
    slots = cursor.fetchall()

    return render_template("add_slots.html", doctor_timings=doctor_timings, slots=slots)
@app.route("/add_slots_action", methods=['POST'])
def add_slots_action():
    doctor_id = session.get("doctor_id")
    doctor_timing_id = request.form.get("doctor_timing_id")
    fromTime = request.form.get("fromTime")
    toTime = request.form.get("toTime")
    slot_number = request.form.get("slot_number")

    try:
        # Fetch the timing info (day, available fromTime/toTime) for validation
        cursor.execute("SELECT day, fromTime, toTime FROM doctor_timings WHERE doctor_timing_id=%s AND doctor_id=%s",
                       (doctor_timing_id, doctor_id))
        timing = cursor.fetchone()

        if not timing:
            return render_template("message1.html", message="Invalid timing selected", color="text-danger")

        day, available_from, available_to = timing

        # Step 0: Check if slot is within available timing
        if fromTime < available_from or toTime > available_to:
            return render_template("message1.html",
                                   message=f"Slot must be within your available timing ({available_from} - {available_to})",
                                   color="text-danger")

        # Step 1: Check for slot time conflicts (overlaps)
        cursor.execute("""
            SELECT * FROM slots
            WHERE doctor_timing_id = %s
            AND (
                (fromTime <= %s AND toTime > %s)
                OR (fromTime < %s AND toTime >= %s)
                OR (fromTime >= %s AND toTime <= %s)
            )
        """, (doctor_timing_id, fromTime, fromTime, toTime, toTime, fromTime, toTime))
        conflict_slot = cursor.fetchone()

        if conflict_slot:
            return render_template("message1.html", message="Slot timing conflicts with an existing slot!", color="text-danger")

        # Step 2: Check for duplicate slot number for the same timing
        cursor.execute("""
            SELECT * FROM slots 
            WHERE doctor_timing_id = %s AND slot_number = %s
        """, (doctor_timing_id, slot_number))
        duplicate_slot = cursor.fetchone()

        if duplicate_slot:
            return render_template("message1.html", message="Slot number already exists for this day!", color="text-danger")

        # Step 3: Insert the slot if all validations pass
        cursor.execute("""
            INSERT INTO slots (fromTime, toTime, slot_number, day, doctor_timing_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (fromTime, toTime, slot_number, day, doctor_timing_id))
        conn.commit()

        return render_template("message1.html", message="Slot Added Successfully", color="text-success")

    except Exception as e:
        print("Slot Error:", e)
        return render_template("message1.html", message="Something Went Wrong", color="text-danger")



@app.template_filter('datetimeformat')
def datetimeformat(value):
    """Converts 24-hour time string (e.g. '14:30') to 12-hour with AM/PM."""
    try:
        t = datetime.strptime(value, "%H:%M")
        return t.strftime("%I:%M %p")  # e.g., 02:30 PM
    except Exception:
        return value

@app.route("/logout")
def logout():
    session.clear()
    return render_template("index.html")


@app.route("/doctors")
def doctors():
    cursor.execute("""
        SELECT d.doctor_id, d.name, d.qualification, d.experience, s.specialization,d.picture
        FROM doctors d
        LEFT JOIN specialization s ON d.specialization_id = s.specialization_id
    """)
    doctors_list = cursor.fetchall()
    return render_template("user_doctors.html", doctors=doctors_list,get_avg_rating=get_avg_rating)

def get_avg_rating(doctor_id):
    cursor.execute("select avg(rating) from reviews where appointment_id in (select appointment_id from appointments where slot_id in (select slot_id from slots where doctor_timing_id in (select doctor_timing_id from doctor_timings where doctor_id='"+str(doctor_id)+"')))")
    details = cursor.fetchone()

    rating = details[0]
    if rating==None:
        rating=0.0
    return rating


# -----------------------------
# View doctor timings
# -----------------------------
@app.route("/doctor/<int:doctor_id>/timings")
def doctor_timings(doctor_id):
    cursor.execute("SELECT name FROM doctors WHERE doctor_id=%s", (doctor_id,))
    doctor = cursor.fetchone()

    cursor.execute("SELECT doctor_timing_id, day, fromTime, toTime FROM doctor_timings WHERE doctor_id=%s",
                   (doctor_id,))
    timings = cursor.fetchall()

    # convert to AM/PM
    formatted_timings = []
    for t in timings:
        dt_id, day, from_time, to_time = t
        from_am_pm = datetime.strptime(from_time, "%H:%M").strftime("%I:%M %p")
        to_am_pm = datetime.strptime(to_time, "%H:%M").strftime("%I:%M %p")
        formatted_timings.append((dt_id, day, from_am_pm, to_am_pm))

    return render_template("user_doctor_timings.html", doctor=doctor, timings=formatted_timings)


# -----------------------------
# View slots based on timing
# -----------------------------
@app.route("/slots/<int:doctor_timing_id>")
def view_slots(doctor_timing_id):
    # Get slots
    cursor.execute("""
        SELECT slot_id, slot_number, fromTime, toTime 
        FROM slots 
        WHERE doctor_timing_id=%s
    """, (doctor_timing_id,))
    slots = cursor.fetchall()

    # Get weekday for this timing
    cursor.execute("""
        SELECT day FROM doctor_timings WHERE doctor_timing_id=%s
    """, (doctor_timing_id,))
    weekday_result = cursor.fetchone()
    weekday = weekday_result[0] if weekday_result else None

    # Convert to AM/PM format
    formatted_slots = []
    for s in slots:
        slot_id, slot_number, from_time, to_time = s
        from_am_pm = datetime.strptime(from_time, "%H:%M").strftime("%I:%M %p")
        to_am_pm = datetime.strptime(to_time, "%H:%M").strftime("%I:%M %p")
        formatted_slots.append((slot_id, slot_number, from_am_pm, to_am_pm))

    return render_template(
        "user_slots.html",
        slots=formatted_slots,
        doctor_timing_id=doctor_timing_id,
        weekday=weekday  # pass weekday to template
    )

# -----------------------------
# Book appointment
# -----------------------------
@app.route("/book_appointment", methods=["POST"])
def book_appointment():
    user_id = session.get("user_id")  # assume user is logged in
    slot_id = request.form.get("slot_id")
    purpose = request.form.get("purpose")
    appointment_date = request.form.get("appointment_date")

    try:
        # 1️⃣ Check for conflict: Is this slot already booked on this date?
        cursor.execute("""
            SELECT * FROM appointments 
            WHERE slot_id=%s AND appointment_date=%s AND status='Booked'
        """, (slot_id, appointment_date))
        conflict = cursor.fetchone()

        if conflict:
            return render_template(
                "message1.html",
                message="This slot is already booked on the selected date! Please choose another slot.",
                color="text-danger"
            )

        # 2️⃣ If no conflict, insert new appointment
        cursor.execute("""
            INSERT INTO appointments (purpose, appointment_date, status, slot_id, user_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (purpose, appointment_date, "Booked", slot_id, user_id))
        conn.commit()

        return render_template("message1.html", message="Appointment Booked Successfully", color="text-success")

    except Exception as e:
        print("Booking Error:", e)
        return render_template("message1.html", message="Something Went Wrong", color="text-danger")


@app.route("/view_appointments")
def view_appointments():
    role = session.get("role")  # 'doctor' or 'user'
    user_id = session.get("user_id")
    doctor_id = session.get("doctor_id")

    if role == "doctor":
        cursor.execute("""
            SELECT a.appointment_id, a.purpose, a.appointment_date, a.status,
                   u.name, u.email, u.phone, u.age, u.gender,
                   s.day, s.fromTime, s.toTime, s.slot_number
            FROM appointments a
            JOIN slots s ON a.slot_id = s.slot_id
            JOIN users u ON a.user_id = u.user_id
            JOIN doctor_timings dt ON s.doctor_timing_id = dt.doctor_timing_id
            WHERE dt.doctor_id = %s
            ORDER BY a.appointment_date DESC
        """, (doctor_id,))
        appointments = cursor.fetchall()

    elif role == "user":
        cursor.execute("""
            SELECT a.appointment_id, a.purpose, a.appointment_date, a.status,
                   d.name, d.email, d.phone, d.qualification, d.experience,
                   s.day, s.fromTime, s.toTime, s.slot_number
            FROM appointments a
            JOIN slots s ON a.slot_id = s.slot_id
            JOIN doctor_timings dt ON s.doctor_timing_id = dt.doctor_timing_id
            JOIN doctors d ON dt.doctor_id = d.doctor_id
            WHERE a.user_id = %s
            ORDER BY a.appointment_date DESC
        """, (user_id,))
        appointments = cursor.fetchall()
    else:
        return render_template("msg.html", msg="Unauthorized Access", color="text-danger")

    # Convert fromTime/toTime to AM/PM
    formatted_appointments = []
    for a in appointments:
        from_time_obj = datetime.strptime(a[10], "%H:%M")
        to_time_obj = datetime.strptime(a[11], "%H:%M")
        formatted_appointments.append(a[:10] + (
            from_time_obj.strftime("%I:%M %p"),
            to_time_obj.strftime("%I:%M %p"),
            a[12]
        ))

    return render_template("view_appointments.html", role=role, appointments=formatted_appointments,get_is_review=get_is_review)


def get_is_review(appointment_id):
    count = cursor.execute("select * from reviews where appointment_id='"+str(appointment_id)+"'")

    return count

@app.route("/cancel_appointment")
def cancel_appointment():
    appointment_id  = request.args.get("appointment_id")
    cursor.execute("update appointments set status='Cancelled' where appointment_id='"+str(appointment_id)+"'")
    conn.commit()
    return redirect("/view_appointments")

@app.route("/write_prescription")
def write_prescription():
    appointment_id  = request.args.get("appointment_id")

    return render_template("write_prescription.html",appointment_id=appointment_id)

@app.route("/submit_prescription",methods=['post'])
def submit_prescription():
    appointment_id = request.form.get("appointment_id")
    prescription = request.form.get("prescription")
    cursor.execute("insert into prescription (prescription,appointment_id) values('"+str(prescription)+"','"+str(appointment_id)+"')")
    conn.commit()
    cursor.execute("update appointments set status='Prescribed' where appointment_id='"+str(appointment_id)+"'")
    conn.commit()
    return render_template("message1.html",message="Prescribed")

@app.route("/view_prescription")
def view_prescription():
    appointment_id = request.args.get("appointment_id")

    if not appointment_id:
        return render_template("msg.html", msg="Appointment ID not provided", color="text-danger")

    try:
        # Fetch all details related to the appointment
        cursor.execute("""
            SELECT 
                p.prescription_id,
                p.prescription,
                p.date AS prescription_date,
                a.appointment_id,
                a.appointment_date,
                s.slot_number,
                s.fromTime,
                s.toTime,
                dt.day,
                u.name AS patient_name,
                u.email AS patient_email,
                u.phone AS patient_phone,
                u.age AS patient_age,
                u.gender AS patient_gender,
                d.name AS doctor_name,
                d.qualification AS doctor_qualification,
                d.email AS doctor_email,
                d.phone AS doctor_phone,
                d.experience AS doctor_experience
            FROM prescription p
            JOIN appointments a ON p.appointment_id = a.appointment_id
            JOIN users u ON a.user_id = u.user_id
            JOIN slots s ON a.slot_id = s.slot_id
            JOIN doctor_timings dt ON s.doctor_timing_id = dt.doctor_timing_id
            JOIN doctors d ON dt.doctor_id = d.doctor_id
            WHERE a.appointment_id = %s
        """, (appointment_id,))

        prescription = cursor.fetchone()

        if not prescription:
            return render_template("msg.html", msg="No prescription found for this appointment", color="text-danger")

        return render_template("view_prescription.html", prescription=prescription)

    except Exception as e:
        print("View Prescription Error:", e)
        return render_template("msg.html", msg="Something went wrong", color="text-danger")

@app.route("/give_review")
def give_review():
    appointment_id = request.args.get("appointment_id")
    return render_template("give_review.html",appointment_id=appointment_id)


@app.route("/submit_feedback",methods=['post'])
def submit_feedback():
    appointment_id = request.form.get("appointment_id")
    rating = request.form.get("rating")
    comment = request.form.get("comment")
    cursor.execute("insert into reviews(rating,comment,appointment_id) values('"+str(rating)+"','"+str(comment)+"','"+str(appointment_id)+"')")
    conn.commit()
    return render_template("message1.html",message="Review Submitted")


@app.route("/upload_reports")
def upload_reports():
    appointment_id = request.args.get("appointment_id")

    return render_template("upload_reports.html",appointment_id=appointment_id)

@app.route("/upload_report_action",methods=['post'])
def upload_report_action():
    report_file = request.files.get("report_file")
    description = request.form.get("description")

    path = APP_ROOT + "/reports/" + report_file.filename
    report_file.save(path)
    appointment_id = request.form.get("appointment_id")
    cursor.execute("insert into reports (report_file,description,appointment_id) values ('"+str(report_file.filename)+"','"+str(description)+"','"+str(appointment_id)+"')")
    conn.commit()
    return render_template("message1.html",message="Reports Uploaded")

@app.route("/view_reports")
def view_reports():
    appointment_id = request.args.get("appointment_id")
    cursor.execute("select * from reports where appointment_id='"+str(appointment_id)+"'")
    reports = cursor.fetchall()
    return render_template("view_reports.html",reports=reports)


@app.route("/view_doctors")
def view_doctors():
    cursor.execute("""
        SELECT 
            d.doctor_id,
            d.name,
            d.email,
            d.phone,
            d.picture,
            d.qualification,
            d.experience,
            s.specialization AS specialization_name,
            d.address,
            d.about
        FROM doctors d
        LEFT JOIN specialization s ON d.specialization_id = s.specialization_id
    """)
    doctors = cursor.fetchall()
    return render_template("view_doctors.html", doctors=doctors)


@app.route("/helthcare_tips")
def helthcare_tips():
    return render_template("helthcare_tips.html")

import  requests

GEMINI_API_KEY = "AIzaSyAN6y4-hcxDB5fHFJfslkKDYc-gKfYW1Jc"

@app.route("/get_response", methods=["POST"])
def get_response():
    user_message = request.json.get("message", "").strip()
    print("User:", user_message)

    def match(*keywords):
        """Case-insensitive keyword search."""
        return any(re.search(rf"\b{kw}\b", user_message, re.IGNORECASE) for kw in keywords)

    # -----------------------------
    # Predefined keyword responses
    # -----------------------------
    if match("health tips" "healthcare"):
        response_html = """
        <b>🩺 Healthcare Categories:</b><br>
        <ol>
            <li>🧒 <b>Children Health Tips</b></li>
            <li>🤰 <b>Pregnant Women Tips</b></li>
            <li>👵 <b>Senior Citizen Tips</b></li>
            <li>🧘‍♀️ <b>Mental Health Tips</b></li>
        </ol>
        Type the category name to get detailed tips.
        """
        return jsonify({"response": response_html})

    elif match("children", "child", "kids", "kid"):
        response_html = """
        <b>🧒 Children Health Tips:</b>
        <ul>
            <li>Ensure regular sleep schedule (8–10 hours).</li>
            <li>Provide a balanced diet rich in fruits, veggies, and proteins.</li>
            <li>Teach proper handwashing and hygiene.</li>
            <li>Encourage outdoor activities and physical play.</li>
            <li>Limit screen time to 1–2 hours daily.</li>
            <li>Keep vaccinations up to date.</li>
        </ul>
        """
        return jsonify({"response": response_html})

    elif match("pregnant", "pregnancy", "women", "woman", "expecting"):
        response_html = """
        <b>🤰 Pregnant Women Tips:</b>
        <ul>
            <li>Eat iron-rich and calcium-rich foods daily.</li>
            <li>Stay hydrated — drink plenty of water.</li>
            <li>Take prenatal vitamins as per doctor’s advice.</li>
            <li>Attend regular medical check-ups and ultrasounds.</li>
            <li>Practice light exercise or prenatal yoga.</li>
            <li>Avoid alcohol, smoking, and junk food.</li>
        </ul>
        """
        return jsonify({"response": response_html})

    elif match("senior", "elder", "aged", "old"):
        response_html = """
        <b>👵 Senior Citizen Health Tips:</b>
        <ul>
            <li>Stay physically active — walk or stretch daily.</li>
            <li>Eat a fiber-rich, balanced diet with vitamins and calcium.</li>
            <li>Monitor blood pressure, sugar, and cholesterol regularly.</li>
            <li>Engage in brain activities like puzzles and reading.</li>
            <li>Sleep 7–8 hours and stay socially active.</li>
            <li>Stay hydrated and reduce salt/sugar intake.</li>
        </ul>
        """
        return jsonify({"response": response_html})

    elif match("mental health", "mind", "stress", "anxiety"):
        response_html = """
        <b>🧘‍♀️ Mental Health Tips:</b>
        <ul>
            <li>Practice mindfulness or meditation regularly.</li>
            <li>Stay connected with friends and family.</li>
            <li>Take breaks to avoid burnout.</li>
            <li>Exercise — boosts endorphins and reduces stress.</li>
            <li>Get enough sleep (7–9 hours).</li>
            <li>Seek counseling if feeling overwhelmed.</li>
        </ul>
        """
        return jsonify({"response": response_html})

    elif match("book", "doctor", "appointment"):
        cursor.execute("""
            SELECT d.doctor_id, d.name, s.specialization, d.experience
            FROM doctors d
            JOIN specialization s ON d.specialization_id = s.specialization_id
            LIMIT 5
        """)
        doctors = cursor.fetchall()
        if doctors:
            doc_html = "<b>👨‍⚕️ Available Doctors:</b><br><ul>"
            for d in doctors:
                doctor_id, name, specialization, experience = d
                doc_html += f"""
                <li>
                    <a href="/doctor/{doctor_id}/timings" 
                       target="_blank" rel="noopener noreferrer"
                       style="color:#14b8a6; text-decoration:none; font-weight:600;">
                       {name}
                    </a> — {specialization}, {experience} years experience
                </li>
                """
            doc_html += "</ul>"
            return jsonify({"response": doc_html})
        else:
            return jsonify({"response": "No doctors found in the database."})

    elif match("hospital", "near", "clinic", "care"):
        hospital_html = """
        <b>🏥 Nearby Hospitals:</b>
        <ul>
            <li>Apollo Hospital — 2 km away</li>
            <li>Fortis Healthcare — 3 km away</li>
            <li>Global Hospital — 4 km away</li>
            <li>CityCare Medical Center — 1.5 km away</li>
        </ul>
        """
        return jsonify({"response": hospital_html})

    elif match("appointment", "appointments", "my appointments"):
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({"response": "Please log in first to view your appointments."})

        cursor.execute("""
            SELECT a.appointment_date, d.name, s.specialization, a.status, u.name
            FROM appointments a
            JOIN slots sl ON a.slot_id = sl.slot_id
            JOIN doctor_timings dt ON sl.doctor_timing_id = dt.doctor_timing_id
            JOIN doctors d ON dt.doctor_id = d.doctor_id
            JOIN specialization s ON d.specialization_id = s.specialization_id
            JOIN users u ON a.user_id = u.user_id
            WHERE a.user_id = %s
            ORDER BY a.appointment_date ASC
        """, (user_id,))
        appointments = cursor.fetchall()
        if appointments:
            appt_html = "<b>📅 Your Appointments:</b><br><table style='width:100%;border-collapse:collapse;'><thead><tr><th>Patient</th><th>Date</th><th>Doctor</th><th>Specialization</th><th>Status</th></tr></thead><tbody>"
            for a in appointments:
                appt_html += f"<tr><td>{a[4]}</td><td>{a[0]}</td><td>Dr. {a[1]}</td><td>{a[2]}</td><td>{a[3]}</td></tr>"
            appt_html += "</tbody></table>"
            return jsonify({"response": appt_html})
        else:
            return jsonify({"response": "You have no upcoming appointments."})

    # -----------------------------
    # Fallback: Gemini API
    # -----------------------------
    else:
        if client and chat_session:
            try:
                response = chat_session.send_message(user_message)
                gemini_reply = response.text or "Sorry, I couldn't generate a response."

                # Convert Gemini text into line-by-line format
                formatted_reply = gemini_reply.replace('\n', '<br>')

                # Optional: Also break long sentences into new lines
                formatted_reply = formatted_reply.replace('. ', '.<br>')

                return jsonify({"response": formatted_reply})

            except Exception as e:
                print("Gemini API Error:", e)

        # Fallback message if Gemini is unavailable
        fallback_html = """
           I'm <b>Lisa 🤖</b>, your smart healthcare assistant.<br><br>
           You can ask me about:
           <ul>
               <li>🩺 Healthcare tips (children, pregnant, senior, mental)</li>
               <li>👨‍⚕️ Booking a doctor</li>
               <li>🏥 Nearby hospitals</li>
               <li>📅 Your appointments</li>
           </ul>
           """
        return jsonify({"response": fallback_html})


app.run(debug=True)
