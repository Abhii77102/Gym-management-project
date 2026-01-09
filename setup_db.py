import mysql.connector

# Connect to MySQL
conn = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password="root"
)

cursor = conn.cursor()

# Check if database exists, if not create it
try:
    cursor.execute("CREATE DATABASE IF NOT EXISTS gym_management")
    print("✓ Database 'gym_management' created or already exists")
except Exception as e:
    print(f"Error creating database: {e}")

# Use the database
cursor.execute("USE gym_management")

# Create admin table
try:
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("✓ Admin table created or already exists")
except Exception as e:
    print(f"Error creating admin table: {e}")

# Create attendance table
try:
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            member_id INT NOT NULL,
            attendance_date DATE NOT NULL,
            check_in_time TIME,
            check_out_time TIME,
            FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE,
            UNIQUE KEY unique_attendance (member_id, attendance_date)
        )
    """)
    print("✓ Attendance table created or already exists")
except Exception as e:
    print(f"Error creating attendance table: {e}")

# Check if admin user exists
cursor.execute("SELECT COUNT(*) FROM admin WHERE username='admin'")
count = cursor.fetchone()[0]

if count == 0:
    try:
        cursor.execute("INSERT INTO admin (username, password) VALUES ('admin', 'admin123')")
        conn.commit()
        print("✓ Default admin user created")
        print("  Username: admin")
        print("  Password: admin123")
    except Exception as e:
        print(f"Error inserting admin user: {e}")
else:
    print("✓ Admin user already exists")

cursor.close()
conn.close()
print("\nDatabase setup completed successfully!")
