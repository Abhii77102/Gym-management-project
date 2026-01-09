import mysql.connector

config = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': 'root'
}

schema_sql = """
CREATE DATABASE IF NOT EXISTS gym_management;
USE gym_management;

CREATE TABLE IF NOT EXISTS members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    age INT,
    dob DATE,
    phone VARCHAR(15),
    membership VARCHAR(50),
    payment DECIMAL(10,2),
    join_date DATE
);
"""

try:
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    for stmt in schema_sql.split(";"):
        s = stmt.strip()
        if not s:
            continue
        cursor.execute(s)
    conn.commit()
    print("Database and table ensured: gym_management.members")
except mysql.connector.Error as e:
    print(f"MySQL error: {e}")
finally:
    try:
        cursor.close()
        conn.close()
    except Exception:
        pass
