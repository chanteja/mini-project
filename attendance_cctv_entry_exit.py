import cv2
import os
import pickle
import time
from datetime import datetime, date
import mysql.connector
import face_recognition

from db_config import DB_CONFIG, RTSP_URL


ENCODINGS_PATH = os.path.join("encodings", "face_encodings.pkl")

# Speed optimization settings
FRAME_RESIZE_SCALE = 0.5       # 0.5 = half size
PROCESS_EVERY_N_FRAMES = 3     # face recognition every 3 frames
TOLERANCE = 0.50               # lower = strict match, higher = more matches
COOLDOWN_SECONDS = 10          # same person repeated marking avoid


# ---------------- DB FUNCTIONS ----------------

def db_connect():
    return mysql.connector.connect(**DB_CONFIG)


def ensure_tables():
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


def get_student_by_name(name):
    """
    name format: "609-teja"
    """
    try:
        sid, sname = name.split("-", 1)
        return int(sid), sname
    except:
        return None, None


def mark_entry(student_id, student_name):
    today = date.today()
    now_time = datetime.now().time().replace(microsecond=0)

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


def mark_exit(student_id, student_name):
    today = date.today()
    now_time = datetime.now().time().replace(microsecond=0)

    conn = db_connect()
    cur = conn.cursor()

    # If entry row not exists, create row with entry_time NULL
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


# ---------------- ENCODINGS ----------------

def load_encodings():
    if not os.path.exists(ENCODINGS_PATH):
        print("❌ encodings file not found:", ENCODINGS_PATH)
        print("👉 Run: python train_model.py")
        return [], []

    with open(ENCODINGS_PATH, "rb") as f:
        data = pickle.load(f)

    # data must be dict {"encodings":[], "names":[]}
    if isinstance(data, dict) and "encodings" in data and "names" in data:
        print(f"✅ Loaded {len(data['names'])} known faces")
        return data["encodings"], data["names"]

    # if older format tuple(list,list)
    if isinstance(data, tuple) and len(data) == 2:
        print(f"✅ Loaded {len(data[1])} known faces (tuple format)")
        return data[0], data[1]

    print("❌ encodings format invalid. Re-train model.")
    return [], []


# ---------------- CCTV ATTENDANCE ----------------

def start_cctv_attendance():
    ensure_tables()

    known_encodings, known_names = load_encodings()
    if len(known_encodings) == 0:
        print("❌ No known faces loaded!")
        return

    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

    # Reduce lag (buffer)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print("❌ CCTV stream not opened! Check RTSP URL.")
        return

    print("🎥 CCTV Attendance Started (ENTRY/EXIT)")
    print("👉 Press Q to quit")

    last_seen = {}  # {name: last_time_marked}
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("⚠️ Frame not received... retrying")
            time.sleep(0.2)
            continue

        h, w = frame.shape[:2]

        # Draw zones (RIGHT = EXIT, LEFT = ENTRY)
        mid_x = w // 2
        cv2.line(frame, (mid_x, 0), (mid_x, h), (255, 255, 0), 3)

        # Labels (TOP EXIT, BOTTOM ENTRY)
        cv2.putText(frame, "EXIT ZONE", (mid_x + 20, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 255), 3)

        cv2.putText(frame, "ENTRY ZONE", (20, h - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 255, 0), 3)

        # Timestamp
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, ts, (20, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        frame_count += 1

        # Process every N frames for speed
        if frame_count % PROCESS_EVERY_N_FRAMES == 0:
            small_frame = cv2.resize(frame, (0, 0), fx=FRAME_RESIZE_SCALE, fy=FRAME_RESIZE_SCALE)
            rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            face_locations = face_recognition.face_locations(rgb_small, model="hog")
            face_encodings = face_recognition.face_encodings(rgb_small, face_locations)

            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=TOLERANCE)
                name = "Unknown"

                if True in matches:
                    best_match_index = matches.index(True)
                    name = known_names[best_match_index]

                # Convert face box back to original frame scale
                top = int(top / FRAME_RESIZE_SCALE)
                right = int(right / FRAME_RESIZE_SCALE)
                bottom = int(bottom / FRAME_RESIZE_SCALE)
                left = int(left / FRAME_RESIZE_SCALE)

                # Draw face box
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 255), 2)

                # Show name
                cv2.putText(frame, name, (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

                if name != "Unknown":
                    # cooldown check
                    now = time.time()
                    if name in last_seen and (now - last_seen[name]) < COOLDOWN_SECONDS:
                        continue

                    center_x = (left + right) // 2

                    sid, sname = get_student_by_name(name)
                    if sid is None:
                        continue

                    # LEFT side => ENTRY
                    if center_x < mid_x:
                        mark_entry(sid, sname)
                        print(f"ENTRY ✅ {sid}-{sname}")

                    # RIGHT side => EXIT
                    else:
                        mark_exit(sid, sname)
                        print(f"EXIT  ✅ {sid}-{sname}")

                    last_seen[name] = now

        cv2.imshow("Single CCTV Attendance (EXIT TOP | ENTRY BOTTOM)", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("🛑 Attendance stopped.")


if __name__ == "__main__":
    start_cctv_attendance()
