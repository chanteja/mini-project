# config.py

DB_CONFIG = {
    "host": "localhost",
    "user": "attendance_user",
    "password": "attend123",
    "database": "ai_attendance"
}

# CCTV RTSP URL
RTSP_URL = "rtsp://Admin1:Admin@123@10.10.46.155:554/stream1"

# If lag ekkuva aithe stream2 try cheyyi:
# RTSP_URL = "rtsp://Admin1:Admin@123@10.10.46.155:554/stream2"

DATASET_DIR = "dataset"
ENCODINGS_DIR = "encodings"
ENCODINGS_FILE = "encodings/face_encodings.pkl"
