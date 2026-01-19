import os
import cv2
import pickle
import datetime
import mysql.connector
import face_recognition
from config import DB_CONFIG, CAMERA_SOURCE, ENCODINGS_FILE

def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def mark_in_out(student_id, student_name):
    conn = db_connect()
    cur = conn.cursor()

    today = datetime.date.today()
    now_time = datetime.datetime.now().time().replace(microsecond=0)

    cur.execute("SELECT in_time, out_time FROM attendance WHERE student_id=%s AND date=%s",
                (student_id, today))
    row = cur.fetchone()

    if row is None:
        # IN TIME
        cur.execute("""
            INSERT INTO attendance(student_id, student_name, date, in_time)
            VALUES (%s, %s, %s, %s)
        """, (student_id, student_name, today, now_time))
        conn.commit()
        print(f"✅ IN-Time Marked: {student_name} ({now_time})")

    else:
        in_time, out_time = row
        if out_time is None:
            # OUT TIME
            cur.execute("""
                UPDATE attendance SET out_time=%s
                WHERE student_id=%s AND date=%s
            """, (now_time, student_id, today))
            conn.commit()
            print(f"✅ OUT-Time Marked: {student_name} ({now_time})")
        else:
            print(f"⚠️ Already IN & OUT done today: {student_name}")

    cur.close()
    conn.close()

def load_encodings():
    if not os.path.exists(ENCODINGS_FILE):
        print("❌ face_encodings.pkl not found!")
        print("👉 First run: python train_model.py")
        return None

    with open(ENCODINGS_FILE, "rb") as f:
        return pickle.load(f)

def start_attendance():
    data = load_encodings()
    if data is None:
        return

    known_encodings = data["encodings"]
    known_ids = data["ids"]
    known_names = data["names"]

    print("🎥 Starting Attendance Camera...")
    print("👉 Press Q to Quit")

    cap = cv2.VideoCapture(CAMERA_SOURCE)

    if not cap.isOpened():
        print("❌ Camera not opening! Check webcam/RTSP link.")
        return

    session_marked = set()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Frame not received (camera issue).")
            break

        small = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb)
        face_encodings = face_recognition.face_encodings(rgb, face_locations)

        for face_encoding, face_loc in zip(face_encodings, face_locations):
            matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)
            name = "Unknown"
            sid = None

            face_distances = face_recognition.face_distance(known_encodings, face_encoding)

            if len(face_distances) > 0:
                best_index = face_distances.argmin()
                if matches[best_index]:
                    sid = known_ids[best_index]
                    name = known_names[best_index]

                    key = f"{sid}_{datetime.date.today()}"
                    if key not in session_marked:
                        mark_in_out(sid, name)
                        session_marked.add(key)

            top, right, bottom, left = face_loc
            top *= 4
            right *= 4
            bottom *= 4
            left *= 4

            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            cv2.putText(frame, name, (left, top - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        cv2.imshow("AI Attendance (IN/OUT)", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("🛑 Attendance Stopped.")

if __name__ == "__main__":
    start_attendance()
