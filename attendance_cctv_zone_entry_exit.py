import cv2
import pickle
import os
import time
import mysql.connector
import numpy as np
import face_recognition
from datetime import datetime, date
from db_config import DB_CONFIG, RTSP_URL

ENCODINGS_FILE = os.path.join("encodings", "face_encodings.pkl")

# ---------------- DB ----------------
def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def get_student_by_name(name):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("SELECT student_id, student_name FROM students WHERE student_name=%s", (name,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row

def mark_entry(student_id, student_name):
    today = date.today()
    now_time = datetime.now().time().replace(microsecond=0)

    try:
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO attendance (student_id, student_name, date, entry_time, status)
            VALUES (%s, %s, %s, %s, 'PRESENT')
            ON DUPLICATE KEY UPDATE
                entry_time = IFNULL(entry_time, VALUES(entry_time)),
                student_name = VALUES(student_name)
        """, (student_id, student_name, today, now_time))
        conn.commit()
        cur.close()
        conn.close()
        print(f"✅ ENTRY Marked in DB: {student_id}-{student_name} at {now_time}")
    except Exception as e:
        print("❌ ENTRY DB Error:", e)

def mark_exit(student_id, student_name):
    today = date.today()
    now_time = datetime.now().time().replace(microsecond=0)

    try:
        conn = db_connect()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO attendance (student_id, student_name, date, exit_time, status)
            VALUES (%s, %s, %s, %s, 'PRESENT')
            ON DUPLICATE KEY UPDATE
                exit_time = VALUES(exit_time),
                student_name = VALUES(student_name)
        """, (student_id, student_name, today, now_time))
        conn.commit()
        cur.close()
        conn.close()
        print(f"✅ EXIT Marked in DB: {student_id}-{student_name} at {now_time}")
    except Exception as e:
        print("❌ EXIT DB Error:", e)

# ---------------- Encodings ----------------
def load_encodings():
    if not os.path.exists(ENCODINGS_FILE):
        print("❌ face_encodings.pkl not found! Run train_model.py")
        return None

    with open(ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)

    if isinstance(data, dict) and "encodings" in data and "names" in data:
        return data["encodings"], data["names"]

    print("❌ Encodings file format wrong! Re-run train_model.py")
    return None

# ---------------- CCTV ----------------
def open_cctv():
    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap

def start_cctv_attendance():
    loaded = load_encodings()
    if loaded is None:
        return

    known_encodings, known_names = loaded
    print(f"✅ Loaded {len(known_encodings)} known faces")

    cap = open_cctv()
    if not cap.isOpened():
        print("❌ CCTV not opened! Check RTSP URL")
        return

    print("🎥 CCTV Attendance Started (ZONE ENTRY/EXIT)")
    print("👉 Press Q to quit\n")

    # Frame settings
    FRAME_W, FRAME_H = 900, 500

    # Door middle line (zones)
    LINE_X = 480

    # Time needed inside zone to confirm entry/exit
    ZONE_CONFIRM_SECONDS = 2.0

    # Cooldown after marking (avoid repeat)
    COOLDOWN_SECONDS = 10.0

    # Track zone time per person
    # name -> {"zone": "ENTRY/EXIT", "start_time": float, "last_mark": float}
    zone_track = {}

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        frame = cv2.resize(frame, (FRAME_W, FRAME_H))

        # Draw zones
        cv2.line(frame, (LINE_X, 0), (LINE_X, FRAME_H), (255, 255, 0), 3)

        cv2.putText(frame, "EXIT (LEFT)", (50, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

        cv2.putText(frame, "ENTRY (RIGHT)", (LINE_X + 20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # small frame for speed
        small = cv2.resize(rgb, (0, 0), fx=0.25, fy=0.25)
        face_locations = face_recognition.face_locations(small)
        face_encodings = face_recognition.face_encodings(small, face_locations)

        now = time.time()

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):

            matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)
            face_distances = face_recognition.face_distance(known_encodings, face_encoding)

            name = "Unknown"
            if len(face_distances) > 0:
                best = np.argmin(face_distances)
                if matches[best]:
                    name = known_names[best]

            # scale back coords
            top *= 4
            right *= 4
            bottom *= 4
            left *= 4

            cx = int((left + right) / 2)

            # draw face box
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 255), 2)

            if name == "Unknown":
                cv2.putText(frame, "Unknown", (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                continue

            # find student from DB
            row = get_student_by_name(name)
            if not row:
                cv2.putText(frame, name, (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                continue

            student_id, student_name = row
            cv2.putText(frame, f"{student_id}-{student_name}", (left, top - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

            # Decide zone
            current_zone = "EXIT" if cx < LINE_X else "ENTRY"

            if name not in zone_track:
                zone_track[name] = {"zone": current_zone, "start_time": now, "last_mark": 0}
            else:
                # if zone changed -> reset timer
                if zone_track[name]["zone"] != current_zone:
                    zone_track[name]["zone"] = current_zone
                    zone_track[name]["start_time"] = now

            # check if stayed enough time
            stayed = now - zone_track[name]["start_time"]
            cooldown = now - zone_track[name]["last_mark"]

            if stayed >= ZONE_CONFIRM_SECONDS and cooldown >= COOLDOWN_SECONDS:
                if current_zone == "ENTRY":
                    mark_entry(student_id, student_name)
                    zone_track[name]["last_mark"] = now
                    cv2.putText(frame, f"ENTRY: {student_name}", (50, 470),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)

                elif current_zone == "EXIT":
                    mark_exit(student_id, student_name)
                    zone_track[name]["last_mark"] = now
                    cv2.putText(frame, f"EXIT: {student_name}", (50, 470),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

        cv2.imshow("CCTV Attendance (ZONE ENTRY/EXIT)", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("🛑 Attendance stopped.")


if __name__ == "__main__":
    start_cctv_attendance()
