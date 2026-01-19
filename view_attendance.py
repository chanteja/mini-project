import mysql.connector
import pandas as pd
from db_config import DB_CONFIG

def view_attendance():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)

        query = """
        SELECT 
            student_id,
            student_name,
            date,
            entry_time AS in_time,
            exit_time  AS out_time,
            status
        FROM attendance
        ORDER BY date DESC, in_time DESC
        """

        df = pd.read_sql(query, conn)
        conn.close()

        if df.empty:
            print("❌ No attendance data found.")
            return

        print("\n==============================")
        print("📌 ATTENDANCE REPORT")
        print("==============================\n")

        print(df.to_string(index=False))

    except Exception as e:
        print("❌ Error:", e)

if __name__ == "__main__":
    view_attendance()
