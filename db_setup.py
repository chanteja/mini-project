import mysql.connector
from db_config import DB_CONFIG

def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def setup_db():
    conn = db_connect()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id INT PRIMARY KEY,
        student_name VARCHAR(100) NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        student_id INT NOT NULL,
        student_name VARCHAR(100) NOT NULL,
        date DATE NOT NULL,
        entry_time TIME NULL,
        exit_time TIME NULL,
        status VARCHAR(20) DEFAULT 'PRESENT',
        UNIQUE(student_id, date)
    )
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("✅ Database & tables ready!")

if __name__ == "__main__":
    setup_db()
