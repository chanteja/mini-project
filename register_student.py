import cv2
import os

def register_student(name, roll_no):
    folder_name = f"{name}_{roll_no}"
    path = os.path.join("dataset", folder_name)

    os.makedirs(path, exist_ok=True)

    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    count = 0

    print("📸 Capturing images... Look into camera (Press Q to stop)")

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        cv2.imshow("Register Student", frame)

        if count < 40:
            img_path = os.path.join(path, f"{count}.jpg")
            cv2.imwrite(img_path, frame)
            count += 1

        if cv2.waitKey(1) & 0xFF == ord("q") or count >= 40:
            break

    cam.release()
    cv2.destroyAllWindows()
    print(f"✅ Registered: {name} ({roll_no}) | Images: {count}")

if __name__ == "__main__":
    name = input("Enter Student Name: ")
    roll_no = input("Enter Roll No: ")
    register_student(name, roll_no)
