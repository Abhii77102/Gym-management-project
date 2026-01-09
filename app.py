from flask import Flask, render_template, request, redirect, session
import mysql.connector
from datetime import datetime, timedelta, time
from functools import wraps
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_in_production'  # Change this to a secure random key

def get_db():
    try:
        return mysql.connector.connect(
            host="127.0.0.1",
            port=3306,
            user="root",
            password="root",
            database="gym_management"
        )
    except mysql.connector.Error as e:
        print(f"DB connection error: {e}")
        raise

def initialize_database():
    """Create missing tables if they don't exist"""
    try:
        db = get_db()
        cur = db.cursor()
        
        # Create payments table if it doesn't exist
        cur.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                member_id INT NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                payment_date DATE NOT NULL,
                due_date DATE NOT NULL,
                status ENUM('Paid', 'Pending', 'Overdue') DEFAULT 'Pending',
                payment_method VARCHAR(50),
                notes VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE,
                INDEX idx_member_id (member_id),
                INDEX idx_due_date (due_date),
                INDEX idx_status (status)
            )
        """)
        
        # Add columns to members table if they don't exist
        try:
            cur.execute("ALTER TABLE members ADD COLUMN last_payment_date DATE DEFAULT NULL")
        except:
            pass  # Column already exists
        
        try:
            cur.execute("ALTER TABLE members ADD COLUMN next_due_date DATE DEFAULT NULL")
        except:
            pass  # Column already exists
        
        try:
            cur.execute("ALTER TABLE members ADD COLUMN payment DECIMAL(10, 2)")
        except:
            pass  # Column already exists
        
        db.commit()
        cur.close()
        db.close()
        print("Database tables initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT id, username FROM admin WHERE username=%s AND password=%s", (username, password))
        admin = cur.fetchone()
        cur.close()
        db.close()

        if admin:
            session['admin_id'] = admin[0]
            session['admin_username'] = admin[1]
            return redirect("/")
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
@login_required
def index():
    return render_template("index.html")

@app.route("/add", methods=["GET", "POST"])
@login_required
def add_member():
    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        dob = request.form["dob"]
        phone = request.form["phone"]
        membership = request.form["membership"]
        payment = request.form["payment"]
        date = request.form["date"]

        db = get_db()
        cur = db.cursor()
        cur.execute(
            "INSERT INTO members (name, age, dob, phone, membership, payment, join_date) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (name, age, dob, phone, membership, payment, date)
        )
        db.commit()
        return redirect("/members")

    return render_template("add_member.html")

@app.route("/members")
@login_required
def members():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM members")
    data = cur.fetchall()

    # Separate lists for Normal and Premium members (with due date and status appended)
    normal_members = []
    premium_members = []

    for member in data:
        member_list = list(member)
        membership = member[5] if len(member) > 5 else ''
        join_date = member[-1] if len(member) > 0 else None

        if join_date:
            due_date = join_date + timedelta(days=30)
            member_list.append(due_date)

            today = datetime.now().date()
            if due_date < today:
                status = "Overdue"
            elif (due_date - today).days <= 5:
                status = "Due Soon"
            else:
                status = "OK"
            member_list.append(status)
        else:
            member_list.append(None)
            member_list.append("N/A")

        if membership == 'Premium':
            premium_members.append(member_list)
        else:
            # default to Normal for anything else
            normal_members.append(member_list)

    return render_template("members.html", normal_members=normal_members, premium_members=premium_members)

@app.route("/edit/<int:member_id>", methods=["GET", "POST"])
@login_required
def edit_member(member_id):
    db = get_db()
    cur = db.cursor()
    
    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        dob = request.form["dob"]
        phone = request.form["phone"]
        membership = request.form["membership"]
        payment = request.form["payment"]
        date = request.form["date"]
        
        cur.execute(
            "UPDATE members SET name=%s, age=%s, dob=%s, phone=%s, membership=%s, payment=%s, join_date=%s WHERE id=%s",
            (name, age, dob, phone, membership, payment, date, member_id)
        )
        db.commit()
        return redirect("/members")
    
    cur.execute("SELECT * FROM members WHERE id=%s", (member_id,))
    member = cur.fetchone()
    return render_template("edit_member.html", member=member)

@app.route("/delete/<int:member_id>")
@login_required
def delete_member(member_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM members WHERE id=%s", (member_id,))
    db.commit()
    return redirect("/members")

# Attendance Tracking Routes
@app.route("/attendance")
@login_required
def attendance():
    """View all members for attendance tracking"""
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT id, name, phone FROM members ORDER BY name")
    members = cur.fetchall()
    cur.close()
    db.close()
    return render_template("attendance.html", members=members)

@app.route("/attendance/checkin/<int:member_id>", methods=["POST"])
@login_required
def checkin(member_id):
    """Check-in a member"""
    db = get_db()
    cur = db.cursor()
    
    today = datetime.now().date()
    checkin_time = datetime.now().time()
    
    try:
        # Try to insert new attendance record
        cur.execute(
            "INSERT INTO attendance (member_id, attendance_date, check_in_time) VALUES (%s, %s, %s)",
            (member_id, today, checkin_time)
        )
        db.commit()
        message = "Check-in successful"
    except mysql.connector.Error as e:
        # Record already exists, just update check-in time
        cur.execute(
            "UPDATE attendance SET check_in_time=%s WHERE member_id=%s AND attendance_date=%s",
            (checkin_time, member_id, today)
        )
        db.commit()
        message = "Check-in time updated"
    
    cur.close()
    db.close()
    return redirect("/attendance")

@app.route("/attendance/checkout/<int:member_id>", methods=["POST"])
@login_required
def checkout(member_id):
    """Check-out a member"""
    db = get_db()
    cur = db.cursor()
    
    today = datetime.now().date()
    checkout_time = datetime.now().time()
    
    cur.execute(
        "UPDATE attendance SET check_out_time=%s WHERE member_id=%s AND attendance_date=%s",
        (checkout_time, member_id, today)
    )
    db.commit()
    cur.close()
    db.close()
    return redirect("/attendance")

@app.route("/attendance/history/<int:member_id>")
@login_required
def attendance_history(member_id):
    """View attendance history for a member"""
    db = get_db()
    cur = db.cursor()
    
    # Get member details
    cur.execute("SELECT id, name, phone FROM members WHERE id=%s", (member_id,))
    member = cur.fetchone()
    
    # Get attendance records (last 30 days)
    thirty_days_ago = datetime.now().date() - timedelta(days=30)
    cur.execute(
        "SELECT attendance_date, check_in_time, check_out_time FROM attendance WHERE member_id=%s AND attendance_date >= %s ORDER BY attendance_date DESC",
        (member_id, thirty_days_ago)
    )
    records = cur.fetchall()
    
    # Convert timedelta objects to time objects if needed
    converted_records = []
    for record in records:
        date, check_in, check_out = record
        # Convert timedelta to time object if necessary
        if check_in and hasattr(check_in, 'total_seconds'):
            # It's a timedelta, convert to time
            total_seconds = int(check_in.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            check_in = time(hours, minutes, seconds)
        if check_out and hasattr(check_out, 'total_seconds'):
            # It's a timedelta, convert to time
            total_seconds = int(check_out.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            check_out = time(hours, minutes, seconds)
        converted_records.append((date, check_in, check_out))
    records = converted_records
    
    cur.close()
    db.close()
    
    # Calculate statistics
    total_visits = len(records)
    avg_duration = None
    if total_visits > 0:
        durations = []
        for record in records:
            if record[1] and record[2]:  # Both check-in and check-out times exist
                check_in = datetime.combine(record[0], record[1])
                check_out = datetime.combine(record[0], record[2])
                duration = (check_out - check_in).total_seconds() / 60
                durations.append(duration)
        if durations:
            avg_duration = sum(durations) / len(durations)
    
    return render_template("attendance_history.html", member=member, records=records, total_visits=total_visits, avg_duration=avg_duration)

@app.route("/payments")
@login_required
def payments():
    db = get_db()
    cur = db.cursor()
    
    # Get total revenue (all paid payments)
    cur.execute("SELECT SUM(amount) FROM payments WHERE status='Paid'")
    total_revenue = cur.fetchone()[0] or 0
    
    # Get total pending amount
    cur.execute("SELECT SUM(amount) FROM payments WHERE status='Pending'")
    total_pending = cur.fetchone()[0] or 0
    
    # Get overdue payments count
    cur.execute("SELECT COUNT(*) FROM payments WHERE status='Overdue' AND due_date < CURDATE()")
    overdue_count = cur.fetchone()[0] or 0
    
    # Get all payments with member info
    cur.execute("""
        SELECT p.id, m.name, p.amount, p.payment_date, p.due_date, p.status, p.payment_method
        FROM payments p
        JOIN members m ON p.member_id = m.id
        ORDER BY p.due_date DESC
    """)
    all_payments = cur.fetchall()
    
    # Get overdue payments details
    cur.execute("""
        SELECT p.id, m.id as member_id, m.name, p.amount, p.due_date, DATEDIFF(CURDATE(), p.due_date) as days_overdue
        FROM payments p
        JOIN members m ON p.member_id = m.id
        WHERE p.status IN ('Pending', 'Overdue') AND p.due_date < CURDATE()
        ORDER BY p.due_date ASC
    """)
    overdue_payments = cur.fetchall()
    
    cur.close()
    db.close()
    
    return render_template("payments.html", 
                         total_revenue=total_revenue, 
                         total_pending=total_pending, 
                         overdue_count=overdue_count,
                         all_payments=all_payments,
                         overdue_payments=overdue_payments)

@app.route("/record_payment", methods=["GET", "POST"])
@login_required
def record_payment():
    if request.method == "POST":
        member_id = request.form["member_id"]
        amount = request.form["amount"]
        payment_date = request.form["payment_date"]
        payment_method = request.form.get("payment_method", "Cash")
        notes = request.form.get("notes", "")
        
        db = get_db()
        cur = db.cursor()
        
        # Get member's membership type to calculate next due date
        cur.execute("SELECT membership FROM members WHERE id=%s", (member_id,))
        member = cur.fetchone()
        
        if member:
            membership = member[0]
            # Calculate due date based on membership (30 days for normal, 30 days for premium)
            due_date = (datetime.now() + timedelta(days=30)).date()
            
            # Insert payment record
            cur.execute("""
                INSERT INTO payments (member_id, amount, payment_date, due_date, status, payment_method, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (member_id, amount, payment_date, due_date, 'Paid', payment_method, notes))
            
            # Update member's last payment date
            cur.execute("""
                UPDATE members SET last_payment_date=%s, next_due_date=%s WHERE id=%s
            """, (payment_date, due_date, member_id))
            
            db.commit()
        
        cur.close()
        db.close()
        
        return redirect("/payments")
    
    # Get list of members for dropdown
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT id, name, payment FROM members")
    members = cur.fetchall()
    cur.close()
    db.close()
    
    return render_template("record_payment.html", members=members)

@app.route("/api/overdue_payments")
@login_required
def api_overdue_payments():
    db = get_db()
    cur = db.cursor()
    
    cur.execute("""
        SELECT p.id, m.id as member_id, m.name, p.amount, p.due_date, DATEDIFF(CURDATE(), p.due_date) as days_overdue
        FROM payments p
        JOIN members m ON p.member_id = m.id
        WHERE p.status IN ('Pending', 'Overdue') AND p.due_date < CURDATE()
        ORDER BY p.due_date ASC
    """)
    overdue_payments = cur.fetchall()
    cur.close()
    db.close()
    
    # Convert to list of dicts for JSON response
    result = []
    for payment in overdue_payments:
        result.append({
            'id': payment[0],
            'member_id': payment[1],
            'member_name': payment[2],
            'amount': float(payment[3]),
            'due_date': payment[4].strftime('%Y-%m-%d'),
            'days_overdue': payment[5]
        })
    
    return {'overdue_payments': result, 'count': len(result)}

if __name__ == "__main__":
    # Initialize database tables on startup
    initialize_database()
    app.run(debug=True)
